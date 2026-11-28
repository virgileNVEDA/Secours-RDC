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
