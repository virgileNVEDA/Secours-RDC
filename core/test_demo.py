import io
import tempfile
from pathlib import Path
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage
from django.core.management import call_command
from django.test import TestCase, Client, override_settings
from django.urls import reverse
from secours_rdc.local_config import demo_mode as configuration_demo
from unittest.mock import patch
from .models import NiveauFormation, EtapeNiveau, ProgressionUtilisateur, PartieJeu, ScenarioJeu, Certificat


@override_settings(DEBUG=True, SECOURS_DEMO_MODE=True)
class DemoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_demo', stdout=io.StringIO())
        call_command('seed_scenario_demo', stdout=io.StringIO())
        cls.niveau = NiveauFormation.objects.get(demonstration=True)
        cls.lecon = cls.niveau.etapes.get(type_etape='lecon')
        cls.quiz = cls.niveau.etapes.get(type_etape='quiz')
        cls.scenario = ScenarioJeu.objects.get(demonstration=True)

    def setUp(self):
        self.client = Client(HTTP_HOST='localhost', REMOTE_ADDR='127.0.0.1')

    def url(self, name, obj):
        return reverse(name, args=[obj.pk])

    def terminer_formation(self):
        self.client.post(self.url('etape', self.lecon))
        return self.client.post(self.url('etape', self.quiz), {
            f'question_{q.pk}': q.bonne_reponse for q in self.quiz.questions.all()})

    def lancer(self, mode, obj):
        url = self.url(mode, obj)
        lancement = self.client.get(url)
        reponse = self.client.post(url, {'jeton': lancement.context['jeton']})
        self.assertEqual(reponse.status_code, 302)
        return PartieJeu.objects.latest('cree_le')

    def test_formation_complete_sans_publication(self):
        avant = list(NiveauFormation.objects.values()) + list(EtapeNiveau.objects.values()) + list(ScenarioJeu.objects.values())
        accueil = self.client.get('/')
        self.assertContains(accueil, self.url('niveau', self.niveau))
        self.assertContains(accueil, 'Mode démonstration — contenus en cours de préparation')
        self.assertEqual(accueil['Cache-Control'], 'private, no-store')
        self.assertContains(self.client.get(reverse('formation')), self.niveau.titre)
        self.assertContains(self.client.get(self.url('niveau', self.niveau)), self.lecon.titre)
        self.assertEqual(self.client.get(self.url('etape', self.quiz)).status_code, 403)
        self.assertEqual(self.client.post(self.url('etape', self.quiz)).status_code, 403)
        self.assertEqual(self.client.get(self.url('etape', self.lecon)).status_code, 200)
        self.assertFalse(ProgressionUtilisateur.objects.exists())
        correction = self.terminer_formation()
        self.assertEqual(correction.context['score'], 100)
        self.assertEqual(len(correction.context['corrections']), 3)
        self.assertEqual(self.client.get(self.url('niveau', self.niveau)).context['niveau'].pourcentage, 100)
        self.assertEqual(self.client.get('/').context['acquis'], 2)
        self.assertEqual(ProgressionUtilisateur.objects.filter(termine=True, session_id__startswith='demo:').count(), 2)
        apres = list(NiveauFormation.objects.values()) + list(EtapeNiveau.objects.values()) + list(ScenarioJeu.objects.values())
        self.assertEqual(avant, apres)
        self.assertFalse(Certificat.objects.exists())

    def test_quiz_echec_correction_et_csrf(self):
        self.client.post(self.url('etape', self.lecon))
        reponse = self.client.post(self.url('etape', self.quiz), {'score': 100})
        self.assertEqual(reponse.context['score'], 0)
        self.assertFalse(ProgressionUtilisateur.objects.get(etape=self.quiz).termine)
        strict = Client(enforce_csrf_checks=True, HTTP_HOST='localhost')
        self.assertEqual(strict.post(self.url('etape', self.lecon)).status_code, 403)

    def test_lecon_vide_jamais_acquise(self):
        vide = EtapeNiveau.objects.create(niveau=self.niveau, numero=3, titre='A rédiger')
        ProgressionUtilisateur.objects.create(session_id='demo:' + self.client.session.session_key, etape=vide, termine=True)
        programme = self.client.get(self.url('niveau', self.niveau))
        self.assertContains(programme, 'En préparation')
        self.assertEqual(programme.context['niveau'].acquis, 0)
        self.assertEqual(self.client.get(self.url('etape', vide)).status_code, 403)
        self.assertEqual(self.client.post(self.url('etape', vide)).status_code, 403)

    def test_quiz_jeu_et_scenario_normaux(self):
        self.assertContains(self.client.get(reverse('jeu')), self.scenario.titre)
        for mode, objet in [('jeu_quiz', self.quiz), ('jeu_scenario', self.scenario)]:
            partie = self.lancer(mode, objet)
            self.assertFalse(partie.apercu)
            self.assertTrue(partie.instantane['demo_mode'])
            url = self.url('partie_jeu', partie)
            for numero in range(3 if mode == 'jeu_quiz' else 2):
                choix = list(self.quiz.questions.order_by('pk'))[numero].bonne_reponse if mode == 'jeu_quiz' else 0
                donnees = {'action': 'repondre', 'numero': numero, 'choix': choix, 'score': 999}
                self.client.post(url, donnees)
                self.client.post(url, donnees)
                self.assertContains(self.client.get(url), 'Temps de lecture libre')
                self.client.post(url, {'action': 'continuer', 'numero': numero})
            partie.refresh_from_db()
            self.assertEqual(partie.statut, 'terminee')
            self.assertEqual(partie.score, 100)
            self.assertEqual(partie.reponses.count(), 3 if mode == 'jeu_quiz' else 2)
            self.assertEqual(self.client.get(url).status_code, 200)
            autre = Client(HTTP_HOST='localhost')
            self.assertEqual(autre.get(url).status_code, 404)
        self.assertFalse(ProgressionUtilisateur.objects.exists())
        self.assertFalse(Certificat.objects.exists())

    def test_retour_normal_masque_drafts_et_resultats(self):
        self.terminer_formation()
        partie = self.lancer('jeu_scenario', self.scenario)
        with override_settings(SECOURS_DEMO_MODE=False):
            self.assertNotContains(self.client.get('/'), self.niveau.titre)
            self.assertNotContains(self.client.get('/'), 'Mode démonstration')
            self.assertEqual(self.client.get('/').context['acquis'], 0)
            for name, objet in [('niveau', self.niveau), ('etape', self.lecon), ('jeu_quiz', self.quiz), ('jeu_scenario', self.scenario), ('partie_jeu', partie)]:
                self.assertEqual(self.client.get(self.url(name, objet)).status_code, 404)
                if name != 'niveau':
                    self.assertEqual(self.client.post(self.url(name, objet)).status_code, 404)
            self.assertNotContains(self.client.get('/jeu/'), self.scenario.titre)
            self.assertNotContains(self.client.get('/formation/?demo=1&SECOURS_DEMO_MODE=1'), self.niveau.titre)
        self.assertEqual(self.client.get(self.url('niveau', self.niveau)).context['niveau'].pourcentage, 100)

    def test_progression_normale_preservee_et_deux_visiteurs(self):
        # Publication de fixtures uniquement, dans la base de test.
        NiveauFormation.objects.filter(pk=self.niveau.pk).update(statut='publie')
        self.niveau.etapes.update(statut='publie')
        with override_settings(SECOURS_DEMO_MODE=False):
            self.terminer_formation()
            self.assertEqual(self.client.get(self.url('niveau', self.niveau)).context['niveau'].pourcentage, 100)
        self.assertEqual(self.client.get(self.url('niveau', self.niveau)).context['niveau'].pourcentage, 0)
        self.terminer_formation()
        autre = Client(HTTP_HOST='localhost')
        self.assertEqual(autre.get(self.url('niveau', self.niveau)).context['niveau'].pourcentage, 0)
        self.assertEqual(ProgressionUtilisateur.objects.filter(termine=True).count(), 4)
        with override_settings(SECOURS_DEMO_MODE=False):
            self.assertEqual(self.client.get(self.url('niveau', self.niveau)).context['niveau'].pourcentage, 100)

    def test_gardes_locales(self):
        for host, remote in [('localhost', '192.168.1.2'), ('example.com', '127.0.0.1')]:
            with override_settings(ALLOWED_HOSTS=['localhost', 'example.com']):
                client = Client(HTTP_HOST=host, REMOTE_ADDR=remote, HTTP_X_FORWARDED_FOR='127.0.0.1')
                self.assertEqual(client.get(self.url('niveau', self.niveau)).status_code, 404)
        for host, remote in [('127.0.0.1:8000', '127.0.0.1'), ('[::1]:8000', '::1')]:
            self.assertEqual(Client(HTTP_HOST=host, REMOTE_ADDR=remote).get(self.url('niveau', self.niveau)).status_code, 200)
        with override_settings(DEBUG=False):
            self.assertEqual(self.client.get(self.url('niveau', self.niveau)).status_code, 404)

    def test_medias_prives_suivent_le_mode(self):
        with tempfile.TemporaryDirectory() as dossier, patch.object(
                NiveauFormation._meta.get_field('illustration'), 'storage', FileSystemStorage(location=dossier)):
            niveau = NiveauFormation.objects.get(pk=self.niveau.pk)
            niveau.illustration.save('demo.png', ContentFile(b'image de test'))
            url = reverse('formation_image', args=['niveau', self.niveau.pk])
            reponse = self.client.get(url)
            self.assertEqual(reponse.status_code, 200)
            reponse.close()
            with override_settings(SECOURS_DEMO_MODE=False):
                self.assertEqual(self.client.get(url).status_code, 404)

    def test_configuration_desactivee_par_defaut(self):
        with tempfile.TemporaryDirectory() as dossier, patch.dict('os.environ', {}, clear=True):
            racine = Path(dossier)
            self.assertFalse(configuration_demo(racine))
            (racine / '.local-settings.json').write_text('{"SECOURS_DEMO_MODE": true}', encoding='utf-8')
            self.assertTrue(configuration_demo(racine))
            with patch.dict('os.environ', {'SECOURS_DEMO_MODE': '0'}):
                self.assertFalse(configuration_demo(racine))
