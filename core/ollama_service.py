"""Pont vers Ollama côté serveur ; modèles préinstallés nécessaires."""
import base64
import os
import tempfile

import requests
from django.conf import settings


def _generate(payload, timeout=180):
    r = requests.post(settings.OLLAMA_URL + "/api/generate", json=payload, timeout=timeout)
    r.raise_for_status()
    return r.json().get("response", "").strip()


def generer_reponse(contexte, system=None, model=None):
    payload = {
        "model": model or settings.OLLAMA_TEXT_MODEL,
        "prompt": contexte,
        "stream": False,
        "options": {"temperature": 0.2, "num_predict": 500},
    }
    if system:
        payload["system"] = system
    return _generate(payload)


def decrire_image(chemin_image,
                  question=("Decris brievement cette image dans un contexte de premiers secours : "
                              "blessure visible, partie du corps, gravite apparente. "
                              "Reponds en francais, phrases courtes.")):
    with open(chemin_image, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    return _generate({
        "model": settings.OLLAMA_VISION_MODEL,
        "prompt": question,
        "images": [b64],
        "stream": False,
        "options": {"temperature": 0.2},
    })


def transcrire_audio(fichier, langue='fr'):
    """Audio -> texte avec faster-whisper (optionnel)."""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return ""

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".webm") as tmp:
            for chunk in fichier.chunks():
                tmp.write(chunk)
            tmp_path = tmp.name
        model = WhisperModel("small", device="cpu", compute_type="int8")
        langues_whisper = {"fr": "fr", "sw": "sw"}
        code = langues_whisper.get(langue)
        options = {"language": code} if code else {}
        segments, _ = model.transcribe(tmp_path, **options)
        return " ".join(s.text for s in segments).strip()
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)
