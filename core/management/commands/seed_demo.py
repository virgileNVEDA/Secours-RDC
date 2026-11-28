from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Max
from core.models import NiveauFormation, EtapeNiveau, SectionLecon, QuestionQuiz


class Command(BaseCommand):
    help = 'Prépare une démonstration non clinique en brouillon, sans approbation inventée.'

    @transaction.atomic
    def handle(self, *args, **options):
        if NiveauFormation.objects.filter(demonstration=True).exists():
            self.stdout.write('Démonstration déjà présente ; aucun contenu réécrit.')
            return
        numero = (NiveauFormation.objects.aggregate(maximum=Max('numero'))['maximum'] or 0) + 1
        source = 'Documentation fonctionnelle Secours RDC, phases 1 et 2. Démonstration non clinique.'
        niveau = NiveauFormation.objects.create(numero=numero, titre='Prendre en main Secours RDC',
            description='Une démonstration non clinique pour apprendre à naviguer, suivre une leçon et répondre à une évaluation.',
            demonstration=True, duree_minutes=5, domaine='prevention', sources=source)
        lecon = EtapeNiveau.objects.create(niveau=niveau, numero=1, titre='Découvrir son parcours',
            objectifs='Repérer les quatre espaces.\nRetrouver sa progression.\nReconnaître une étape en préparation.',
            points_cles='La Formation présente les contenus disponibles.\nLa progression est liée à ce navigateur.\nUne étape en préparation ne peut pas être terminée.', sources=source)
        for ordre, titre, texte in [
            (1, 'Choisir un espace', 'La navigation donne accès à Accueil, Urgence SOS, Formation et Jeux et défis. Sur mobile, elle reste en bas de l’écran.'),
            (2, 'Lire puis avancer', 'Une leçon présente des objectifs et des sections. Après lecture, le bouton de validation enregistre son achèvement et ouvre l’étape suivante.'),
            (3, 'Reprendre plus tard', 'Le bouton Reprendre mène à la première étape disponible non achevée. Utilisez le même navigateur et conservez ses cookies pour retrouver votre progression.'),
        ]:
            SectionLecon.objects.create(etape=lecon, ordre=ordre, titre=titre, texte=texte)
        quiz = EtapeNiveau.objects.create(niveau=niveau, numero=2, titre='Vérifier sa prise en main', type_etape='quiz', sources=source)
        for question, options, bonne, explication in [
            ('Où consulter les formations disponibles ?', ['Formation', 'Urgence SOS'], 0, 'L’espace Formation contient le catalogue et la progression.'),
            ('Une étape en préparation est-elle acquise ?', ['Oui', 'Non'], 1, 'Seuls les achèvements réels de contenus disponibles sont comptés.'),
            ('Comment retrouver sa progression visiteur ?', ['Conserver les cookies du même navigateur', 'Changer de navigateur'], 0, 'La session de ce navigateur donne accès aux achèvements enregistrés.'),
        ]:
            QuestionQuiz.objects.create(etape=quiz, question=question, options=options, bonne_reponse=bonne, explication=explication)
        self.stdout.write(self.style.SUCCESS('Démonstration créée en brouillon. Affecter les auteurs, puis suivre revue, approbation et publication.'))
