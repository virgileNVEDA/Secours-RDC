"""Ajoute des mises en situation non cliniques de prévention et de sécurité.

Les scénarios restent en brouillon : l'aperçu public est explicitement signalé
comme pédagogique et ne vaut ni validation officielle ni formation certifiée.
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from core.models import ScenarioJeu, NoeudScenario, ChoixScenario

SCENARIOS = [
    {
        "titre": "Départ de fumée dans un bâtiment",
        "description": "Décider comment donner l'alerte et rejoindre une sortie sûre, sans tenter une intervention dangereuse.",
        "sources": "Principes généraux de prévention incendie ; consignes des autorités locales à vérifier.",
        "nodes": [
            ("Observer la fumée", "Vous remarquez une fumée qui s'échappe d'une pièce. Que faites-vous en premier ?", ""),
            ("Choisir une sortie sûre", "Vous avez donné l'alerte. Une sortie connue semble dégagée. Comment évacuer ?", ""),
            ("Éviter le danger", "Un couloir est rempli de fumée et un ascenseur est accessible. Quelle décision prenez-vous ?", ""),
            ("Bilan : évacuation prudente", "Vous rejoignez un point de rassemblement sûr et signalez les personnes éventuellement manquantes.", "Alertez, évacuez par une issue sûre, n'utilisez pas l'ascenseur et ne retournez pas dans le bâtiment."),
            ("Bilan : ne pas s'exposer", "Vous évitez le couloir enfumé et cherchez une consigne ou une issue sûre sans traverser la fumée.", "Ne traversez pas une zone enfumée et ne prenez pas l'ascenseur en cas d'incendie.")
        ],
        "choices": [
            (1, "Alerter les personnes autour et déclencher l'alerte prévue", True, 2, "L'alerte précoce permet de commencer l'évacuation."),
            (1, "Entrer dans la pièce pour chercher l'origine du feu", False, 3, "N'entrez pas dans une zone dangereuse et ne tentez pas d'éteindre un feu qui se développe."),
            (2, "Emprunter la sortie sûre et rejoindre le point de rassemblement", True, 4, "Suivez les consignes locales et éloignez-vous du bâtiment."),
            (2, "Utiliser l'ascenseur pour gagner du temps", False, 5, "L'ascenseur peut devenir dangereux pendant un incendie."),
            (3, "Ne pas traverser la fumée et demander les consignes aux secours", True, 5, "La fumée peut être toxique et désorienter."),
            (3, "Traverser rapidement le couloir enfumé", False, 5, "Ne vous exposez pas à la fumée.")
        ]
    },
    {
        "titre": "Câble électrique endommagé dans la rue",
        "description": "Reconnaître un danger électrique et protéger les passants sans toucher l'installation.",
        "sources": "Principes généraux de sécurité électrique ; coordonnées et procédures d'alerte locales à vérifier.",
        "nodes": [
            ("Repérer le danger", "Après une pluie, vous voyez un câble tombé près d'un passage fréquenté. Quelle est votre priorité ?", ""),
            ("Protéger à distance", "Des passants s'approchent. Comment réagissez-vous sans vous exposer ?", ""),
            ("Éviter le contact", "Quelqu'un propose de déplacer le câble avec un bâton. Que lui répondez-vous ?", ""),
            ("Bilan : alerte sécurisée", "Les personnes sont tenues à distance et le danger est signalé aux services compétents.", "Ne touchez jamais un câble tombé, même avec un objet. Gardez vos distances et alertez les services compétents."),
            ("Bilan : ne pas manipuler", "Vous refusez toute manipulation et attendez l'intervention des personnes habilitées.", "Un câble peut rester sous tension. Seuls les professionnels habilités peuvent intervenir.")
        ],
        "choices": [
            (1, "Garder ses distances et avertir les autres sans s'approcher", True, 2, "La distance réduit le risque d'électrisation."),
            (1, "S'approcher pour vérifier si le câble est encore alimenté", False, 3, "Il est impossible de vérifier la sécurité par simple observation."),
            (2, "Empêcher l'accès à distance et appeler les services compétents", True, 4, "L'alerte et l'éloignement sont les bonnes priorités."),
            (2, "Déplacer le câble avec un objet", False, 5, "Un objet ne garantit aucune isolation électrique."),
            (3, "Refuser de toucher et maintenir les personnes éloignées", True, 4, "Ne manipulez pas une installation endommagée."),
            (3, "Tester le câble avec un outil improvisé", False, 5, "N'improvisez aucun test électrique.")
        ]
    },
    {
        "titre": "Inondation : choisir un itinéraire prudent",
        "description": "Prendre des décisions de prévention face à une montée des eaux et suivre les consignes locales.",
        "sources": "Principes généraux de préparation aux inondations ; alertes officielles locales à vérifier.",
        "nodes": [
            ("L'eau monte dans le quartier", "Une forte pluie fait monter rapidement l'eau près de votre maison. Quelle information recherchez-vous ?", ""),
            ("Préparer le déplacement", "Les autorités recommandent de rejoindre une zone sûre. Quel itinéraire choisissez-vous ?", ""),
            ("Éviter une traversée risquée", "La route habituelle est recouverte par une eau dont la profondeur est inconnue. Que faites-vous ?", ""),
            ("Bilan : suivre les consignes", "Vous suivez les informations officielles et rejoignez un lieu sûr par un itinéraire praticable.", "Ne traversez pas une eau d'inondation à pied ou en véhicule. Suivez les consignes des autorités."),
            ("Bilan : éviter l'eau", "Vous renoncez à traverser et cherchez une consigne ou un itinéraire alternatif sûr.", "La profondeur et le courant sont difficiles à évaluer. Ne vous engagez pas dans l'eau.")
        ],
        "choices": [
            (1, "Consulter les alertes officielles et préparer les personnes vulnérables", True, 2, "Les informations officielles aident à anticiper les déplacements."),
            (1, "Attendre que l'eau entre dans le logement avant d'agir", False, 3, "Préparez-vous dès que le risque est signalé."),
            (2, "Suivre l'itinéraire recommandé par les autorités", True, 4, "Les itinéraires sûrs doivent être définis localement."),
            (2, "Choisir le chemin le plus court même s'il est inondé", False, 5, "La distance ne garantit pas la sécurité."),
            (3, "Ne pas traverser et chercher un itinéraire sûr ou demander de l'aide", True, 5, "N'entrez pas dans une eau de profondeur ou de courant inconnus."),
            (3, "Traverser à pied ou en véhicule", False, 5, "Une eau peu profonde en apparence peut emporter une personne ou un véhicule.")
        ]
    }
]

class Command(BaseCommand):
    help = "Crée trois mises en situation non cliniques de prévention."

    @transaction.atomic
    def handle(self, *args, **options):
        created = 0
        for item in SCENARIOS:
            scenario, made = ScenarioJeu.objects.get_or_create(
                titre=item["titre"],
                defaults={
                    "description": item["description"],
                    "sources": item["sources"],
                    "demonstration": False,
                },
            )
            if not made:
                continue
            created += 1
            nodes = [
                NoeudScenario.objects.create(
                    scenario=scenario, ordre=i, titre=n[0], contexte=n[1], bilan=n[2]
                )
                for i, n in enumerate(item["nodes"], 1)
            ]
            for ordre, texte, pertinent, suivant, explication in item["choices"]:
                ChoixScenario.objects.create(
                    noeud=nodes[ordre - 1],
                    ordre=sum(1 for c in item["choices"][:item["choices"].index((ordre, texte, pertinent, suivant, explication))] if c[0] == ordre) + 1,
                    texte=texte,
                    pertinent=pertinent,
                    suivant=nodes[suivant - 1],
                    consequence=explication,
                    explication=explication,
                )
        self.stdout.write(self.style.SUCCESS(
            f"{created} scénarios non cliniques créés ; ils restent en brouillon jusqu'à revue."
        ))
