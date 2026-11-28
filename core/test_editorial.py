import io
import tempfile
from unittest.mock import patch
from PIL import Image
from django.contrib.auth.models import User, Permission
from django.core.exceptions import ValidationError, PermissionDenied
from django.core.files.storage import FileSystemStorage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, Client
from django.urls import reverse
from .models import NiveauFormation, EtapeNiveau, SectionLecon, QuestionQuiz, ProgressionUtilisateur, EvenementEditorial
from .services.editorial import transition
from .forms import QuestionQuizForm


class EditorialTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.auteur = User.objects.create_user('redaction-test', is_staff=True)
        cls.relecteur = User.objects.create_user('revue-test', is_staff=True)
        cls.editeur = User.objects.create_user('publication-test', is_staff=True)
        for user, supplement in [(cls.auteur, []), (cls.relecteur, ['approuver']), (cls.editeur, ['publier'])]:
            codes = [f'{action}_{modele}' for modele in ['niveauformation', 'etapeniveau', 'questionquiz', 'sectionlecon'] for action in ['view', 'change', 'add'] + supplement]
            user.user_permissions.add(*Permission.objects.filter(content_type__app_label='core', codename__in=codes))
        cls.niveau = NiveauFormation.objects.create(numero=1, titre='Titre privé de formation', description='Description privée', sources='Documentation du site', auteur=cls.auteur)
        cls.lecon = EtapeNiveau.objects.create(niveau=cls.niveau, numero=1, titre='Titre privé de leçon', objectifs='Utiliser la navigation', points_cles='Conserver ses cookies', sources='Documentation du site', auteur=cls.auteur)
        cls.section = SectionLecon.objects.create(etape=cls.lecon, ordre=1, titre='Navigation du site', texte='Quatre espaces sont accessibles depuis la navigation.')
        cls.quiz = EtapeNiveau.objects.create(niveau=cls.niveau, numero=2, type_etape='quiz', titre='Évaluation du site', sources='Documentation du site', auteur=cls.auteur)
        cls.question = QuestionQuiz.objects.create(etape=cls.quiz, question='Où voir les niveaux ?', options=['Formation', 'Jeux'], bonne_reponse=0, explication='Le catalogue se trouve dans Formation.')

    def publier(self, obj):
        transition(obj, 'revue', self.auteur)
        transition(obj, 'approuve', self.relecteur)
        return transition(obj, 'publie', self.editeur)

    def publier_parcours(self):
        for obj in [self.lecon, self.quiz, self.niveau]:
            self.publier(obj)

    def test_workflow_permissions_et_dates(self):
        with self.assertRaises(ValidationError):
            transition(self.lecon, 'publie', self.editeur)
        transition(self.lecon, 'revue', self.auteur)
        with self.assertRaises(PermissionDenied):
            transition(self.lecon, 'approuve', self.auteur)
        approuve = transition(self.lecon, 'approuve', self.relecteur)
        self.assertEqual(approuve.approuve_par, self.relecteur)
        self.assertIsNotNone(approuve.soumis_le)
        self.assertIsNotNone(approuve.approuve_le)
        with self.assertRaises(PermissionDenied):
            transition(self.lecon, 'publie', self.relecteur)
        publie = transition(self.lecon, 'publie', self.editeur)
        self.assertIsNotNone(publie.publie_le)
        self.assertEqual(EvenementEditorial.objects.count(), 3)

    def test_auteur_ne_peut_pas_approuver_son_contenu(self):
        permission = Permission.objects.get(codename='approuver_etapeniveau')
        self.auteur.user_permissions.add(permission)
        auteur = User.objects.get(pk=self.auteur.pk)
        transition(self.lecon, 'revue', auteur)
        with self.assertRaises(ValidationError):
            transition(self.lecon, 'approuve', auteur)

    def test_modification_retire_approbation_et_publication(self):
        publie = self.publier(self.lecon)
        publie.titre = 'Titre modifié'
        publie.save(update_fields=['titre'])
        publie.refresh_from_db()
        self.assertEqual(publie.statut, 'brouillon')
        self.assertIsNone(publie.approuve_par)
        self.assertIsNone(publie.publie_le)
        self.assertEqual(EvenementEditorial.objects.first().apres, 'brouillon')
        with self.assertRaises(ValidationError):
            transition(publie, 'publie', self.editeur)

    def test_sections_et_questions_invalident_parent(self):
        self.publier(self.lecon)
        self.section.texte = 'Texte mis à jour'
        self.section.save()
        self.lecon.refresh_from_db()
        self.assertEqual(self.lecon.statut, 'brouillon')
        self.publier(self.quiz)
        self.question.explication = 'Explication modifiée'
        self.question.save()
        self.quiz.refresh_from_db()
        self.assertEqual(self.quiz.statut, 'brouillon')
        self.publier(self.quiz)
        self.question.delete()
        self.quiz.refresh_from_db()
        self.assertEqual(self.quiz.statut, 'brouillon')

    def test_statut_forge_par_save_refuse(self):
        self.lecon.statut = 'approuve'
        with self.assertRaises(ValidationError):
            self.lecon.save()
        with self.assertRaises(ValidationError):
            NiveauFormation.objects.create(numero=10, titre='Tentative', description='Test', statut='publie')

    def test_brouillons_invisibles_et_apercu_permissionne(self):
        response = self.client.get('/formation/')
        self.assertNotContains(response, self.niveau.titre)
        self.assertContains(response, 'En préparation')
        for route, obj in [('niveau', self.niveau), ('etape', self.lecon), ('apercu_niveau', self.niveau), ('apercu_etape', self.lecon)]:
            self.assertEqual(self.client.get(reverse(route,args=[obj.pk])).status_code,404)
        simple_staff = User.objects.create_user('staff-sans-droits', is_staff=True)
        self.client.force_login(simple_staff)
        self.assertEqual(self.client.get(reverse('apercu_etape',args=[self.lecon.pk])).status_code,404)
        self.client.force_login(self.auteur)
        url = reverse('apercu_etape',args=[self.lecon.pk])
        self.assertContains(self.client.get(url), self.section.texte)
        self.assertEqual(self.client.post(url).status_code,405)
        self.assertFalse(ProgressionUtilisateur.objects.exists())

    def test_titre_etape_brouillon_non_divulgue(self):
        self.publier(self.niveau)
        response = self.client.get(reverse('niveau',args=[self.niveau.pk]))
        self.assertNotContains(response, self.lecon.titre)
        self.assertContains(response, 'Contenu en préparation')
        self.assertEqual(self.client.get(reverse('etape',args=[self.lecon.pk])).status_code,404)

    def test_revue_et_approbation_restent_privees(self):
        for cible, acteur in [('revue',self.auteur),('approuve',self.relecteur)]:
            transition(self.niveau,cible,acteur)
            self.assertNotContains(self.client.get('/formation/'),self.niveau.titre)
            self.assertEqual(self.client.get(reverse('niveau',args=[self.niveau.pk])).status_code,404)
        self.publier(self.lecon)
        self.assertEqual(self.client.get(reverse('etape',args=[self.lecon.pk])).status_code,404)

    def test_retrait_conserve_les_achevements(self):
        self.publier_parcours()
        self.client.post(reverse('etape',args=[self.lecon.pk]))
        self.assertEqual(self.client.get('/formation/').context['pourcentage'],50)
        transition(self.niveau,'brouillon',self.auteur)
        self.assertEqual(self.client.get('/formation/').context['acquis'],0)
        self.assertEqual(ProgressionUtilisateur.objects.filter(termine=True).count(),1)
        self.publier(self.niveau)
        self.assertEqual(self.client.get('/formation/').context['pourcentage'],50)

    def test_video_alternative_obligatoire_et_fichier_manquant(self):
        self.lecon.video='videos/absente.mp4'
        with self.assertRaises(ValidationError):
            self.lecon.full_clean()
        self.lecon.video_description='Présentation non clinique'
        self.lecon.video_transcription='Transcription de la démonstration du site.'
        self.lecon.save()
        self.publier_parcours()
        response=self.client.get(reverse('etape',args=[self.lecon.pk]))
        self.assertNotContains(response,'<video')
        self.assertContains(response,self.lecon.video_transcription)
        self.assertEqual(self.client.get(reverse('formation_video',args=[self.lecon.pk])).status_code,404)

    def test_sections_ordonnees_et_html_echappe(self):
        SectionLecon.objects.create(etape=self.lecon,ordre=2,titre='Deuxième section',texte='<script>alert(1)</script>')
        self.publier_parcours()
        response=self.client.get(reverse('etape',args=[self.lecon.pk]))
        self.assertContains(response,'&lt;script&gt;alert(1)&lt;/script&gt;')
        texte=response.content.decode()
        self.assertLess(texte.index(self.section.titre),texte.index('Deuxième section'))

    def test_validation_contenu_sources_et_alt(self):
        self.lecon.sources = ''
        self.lecon.save()
        with self.assertRaises(ValidationError):
            transition(self.lecon, 'revue', self.auteur)
        self.niveau.illustration = 'missing.png'
        with self.assertRaises(ValidationError):
            self.niveau.full_clean()
        self.question.options = ['Une option']
        with self.assertRaises(ValidationError):
            self.question.full_clean()

    def test_formulaire_questions_choix_par_ligne_et_numero_humain(self):
        donnees={'etape':self.quiz.pk,'question':'Où voir les niveaux ?', 'options':'Accueil\nFormation', 'bonne_reponse':2,'explication':'Le catalogue est dans Formation.'}
        formulaire=QuestionQuizForm(data=donnees)
        self.assertTrue(formulaire.is_valid(),formulaire.errors)
        question=formulaire.save()
        self.assertEqual(question.options,['Accueil','Formation'])
        self.assertEqual(question.bonne_reponse,1)
        donnees['bonne_reponse']=3
        self.assertFalse(QuestionQuizForm(data=donnees).is_valid())

    def test_lecon_vide_jamais_publiee(self):
        self.section.delete()
        with self.assertRaises(ValidationError):
            transition(self.lecon, 'revue', self.auteur)

    def test_lecteur_ordre_reprise_et_quiz_complet(self):
        self.publier_parcours()
        url = reverse('etape',args=[self.lecon.pk])
        self.assertEqual(self.client.get(reverse('etape',args=[self.quiz.pk])).status_code,403)
        response = self.client.get(url)
        self.assertContains(response, 'Ce que vous allez apprendre')
        self.assertContains(response, self.section.texte)
        self.assertContains(response, 'L’essentiel à retenir')
        self.assertFalse(ProgressionUtilisateur.objects.exists())
        self.assertRedirects(self.client.post(url), reverse('etape',args=[self.quiz.pk]))
        self.assertContains(self.client.get('/formation/'), 'Reprendre')
        response = self.client.post(reverse('etape',args=[self.quiz.pk]),{f'question_{self.question.pk}':0})
        self.assertTrue(response.context['reussi'])
        self.assertEqual(self.client.get('/formation/').context['pourcentage'],100)
        autre = Client()
        self.assertEqual(autre.get('/formation/').context['acquis'],0)

    def test_medias_prives_et_fichier_absent(self):
        with tempfile.TemporaryDirectory() as directory:
            field = NiveauFormation._meta.get_field('illustration')
            with patch.object(field, 'storage', FileSystemStorage(directory)):
                image = io.BytesIO()
                Image.new('RGB',(4,4)).save(image,'PNG')
                self.niveau.illustration.save('fixture.png', SimpleUploadedFile('fixture.png',image.getvalue()))
                self.niveau.illustration_alt = 'Schéma non clinique'
                self.niveau.save()
                url = reverse('formation_image',args=['niveau',self.niveau.pk])
                self.assertEqual(self.client.get(url).status_code,404)
                self.client.force_login(self.auteur)
                response = self.client.get(url)
                self.assertEqual(response.status_code,200)
                self.assertEqual(response['Cache-Control'],'private, no-store')
                response.close()
                self.client.logout()
                self.publier(self.niveau)
                response = self.client.get(url)
                self.assertEqual(response.status_code,200)
                response.close()
                self.niveau.illustration.storage.delete(self.niveau.illustration.name)
                self.assertEqual(self.client.get(url).status_code,404)
                self.assertContains(self.client.get('/formation/'),'Illustration à venir')

    def test_admin_actions_et_statut_non_editable(self):
        self.client.force_login(self.auteur)
        response = self.client.get('/admin/core/etapeniveau/')
        self.assertContains(response, 'Soumettre à la revue')
        self.assertNotContains(response, 'Approuver en interne après revue')
        self.assertNotContains(response, 'Publier les contenus approuvés')
        response = self.client.get(f'/admin/core/etapeniveau/{self.lecon.pk}/change/')
        self.assertEqual(response.status_code,200)
        self.assertNotContains(response, 'name="statut"')
        transition(self.lecon, 'revue', self.auteur)
        self.client.post('/admin/core/etapeniveau/', {'action':'approuver', '_selected_action':[self.lecon.pk]})
        self.lecon.refresh_from_db()
        self.assertEqual(self.lecon.statut,'revue')

    def test_groupes_et_demo_idempotents_et_isoles(self):
        call_command('init_content_roles',stdout=io.StringIO())
        call_command('seed_demo',stdout=io.StringIO())
        demo = NiveauFormation.objects.get(demonstration=True)
        self.assertEqual(demo.statut,'brouillon')
        self.assertIsNone(demo.approuve_par)
        nombre = EtapeNiveau.objects.count()
        call_command('seed_demo',stdout=io.StringIO())
        self.assertEqual(EtapeNiveau.objects.count(),nombre)
        for etape in demo.etapes.all():
            etape.auteur = self.auteur
            etape.save()
            self.publier(etape)
        demo.auteur = self.auteur
        demo.save()
        self.publier(demo)
        response = self.client.get('/formation/demonstration/')
        self.assertContains(response,'Démonstration non clinique')
        self.assertEqual(response.context['total'],2)
        lecon = demo.etapes.get(numero=1)
        self.assertEqual(self.client.get(reverse('etape',args=[lecon.pk])).status_code,200)
        self.client.post(reverse('etape',args=[lecon.pk]))
        self.assertEqual(self.client.get('/formation/demonstration/').context['acquis'],1)
        self.assertEqual(self.client.get('/formation/').context['acquis'],0)
