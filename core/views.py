from django.shortcuts import render
from .models import PublicationChallenge
from .services.formation import catalogue_navigation

def home(request):
    return render(request, "home.html", catalogue_navigation(request))

def chat(request):
    return render(request, "chat.html")

def salubrite(request):
    pubs = PublicationChallenge.objects.filter(approuve=True).order_by("-date")[:12]
    return render(request, "salubrite.html", {"publications": pubs})

def installation(request):
    return render(request, "installation.html")

from django.shortcuts import redirect
from django.views.decorators.http import require_POST
from django.utils.http import url_has_allowed_host_and_scheme
from .services.interface_i18n import LANGUES_INTERFACE


@require_POST
def changer_langue(request):
    """Mémorise la langue d'interface choisie sans changer la langue des contenus."""
    codes = {code for code, _nom in LANGUES_INTERFACE}
    langue = request.POST.get("langue", "fr")
    request.session["interface_language"] = langue if langue in codes else "fr"
    destination = request.POST.get("next") or "/"
    if not url_has_allowed_host_and_scheme(
        destination,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        destination = "/"
    return redirect(destination)
