"""Clé de développement stable entre redémarrages, exclue du versionnement."""
import os
import secrets
import json


def demo_mode(base_dir):
    configured = os.environ.get('SECOURS_DEMO_MODE')
    if configured is not None:
        return configured == '1'
    path = base_dir / '.local-settings.json'
    if not path.exists():
        return False
    return json.loads(path.read_text(encoding='utf-8')).get('SECOURS_DEMO_MODE') is True


def secret_key(base_dir):
    configured = os.environ.get("DJANGO_SECRET_KEY")
    if configured:
        return configured
    path = base_dir / ".local-secret"
    try:
        with path.open("x", encoding="ascii") as secret:
            secret.write(secrets.token_urlsafe(50))
    except FileExistsError:
        pass
    return path.read_text(encoding="ascii").strip()
