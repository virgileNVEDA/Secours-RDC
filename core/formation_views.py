from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_GET
from core.models import NiveauFormation, EtapeNiveau
from core.services.formation import catalogue, catalogue_navigation, corriger, enregistrer
from core.services.formation import fichier_present
from django.http import Http404, FileResponse
from django.urls import reverse
from core.models import SectionLecon, RessourcePedagogique
from django.views.decorators.cache import never_cache
from core.services.demo import contenu_visible


def peut_previsualiser(request, obj):
    return request.user.is_active and request.user.is_staff and request.user.has_perm(f'core.view_{obj._meta.model_name}')


def contexte_lecteur(etape):
    sections = list(etape.sections.all())
    for section in sections:
        section.illustration_url = reverse('formation_image', args=['section', section.pk]) if fichier_present(section.illustration) else ''
    # MODIFICATION DE VIRGILE — supports complémentaires de la leçon.
    ressources = list(
        etape.ressources.filter(actif=True).order_by("ordre", "pk")
    )
    for ressource in ressources:
        if fichier_present(ressource.fichier):
            ressource.media_url = reverse(
                "formation_ressource", args=[ressource.pk]
            )
        else:
            ressource.media_url = ressource.url_externe
    return {'sections': sections, 'ressources': ressources, 'objectifs': etape.objectifs.splitlines(),
            'points_cles': etape.points_cles.splitlines(),
            'video_url': reverse('formation_video', args=[etape.pk]) if fichier_present(etape.video) else ''}


@require_GET
def formation(request):
    return render(request, "formation.html", catalogue_navigation(request))


@require_GET
def demonstration(request):
    contexte = catalogue(request, demonstration=True)
    # Le template partagé attend cette clé pour afficher le bloc dédié.
    # Sans elle, les cartes apparaissent dans les domaines mais le texte
    # « Démonstration non clinique » du bloc de présentation est absent.
    contexte['formations_demo'] = contexte['niveaux']
    return render(request, 'formation.html', contexte)


@require_GET
def niveau(request, pk):
    filtres = {} if contenu_visible(request) else {'statut': 'publie'}
    objet = get_object_or_404(NiveauFormation, pk=pk, **filtres)
    contexte = catalogue(request, demonstration=objet.demonstration)
    contexte["niveau"] = next(n for n in contexte["niveaux"] if n.pk == pk)
    return render(request, "formation/niveau.html", contexte)


@require_http_methods(["GET", "POST"])
def etape(request, pk):
    filtres = {} if contenu_visible(request) else {'statut': 'publie', 'niveau__statut': 'publie'}
    objet = get_object_or_404(EtapeNiveau.objects.select_related('niveau'), pk=pk, **filtres)
    contexte = catalogue(request, demonstration=objet.niveau.demonstration)
    etapes = [e for n in contexte["niveaux"] for e in n.cartes]
    index = next(i for i, e in enumerate(etapes) if e.pk == pk)
    actuelle = etapes[index]
    if not actuelle.ouverte and not actuelle.achevee:
        return render(request, "formation/indisponible.html", {"etape": actuelle}, status=403)
    contexte.update(etape=actuelle, precedente=etapes[index-1] if index else None,
                    suivante=etapes[index+1] if index+1 < len(etapes) else None)
    contexte.update(contexte_lecteur(actuelle))
    contexte['evaluation'] = next((e for e in etapes if e.niveau_id == actuelle.niveau_id and e.type_etape == 'quiz' and e.prete), None)
    if request.method == "POST":
        if actuelle.type_etape == "quiz":
            score, corrections = corriger(actuelle, request.POST)
            reussi = score >= actuelle.niveau.seuil_reussite
            enregistrer(request, actuelle, score, reussi)
            # Correction rendue immédiatement : aucun GET d'achèvement.
            contexte.update(score=score, corrections=corrections, reussi=reussi)
            if contexte["suivante"]:
                suivante_id = contexte["suivante"].pk
                contexte["suivante"] = next(
                    e for n in catalogue(request, demonstration=objet.niveau.demonstration)["niveaux"] for e in n.cartes if e.pk == suivante_id)
            return render(request, "formation/correction.html", contexte)
        enregistrer(request, actuelle, 100, True)
        apres = catalogue(request, demonstration=objet.niveau.demonstration)
        prochaine = next((e for n in apres['niveaux'] for e in n.cartes if e.ouverte and not e.achevee), None)
        return redirect('etape', pk=prochaine.pk) if prochaine else redirect('niveau', pk=actuelle.niveau_id)
    return render(request, "formation/etape.html", contexte)


