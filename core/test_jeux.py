import io
from datetime import timedelta
from unittest.mock import patch
from django.contrib.auth.models import User, Permission
from django.core.exceptions import ValidationError, PermissionDenied
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from .models import (NiveauFormation, EtapeNiveau, QuestionQuiz, PartieJeu, ReponseJeu,
                     ScenarioJeu, NoeudScenario, ChoixScenario, ProgressionUtilisateur, Certificat, ScoreJeu)
from .services.jeux import banque, agir
from .services.scenarios import graphe_scenario
from .services.editorial import transition


class JeuxTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.niveau=NiveauFormation.objects.create(numero=90,titre='Navigation non clinique',description='Fixture de test')
        cls.etape=EtapeNiveau.objects.create(niveau=cls.niveau,numero=1,titre='Comprendre le site',type_etape='quiz')
        cls.q1=QuestionQuiz.objects.create(etape=cls.etape,question='Où voir les leçons ?',options=['Formation','Jeux'],bonne_reponse=0,explication='Les leçons sont dans Formation.',autorise_jeux=True)
        cls.q2=QuestionQuiz.objects.create(etape=cls.etape,question='Une étape vide est-elle acquise ?',options=['Oui','Non'],bonne_reponse=1,explication='Seuls les contenus réellement terminés sont acquis.',autorise_jeux=True)
        # Fixtures publiées, sans prétendre attribuer une vraie revue médicale.
        NiveauFormation.objects.filter(pk=cls.niveau.pk).update(statut='publie')
        EtapeNiveau.objects.filter(pk=cls.etape.pk).update(statut='publie')

    def demarrer(self,mode='quiz',client=None):
        client=client or self.client
        route=reverse('jeu_quiz',args=[self.etape.pk]) if mode=='quiz' else reverse('jeu_chrono')
        lancement=client.get(route)
        response=client.post(route,{'jeton':lancement.context['jeton']})
        self.assertEqual(response.status_code,302)
        return PartieJeu.objects.get(pk=response.url.strip('/').split('/')[-1])

    def url(self,p):
        return reverse('partie_jeu',args=[p.pk])

    def test_visibilite_publie_et_autorise_seulement(self):
        self.assertEqual(len(banque()),2)
        self.assertContains(self.client.get('/jeu/'),self.etape.titre)
        for statut in ['brouillon','revue','approuve']:
            EtapeNiveau.objects.filter(pk=self.etape.pk).update(statut=statut)
            self.assertEqual(banque(),[])
            self.assertEqual(self.client.get('/jeu/chrono/').status_code,404)
            self.assertNotContains(self.client.get('/jeu/'),self.etape.titre)
        EtapeNiveau.objects.filter(pk=self.etape.pk).update(statut='publie')
        QuestionQuiz.objects.filter(etape=self.etape).update(autorise_jeux=False)
        self.assertEqual(banque(),[])
        self.assertContains(self.client.get('/jeu/'),'En préparation')

    def test_formation_privee_demo_ou_quiz_incomplet_exclus(self):
        NiveauFormation.objects.filter(pk=self.niveau.pk).update(statut='revue')
        self.assertEqual(banque(),[])
        NiveauFormation.objects.filter(pk=self.niveau.pk).update(statut='publie',demonstration=True)
        self.assertEqual(banque(),[])
        NiveauFormation.objects.filter(pk=self.niveau.pk).update(demonstration=False)
        QuestionQuiz.objects.filter(pk=self.q1.pk).update(explication='')
        self.assertEqual(banque(),[])

    def test_demarrage_post_csrf_et_idempotent(self):
        url=reverse('jeu_chrono')
        response=self.client.get(url)
        self.assertFalse(PartieJeu.objects.exists())
        jeton=response.context['jeton']
        self.client.post(url,{'jeton':jeton})
        p=PartieJeu.objects.get()
        echeance=p.echeance
        self.client.post(url,{'jeton':jeton,'score':999})
        p.refresh_from_db()
        self.assertEqual(p.echeance,echeance)
        self.assertEqual(PartieJeu.objects.count(),1)
        self.assertEqual(Client(enforce_csrf_checks=True).post(url,{'jeton':jeton}).status_code,403)

    def test_correction_et_score_entierement_serveur(self):
        p=self.demarrer()
        page=self.client.get(self.url(p))
        self.assertNotContains(page,self.q1.explication)
        self.assertNotContains(page,'bonne_reponse')
        self.client.post(self.url(p),{'action':'repondre','numero':0,'choix':0,'score':999,'bonnes':999})
        correction=self.client.get(self.url(p))
        self.assertContains(correction,self.q1.explication)
        self.assertContains(correction,'Temps de lecture libre')
        self.client.post(self.url(p),{'action':'continuer','numero':0})
        self.client.post(self.url(p),{'action':'repondre','numero':1,'choix':0})
        self.client.post(self.url(p),{'action':'continuer','numero':1})
        p.refresh_from_db()
        self.assertEqual(p.statut,'terminee')
        self.assertEqual(p.score,50)
        self.assertEqual(p.reponses.filter(correct=True).count(),1)
        bilan=self.client.get(self.url(p))
        self.assertContains(bilan,'1 choix à revoir')
        self.assertContains(bilan,self.q2.explication)
        self.assertFalse(ProgressionUtilisateur.objects.exists())
        self.assertFalse(Certificat.objects.exists())

    def test_reponses_inventees_ou_hors_ordre_refusees(self):
        p=self.demarrer()
        for data in [{'numero':1,'choix':0},{'numero':0,'choix':8},{'numero':0,'choix':-1}]:
            self.assertEqual(self.client.post(self.url(p),{'action':'repondre',**data}).status_code,400)
        self.assertFalse(p.reponses.exists())

    def test_double_reponse_et_double_fin(self):
        p=self.demarrer()
        for choix in [0,1,0]:
            self.client.post(self.url(p),{'action':'repondre','numero':0,'choix':choix})
        self.assertEqual(p.reponses.count(),1)
        self.assertTrue(p.reponses.get().correct)
        self.client.post(self.url(p),{'action':'arreter'})
        p.refresh_from_db()
        date=p.terminee_le
        for _ in range(2):
            self.client.post(self.url(p),{'action':'arreter','score':100})
        p.refresh_from_db()
        self.assertEqual(p.terminee_le,date)
        self.assertEqual(p.score,50)
        with self.assertRaises(IntegrityError),transaction.atomic():
            ReponseJeu.objects.create(partie=p,numero=0,choix=1)

    def test_isolation_sessions_historique_et_csrf_reponse(self):
        p=self.demarrer()
        autre=Client()
        self.assertEqual(autre.get(self.url(p)).status_code,404)
        self.assertEqual(autre.post(self.url(p),{'action':'arreter'}).status_code,404)
        self.assertFalse(autre.get('/jeu/').context['parties'])
        self.assertEqual(Client(enforce_csrf_checks=True).post(self.url(p),{'action':'arreter'}).status_code,403)
        self.assertFalse(p.reponses.exists())

    def test_chrono_expiration_exacte_et_score_non_declare(self):
        p=self.demarrer('chrono')
        with patch('core.services.jeux.timezone.now',return_value=p.echeance):
            self.client.post(self.url(p),{'action':'repondre','numero':0,'choix':0,'score':100})
        p.refresh_from_db()
        self.assertEqual(p.statut,'expiree')
        self.assertEqual(p.score,0)
        self.assertFalse(p.reponses.exists())

    def test_pause_correction_et_double_continuer_sans_remise_a_zero(self):
        p=self.demarrer('chrono')
        maintenant=p.echeance-timedelta(seconds=40)
        with patch('core.services.jeux.timezone.now',return_value=maintenant):
            self.client.post(self.url(p),{'action':'repondre','numero':0,'choix':0})
        p.refresh_from_db()
        self.assertEqual(p.reste_ms,40000)
        self.assertIsNone(p.echeance)
        plus_tard=maintenant+timedelta(hours=2)
        with patch('core.services.jeux.timezone.now',return_value=plus_tard):
            self.assertContains(self.client.get(self.url(p)),'Temps de lecture libre')
            self.client.post(self.url(p),{'action':'continuer','numero':0})
        p.refresh_from_db()
        self.assertEqual(p.echeance,plus_tard+timedelta(seconds=40))
        echeance=p.echeance
        with patch('core.services.jeux.timezone.now',return_value=plus_tard+timedelta(seconds=1)):
            self.client.post(self.url(p),{'action':'continuer','numero':0})
        p.refresh_from_db()
        self.assertEqual(p.echeance,echeance)

    def test_expiration_forgee_ne_termine_pas_et_get_ne_reinitialise_pas(self):
        p=self.demarrer('chrono')
        debut=p.echeance-timedelta(seconds=60)
        with patch('core.services.jeux.timezone.now',return_value=debut+timedelta(seconds=5)):
            self.client.post(self.url(p),{'action':'expirer'})
            self.client.get(self.url(p))
        p.refresh_from_db()
        self.assertEqual(p.statut,'en_cours')
        self.assertEqual(p.echeance,debut+timedelta(seconds=60))

    def test_entrainement_sans_limite_de_temps(self):
        p=self.demarrer()
        self.assertIsNone(p.echeance)
        with patch('core.services.jeux.timezone.now',return_value=timezone.now()+timedelta(days=2)):
            self.client.post(self.url(p),{'action':'repondre','numero':0,'choix':0})
        p.refresh_from_db()
        self.assertEqual(p.statut,'correction')

    def test_retrait_ou_modification_retire_selection_et_cache_correction(self):
        p=self.demarrer()
        self.client.post(self.url(p),{'action':'repondre','numero':0,'choix':0})
        self.q1.question='Nouveau brouillon privé'
        self.q1.save()
        self.assertEqual(banque(),[])
        page=self.client.get(self.url(p))
        self.assertNotContains(page,self.q1.explication)
        self.assertContains(page,'Contenu indisponible')
        self.client.post(self.url(p),{'action':'continuer','numero':0})
        p.refresh_from_db()
        self.assertEqual(p.statut,'annulee')
        self.assertEqual(p.reponses.count(),1)

    def test_defi_six_questions_max_sans_doublons(self):
        for n in range(8):
            QuestionQuiz.objects.create(etape=self.etape,question=f'Question non clinique {n}',options=['A','B'],bonne_reponse=0,explication='Fixture',autorise_jeux=True)
        EtapeNiveau.objects.filter(pk=self.etape.pk).update(statut='publie')
        p=self.demarrer('chrono')
        ids=[q['id'] for q in p.instantane['questions']]
        self.assertEqual(len(ids),6)
        self.assertEqual(len(set(ids)),6)

    def test_api_historique_ne_cree_plus_de_scores(self):
        self.assertEqual(self.client.post('/api/score-jeu/',{'score':150,'bonnes':5}).status_code,410)
        self.assertFalse(ScoreJeu.objects.exists())


