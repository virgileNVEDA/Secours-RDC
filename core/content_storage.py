from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.urls import reverse


class PedagogicalStorage(FileSystemStorage):
    def url(self, name):
        return reverse('formation_fichier', kwargs={'name': name})


def pedagogical_storage():
    # Hors de MEDIA_ROOT : aucun accès direct aux fichiers des brouillons.
    return PedagogicalStorage(location=settings.PEDAGOGICAL_ROOT)
