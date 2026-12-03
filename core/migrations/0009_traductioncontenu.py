# Generated for the Secours Afrique multilingual editorial layer.
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("contenttypes", "0002_remove_content_type_name"),
        ("core", "0008_ressourcepedagogique"),
    ]

    operations = [
        migrations.CreateModel(
            name="TraductionContenu",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("object_id", models.PositiveBigIntegerField()),
                ("langue", models.CharField(choices=[("ln", "Lingala"), ("sw", "Kiswahili"), ("kg", "Kikongo"), ("lua", "Tshiluba")], max_length=5)),
                ("champs", models.JSONField(default=dict, help_text="Objet JSON : titre, contenu, objectifs, points_cles, texte, question, options, explication, etc.")),
                ("statut", models.CharField(choices=[("brouillon", "Brouillon"), ("revue", "En revue"), ("validee", "Validée linguistiquement")], default="brouillon", max_length=12)),
                ("note_revue", models.TextField(blank=True)),
                ("modifie_le", models.DateTimeField(auto_now=True)),
                ("content_type", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="contenttypes.contenttype")),
            ],
            options={
                "verbose_name": "traduction de contenu",
                "verbose_name_plural": "Traductions de contenus",
            },
        ),
        migrations.AddConstraint(
            model_name="traductioncontenu",
            constraint=models.UniqueConstraint(fields=("content_type", "object_id", "langue"), name="traduction_unique_objet_langue"),
        ),
        migrations.AddIndex(
            model_name="traductioncontenu",
            index=models.Index(fields=["content_type", "object_id", "langue", "statut"], name="core_traduc_content_4c8a7f_idx"),
        ),
    ]
