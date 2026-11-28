import io
import tempfile
from unittest.mock import patch
from PIL import Image
from django.test import TestCase, Client, override_settings
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from .models import (NiveauFormation, EtapeNiveau, QuestionQuiz, ProgressionUtilisateur,
                     CategorieUrgence, GuidePremiersSecours, PublicationChallenge, ScoreJeu)
from .services.guides import _trouver_guides


class FormationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.niveau = NiveauFormation.objects.create(numero=1, titre="Découvrir le site", description="Fixture non clinique", seuil_reussite=100)
        cls.lecon = EtapeNiveau.objects.create(niveau=cls.niveau, numero=1, titre="Navigation", contenu="La navigation donne accès aux espaces.")
        cls.quiz = EtapeNiveau.objects.create(niveau=cls.niveau, numero=2, titre="Évaluation", type_etape="quiz")
        cls.question = QuestionQuiz.objects.create(etape=cls.quiz, question="Où voir les niveaux ?", options=["Formation", "Footer"], bonne_reponse=0, explication="La Formation présente le catalogue des niveaux.")
        cls.niveau2 = NiveauFormation.objects.create(numero=9, titre="Suite", description="Autre niveau")
        cls.suite = EtapeNiveau.objects.create(niveau=cls.niveau2, numero=1, titre="Suite", contenu="Un autre contenu non clinique.")
        # Simuler les publications héritées de phase 1 sans prétendre avoir
        # effectué une revue. Le workflow de phase 2 est testé séparément.
        NiveauFormation.objects.all().update(statut='publie')
        EtapeNiveau.objects.all().update(statut='publie')
        cls.niveau.refresh_from_db()
        cls.niveau2.refresh_from_db()
        cls.lecon.refresh_from_db()
        cls.quiz.refresh_from_db()
        cls.suite.refresh_from_db()

    def url(self, etape):
        return reverse('etape', args=[etape.pk])

    def test_get_ne_termine_pas_et_post_idempotent(self):
        self.assertEqual(self.client.get(self.url(self.lecon)).status_code, 200)
        self.assertFalse(ProgressionUtilisateur.objects.exists())
        self.assertEqual(self.client.post(self.url(self.lecon)).status_code, 302)
        self.client.post(self.url(self.lecon))
        self.assertEqual(ProgressionUtilisateur.objects.filter(termine=True).count(), 1)
        self.assertEqual(self.client.get('/formation/').context['pourcentage'], 33)

    def test_deux_sessions_isolees(self):
        self.client.post(self.url(self.lecon))
        autre = Client()
        self.assertEqual(autre.get('/formation/').context['acquis'], 0)
        self.assertEqual(autre.post(self.url(self.quiz)).status_code, 403)
        self.assertEqual(self.client.get('/formation/').context['acquis'], 1)

    def test_verrouillage_get_post_et_niveau_suivant(self):
        for etape in [self.quiz, self.suite]:
            self.assertEqual(self.client.get(self.url(etape)).status_code, 403)
            self.assertEqual(self.client.post(self.url(etape), {f'question_{self.question.pk}': 0, 'score':100}).status_code, 403)
        self.assertFalse(ProgressionUtilisateur.objects.exists())

    def test_quiz_corrige_serveur_et_reprise(self):
        self.client.post(self.url(self.lecon))
        q = f'question_{self.question.pk}'
        # Le GET ne révèle ni solution ni explication.
        self.assertNotContains(self.client.get(self.url(self.quiz)), self.question.explication)
        faux = self.client.post(self.url(self.quiz), {q: 1, 'score':100, 'termine':True})
        self.assertEqual(faux.context['score'], 0)
        self.assertContains(faux, self.question.explication)
        self.assertFalse(ProgressionUtilisateur.objects.get(etape=self.quiz).termine)
        self.assertEqual(self.client.get(self.url(self.suite)).status_code, 403)
        bon = self.client.post(self.url(self.quiz), {q:0})
        self.assertTrue(bon.context['reussi'])
        self.assertEqual(self.client.get(self.url(self.suite)).status_code, 200)
        reprise = self.client.post(self.url(self.quiz), {q:999})
        self.assertTrue(reprise.context['suivante'].ouverte)
        self.assertTrue(ProgressionUtilisateur.objects.get(etape=self.quiz).termine)
        self.assertEqual(ProgressionUtilisateur.objects.get(etape=self.quiz).score, 100)
        self.suite.statut = 'brouillon'
        self.suite.save()
        correction = self.client.post(self.url(self.quiz), {q:0})
        self.assertFalse(correction.context['suivante'].ouverte)
        self.assertNotContains(correction, 'Étape suivante →')

    def test_contenus_vides_brouillons_et_quiz_incomplet(self):
        for contenu, statut in [('', 'publie'), ('Lecon a rediger (prototype)', 'publie'), ('Contenu', 'brouillon'), ('Contenu', 'revue')]:
            EtapeNiveau.objects.filter(pk=self.lecon.pk).update(contenu=contenu, statut=statut)
            self.lecon.refresh_from_db()
            self.assertIn(self.client.post(self.url(self.lecon)).status_code, [403,404])
            self.assertEqual(self.client.get('/formation/').context['acquis'], 0)
        self.lecon.contenu, self.lecon.statut = 'Navigation du site.', 'publie'
        self.lecon.save()
        EtapeNiveau.objects.filter(pk=self.lecon.pk).update(statut='publie')
        self.client.post(self.url(self.lecon))
        self.question.delete()
        EtapeNiveau.objects.filter(pk=self.quiz.pk).update(statut='publie')
        self.assertEqual(self.client.post(self.url(self.quiz)).status_code, 403)

    def test_seuil_configurable_et_reponses_absentes(self):
        QuestionQuiz.objects.create(etape=self.quiz, question="Deuxième question", options=['Oui','Non'], bonne_reponse=0, explication='Explication non clinique.')
        self.niveau.seuil_reussite = 50
        self.niveau.save()
        NiveauFormation.objects.filter(pk=self.niveau.pk).update(statut='publie')
        EtapeNiveau.objects.filter(pk=self.quiz.pk).update(statut='publie')
        self.client.post(self.url(self.lecon))
        response = self.client.post(self.url(self.quiz), {f'question_{self.question.pk}':0})
        self.assertEqual(response.context['score'], 50)
        self.assertTrue(response.context['reussi'])

    def test_csrf_et_methodes(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post(self.url(self.lecon)).status_code, 403)
        client.get(self.url(self.lecon))
        token = client.cookies['csrftoken'].value
        self.assertEqual(client.post(self.url(self.lecon), HTTP_X_CSRFTOKEN=token).status_code, 302)
        self.assertEqual(self.client.put(self.url(self.lecon)).status_code, 405)

    def test_catalogue_vide(self):
        NiveauFormation.objects.all().delete()
        self.assertEqual(self.client.get('/formation/').context['pourcentage'], 0)

    def test_compte_optionnel(self):
        from django.contrib.auth.models import User
        user = User.objects.create_user('visiteur-test')
        self.client.force_login(user)
        self.client.post(self.url(self.lecon))
        self.assertEqual(ProgressionUtilisateur.objects.get(etape=self.lecon).utilisateur, user)


class SOSTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cat = CategorieUrgence.objects.create(nom='Brûlure', mots_cles='brulure,brule')
        cls.guide = GuidePremiersSecours.objects.create(categorie=cat, titre='Fixture', etapes=['Contenu de test non clinique'], source_reference='Test')

    def test_accents_casse(self):
        for texte in ['brulure', 'brûlure', 'brûlé', 'MON ENFANT EST BRÛLÉ']:
            self.assertEqual(_trouver_guides(texte)[1][0], self.guide)

    @patch('core.api_views.generer_reponse')
    def test_absence_guide_et_demande_vide_sans_ia(self, ia):
        self.assertEqual(self.client.post('/api/ask/', {'text':''}).status_code, 400)
        response = self.client.post('/api/ask/', {'text':'aucun mot connu'})
        self.assertContains(response, 'Aucun guide')
        ia.assert_not_called()

    @patch('core.api_views.generer_reponse')
    @patch('core.api_views.transcrire_audio', return_value='')
    def test_audio_vide_explicite_sans_ia(self, audio, ia):
        fichier = SimpleUploadedFile('test.webm', b'fake audio', content_type='audio/webm')
        response = self.client.post('/api/ask/', {'audio':fichier})
        self.assertEqual(response.status_code, 400)
        self.assertIn('Audio non transcrit', response.json()['error'])
        ia.assert_not_called()

    @patch('core.api_views.decrire_image')
    @patch('core.api_views.generer_reponse')
    def test_image_sans_guide_aucun_modele(self, ia, vision):
        with tempfile.TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media):
            for text in ['', 'aucun mot connu']:
                fichier = SimpleUploadedFile('test.jpg', b'fixture', content_type='image/jpeg')
                self.client.post('/api/ask/', {'text':text,'image':fichier})
            ia.assert_not_called()
            vision.assert_not_called()

    @patch('core.api_views.generer_reponse')
    def test_guide_inactif_sans_ia(self, ia):
        self.guide.actif = False
        self.guide.save()
        self.client.post('/api/ask/', {'text':'brûlure'})
        ia.assert_not_called()

    @patch('core.api_views.generer_reponse', side_effect=ConnectionError)
    def test_repli_guide_sans_ollama(self, ia):
        response = self.client.post('/api/ask/', {'text':'brûlure'})
        self.assertIn('Contenu de test non clinique', response.json()['advice'])
        self.assertNotIn('Mode hors ligne', response.json()['advice'])


