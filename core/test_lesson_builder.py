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

    def test_integre_les_lecons_de_prevention_communautaire_et_routiere(self):
        cas = [
            ("Prévenir les collisions", "Adopter une conduite prévisible"),
            ("Sécuriser une scène routière", "Ne pas devenir une seconde victime"),
            ("Identifier les risques locaux", "Construire une carte simple des risques"),
            ("Préparer un plan familial", "Choisir des points de rendez-vous"),
            ("Repérer les dangers d'un établissement", "Tenir un registre de prévention"),
            ("Organiser les rôles", "Définir une coordination simple"),
            ("Protection et information communautaire", "Diffuser des messages fiables"),
            ("Écoute et soutien de base", "Écouter sans forcer le récit"),
            ("Hygiène des mains et environnement", "Comprendre les moments importants"),
            ("Comprendre les réactions au stress", "Reconnaître des réactions possibles"),
        ]
        for titre, sous_partie in cas:
            with self.subTest(titre=titre):
                contenu = construire_contenu_pedagogique(self.niveau, titre, [], [], [])
                self.assertIn("APPROFONDISSEMENTS SPÉCIALISÉS", contenu)
                self.assertIn(sous_partie, contenu)

    def test_integre_les_fiches_sante_communautaire_et_evacuation(self):
        cas = [
            ("Chutes et fragilité", "Repérer les facteurs de chute"),
            ("Dignité et accompagnement", "Respecter les choix"),
            ("Repérer les changements inhabituels", "Observer l'évolution"),
            ("Signes d'alerte pendant la grossesse", "Reconnaître les signaux préoccupants"),
            ("Urgences autour de l'accouchement", "Identifier une situation urgente"),
            ("Après l'accouchement", "Surveiller les signes d'alerte"),
            ("Comprendre la transmission", "Distinguer transmission et contamination"),
            ("Alerte et évacuation", "Reconnaître les critères d'évacuation"),
            ("Limites de l'extinction", "Évaluer le danger à distance"),
            ("Aider et transmettre", "Définir ce que l'on peut faire"),
            ("Réagir pendant et après", "Pendant l'événement"),
            ("Protéger les publics", "Identifier les besoins spécifiques"),
        ]
        for titre, sous_partie in cas:
            with self.subTest(titre=titre):
                contenu = construire_contenu_pedagogique(self.niveau, titre, [], [], [])
                self.assertIn("APPROFONDISSEMENTS SPÉCIALISÉS", contenu)
                self.assertIn(sous_partie, contenu)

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

        self.assertIn("règles de sécurité de votre établissement", contenu)
        self.assertIn("Comprendre les notions essentielles", contenu)

    def test_integre_les_approfondissements_du_catalogue_complementaire(self):
        titres = [
            "Comprendre les plaies",
            "Conduite devant un saignement",
            "Surveillance et transmission",
            "Reconnaître une brûlure",
            "Premiers réflexes prudents",
            "Quand demander une aide urgente",
            "Reconnaître l'étouffement",
            "Conduite encadrée",
            "Prévention de l'étouffement",
            "Reconnaître un arrêt cardiaque possible",
            "RCP : apprentissage pratique",
            "Défibrillateur automatisé externe",
            "Reconnaître un AVC",
            "Douleur thoracique et infarctus possible",
            "Convulsions et troubles neurologiques",
            "Reconnaître un traumatisme",
            "Protéger sans déplacer inutilement",
            "Transmission et suivi",
            "Particularités de l'enfant",
            "Urgences fréquentes",
            "Prévention et environnement sûr",
            "Prévenir les départs de feu",
            "Orienter et protéger",
        ]
        for titre in titres:
            with self.subTest(titre=titre):
                contenu = construire_contenu_pedagogique(self.niveau, titre, [], [], [])
                self.assertIn("APPROFONDISSEMENTS SPÉCIALISÉS", contenu)
