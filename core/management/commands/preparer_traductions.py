"""Prépare des fiches de traduction brouillon pour les contenus éditoriaux."""
from django.core.management.base import BaseCommand
from django.contrib.contenttypes.models import ContentType

from core.models import (
    TraductionContenu, NiveauFormation, EtapeNiveau, SectionLecon,
    QuestionQuiz, ScenarioJeu, NoeudScenario, ChoixScenario, GuidePremiersSecours, CategorieUrgence,
)


CIBLES = {
    NiveauFormation: ("titre", "description"),
    EtapeNiveau: ("titre", "contenu", "objectifs", "points_cles", "video_description", "video_transcription"),
    SectionLecon: ("titre", "texte", "legende", "illustration_alt"),
    QuestionQuiz: ("question", "options", "explication"),
    GuidePremiersSecours: ("titre", "etapes", "signes_alerte"),
    CategorieUrgence: ("nom", "mots_cles", "description"),
    ScenarioJeu: ("titre", "description"),
    NoeudScenario: ("titre", "contexte", "bilan"),
    ChoixScenario: ("texte", "consequence", "explication"),
}
LANGUES = ("ln", "sw", "kg", "lua")


class Command(BaseCommand):
    help = "Crée les fiches brouillon à traduire en Lingala, Kiswahili, Kikongo et Tshiluba."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Compte sans créer les fiches.")

    def handle(self, *args, **options):
        total = 0
        creees = 0
        for modele, champs in CIBLES.items():
            objets = modele.objects.all().iterator()
            for objet in objets:
                valeurs = {}
                for champ in champs:
                    valeur = getattr(objet, champ)
                    valeurs[champ] = list(valeur) if isinstance(valeur, list) else str(valeur or "")
                ct = ContentType.objects.get_for_model(modele)
                for langue in LANGUES:
                    total += 1
                    if options["dry_run"]:
                        continue
                    _, created = TraductionContenu.objects.get_or_create(
                        content_type=ct,
                        object_id=objet.pk,
                        langue=langue,
                        defaults={
                            "champs": valeurs,
                            "statut": "brouillon",
                            "note_revue": "Brouillon initial copié depuis la source française : remplacer chaque valeur par une traduction, puis soumettre à la relecture linguistique.",
                        },
                    )
                    creees += int(created)
        if options["dry_run"]:
            self.stdout.write(self.style.WARNING(f"{total} fiches de traduction seraient préparées. Aucune donnée modifiée."))
        else:
            self.stdout.write(self.style.SUCCESS(f"{creees} fiches brouillon créées sur {total} possibilités. Les fiches existantes ont été conservées."))
