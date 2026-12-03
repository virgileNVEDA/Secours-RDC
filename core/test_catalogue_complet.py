"""Tests d'intégration de la commande de chargement du catalogue."""
from io import StringIO

from django.core.management import call_command
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.db.models import Count
from django.test import RequestFactory
from django.http import HttpResponse, Http404
from django.urls import reverse
from unittest.mock import patch

from core.models import (
    EtapeNiveau,
    NiveauFormation,
    QuestionQuiz,
    SectionLecon,
    RessourcePedagogique,
    Langue,
)
from django.contrib.auth.models import AnonymousUser


class CatalogueCompletSeedTests(TestCase):
    def test_charge_les_quinze_parcours_et_leur_structure(self):
        call_command("seed_catalogue_complet", stdout=StringIO())

        niveaux = NiveauFormation.objects.filter(numero__gte=4, numero__lte=18)
        self.assertEqual(niveaux.count(), 15)
        self.assertEqual(EtapeNiveau.objects.filter(niveau__in=niveaux).count(), 60)
        self.assertEqual(SectionLecon.objects.filter(etape__niveau__in=niveaux).count(), 135)
        self.assertEqual(QuestionQuiz.objects.filter(etape__niveau__in=niveaux).count(), 45)
        self.assertFalse(niveaux.exclude(statut="brouillon").exists())
        self.assertFalse(niveaux.filter(duree_minutes__isnull=True).exists())

        lecons = EtapeNiveau.objects.filter(niveau__in=niveaux, type_etape="lecon")
        self.assertEqual(lecons.count(), 45)
        self.assertFalse(lecons.exclude(sections__isnull=False).exists())
        self.assertFalse(lecons.annotate(section_count=Count("sections")).exclude(section_count=3).exists())
        quizzes = EtapeNiveau.objects.filter(niveau__in=niveaux, type_etape="quiz")
        self.assertEqual(quizzes.count(), 15)
        self.assertFalse(quizzes.annotate(question_count=Count("questions")).exclude(question_count=3).exists())

    def test_reexecution_ne_duplique_pas_le_catalogue(self):
        call_command("seed_catalogue_complet", stdout=StringIO())
        call_command("seed_catalogue_complet", stdout=StringIO())

        niveaux = NiveauFormation.objects.filter(numero__gte=4, numero__lte=18)
        self.assertEqual(niveaux.count(), 15)
        self.assertEqual(EtapeNiveau.objects.filter(niveau__in=niveaux).count(), 60)
        self.assertEqual(SectionLecon.objects.filter(etape__niveau__in=niveaux).count(), 135)
        self.assertEqual(QuestionQuiz.objects.filter(etape__niveau__in=niveaux).count(), 45)

    def test_ne_modifie_pas_un_parcours_deja_publie(self):
        niveau = NiveauFormation.objects.create(
            numero=4,
            titre="Formation publiée protégée",
            description="Contenu validé à préserver.",
        )
        NiveauFormation.objects.filter(pk=niveau.pk).update(statut="publie")

        call_command("seed_catalogue_complet", stdout=StringIO())

        niveau.refresh_from_db()
        self.assertEqual(niveau.titre, "Formation publiée protégée")
        self.assertEqual(niveau.statut, "publie")
        self.assertFalse(niveau.etapes.exists())

    def test_charge_egalement_les_trois_parcours_initiaux(self):
        call_command("seed_academie", stdout=StringIO())

        niveaux = NiveauFormation.objects.filter(numero__gte=1, numero__lte=3)
        self.assertEqual(niveaux.count(), 3)
        self.assertEqual(EtapeNiveau.objects.filter(niveau__in=niveaux).count(), 12)
        self.assertEqual(SectionLecon.objects.filter(etape__niveau__in=niveaux).count(), 27)
        self.assertEqual(QuestionQuiz.objects.filter(etape__niveau__in=niveaux).count(), 9)
        self.assertFalse(niveaux.filter(duree_minutes__isnull=True).exists())


class RessourcePedagogiqueTests(TestCase):
    def setUp(self):
        self.niveau = NiveauFormation.objects.create(
            numero=90,
            titre="Parcours de test",
            description="Parcours utilisé pour tester les ressources.",
        )

    def test_une_ressource_ne_peut_pas_etre_associee_a_un_quiz(self):
        quiz = EtapeNiveau.objects.create(
            niveau=self.niveau,
            numero=1,
            titre="Évaluation",
            type_etape="quiz",
        )
        ressource = RessourcePedagogique(
            etape=quiz,
            type_ressource="lien",
            titre="Support externe",
            url_externe="https://example.org/guide",
        )

        with self.assertRaises(ValidationError):
            ressource.full_clean()

    def test_un_lien_externe_est_valide_sur_une_lecon(self):
        lecon = EtapeNiveau.objects.create(
            niveau=self.niveau,
            numero=1,
            titre="Leçon",
            type_etape="lecon",
        )
        ressource = RessourcePedagogique(
            etape=lecon,
            type_ressource="lien",
            titre="Guide complémentaire",
            url_externe="https://example.org/guide",
        )

        ressource.full_clean()


class RessourcePedagogiqueAccessTests(TestCase):
    def setUp(self):
        self.niveau = NiveauFormation.objects.create(
            numero=91, titre="Accès ressource", description="Test de confidentialité."
        )
        self.lecon = EtapeNiveau.objects.create(
            niveau=self.niveau, numero=1, titre="Leçon", type_etape="lecon"
        )
        self.ressource = RessourcePedagogique.objects.create(
            etape=self.lecon, type_ressource="lien", titre="Lien de test",
            url_externe="https://example.org/guide",
        )
        self.factory = RequestFactory()

    @patch("core.formation_views.contenu_visible", return_value=False)
    @patch("core.formation_views.fichier_present", return_value=True)
    def test_une_ressource_de_brouillon_reste_inaccessible_au_public(self, _fichier, _demo):
        request = self.factory.get(reverse("formation_ressource", args=[self.ressource.pk]))
        request.user = AnonymousUser()

        from core.formation_views import ressource
        with self.assertRaises(Http404):
            ressource(request, self.ressource.pk)

    @patch("core.formation_views.contenu_visible", return_value=False)
    @patch("core.formation_views.fichier_present", return_value=True)
    @patch("core.formation_views.reponse_media", return_value=HttpResponse("support"))
    def test_une_ressource_publiee_est_diffusable(self, _media, _fichier, _demo):
        NiveauFormation.objects.filter(pk=self.niveau.pk).update(statut="publie")
        EtapeNiveau.objects.filter(pk=self.lecon.pk).update(statut="publie")
        request = self.factory.get(reverse("formation_ressource", args=[self.ressource.pk]))
        request.user = AnonymousUser()

        from core.formation_views import ressource
        response = ressource(request, self.ressource.pk)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"support")


class LanguesNationalesTests(TestCase):
    def test_initialise_les_cinq_langues_sans_doublons(self):
        call_command("seed_langues", stdout=StringIO())
        call_command("seed_langues", stdout=StringIO())
        attendues = {
            "fr": "Français",
            "ln": "Lingala",
            "sw": "Swahili",
            "lua": "Tshiluba",
            "kg": "Kikongo",
        }
        self.assertEqual(Langue.objects.count(), 5)
        self.assertEqual(dict(Langue.objects.values_list("code", "nom")), attendues)
