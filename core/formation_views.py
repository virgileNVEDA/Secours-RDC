from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_GET
from core.models import NiveauFormation, EtapeNiveau
from core.services.formation import catalogue, catalogue_navigation, corriger, enregistrer
from core.services.formation import fichier_present
from django.http import Http404, FileResponse, HttpResponse
from django.urls import reverse
from core.models import SectionLecon, RessourcePedagogique
from django.views.decorators.cache import never_cache
from django.utils.text import slugify
from xml.sax.saxutils import escape
from core.services.demo import contenu_visible
from core.services.content_i18n import langue_active, appliquer_traduction_complete, obtenir_traduction, traduire_objets, langue_voix
from core.services.interface_i18n import traduire_interface


def peut_previsualiser(request, obj):
    return request.user.is_active and request.user.is_staff and request.user.has_perm(f'core.view_{obj._meta.model_name}')


def contexte_lecteur(etape, langue="fr"):
    traduction_etape = obtenir_traduction(etape, langue)
    traduction_niveau = obtenir_traduction(etape.niveau, langue)
    appliquer_traduction_complete(etape.niveau, langue, ("titre", "description"))
    appliquer_traduction_complete(etape, langue, ("titre", "contenu", "objectifs", "points_cles"))
    sections = list(etape.sections.all())
    for section in sections:
        appliquer_traduction_complete(section, langue, ("titre", "texte"))
    questions = list(etape.questions.all())
    for question in questions:
        appliquer_traduction_complete(question, langue, ("question", "options", "explication"))
    traduction_complete = (langue == "fr" or (etape._traduction_disponible and etape.niveau._traduction_disponible and all(getattr(section, "_traduction_disponible", False) for section in sections) and all(getattr(question, "_traduction_disponible", False) for question in questions)))
    if langue != "fr" and not traduction_complete:
        source = EtapeNiveau.objects.select_related("niveau").get(pk=etape.pk)
        etape.titre, etape.contenu = source.titre, source.contenu
        etape.objectifs, etape.points_cles = source.objectifs, source.points_cles
        etape.niveau.titre, etape.niveau.description = source.niveau.titre, source.niveau.description
        sections_source = {s.pk: s for s in source.sections.all()}
        for section in sections:
            original = sections_source.get(section.pk)
            if original:
                section.titre, section.texte = original.titre, original.texte
                section.legende = original.legende
        questions_source = {q.pk: q for q in source.questions.all()}
        for question in questions:
            original = questions_source.get(question.pk)
            if original:
                question.question, question.options = original.question, original.options
                question.explication = original.explication
    etape.audio_locale = langue_voix(langue) if traduction_complete and langue != "fr" else "fr-FR"
    etape.traduction_complete = traduction_complete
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
            'video_url': reverse('formation_video', args=[etape.pk]) if fichier_present(etape.video) else '', 'questions': questions}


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
    contexte.update(contexte_lecteur(actuelle, langue_active(request)))
    contexte['evaluation'] = next((e for e in etapes if e.niveau_id == actuelle.niveau_id and e.type_etape == 'quiz' and e.prete), None)
    if request.method == "POST":
        if actuelle.type_etape == "quiz":
            score, corrections = corriger(actuelle, request.POST, langue=langue_active(request))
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
def pdf_lecon(request, pk):
    """Génère une fiche PDF imprimable à partir d'une leçon accessible."""
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable

    filtres = {} if contenu_visible(request) else {'statut': 'publie', 'niveau__statut': 'publie'}
    objet = get_object_or_404(
        EtapeNiveau.objects.select_related('niveau').prefetch_related('sections'),
        pk=pk, type_etape='lecon', **filtres
    )
    langue = langue_active(request)
    appliquer_traduction_complete(objet.niveau, langue, ("titre", "description"))
    appliquer_traduction_complete(objet, langue, ("titre", "contenu", "objectifs", "points_cles"))
    sections_pdf = list(objet.sections.all())
    for section in sections_pdf:
        appliquer_traduction_complete(section, langue, ("titre", "texte"))
    pdf_traduction_complete = (langue == "fr" or (getattr(objet, "_traduction_disponible", False) and getattr(objet.niveau, "_traduction_disponible", False) and all(getattr(section, "_traduction_disponible", False) for section in sections_pdf)))
    if langue != "fr" and not pdf_traduction_complete:
        objet = get_object_or_404(EtapeNiveau.objects.select_related("niveau").prefetch_related("sections"), pk=pk, type_etape="lecon", **filtres)
        sections_pdf = list(objet.sections.all())

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = (
        f'attachment; filename="secours-afrique-lecon-{slugify(objet.titre) or objet.pk}.pdf"'
    )

    font_dir = __import__('os').path.join(__import__('os').path.dirname(__import__('reportlab').__file__), 'fonts')
    regular_font = __import__('os').path.join(font_dir, 'Vera.ttf')
    bold_font = __import__('os').path.join(font_dir, 'VeraBd.ttf')
    if __import__('os').path.exists(regular_font):
        pdfmetrics.registerFont(TTFont('SecoursVera', regular_font))
        pdfmetrics.registerFont(TTFont('SecoursVera-Bold', bold_font))
        font_name, bold_name = 'SecoursVera', 'SecoursVera-Bold'
    else:
        font_name, bold_name = 'Helvetica', 'Helvetica-Bold'

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name='SecoursTitle', parent=styles['Title'], fontName=bold_name,
        fontSize=19, leading=24, alignment=TA_CENTER, textColor=colors.HexColor('#073b80'),
        spaceAfter=8*mm
    ))
    styles.add(ParagraphStyle(
        name='SecoursHeading', parent=styles['Heading2'], fontName=bold_name,
        fontSize=12, leading=16, textColor=colors.HexColor('#073b80'),
        spaceBefore=5*mm, spaceAfter=2*mm
    ))
    styles.add(ParagraphStyle(
        name='SecoursBody', parent=styles['BodyText'], fontName=font_name,
        fontSize=9.5, leading=14, spaceAfter=2.5*mm
    ))
    styles.add(ParagraphStyle(
        name='SecoursSmall', parent=styles['BodyText'], fontName=font_name,
        fontSize=8, leading=11, textColor=colors.HexColor('#555555')
    ))

    def para(value, style='SecoursBody'):
        return Paragraph(escape(str(value or '')).replace('\\n', '<br/>'), styles[style])

    story = [
        para(f'SECOURS AFRIQUE · {traduire_interface("FICHE PÉDAGOGIQUE", langue)} · {langue.upper()}', 'SecoursSmall'),
        *([] if pdf_traduction_complete else [para('Traduction intégrale non disponible : le contenu pédagogique ci-dessous est conservé en français afin d’éviter un mélange de langues.', 'SecoursSmall')]),
        Spacer(1, 2*mm),
        para(objet.titre, 'SecoursTitle'),
        para(f'{traduire_interface("Parcours", langue)} {objet.niveau.numero} — {objet.niveau.titre}', 'SecoursBody'),
        para(objet.niveau.description, 'SecoursBody'),
        HRFlowable(width='100%', thickness=0.7, color=colors.HexColor('#d6dfeb')),
    ]
    objectifs = [x.strip() for x in objet.objectifs.splitlines() if x.strip()]
    if objectifs:
        story.append(para(traduire_interface('Objectifs d’apprentissage', langue), 'SecoursHeading'))
        story.extend(para('• ' + item) for item in objectifs)
    if objet.contenu.strip():
        story.append(para(traduire_interface('Présentation', langue), 'SecoursHeading'))
        story.append(para(objet.contenu))
    for index, section in enumerate(sections_pdf, start=1):
        story.append(para(f'{index}. {section.titre}', 'SecoursHeading'))
        story.append(para(section.texte))
    points = [x.strip() for x in objet.points_cles.splitlines() if x.strip()]
    if points:
        story.append(para(traduire_interface('À retenir', langue), 'SecoursHeading'))
        story.extend(para('• ' + item) for item in points)
    story.extend([
        Spacer(1, 5*mm),
        HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#d6dfeb')),
        para(
            'Document pédagogique de sensibilisation. Il ne remplace pas une formation pratique, '
            'un avis médical ni les instructions des services d’urgence. Les contenus de premiers '
            'secours doivent être validés localement par des professionnels compétents avant publication.',
            'SecoursSmall'
        )
    ])
    document = SimpleDocTemplate(
        response, pagesize=A4, rightMargin=18*mm, leftMargin=18*mm,
        topMargin=16*mm, bottomMargin=16*mm,
        title=objet.titre, author='Secours Afrique'
    )
    document.build(story)
    return response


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
    contexte = {'etape': objet, 'apercu': True, **contexte_lecteur(objet, langue_active(request))}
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
