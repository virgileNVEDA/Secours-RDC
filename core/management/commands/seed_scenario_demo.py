from django.core.management.base import BaseCommand
from django.db import transaction
from core.models import ScenarioJeu, NoeudScenario, ChoixScenario


class Command(BaseCommand):
    help='Prépare un scénario non clinique, en brouillon et réservé à l’aperçu privé.'

    @transaction.atomic
    def handle(self,*args,**options):
        if ScenarioJeu.objects.filter(demonstration=True).exists():
            self.stdout.write('Démonstration de scénario déjà présente ; aucun contenu réécrit.')
            return
        scenario=ScenarioJeu.objects.create(titre='Retrouver son parcours sur Secours RDC',
            description='Démonstration non clinique : choisir un espace, reconnaître une étape en préparation et reprendre son apprentissage.',
            sources='Documentation fonctionnelle Secours RDC, phases 1 à 3. Aucun contenu médical.',demonstration=True)
        depart=NoeudScenario.objects.create(scenario=scenario,ordre=1,titre='Choisir un espace',contexte='Vous voulez reprendre une leçon sur le site. Quel espace ouvrez-vous ?')
        suite=NoeudScenario.objects.create(scenario=scenario,ordre=2,titre='Reconnaître un contenu en préparation',contexte='Dans le programme, une étape indique « En préparation ». Que choisissez-vous ?')
        fin=NoeudScenario.objects.create(scenario=scenario,ordre=3,titre='Poursuivre son apprentissage',contexte='Vous avez choisi les contenus disponibles.',bilan='Le catalogue Formation donne accès aux contenus publiés. Une étape en préparation ne compte jamais comme acquise. Vous pouvez revenir plus tard avec le même navigateur.')
        revoir=NoeudScenario.objects.create(scenario=scenario,ordre=4,titre='Un repère à revoir',contexte='Vous avez cherché à valider une étape encore vide.',bilan='Une étape en préparation ne peut pas être terminée. Revenez au programme pour consulter les contenus disponibles ; les jeux ne valident pas automatiquement les formations.')
        ChoixScenario.objects.create(noeud=depart,ordre=1,texte='Ouvrir Formation',pertinent=True,suivant=suite,consequence='Vous retrouvez le catalogue et la progression.',explication='L’espace Formation contient les leçons et leurs étapes.')
        ChoixScenario.objects.create(noeud=depart,ordre=2,texte='Ouvrir Jeux et défis',pertinent=False,suivant=suite,consequence='Vous consultez les entraînements, sans reprendre la leçon.',explication='Les jeux ont des résultats distincts de la progression Formation.')
        ChoixScenario.objects.create(noeud=suite,ordre=1,texte='Revenir aux contenus disponibles',pertinent=True,suivant=fin,consequence='Vous poursuivez avec des contenus publiés.',explication='Un contenu en préparation attend sa rédaction et sa revue.')
        ChoixScenario.objects.create(noeud=suite,ordre=2,texte='Chercher à valider l’étape vide',pertinent=False,suivant=revoir,consequence='Aucun achèvement ne peut être enregistré pour cette étape.',explication='Un apprentissage terminé doit correspondre à un contenu disponible et réellement parcouru.')
        self.stdout.write(self.style.SUCCESS('Scénario non clinique créé en brouillon. Aperçu privé accessible aux comptes autorisés ; aucune approbation inventée.'))
