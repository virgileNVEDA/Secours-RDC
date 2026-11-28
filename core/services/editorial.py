"""Transitions explicites avec permissions, invalidation et journal interne."""
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone


def champs_editoriaux(obj):
    exclus = {'id', 'statut', 'approuve_par', 'cree_le', 'modifie_le',
              'soumis_le', 'approuve_le', 'publie_le'}
    return [f.attname for f in obj._meta.fields if f.name not in exclus]


def invalider(obj, persister=True):
    from core.models import EvenementEditorial
    ancien = obj.statut
    obj.statut = 'brouillon'
    obj.approuve_par = None
    obj.soumis_le = obj.approuve_le = obj.publie_le = None
    if persister:
        type(obj).objects.filter(pk=obj.pk).update(statut='brouillon', approuve_par=None,
            soumis_le=None, approuve_le=None, publie_le=None, modifie_le=timezone.now())
        if ancien != 'brouillon':
            EvenementEditorial.objects.create(type_contenu=obj._meta.model_name, objet_id=obj.pk,
                avant=ancien, apres='brouillon', note='Section ou question modifiée : nouvelle revue nécessaire.')


def verifier_contenu(obj):
    from core.models import EtapeNiveau, ScenarioJeu
    from .formation import redigee
    erreurs = []
    if not obj.auteur_id:
        erreurs.append('Un auteur doit être renseigné.')
    if not obj.sources.strip():
        erreurs.append('Les sources doivent être renseignées (y compris pour une démonstration).')
    obj.full_clean()
    if isinstance(obj, ScenarioJeu):
        from .scenarios import graphe_scenario
        graphe_scenario(obj)
    elif isinstance(obj, EtapeNiveau):
        if not redigee(obj):
            erreurs.append('La leçon ou l’évaluation est vide, incomplète ou contient un texte d’attente.')
        if obj.type_etape == 'lecon' and (not obj.objectifs.strip() or not obj.points_cles.strip()):
            erreurs.append('Renseignez les objectifs et les points essentiels.')
        for section in obj.sections.all():
            section.full_clean()
        for question in obj.questions.all():
            question.full_clean()
    elif not obj.description.strip() or not obj.etapes.exists():
        erreurs.append('Ajoutez une description et au moins une étape.')
    if erreurs:
        raise ValidationError(erreurs)


@transaction.atomic
def transition(obj, cible, acteur):
    from core.models import EvenementEditorial
    obj = type(obj).objects.select_for_update().get(pk=obj.pk)
    nom = obj._meta.model_name
    if not acteur.is_active or not acteur.is_staff or not acteur.has_perm(f'core.change_{nom}'):
        raise PermissionDenied
    regles = {'revue': ('brouillon', None), 'approuve': ('revue', 'approuver'),
              'publie': ('approuve', 'publier')}
    if cible == 'brouillon':
        if obj.statut == 'brouillon':
            return obj
    else:
        if cible not in regles or obj.statut != regles[cible][0]:
            raise ValidationError('Transition impossible : respectez brouillon → en revue → approuvé → publié.')
        permission = regles[cible][1]
        if permission and not acteur.has_perm(f'core.{permission}_{nom}'):
            raise PermissionDenied
        verifier_contenu(obj)
        if cible == 'approuve' and acteur.pk == obj.auteur_id:
            raise ValidationError('La revue doit être approuvée par une autre personne que l’auteur.')
        if cible == 'publie' and (not obj.approuve_par_id or not obj.approuve_le):
            raise ValidationError('Une approbation interne explicite est nécessaire.')
    avant = obj.statut
    valeurs = {'statut': cible, 'modifie_le': timezone.now()}
    if cible == 'revue':
        valeurs['soumis_le'] = timezone.now()
    elif cible == 'approuve':
        valeurs.update(approuve_par=acteur, approuve_le=timezone.now())
    elif cible == 'publie':
        valeurs['publie_le'] = timezone.now()
    else:
        valeurs.update(approuve_par=None, soumis_le=None, approuve_le=None, publie_le=None)
    type(obj).objects.filter(pk=obj.pk).update(**valeurs)
    EvenementEditorial.objects.create(type_contenu=nom, objet_id=obj.pk, acteur=acteur,
        avant=avant, apres=cible, note='Décision éditoriale interne ; aucun agrément officiel.')
    obj.refresh_from_db()
    return obj
