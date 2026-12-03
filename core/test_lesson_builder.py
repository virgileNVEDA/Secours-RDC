from types import SimpleNamespace

from django.test import SimpleTestCase

from core.services.lesson_builder import construire_contenu_pedagogique


class ConstruireContenuPedagogiqueTests(SimpleTestCase):
    def setUp(self):
        self.niveau = SimpleNamespace(
            titre="Fondamentaux de prévention et sécurité",
            description="Repérer les dangers et réduire les risques.",
            domaine="prevention",
        )

    def test_inclut_les_objectifs_sections_et_points_cles(self):
        contenu = construire_contenu_pedagogique(
            self.niveau,
            "Comprendre les risques du quotidien",
            ["Distinguer danger et risque"],
            [("Danger et risque", "Un danger peut causer un dommage.")],
            ["Observer avant d'agir."],
        )

        self.assertIn("Distinguer danger et risque", contenu)
        self.assertIn("Danger et risque", contenu)
        self.assertIn("Un danger peut causer un dommage.", contenu)
        self.assertIn("Observer avant d'agir.", contenu)
        self.assertIn("SYNTHÈSE", contenu)

    def test_ajoute_une_mise_en_situation_et_une_activite(self):
        contenu = construire_contenu_pedagogique(
            self.niveau,
            "Prévention des accidents domestiques",
            ["Identifier les risques"],
            [("Chutes", "Garder les passages dégagés.")],
            ["Prévenir vaut mieux que subir."],
        )

        self.assertIn("MISE EN SITUATION PÉDAGOGIQUE", contenu)
        self.assertIn("ACTIVITÉ D'APPRENTISSAGE", contenu)
        self.assertIn("QUESTIONS DE RÉFLEXION", contenu)

    def test_integre_un_approfondissement_propre_au_titre_de_la_lecon(self):
        contenu = construire_contenu_pedagogique(
            self.niveau,
            "Prévention des accidents domestiques",
            ["Identifier les risques"],
            [("Chutes", "Garder les passages dégagés.")],
            ["Prévenir vaut mieux que subir."],
        )

        self.assertIn("APPROFONDISSEMENTS SPÉCIALISÉS", contenu)
        self.assertIn("Organiser le logement pour prévenir les chutes", contenu)
        self.assertIn("produit dans une bouteille d'eau ou de boisson", contenu)
        self.assertIn("Exercice d'observation", contenu)

    def test_les_lecons_de_secours_portent_une_note_de_securite_renforcee(self):
        niveau_secours = SimpleNamespace(
            titre="Premiers secours",
            description="Reconnaître une urgence et alerter.",
            domaine="secours",
        )

        contenu = construire_contenu_pedagogique(
            niveau_secours,
            "Sécuriser une situation d'urgence",
            ["Évaluer les dangers"],
            [("Observer", "Garder une distance de sécurité.")],
            ["Ne pas se mettre en danger."],
        )

        self.assertIn("formation pratique encadrée", contenu)
        self.assertIn("professionnels qualifiés", contenu)
        self.assertIn("ne remplace pas", contenu)

    def test_les_autres_domaines_recoivent_une_note_generale(self):
        contenu = construire_contenu_pedagogique(
            self.niveau,
            "Sécurité à l'école",
            [],
            [],
            [],
        )

        self.assertIn("consignes de sécurité de votre établissement", contenu)
        self.assertIn("Comprendre les notions essentielles", contenu)
