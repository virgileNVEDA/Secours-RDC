from django.db import migrations


def classer(apps, schema_editor):
    Niveau = apps.get_model('core', 'NiveauFormation')
    # Seule la nouvelle colonne est modifiée ; les titres, textes, statuts et
    # achèvements du prototype restent intacts.
    Niveau.objects.filter(numero__in=[2, 3, 4], demonstration=False).update(domaine='secours')


class Migration(migrations.Migration):
    dependencies = [('core', '0003_alter_etapeniveau_options_and_more')]
    operations = [migrations.RunPython(classer, migrations.RunPython.noop)]
