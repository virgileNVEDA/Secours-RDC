"""Services de résolution des traductions éditoriales validées."""
from django.contrib.contenttypes.models import ContentType
from core.models import TraductionContenu

LANGUES_VOIX = {
    "fr": "fr-FR", "ln": "ln-CD", "sw": "sw-KE", "kg": "kg-CD", "lua": "lua-CD",
}
CHAMPS_AUTORISES = {
    "NiveauFormation": {"titre", "description"},
    "EtapeNiveau": {"titre", "contenu", "objectifs", "points_cles", "video_description", "video_transcription"},
    "SectionLecon": {"titre", "texte", "legende", "illustration_alt"},
    "QuestionQuiz": {"question", "options", "explication"},
    "GuidePremiersSecours": {"titre", "etapes", "signes_alerte"},
    "CategorieUrgence": {"nom", "mots_cles", "description"},
    "ScenarioJeu": {"titre", "description"},
    "NoeudScenario": {"titre", "contexte", "bilan"},
    "ChoixScenario": {"texte", "consequence", "explication"},
}


def langue_active(request):
    code = getattr(request, "LANGUE_SECOURS", None) or request.session.get("interface_language", "fr")
    return code if code in {"fr", "ln", "sw", "kg", "lua"} else "fr"


def obtenir_traduction(obj, langue):
    if not obj or not getattr(obj, "pk", None) or langue == "fr":
        return {}
    champs_autorises = CHAMPS_AUTORISES.get(obj.__class__.__name__, set())
    if not champs_autorises:
        return {}
    ct = ContentType.objects.get_for_model(obj, for_concrete_model=False)
    entree = TraductionContenu.objects.filter(
        content_type=ct, object_id=obj.pk, langue=langue, statut="validee"
    ).only("champs").first()
    if not entree or not isinstance(entree.champs, dict):
        return {}
    return {
        cle: valeur for cle, valeur in entree.champs.items()
        if cle in champs_autorises and isinstance(valeur, (str, list))
        and (isinstance(valeur, list) and all(isinstance(x, str) for x in valeur) or isinstance(valeur, str))
    }


def appliquer_traduction(obj, langue):
    """Applique en mémoire uniquement les champs traduits et validés."""
    valeurs = obtenir_traduction(obj, langue)
    for cle, valeur in valeurs.items():
        setattr(obj, cle, valeur)
    obj._traduction_langue = langue if valeurs else "fr"
    obj._traduction_disponible = bool(valeurs)
    return obj


def traduire_objets(objets, langue):
    return [appliquer_traduction(obj, langue) for obj in objets]


def langue_voix(langue):
    return LANGUES_VOIX.get(langue, "fr-FR")


def contexte_langue(request):
    code = langue_active(request)
    return {
        "langue_active": code,
        "langue_voix": langue_voix(code),
        "nom_langue_active": dict([
            ("fr", "Français"), ("ln", "Lingala"), ("sw", "Kiswahili"),
            ("kg", "Kikongo"), ("lua", "Tshiluba"),
        ]).get(code, "Français"),
    }


def appliquer_traduction_complete(obj, langue, champs_requis):
    """N'affiche pas une traduction partielle qui mélangerait deux langues."""
    valeurs = obtenir_traduction(obj, langue)
    if not set(champs_requis).issubset(valeurs):
        obj._traduction_langue = "fr"
        obj._traduction_disponible = False
        return obj
    for cle, valeur in valeurs.items():
        setattr(obj, cle, valeur)
    obj._traduction_langue = langue
    obj._traduction_disponible = True
    return obj
