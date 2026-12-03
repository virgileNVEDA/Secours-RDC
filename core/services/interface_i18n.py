"""Traductions initiales et limitées de l'interface Secours RDC.

Les textes pédagogiques et médicaux restent dans leur langue source tant qu'une
traduction humaine complète et une revue linguistique ne sont pas disponibles.
"""
LANGUES_INTERFACE = (
    ("fr", "Français"),
    ("ln", "Lingala"),
    ("sw", "Kiswahili"),
    ("kg", "Kikongo"),
    ("lua", "Tshiluba"),
)

TRADUCTIONS = {
    "ln": {
        "Apprendre aujourd’hui. Savoir réagir demain.": "Yekola lelo. Yeba ndenge ya kosala lobi.",
        "Accueil": "Ndako",
        "Urgence SOS": "Likambo ya lombangu SOS",
        "Formation": "Mateya",
        "Jeux et défis": "Masano mpe mikakatano",
        "Navigation principale": "Nzela ya kotambola",
        "Apprendre les premiers secours et prévenir les risques en RDC.": "Yekola lisalisi ya liboso mpe kebisa makama na RDC.",
        "Ma progression": "Ndenge nazali kokende liboso",
        "Utilisation locale": "Kosalela na masini oyo",
        "Interface partiellement traduite : les leçons restent en français pour le moment.": "Eteni ya interface ebongolami: mateya ezali naino na Lifalanse.",
    },
    "sw": {
        "Apprendre aujourd’hui. Savoir réagir demain.": "Jifunze leo. Jua jinsi ya kuchukua hatua kesho.",
        "Accueil": "Mwanzo",
        "Urgence SOS": "Dharura SOS",
        "Formation": "Mafunzo",
        "Jeux et défis": "Michezo na changamoto",
        "Navigation principale": "Urambazaji mkuu",
        "Apprendre les premiers secours et prévenir les risques en RDC.": "Jifunze huduma ya kwanza na kuzuia hatari katika DRC.",
        "Ma progression": "Maendeleo yangu",
        "Utilisation locale": "Matumizi ya ndani",
        "Interface partiellement traduite : les leçons restent en français pour le moment.": "Kiolesura kimetafsiriwa kwa sehemu; masomo bado yako kwa Kifaransa kwa sasa.",
    },
    "kg": {
        "Apprendre aujourd’hui. Savoir réagir demain.": "Longuka bubu. Zaba kusala mbote mbasi.",
        "Accueil": "Nzo",
        "Urgence SOS": "Lusadisu ya nswalu SOS",
        "Formation": "Malongi",
        "Jeux et défis": "Minsambu ye mambu ya kusosa",
        "Navigation principale": "Nzila ya kutambula",
        "Apprendre les premiers secours et prévenir les risques en RDC.": "Longuka lusadisu ya ntete ye keba makama na RDC.",
        "Ma progression": "Ntetembolo na mono",
        "Utilisation locale": "Kusalela awa",
        "Interface partiellement traduite : les leçons restent en français pour le moment.": "Eteni ya interface me balulwa; malongi kele kaka na Français ntangu yayi.",
    },
    "lua": {
        "Apprendre aujourd’hui. Savoir réagir demain.": "Longa lelu. Zaba bua kusala lobi.",
        "Accueil": "Kuambila",
        "Urgence SOS": "Ditalala dia tshijima SOS",
        "Formation": "Dilongesha",
        "Jeux et défis": "Misambu ne milombilu",
        "Navigation principale": "Nzila wa kutambula",
        "Apprendre les premiers secours et prévenir les risques en RDC.": "Longa malu a lusadisu lua kumpala ne kudikanda ku makenga mu RDC.",
        "Ma progression": "Kutenduka kwanyi",
        "Utilisation locale": "Kushikila pano",
        "Interface partiellement traduite : les leçons restent en français pour le moment.": "Tshipungu tshia interface tshibadilulwe; dilongesha ditshala mu Français pa tshikondo etshi.",
    },
}

def traduire_interface(texte, langue):
    return TRADUCTIONS.get(langue, {}).get(texte, texte)
