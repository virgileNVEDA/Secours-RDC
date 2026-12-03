"""Accès de démonstration limité à une connexion locale de développement."""
import os
from ipaddress import ip_address
from urllib.parse import urlsplit
from django.conf import settings


def mode_demo(request):
    if not settings.DEBUG or not getattr(settings, 'SECOURS_DEMO_MODE', False):
        return False
    host = urlsplit('//' + request.get_host()).hostname
    try:
        distant_local = ip_address(request.META.get('REMOTE_ADDR', '')).is_loopback
        hote_local = host == 'localhost' or ip_address(host).is_loopback
    except ValueError:
        return False
    return distant_local and hote_local


def contenu_visible(request):
    """Autorise la consultation de prévisualisation publique, sans la présenter comme publiée."""
    return mode_demo(request) or os.environ.get('SECOURS_CATALOGUE_PREVIEW', '0') == '1'


def contexte_demo(request):
    return {
        'demo_mode': mode_demo(request),
        'catalogue_preview': contenu_visible(request) and not mode_demo(request),
    }


class DemoCacheMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if contenu_visible(request):
            response['Cache-Control'] = 'private, no-store'
        return response