class SocleTests(TestCase):
    def test_pages_et_navigation(self):
        for path in ['/', '/chat/', '/formation/', '/jeu/', '/salubrite/', '/installation/']:
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, 'Navigation principale mobile')
            self.assertContains(response, 'site-footer')
            if path != '/installation/':
                self.assertContains(response, 'aria-current="page"', count=2)

    def test_score_borne_et_csrf(self):
        for score, bonnes in [(60000,999),(-1,0),(180,0),('abc',1)]:
            self.assertEqual(self.client.post('/api/score-jeu/', {'score':score,'bonnes':bonnes}).status_code,410)
        self.assertFalse(ScoreJeu.objects.exists())
        self.assertEqual(self.client.post('/api/score-jeu/', {'score':150,'bonnes':5}).status_code,410)
        self.assertFalse(ScoreJeu.objects.exists())
        self.assertEqual(Client(enforce_csrf_checks=True).post('/api/score-jeu/', {'score':0,'bonnes':0}).status_code,403)

    def test_salubrite_csrf_revue_et_image_valide(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post('/api/challenge/').status_code,403)
        client.get('/salubrite/')
        token = client.cookies['csrftoken'].value
        image = io.BytesIO()
        Image.new('RGB',(2,2)).save(image,format='PNG')
        with tempfile.TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media):
            response = client.post('/api/challenge/', {'pseudo':'Test','quartier':'Test','photo_avant':SimpleUploadedFile('test.png',image.getvalue(),content_type='image/png')}, HTTP_X_CSRFTOKEN=token)
            self.assertEqual(response.status_code,200)
            self.assertFalse(PublicationChallenge.objects.get().approuve)
            self.assertNotContains(client.get('/salubrite/'), 'Photo avant')
            response = client.post('/api/challenge/', {'pseudo':'Test','quartier':'Test','photo_avant':SimpleUploadedFile('fake.png',b'not an image')}, HTTP_X_CSRFTOKEN=token)
            self.assertEqual(response.status_code,400)

    def test_coordonnees_invalides(self):
        for lat,lng in [('nan',1),(91,0),(0,181)]:
            self.assertEqual(self.client.get('/api/structures/', {'lat':lat,'lng':lng}).status_code,400)
