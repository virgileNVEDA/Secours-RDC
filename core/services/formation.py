"""Catalogue ordonné et règles de progression, indépendants de la présentation."""
from django.db import transaction
from django.utils import timezone
from core.models import NiveauFormation, ProgressionUtilisateur
from django.urls import reverse
from .demo import contenu_visible
from .course_media import appliquer_visuels_catalogue


def identite(request):
    if not request.session.session_key:
        request.session.create()
    # La session reste l'identité de référence ; le lien compte est prêt pour une fusion future.
    return ('demo:' if contenu_visible(request) else '') + request.session.session_key


def redigee(etape):
    if etape.type_etape == "lecon":
        texte = etape.contenu.strip()
        sections = list(etape.sections.all())
        if "lecon a rediger" in texte.lower() or "leçon à rédiger" in texte.lower():
            return False
        return bool(texte or sections) and all(s.titre.strip() and s.texte.strip() for s in sections)
    questions = list(etape.questions.all())
    return bool(questions) and all(
        isinstance(q.options, list) and len(q.options) >= 2
        and all(isinstance(o, str) and o.strip() for o in q.options)
        and 0 <= q.bonne_reponse < len(q.options) and q.explication.strip()
        for q in questions
    )


def disponible(etape, demo=False):
    return (demo or etape.statut == 'publie') and redigee(etape)


def fichier_present(fichier):
    return bool(fichier and fichier.storage.exists(fichier.name))


def catalogue(request, demonstration=False):
    demo = contenu_visible(request)
    session_id = identite(request)
    finis = set(ProgressionUtilisateur.objects.filter(session_id=session_id, termine=True)
                .values_list("etape_id", flat=True))
    tous = list(NiveauFormation.objects.filter(demonstration=demonstration).order_by("numero")
                .prefetch_related("etapes__questions", "etapes__sections"))
    niveaux = []
    precedent_termine = True
    total = acquis = 0
    for niveau in tous:
        if niveau.statut != 'publie' and not demo:
            # Les brouillons gardent leur place dans la chaîne des prérequis,
            # mais aucun texte privé n'est envoyé au template public.
            precedent_termine = False
            continue
        niveaux.append(niveau)
        niveau.cartes = []
        niveau.ouvert = precedent_termine
        for etape in sorted(niveau.etapes.all(), key=lambda e: e.numero):
            etape.prete = disponible(etape, demo=demo)
            etape.achevee = etape.prete and etape.pk in finis
            etape.ouverte = precedent_termine and etape.prete
            niveau.cartes.append(etape)
            precedent_termine = precedent_termine and etape.achevee
        niveau.total = len(niveau.cartes)
        niveau.acquis = sum(e.achevee for e in niveau.cartes)
        niveau.pourcentage = round(100 * niveau.acquis / niveau.total) if niveau.total else 0
        niveau.reprise = next((e for e in niveau.cartes if e.ouverte and not e.achevee), None)
        niveau.illustration_url = reverse('formation_image', args=['niveau', niveau.pk]) if fichier_present(niveau.illustration) else ''
        # Un niveau vide ne débloque pas le suivant.
        precedent_termine = precedent_termine and bool(niveau.total)
        total += niveau.total
        acquis += niveau.acquis
    appliquer_visuels_catalogue(niveaux)
    domaines = [{'code': code, 'titre': titre, 'formations': [n for n in niveaux if n.domaine == code]}
                for code, titre in NiveauFormation._meta.get_field('domaine').choices]
    return {"niveaux": niveaux, "domaines": domaines, "total": total, "acquis": acquis,
            "demonstration": demonstration,
            "pourcentage": round(100 * acquis / total) if total else 0}


def catalogue_navigation(request):
    contexte = catalogue(request)
    if contenu_visible(request):
        prise_en_main = catalogue(request, demonstration=True)
        contexte['formations_demo'] = prise_en_main['niveaux']
        contexte['accueil_niveaux'] = prise_en_main['niveaux']
        contexte['total'] += prise_en_main['total']
        contexte['acquis'] += prise_en_main['acquis']
        contexte['pourcentage'] = round(100 * contexte['acquis'] / contexte['total']) if contexte['total'] else 0
    else:
        contexte['accueil_niveaux'] = contexte['niveaux']
    return contexte


@transaction.atomic
def enregistrer(request, etape, score, reussi):
    progression, _ = ProgressionUtilisateur.objects.get_or_create(
        session_id=identite(request), etape=etape)
    progression.score = max(progression.score, score)
    if reussi:
        progression.termine = True
        progression.date_completion = progression.date_completion or timezone.now()
    if request.user.is_authenticated:
        progression.utilisateur = request.user
    progression.save()


def corriger(etape, donnees, langue='fr'):
    corrections = []
    from core.services.content_i18n import appliquer_traduction_complete
    for q in etape.questions.order_by("pk"):
        appliquer_traduction_complete(q, langue, ("question", "options", "explication"))
        try:
            choix = int(donnees.get(f"question_{q.pk}", ""))
        except (ValueError, TypeError):
            choix = -1
        correct = choix == q.bonne_reponse
        corrections.append({"question": q.question, "correct": correct,
                            "reponse": q.options[q.bonne_reponse], "explication": q.explication})
    score = sum(c["correct"] for c in corrections) * 100 // len(corrections)
    return score, corrections
