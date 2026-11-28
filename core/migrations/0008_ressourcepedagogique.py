# Generated for the Page Formation resource library.
# MODIFICATION DE VIRGILE — création de la bibliothèque de ressources pédagogiques.
from django.db import migrations, models
import django.db.models.deletion
import core.content_storage


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0007_questions_jeu_historique"),
    ]

    operations = [
        migrations.CreateModel(
            name="RessourcePedagogique",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "type_ressource",
                    models.CharField(
                        choices=[
                            ("pdf", "Document PDF"),
                            ("audio", "Audio"),
                            ("video", "Vidéo complémentaire"),
                            ("image", "Image"),
                            ("lien", "Lien externe"),
                        ],
                        max_length=12,
                    ),
                ),
                ("titre", models.CharField(max_length=180)),
                (
                    "fichier",
                    models.FileField(
                        blank=True,
                        storage=core.content_storage.pedagogical_storage,
                        upload_to="ressources/",
                    ),
                ),
                ("url_externe", models.URLField(blank=True)),
                ("description", models.CharField(blank=True, max_length=255)),
                ("ordre", models.PositiveSmallIntegerField(default=1)),
                ("actif", models.BooleanField(default=True)),
                ("ajoute_le", models.DateTimeField(auto_now_add=True)),
                (
                    "etape",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="ressources",
                        to="core.etapeniveau",
                    ),
                ),
            ],
            options={
                "verbose_name": "ressource pédagogique",
                "verbose_name_plural": "Ressources pédagogiques",
                "ordering": ["ordre", "pk"],
            },
        ),
    ]
