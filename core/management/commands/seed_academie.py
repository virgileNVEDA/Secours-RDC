"""
SECOURS RDC — contenu initial de l'Académie.
Commande idempotente : complète les trois premiers parcours sans publier
automatiquement les contenus. Une revue compétente reste obligatoire.
Exécution : python manage.py seed_academie
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from core.services.lesson_builder import construire_contenu_pedagogique\nfrom core.models import (
    NiveauFormation, EtapeNiveau, SectionLecon, QuestionQuiz,
)

PARCOURS = [
    {
        "numero": 1,
        "titre": "Fondamentaux de prévention et sécurité",
        "description": "Parcours débutant : repérer les dangers, réduire les risques et préparer une réponse organisée.",
        "domaine": "prevention",
        "difficulte": "debutant",
        "duree_minutes": 50,
        "lecons": [
            {
                "titre": "Comprendre les risques du quotidien",
                "objectifs": ["Distinguer danger et risque", "Repérer les situations dangereuses à la maison, à l'école et au travail"],
                "sections": [
                    ("Danger, exposition et risque", "Un danger est une source possible de dommage. Le risque dépend notamment de la probabilité d'exposition et de la gravité possible. Observer l'environnement permet d'agir avant l'accident."),
                    ("Observer sans se mettre en danger", "Repérez les sols glissants, objets instables, produits mal rangés, voies encombrées et installations détériorées. N'approchez pas une source électrique, chimique ou un incendie si cela vous expose."),
                    ("Agir sur la prévention", "Éloignez les personnes de la zone à risque si cela peut être fait sans danger, signalez le problème et demandez l'intervention d'une personne qualifiée.")
                ],
                "points": ["La sécurité commence par l'observation.", "Ne devenez pas une deuxième victime.", "Signalez les dangers et faites intervenir les personnes compétentes."]
            },
            {
                "titre": "Prévention des accidents domestiques",
                "objectifs": ["Identifier les risques fréquents dans un logement", "Adopter des mesures simples de prévention"],
                "sections": [
                    ("Chutes et blessures", "Gardez les passages dégagés, essuyez rapidement les liquides renversés, rangez les objets lourds de façon stable et utilisez un éclairage suffisant."),
                    ("Produits ménagers et médicaments", "Conservez-les dans leur emballage d'origine, avec leur étiquette, hors de portée des enfants. Ne mélangez jamais des produits ménagers."),
                    ("Cuisine et chaleur", "Surveillez les appareils de cuisson, éloignez les matières inflammables et gardez les manches de casseroles tournées vers l'intérieur.")
                ],
                "points": ["Ranger et éclairer réduit les chutes.", "Ne transvasez pas un produit chimique dans une bouteille alimentaire.", "Surveillez les sources de chaleur."]
            },
            {
                "titre": "Sécurité électrique et prévention des incendies",
                "objectifs": ["Reconnaître les signes d'une installation dangereuse", "Savoir donner l'alerte et évacuer"],
                "sections": [
                    ("Électricité", "Un câble dénudé, une prise noircie, une odeur de brûlé ou un appareil qui chauffe anormalement sont des signaux d'alerte. Ne touchez jamais un fil tombé ou une personne encore en contact avec le courant."),
                    ("Départ de feu", "Alertez immédiatement les personnes autour de vous. Ne tentez pas d'éteindre un feu qui se développe, produit beaucoup de fumée ou bloque une sortie."),
                    ("Évacuation", "Empruntez les sorties sûres, n'utilisez pas l'ascenseur, restez près du sol si la fumée envahit le passage et rejoignez un point de rassemblement. Ne retournez pas dans le bâtiment.")
                ],
                "points": ["Ne manipulez jamais un câble dangereux.", "Donnez l'alerte tôt.", "La vie humaine prime sur les biens."]
            },
        ],
        "quiz": [
            ("Quel est le meilleur premier réflexe devant un câble électrique dénudé ?", ["Le toucher avec un tissu", "Éloigner les personnes et signaler le danger sans le toucher", "Verser de l'eau", "Le déplacer avec un objet métallique"], 1, "Un câble endommagé peut provoquer une électrisation ou un incendie. Ne le touchez pas."),
            ("Que faut-il faire avec un produit ménager ?", ["Le mettre dans une bouteille de boisson", "Le mélanger à un autre produit", "Le conserver dans son emballage étiqueté, hors de portée des enfants", "Le laisser ouvert"], 2, "L'emballage d'origine conserve l'étiquette et les informations de sécurité."),
            ("Lorsqu'un incendie se développe et que la fumée envahit le passage, il faut :", ["Récupérer ses affaires", "Se cacher dans l'ascenseur", "Alerter et évacuer par une issue sûre", "Ouvrir toutes les portes sans précaution"], 2, "Alertez et évacuez. Ne prenez pas de risque pour les biens.")
        ]
    },
    {
        "numero": 2,
        "titre": "Premiers secours : reconnaître et alerter",
        "description": "Parcours intermédiaire : sécuriser une scène, observer une personne en difficulté et transmettre une alerte claire.",
        "domaine": "secours",
        "difficulte": "intermediaire",
        "duree_minutes": 55,
        "lecons": [
            {
                "titre": "Sécuriser une situation d'urgence",
                "objectifs": ["Évaluer les dangers avant d'approcher", "Éviter le suraccident"],
                "sections": [
                    ("Observer la scène", "Avant d'approcher, regardez la circulation, l'électricité, le feu, la fumée, les produits dangereux, l'eau et tout autre danger. Gardez une distance de sécurité."),
                    ("Protéger", "Ne vous exposez pas. Demandez aux témoins de s'éloigner et empêchez l'accès à la zone dangereuse uniquement si vous pouvez le faire sans risque."),
                    ("Faire appel aux secours", "Demandez l'aide des services d'urgence ou d'une structure de santé locale. Suivez les consignes du régulateur ou du personnel qualifié.")
                ],
                "points": ["Protéger, alerter, puis aider selon sa formation.", "Ne déplacez pas une victime sauf danger immédiat.", "Ne vous mettez pas en danger."]
            },
            {
                "titre": "Observer une personne et transmettre les informations",
                "objectifs": ["Vérifier si la personne répond", "Décrire les faits de façon claire aux secours"],
                "sections": [
                    ("Approche prudente", "Après avoir vérifié la sécurité, adressez-vous à la personne à voix claire. Ne la secouez pas violemment et évitez les gestes qui pourraient aggraver une blessure."),
                    ("Informations utiles", "Indiquez le lieu précis, ce qui s'est passé, le nombre de personnes concernées, les dangers présents et l'état observable de la personne."),
                    ("Suivre les instructions", "Restez en ligne si l'opérateur le demande. Envoyez quelqu'un guider les secours et ne raccrochez pas avant d'y être invité.")
                ],
                "points": ["Donnez une localisation précise.", "Décrivez ce que vous observez, sans supposer un diagnostic.", "Suivez les instructions des secours."]
            },
            {
                "titre": "Malaise et perte de connaissance : conduite prudente",
                "objectifs": ["Reconnaître une situation nécessitant une aide urgente", "Ne pas donner de boisson ou de médicament à une personne inconsciente"],
                "sections": [
                    ("Signes à prendre au sérieux", "Une perte de connaissance, une difficulté respiratoire, une douleur thoracique, une confusion soudaine ou une aggravation rapide nécessitent une aide médicale urgente."),
                    ("Personne inconsciente", "Alertez immédiatement les secours. Vérifiez la respiration selon votre formation et suivez les instructions du service d'urgence. Ne donnez rien à boire ou à manger."),
                    ("Surveillance", "Restez auprès de la personne, observez l'évolution et transmettez tout changement aux secours. N'administrez pas de médicament sans consigne professionnelle.")
                ],
                "points": ["Alertez sans délai en cas de perte de connaissance.", "Rien par la bouche à une personne inconsciente.", "Surveillez et transmettez les changements."]
            },
        ],
        "quiz": [
            ("Avant d'approcher une personne blessée, il faut d'abord :", ["Courir vers elle", "Vérifier les dangers de la scène", "La déplacer immédiatement", "Lui donner à boire"], 1, "La sécurité de l'intervenant et des témoins est prioritaire."),
            ("Quelle information est essentielle lors d'une alerte ?", ["Une supposition sur le diagnostic", "Le lieu précis et les faits observés", "Le nom d'un voisin absent", "Une estimation non vérifiée"], 1, "Une localisation précise et des faits observables aident les secours à intervenir."),
            ("Une personne est inconsciente. Vous devez :", ["Lui faire boire de l'eau", "Lui donner un médicament", "Alerter les secours et suivre leurs instructions", "La laisser seule"], 2, "Une personne inconsciente nécessite une prise en charge urgente. Ne donnez rien par la bouche.")
        ]
    },
    {
        "numero": 3,
        "titre": "Intervention organisée et situations complexes",
        "description": "Parcours avancé : coordonner l'alerte, communiquer avec les témoins et comprendre les limites d'une intervention non professionnelle.",
        "domaine": "secours",
        "difficulte": "avance",
        "duree_minutes": 60,
        "lecons": [
            {
                "titre": "Organiser les témoins et les premières actions",
                "objectifs": ["Répartir des tâches simples", "Faciliter l'arrivée des secours"],
                "sections": [
                    ("Désigner les rôles", "Si plusieurs témoins sont présents, désignez clairement une personne pour appeler les secours, une autre pour guider l'équipe à l'entrée et une autre pour éloigner les curieux."),
                    ("Communication claire", "Utilisez des consignes courtes, précises et adressées à une personne déterminée. Demandez à la personne de confirmer qu'elle a compris."),
                    ("Préparer l'arrivée", "Libérez un accès sûr, rassemblez les informations utiles et signalez les dangers persistants aux intervenants.")
                ],
                "points": ["Attribuez une tâche à une personne précise.", "Demandez confirmation.", "Ne gênez pas l'accès des secours."]
            },
            {
                "titre": "Traumatismes et protection de la personne",
                "objectifs": ["Repérer les circonstances préoccupantes", "Limiter les mouvements inutiles"],
                "sections": [
                    ("Évaluer sans manipuler", "Après une chute ou un accident, recherchez les dangers et observez les plaintes et signes visibles. Ne cherchez pas à tester les articulations ou à remettre un membre en place."),
                    ("Limiter les déplacements", "Évitez de déplacer une personne après un traumatisme important, particulièrement si une atteinte du cou ou du dos est possible, sauf danger immédiat."),
                    ("Transmettre", "Précisez aux secours le mécanisme de l'accident, l'heure approximative, les changements observés et les gestes déjà réalisés.")
                ],
                "points": ["Évitez les manipulations inutiles.", "Ne réalignez jamais un os.", "Transmettez les circonstances et l'évolution."]
            },
            {
                "titre": "Limites d'intervention, hygiène et suivi",
                "objectifs": ["Respecter son niveau de compétence", "Réduire le risque de contamination", "Assurer une transmission utile"],
                "sections": [
                    ("Agir dans ses compétences", "N'effectuez que les gestes pour lesquels vous avez reçu une formation adaptée. Pour toute situation dépassant vos compétences, alertez et suivez les instructions des professionnels."),
                    ("Protection et hygiène", "Utilisez des gants ou une barrière adaptée si disponibles. Évitez le contact direct avec le sang et les liquides biologiques. Lavez-vous les mains après l'intervention."),
                    ("Transmission et confidentialité", "Transmettez les faits utiles aux professionnels. Ne diffusez pas de photo, de nom ou d'information personnelle de la victime sur les réseaux sociaux.")
                ],
                "points": ["Respectez votre formation.", "Protégez-vous contre les liquides biologiques.", "Respectez la dignité et la confidentialité."]
            },
        ],
        "quiz": [
            ("Sur une scène avec plusieurs témoins, une bonne organisation consiste à :", ["Donner des ordres contradictoires", "Désigner des tâches simples et précises", "Laisser tout le monde agir en même temps", "Bloquer l'entrée"], 1, "La répartition claire des tâches facilite l'alerte et l'arrivée des secours."),
            ("Après un accident avec suspicion de blessure au cou, il faut :", ["Faire asseoir la personne", "Tester la mobilité du cou", "Éviter les mouvements inutiles et alerter", "La faire marcher"], 2, "Les mouvements inutiles peuvent aggraver certaines blessures."),
            ("Quelle conduite respecte la confidentialité ?", ["Publier une photo de la victime", "Partager son identité dans un groupe public", "Transmettre les faits utiles aux secours sans diffusion publique", "Filmer pour les réseaux sociaux"], 2, "La dignité et la confidentialité de la personne doivent être protégées.")
        ]
    },
]

class Command(BaseCommand):
    help = "Complète les parcours débutant, intermédiaire et avancé de l'Académie Secours RDC."

    @transaction.atomic
    def handle(self, *args, **options):
        niveaux_crees = etapes_creees = questions_creees = 0
        for parcours in PARCOURS:
            niveau, created = NiveauFormation.objects.get_or_create(
                numero=parcours["numero"],
                defaults={
                    "titre": parcours["titre"],
                    "description": parcours["description"],
                    "domaine": parcours["domaine"],
                    "difficulte": parcours["difficulte"],
                    "seuil_reussite": 80,
                    "duree_minutes": parcours["duree_minutes"],
                    "sources": "Référentiel pédagogique introductif Secours RDC. Contenu à relire et valider avant publication.",
                },
            )
            if created:
                niveaux_crees += 1
            if niveau.statut != "brouillon":
                self.stdout.write(self.style.WARNING(
                    f"Niveau {niveau.numero} déjà engagé dans la revue : contenu conservé."
                ))
                continue
            niveau.titre = parcours["titre"]
            niveau.description = parcours["description"]
            niveau.domaine = parcours["domaine"]
            niveau.difficulte = parcours["difficulte"]
            niveau.duree_minutes = parcours["duree_minutes"]
            niveau.sources = "Référentiel pédagogique introductif Secours RDC. Contenu à relire et valider avant publication."
            niveau.save()

            lecons = parcours["lecons"]
            for index, data in enumerate(lecons, start=1):
                etape, created = EtapeNiveau.objects.get_or_create(
                    niveau=niveau, numero=index,
                    defaults={
                        "titre": data["titre"],
                        "type_etape": "lecon",
                        "sources": "Référentiel pédagogique introductif Secours RDC. Relecture spécialisée requise avant publication.",
                    },
                )
                if etape.statut != "brouillon":
                    self.stdout.write(self.style.WARNING(
                        f"Étape publiée/en revue conservée : {etape}"
                    ))
                    continue
                if created:
                    etapes_creees += 1
                etape.titre = data["titre"]
                etape.type_etape = "lecon"
                etape.objectifs = "\n".join(data["objectifs"])
                etape.contenu = construire_contenu_pedagogique(\n                    niveau, data["titre"], data["objectifs"], data["sections"], data["points"]\n                )
                etape.points_cles = "\n".join(data["points"])
                etape.sources = "Référentiel pédagogique introductif Secours RDC. Relecture spécialisée requise avant publication."
                etape.save()
                for ordre, (titre, texte) in enumerate(data["sections"], start=1):
                    SectionLecon.objects.update_or_create(
                        etape=etape, ordre=ordre,
                        defaults={"titre": titre, "texte": texte},
                    )

            quiz_numero = 4
            quiz_etape, created = EtapeNiveau.objects.get_or_create(
                niveau=niveau, numero=quiz_numero,
                defaults={
                    "titre": "Évaluation des acquis",
                    "type_etape": "quiz",
                    "sources": "Questions pédagogiques de contrôle des acquis. Relecture spécialisée requise avant publication.",
                },
            )
            if quiz_etape.statut == "brouillon":
                if created:
                    etapes_creees += 1
                quiz_etape.titre = "Évaluation des acquis"
                quiz_etape.type_etape = "quiz"
                quiz_etape.sources = "Questions pédagogiques de contrôle des acquis. Relecture spécialisée requise avant publication."
                quiz_etape.save()
                for question, options_q, bonne, explication in parcours["quiz"]:
                    obj, q_created = QuestionQuiz.objects.get_or_create(
                        etape=quiz_etape, question=question,
                        defaults={
                            "options": options_q,
                            "bonne_reponse": bonne,
                            "explication": explication,
                        },
                    )
                    if q_created:
                        questions_creees += 1

        self.stdout.write(self.style.SUCCESS(
            f"Académie préparée : {niveaux_crees} parcours créés, "
            f"{etapes_creees} étapes créées, {questions_creees} questions créées. "
            "Les contenus restent en brouillon pour revue avant publication."
        ))