@require_GET
@never_cache
def apercu_niveau(request, pk):
    objet = get_object_or_404(NiveauFormation, pk=pk)
    if not peut_previsualiser(request, objet):
        raise Http404
    objet.cartes = list(objet.etapes.order_by('numero'))
    objet.acquis = objet.pourcentage = 0
    objet.total = len(objet.cartes)
    objet.illustration_url = reverse('formation_image', args=['niveau', objet.pk]) if fichier_present(objet.illustration) else ''
    return render(request, 'formation/niveau.html', {'niveau': objet, 'apercu': True})


@require_GET
@never_cache
def apercu_etape(request, pk):
    objet = get_object_or_404(EtapeNiveau, pk=pk)
    if not peut_previsualiser(request, objet):
        raise Http404
    contexte = {'etape': objet, 'apercu': True, **contexte_lecteur(objet)}
    return render(request, 'formation/etape.html', contexte)


@require_GET
def illustration(request, type_objet, pk):
    if type_objet == 'niveau':
        objet = get_object_or_404(NiveauFormation, pk=pk)
        autorise = contenu_visible(request) or objet.statut == 'publie' or peut_previsualiser(request, objet)
    elif type_objet == 'section':
        objet = get_object_or_404(SectionLecon.objects.select_related('etape__niveau'), pk=pk)
        parent = objet.etape
        autorise = contenu_visible(request) or (parent.statut == 'publie' and parent.niveau.statut == 'publie') or peut_previsualiser(request, parent)
    else:
        raise Http404
    if not autorise or not fichier_present(objet.illustration):
        raise Http404
    return reponse_media(objet.illustration)


@require_GET
def video(request, pk):
    objet = get_object_or_404(EtapeNiveau.objects.select_related('niveau'), pk=pk)
    if not (contenu_visible(request) or (objet.statut == 'publie' and objet.niveau.statut == 'publie') or peut_previsualiser(request, objet)) or not fichier_present(objet.video):
        raise Http404
    return reponse_media(objet.video)


def reponse_media(fichier):
    response = FileResponse(fichier.open('rb'))
    response['Cache-Control'] = 'private, no-store'
    response['X-Content-Type-Options'] = 'nosniff'
    return response


@require_GET
def fichier_prive(request, name):
    niveau = NiveauFormation.objects.filter(illustration=name).first()
    if niveau:
        return illustration(request, 'niveau', niveau.pk)
    section = SectionLecon.objects.filter(illustration=name).first()
    if section:
        return illustration(request, 'section', section.pk)
    etape = EtapeNiveau.objects.filter(video=name).first()
    if etape:
        return video(request, etape.pk)
    raise Http404


# ============================================================================
# MODIFICATION DE VIRGILE — accès sécurisé aux ressources complémentaires
# Les fichiers restent privés : seule une leçon publiée, la démo ou un aperçu
# autorisé par l'administration permet leur consultation.
# ============================================================================
@require_GET
def ressource(request, pk):
    """Diffuse une ressource après vérification des droits sur sa leçon."""
    objet = get_object_or_404(
        RessourcePedagogique.objects.select_related("etape__niveau"),
        pk=pk,
        actif=True,
    )
    etape_obj = objet.etape
    contenu_publie = (
        etape_obj.statut == "publie"
        and etape_obj.niveau.statut == "publie"
    )
    autorise = (
        contenu_visible(request)
        or contenu_publie
        or peut_previsualiser(request, etape_obj)
    )

    if not autorise or not fichier_present(objet.fichier):
        raise Http404

    return reponse_media(objet.fichier)
