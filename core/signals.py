from django.db.models.signals import pre_save, post_save, post_delete
from django.dispatch import receiver
from .models import (
    QuestionQuiz,
    SectionLecon,
    EtapeNiveau,
    ScenarioJeu,
    NoeudScenario,
    ChoixScenario,
    RessourcePedagogique,  # MODIFICATION DE VIRGILE : ressources pédagogiques.
)
from .services.editorial import invalider


@receiver(pre_save, sender=QuestionQuiz)
@receiver(pre_save, sender=SectionLecon)
def noter_ancienne_etape(sender, instance, **kwargs):
    instance._ancienne_etape_id = sender.objects.filter(pk=instance.pk).values_list('etape_id', flat=True).first() if instance.pk else None


@receiver(post_save, sender=QuestionQuiz)
@receiver(post_save, sender=SectionLecon)
@receiver(post_delete, sender=QuestionQuiz)
@receiver(post_delete, sender=SectionLecon)
def invalider_parent(sender, instance, **kwargs):
    ids = {instance.etape_id, getattr(instance, '_ancienne_etape_id', None)} - {None}
    for etape in EtapeNiveau.objects.filter(pk__in=ids):
        invalider(etape)


@receiver(pre_save, sender=NoeudScenario)
@receiver(pre_save, sender=ChoixScenario)
def noter_ancien_scenario(sender, instance, **kwargs):
    champ='scenario_id' if sender is NoeudScenario else 'noeud__scenario_id'
    instance._ancien_scenario_id=sender.objects.filter(pk=instance.pk).values_list(champ,flat=True).first() if instance.pk else None


@receiver(post_save, sender=NoeudScenario)
@receiver(post_save, sender=ChoixScenario)
@receiver(post_delete, sender=NoeudScenario)
@receiver(post_delete, sender=ChoixScenario)
def invalider_scenario(sender, instance, **kwargs):
    actuel=instance.scenario_id if sender is NoeudScenario else NoeudScenario.objects.filter(pk=instance.noeud_id).values_list('scenario_id',flat=True).first()
    ids={actuel,getattr(instance,'_ancien_scenario_id',None)}-{None}
    for scenario in ScenarioJeu.objects.filter(pk__in=ids):
        invalider(scenario)


# ============================================================================
# MODIFICATION DE VIRGILE — cycle éditorial des ressources pédagogiques
# Toute modification d'une ressource force une nouvelle revue de sa leçon.
# ============================================================================
@receiver(post_save, sender=RessourcePedagogique)
@receiver(post_delete, sender=RessourcePedagogique)
def invalider_etape_ressource(sender, instance, **kwargs):
    """Remet la leçon en revue après ajout, modification ou retrait d'une ressource."""
    etape = EtapeNiveau.objects.filter(pk=instance.etape_id).first()
    if etape:
        invalider(etape)
