from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST
from .models import MessageConversation
from .ollama_service import generer_reponse, transcrire_audio, decrire_image
from .services.guides import _trouver_guides
from .services.geographie import _proches_structures
from .forms import ChallengeForm
from .services.content_i18n import langue_active

SYSTEM_PROMPT = (
    "Tu es Secours Afrique, un assistant de premiers secours destiné aux publics africains, "
    "avec un langage simple et accessible. "
    "Regles strictes : "
    "1) Reponds dans la langue demandee par le systeme, avec des phrases courtes et simples. "
    "2) Numérote les etapes. "
    "3) Base-toi UNIQUEMENT sur le guide fourni : n'invente aucun dosage, "
    "aucun medicament. "
    "4) Si la vie est en danger, dis clairement d'emmener la personne vers "
    "une structure de sante le plus vite possible. "
    "5) Rappelle en une phrase que tu ne remplaces pas un professionnel de sante. "
    "6) Reste calme et rassurant."
)


# ---------- API principale : /api/ask/ ----------
@require_POST
def api_ask(request):
    langue = langue_active(request)
    langue_reponse = "fr"
    noms_langues = {"fr": "français", "ln": "lingala", "sw": "kiswahili", "kg": "kikongo", "lua": "tshiluba"}
    texte = (request.POST.get("text") or "").strip()
    image = request.FILES.get("image")
    audio = request.FILES.get("audio")

    lat = request.POST.get("latitude")
    lng = request.POST.get("longitude")
    try:
        from .validation import coordonnees
        lat, lng = coordonnees(lat, lng)
    except (TypeError, ValueError):
        lat = lng = None

    if not request.session.session_key:
        request.session.create()
    session_id = request.session.session_key

    msg = MessageConversation(session_id=session_id, texte=texte,
                              latitude=lat, longitude=lng)
    type_msg = "texte"
    if image:
        msg.image = image
        type_msg = "image"
    if audio:
        msg.audio = audio
        type_msg = "audio" if type_msg == "texte" else "mixte"

    # 1) Voix -> texte
    if audio:
        try:
            transcrit = transcrire_audio(msg.audio, langue=langue)
            if transcrit:
                texte = (texte + " " + transcrit).strip()
                msg.texte = texte
        except Exception:
            transcrit = ""
        if not transcrit or not transcrit.strip():
            return JsonResponse({"error": "Audio non transcrit. Veuillez écrire votre demande."}, status=400)

    # La recherche textuelle précède tout appel au modèle. Une image seule
    # ne permet pas de sélectionner un guide de manière sûre dans cette phase.
    description_image = ""
    if not texte:
        return JsonResponse({"error": "Décrivez la situation par écrit pour rechercher un guide."}, status=400)
    cat, guides = _trouver_guides(texte, langue=langue)

    if guides:
        g = guides[0]
        if image:
            msg.save()
            try:
                description_image = decrire_image(msg.image.path)
            except Exception:
                description_image = "Image non analysée."
        etapes = "\n".join("%d. %s" % (i + 1, e) for i, e in enumerate(g.etapes))
        contexte = ("Situation decrite : %s\nDescription de l'image : %s\n"
                    "Guide de reference (%s - source : %s) :\n%s"
                    % (texte, description_image, g.titre, g.source_reference, etapes))
        try:
            langue_guide = g.langue.code if g.langue else "fr"
            traduction_guide_validee = getattr(g, "_traduction_disponible", False)
            langue_reponse = langue if langue_guide == langue or traduction_guide_validee else "fr"
            prompt_langue = SYSTEM_PROMPT + (" Réponds exclusivement en " + noms_langues.get(langue, "français") + "." if langue_reponse == langue else " Le guide est uniquement disponible en français : ne prétends pas avoir traduit les consignes. Réponds en français simple.")
            reponse = generer_reponse(contexte, prompt_langue)
            if not reponse:
                raise ValueError("Réponse IA vide")
            reponse = "Guide du prototype, revue médicale à réaliser.\n" + reponse
        except Exception:
            reponse = ("(IA indisponible — guide du prototype, non validé médicalement)\n" + etapes + "\n\n" + g.signes_alerte)
    else:
        reponse = ("Aucun guide adapté n'est disponible dans ce prototype. "
                   "Demandez l'aide d'un professionnel de santé. "
                   "En cas de danger immédiat, recherchez une aide sur place rapidement.")

    # 4) Structures de sante proches (geolocalisation)
    if lat is not None and lng is not None:
        proches = _proches_structures(lat, lng)
        if proches:
            lignes = ["%s - %s (%s km)" % (s.nom, s.ville, round(d, 1))
                      for d, s in proches]
            reponse += "\n\nStructures indicatives, coordonnées et disponibilités non vérifiées localement :\n" + "\n".join(lignes)

    msg.reponse_ia = reponse
    msg.type_message = type_msg
    msg.save()

    return JsonResponse({"advice": reponse, "categorie": cat.nom if cat else None, "langue": langue, "langue_reponse": langue_reponse})


# ---------- API jeu ----------
@require_POST
def api_score_jeu(request):
    return JsonResponse({'error':'Cette ancienne API est retirée. Les résultats sont désormais calculés depuis les réponses d’une partie serveur.'},status=410)


# ---------- API challenge salubrite ----------
@require_POST
def api_challenge(request):
    form = ChallengeForm(request.POST, request.FILES)
    if not form.is_valid():
        return JsonResponse({"error": "Vérifiez le quartier, le pseudo et les photos.",
                             "fields": form.errors}, status=400)
    pub = form.save(commit=False)
    pub.approuve = False
    pub.save()
    return JsonResponse({"ok": True, "message": "Participation reçue, en attente de revue."})


# ---------- API structures ----------
@require_GET
def api_structures(request):
    try:
        from .validation import coordonnees
        lat, lng = coordonnees(request.GET.get("lat"), request.GET.get("lng"))
    except (TypeError, ValueError):
        return JsonResponse({"error": "lat et lng requis"}, status=400)
    data = [{"nom": s.nom, "ville": s.ville, "type": s.type_structure,
             "distance_km": round(d, 1), "telephone": s.telephone}
            for d, s in _proches_structures(lat, lng, 10)]
    return JsonResponse({"structures": data})
