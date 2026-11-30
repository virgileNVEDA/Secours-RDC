from django.core.management.base import BaseCommand
from core.models import Langue


LANGUES = (
    ("fr", "Français"),
    ("ln", "Lingala"),
    ("sw", "Swahili"),
    ("lua", "Tshiluba"),
    ("kg", "Kikongo"),
)


class Command(BaseCommand):
    help = "Initialise les langues proposées par Secours RDC."

    def handle(self, *args, **options):
        for code, nom in LANGUES:
            Langue.objects.update_or_create(code=code, defaults={"nom": nom})
        self.stdout.write(self.style.SUCCESS(
            f"{len(LANGUES)} langues disponibles (libellés de langue uniquement)."
        ))
