from django.test import SimpleTestCase, TestCase
from django.urls import reverse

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
