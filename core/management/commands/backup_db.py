from datetime import datetime
from pathlib import Path
import sqlite3
from contextlib import closing
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Sauvegarde SQLite cohérente avant migration ou modification des données."

    def handle(self, *args, **options):
        if settings.DATABASES['default']['ENGINE'] != 'django.db.backends.sqlite3':
            raise CommandError(
                "Cette commande sauvegarde SQLite uniquement. Pour PostgreSQL, "
                "utilisez pg_dump et testez la restauration avec pg_restore."
            )
        source = Path(settings.DATABASES['default']['NAME'])
        if not source.is_file():
            raise CommandError("Aucune base existante à sauvegarder.")
        directory = settings.BASE_DIR / 'backups'
        directory.mkdir(exist_ok=True)
        destination = directory / f"db_{datetime.now():%Y%m%d_%H%M%S_%f}.sqlite3"
        with closing(sqlite3.connect(source)) as database, closing(sqlite3.connect(destination)) as backup:
            database.backup(backup)
        self.stdout.write(self.style.SUCCESS(f"Sauvegarde : {destination.name}"))
