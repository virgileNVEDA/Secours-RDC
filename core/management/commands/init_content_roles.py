from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Prépare trois groupes éditoriaux ; aucun compte ni mot de passe créé.'

    def handle(self, *args, **options):
        commun = [f'{action}_{model}' for model in ['niveauformation', 'etapeniveau', 'sectionlecon', 'questionquiz', 'scenariojeu', 'noeudscenario', 'choixscenario'] for action in ['view', 'change']]
        roles = {
            'Secours RDC — Rédaction': commun + [f'add_{m}' for m in ['niveauformation','etapeniveau','sectionlecon','questionquiz','scenariojeu','noeudscenario','choixscenario']] + ['delete_sectionlecon', 'delete_questionquiz', 'delete_choixscenario'],
            'Secours RDC — Revue': commun + ['approuver_niveauformation', 'approuver_etapeniveau', 'approuver_scenariojeu'],
            'Secours RDC — Publication': commun + ['publier_niveauformation', 'publier_etapeniveau', 'publier_scenariojeu'],
        }
        for nom, codes in roles.items():
            groupe, _ = Group.objects.get_or_create(name=nom)
            groupe.permissions.add(*Permission.objects.filter(content_type__app_label='core', codename__in=codes + ['view_evenementeditorial']))
        self.stdout.write(self.style.SUCCESS('Trois groupes préparés. Affecter des comptes staff existants dans l’administration.'))
