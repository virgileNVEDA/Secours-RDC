from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.contrib.contenttypes.models import ContentType
from core.models import CategorieUrgence, GuidePremiersSecours, TraductionContenu
from core.services.content_i18n import appliquer_traduction_complete

from core.services.interface_i18n import LANGUES_INTERFACE, traduire_interface


class TraductionsInterfaceTests(SimpleTestCase):
    def test_cinq_langues_sont_declarees(self):
        self.assertEqual(
            {code for code, _nom in LANGUES_INTERFACE},
            {"fr", "ln", "sw", "kg", "lua"},
        )

    def test_navigation_est_traduite_dans_les_quatre_langues_nationales(self):
        for code in ("ln", "sw", "kg", "lua"):
            with self.subTest(langue=code):
                self.assertNotEqual(traduire_interface("Accueil", code), "Accueil")

    def test_texte_non_traduit_reste_dans_sa_langue_source(self):
        texte = "Un contenu médical en cours de validation"
        self.assertEqual(traduire_interface(texte, "ln"), texte)


class ChangementLangueTests(TestCase):
    def test_enregistre_une_langue_valide_dans_la_session(self):
        response = self.client.post(
            reverse("changer_langue"),
            {"langue": "sw", "next": "/"},
        )
        self.assertRedirects(response, "/", fetch_redirect_response=False)
        self.assertEqual(self.client.session["interface_language"], "sw")

    def test_refuse_une_redirection_externe(self):
        response = self.client.post(
            reverse("changer_langue"),
            {"langue": "ln", "next": "https://example.com"},
        )
        self.assertRedirects(response, "/", fetch_redirect_response=False)

    def test_langue_inconnue_redevient_francais(self):
        self.client.post(
            reverse("changer_langue"),
            {"langue": "xx", "next": "/"},
        )
        self.assertEqual(self.client.session["interface_language"], "fr")



class TraductionGuidesSOSTests(TestCase):
    def test_un_guide_sos_peut_recevoir_une_traduction_validee_complete(self):
        categorie = CategorieUrgence.objects.create(nom="Brûlure", mots_cles="brûlure")
        guide = GuidePremiersSecours.objects.create(
            categorie=categorie,
            titre="Conduite en cas de brûlure",
            etapes=["Éloigner la source de chaleur"],
            signes_alerte="Consulter rapidement",
            source_reference="Référence pédagogique à vérifier",
        )
        TraductionContenu.objects.create(
            content_type=ContentType.objects.get_for_model(guide),
            object_id=guide.pk,
            langue="ln",
            champs={
                "titre": "Ndenge ya kosala soki moto aziki",
                "etapes": ["Longola ye pembeni ya moto"],
                "signes_alerte": "Luka lisalisi noki",
            },
            statut="validee",
        )
        appliquer_traduction_complete(guide, "ln", ("titre", "etapes", "signes_alerte"))
        self.assertTrue(guide._traduction_disponible)
        self.assertEqual(guide.titre, "Ndenge ya kosala soki moto aziki")
        self.assertEqual(guide.etapes, ["Longola ye pembeni ya moto"])
