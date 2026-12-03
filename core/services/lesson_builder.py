"""Construction d'un support pédagogique structuré à partir des données éditoriales du catalogue.

Le générateur combine les données du parcours avec des approfondissements spécialisés
lorsqu'ils existent. Il ne certifie aucun geste et conserve les contenus en brouillon.
"""
from core.services.lesson_specialized import approfondissement_pour


def construire_contenu_pedagogique(niveau, titre, objectifs, sections, points):
    objectifs = [str(x).strip() for x in objectifs if str(x).strip()]
    sections = [(str(t).strip(), str(c).strip()) for t, c in sections if str(t).strip() and str(c).strip()]
    points = [str(x).strip() for x in points if str(x).strip()]
    domaine_secours = getattr(niveau, "domaine", "") == "secours"

    lignes = [
        "PRÉSENTATION DE LA LEÇON",
        f"Cette leçon « {titre} » s'inscrit dans le parcours « {niveau.titre} ». "
        "Elle aide l'apprenant à comprendre le sujet, à repérer les informations importantes "
        "et à adopter une attitude prudente dans son environnement.",
        "",
        "POURQUOI ÉTUDIER CE SUJET ?",
        f"{niveau.description} L'objectif n'est pas d'improviser ni de se substituer à un "
        "professionnel, mais de mieux comprendre une situation, de reconnaître ses limites "
        "et de savoir quand demander une aide compétente.",
        "",
        "OBJECTIFS D'APPRENTISSAGE",
    ]
    lignes.extend([f"• {x}" for x in objectifs] or ["• Comprendre les notions essentielles présentées dans cette leçon."])

    approfondissements = approfondissement_pour(titre)
    if approfondissements:
        lignes += ["", "APPROFONDISSEMENTS SPÉCIALISÉS"]
        for index, (heading, body) in enumerate(approfondissements, 1):
            lignes += [f"{index}. {heading}", body, ""]

    lignes += ["DÉROULEMENT ET REPÈRES DE COMPRÉHENSION"]
    for i, (heading, body) in enumerate(sections, 1):
        lignes += [
            f"{i}. {heading}",
            body,
            f"À observer : identifiez les faits vérifiables liés à « {heading.lower()} ». "
            "Distinguez ce que vous voyez de ce que vous supposez et évitez toute conclusion hâtive.",
            "",
        ]

    lignes += [
        "MISE EN SITUATION PÉDAGOGIQUE",
        f"Imaginez qu'au cours d'une activité quotidienne, dans une maison, une école ou un lieu public, "
        f"une situation liée au thème « {titre.lower()} » soit signalée. Avant toute action, "
        "prenez un temps d'observation : où se trouve le danger, qui est concerné, quels faits "
        "sont certains et quelles informations manquent ?",
        "Discutez ensuite de la manière de transmettre une alerte claire, de protéger les personnes "
        "sans vous exposer et de solliciter les services ou professionnels compétents. "
        "Dans le domaine des premiers secours, n'effectuez que les gestes correspondant à une "
        "formation adaptée et aux consignes des intervenants qualifiés.",
        "",
        "ACTIVITÉ D'APPRENTISSAGE",
        "1. Relisez les sous-parties et soulignez les mots qui décrivent un danger, un signe ou une mesure de prévention.",
        "2. En binôme, reformulez le problème avec des faits précis, sans inventer d'information.",
        "3. Présentez oralement une conduite prudente : se protéger, demander de l'aide, transmettre les faits et respecter les consignes.",
        "4. Expliquez ce qu'il ne faut pas faire et pourquoi une intervention hors de ses compétences peut aggraver la situation.",
        "",
        "QUESTIONS DE RÉFLEXION",
        f"• Quels sont les trois enseignements principaux de « {titre} » ?",
        "• Quelle information faut-il vérifier avant de prendre une décision ?",
        "• À quel moment faut-il arrêter d'agir seul et demander une aide professionnelle ?",
        "",
        "SYNTHÈSE",
        "Une bonne préparation repose sur l'observation, la prévention, une communication compréhensible "
        "et le respect des limites de compétence. La sécurité de toutes les personnes reste prioritaire.",
        "",
        "À RETENIR",
    ]
    lignes.extend([f"• {x}" for x in points] or ["• Rester prudent, demander de l'aide et suivre les consignes compétentes."])
    lignes += [
        "",
        "NOTE PÉDAGOGIQUE ET DE SÉCURITÉ",
        ("Ce support est un document d'apprentissage introductif. Il ne remplace pas une formation pratique "
         "encadrée, les protocoles nationaux, les services d'urgence ni l'avis d'un professionnel. "
         "Les contenus de premiers secours doivent être relus et validés par des professionnels qualifiés "
         "avant toute publication comme consignes opérationnelles.")
        if domaine_secours else
        ("Ce support est un document d'apprentissage introductif. Adaptez les exemples aux règles de "
         "sécurité de votre établissement et aux consignes des autorités compétentes.")
    ]
    return "\n".join(lignes)