class ScenarioTests(TestCase):
    def setUp(self):
        call_command('seed_scenario_demo',stdout=io.StringIO())
        self.scenario=ScenarioJeu.objects.get(demonstration=True)
        self.user=User.objects.create_user('aperçu-test',is_staff=True)
        self.user.user_permissions.add(Permission.objects.get(codename='view_scenariojeu'))

    def demarrer(self):
        self.client.force_login(self.user)
        route=reverse('apercu_scenario',args=[self.scenario.pk])
        response=self.client.get(route)
        self.assertContains(response,'Aperçu privé non clinique')
        self.client.post(route,{'jeton':response.context['jeton']})
        return PartieJeu.objects.get()

    def test_apercu_permissionne_pas_de_publication(self):
        route=reverse('apercu_scenario',args=[self.scenario.pk])
        self.assertEqual(self.client.get(route).status_code,404)
        simple=User.objects.create_user('staff-sans-permission',is_staff=True)
        self.client.force_login(simple)
        self.assertEqual(self.client.get(route).status_code,404)
        p=self.demarrer()
        self.assertTrue(p.apercu)
        self.scenario.refresh_from_db()
        self.assertEqual(self.scenario.statut,'brouillon')
        self.assertIsNone(self.scenario.approuve_par)
        self.assertFalse(self.client.get('/jeu/').context['parties'])
        self.client.logout()
        self.assertEqual(self.client.get(reverse('partie_jeu',args=[p.pk])).status_code,404)

    def test_branche_consequence_explication_et_bilan(self):
        p=self.demarrer()
        url=reverse('partie_jeu',args=[p.pk])
        self.client.post(url,{'action':'repondre','numero':0,'choix':0})
        correction=self.client.get(url)
        self.assertContains(correction,'Conséquence pédagogique')
        self.assertContains(correction,'L’espace Formation contient les leçons et leurs étapes.')
        self.client.post(url,{'action':'continuer','numero':0,'suivant':999})
        p.refresh_from_db()
        self.assertEqual(p.noeud_courant,str(self.scenario.noeuds.get(ordre=2).pk))
        self.client.post(url,{'action':'repondre','numero':1,'choix':1})
        self.client.post(url,{'action':'continuer','numero':1})
        p.refresh_from_db()
        self.assertEqual(p.statut,'terminee')
        self.assertEqual(p.score,50)
        self.assertEqual(p.noeud_courant,str(self.scenario.noeuds.get(ordre=4).pk))
        self.assertContains(self.client.get(url),'Une étape en préparation ne peut pas être terminée.')
        self.assertFalse(ProgressionUtilisateur.objects.exists())
        self.assertFalse(Certificat.objects.exists())

    def test_autre_branche_et_doubles_soumissions(self):
        p=self.demarrer()
        for numero in [0,1]:
            for _ in range(2):
                agir(p.pk,'repondre',numero,0)
            for _ in range(2):
                agir(p.pk,'continuer',numero)
        p.refresh_from_db()
        self.assertEqual(p.score,100)
        self.assertEqual(p.reponses.count(),2)
        self.assertEqual(p.noeud_courant,str(self.scenario.noeuds.get(ordre=3).pk))

    def test_graphe_boucle_et_noeud_inaccessible_refuses(self):
        premier=self.scenario.noeuds.get(ordre=1)
        choix=premier.choix.first()
        choix.suivant=premier
        choix.save()
        with self.assertRaises(ValidationError):
            graphe_scenario(self.scenario)
        choix.suivant=self.scenario.noeuds.get(ordre=2)
        choix.save()
        NoeudScenario.objects.create(scenario=self.scenario,ordre=8,titre='Isolé',contexte='Fixture',bilan='Sans accès')
        with self.assertRaises(ValidationError):
            graphe_scenario(self.scenario)

    def test_transition_entre_scenarios_refusee(self):
        autre=ScenarioJeu.objects.create(titre='Autre',description='Fixture')
        fin=NoeudScenario.objects.create(scenario=autre,ordre=1,titre='Fin',contexte='Fixture',bilan='Fin')
        choix=self.scenario.noeuds.get(ordre=1).choix.first()
        choix.suivant=fin
        with self.assertRaises(ValidationError):
            choix.full_clean()

    def test_publication_scenario_permissions_et_invalidation(self):
        auteur=User.objects.create_user('auteur-scénario',is_staff=True)
        relecteur=User.objects.create_user('relecteur-scénario',is_staff=True)
        publieur=User.objects.create_user('publication-scénario',is_staff=True)
        for user,extra in [(auteur,[]),(relecteur,['approuver_scenariojeu']),(publieur,['publier_scenariojeu'])]:
            user.user_permissions.add(*Permission.objects.filter(codename__in=['change_scenariojeu']+extra))
        self.scenario.auteur=auteur
        self.scenario.demonstration=False
        self.scenario.save()
        transition(self.scenario,'revue',auteur)
        with self.assertRaises(PermissionDenied):
            transition(self.scenario,'approuve',auteur)
        transition(self.scenario,'approuve',relecteur)
        transition(self.scenario,'publie',publieur)
        self.assertContains(self.client.get('/jeu/'),self.scenario.titre)
        noeud=self.scenario.noeuds.first()
        noeud.contexte='Texte corrigé'
        noeud.save()
        self.scenario.refresh_from_db()
        self.assertEqual(self.scenario.statut,'brouillon')
        self.assertNotContains(self.client.get('/jeu/'),self.scenario.titre)

    def test_seed_idempotent(self):
        call_command('seed_scenario_demo',stdout=io.StringIO())
        self.assertEqual(ScenarioJeu.objects.count(),1)
        self.assertEqual(NoeudScenario.objects.count(),4)
