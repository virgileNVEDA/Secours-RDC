from django.contrib.contenttypes.models import ContentType
from django.test import TestCase

from core.models import EtapeNiveau, NiveauFormation, TraductionContenu
from core.services.content_i18n import appliquer_traduction_complete, langue_voix


class TraductionsEditorialesTests(TestCase):
    def setUp(self):
        self.niveau = NiveauFormation.objects.create(
            numero=990, titre="Prévention", description="Description française"
        )
        self.etape = EtapeNiveau.objects.create(
            niveau=self.niveau, numero=1, titre="Observer",
            contenu="Texte français", objectifs="Objectif français",
            points_cles="Point clé français",
        )
        self.content_type = ContentType.objects.get_for_model(self.etape)

    def ajouter_traduction(self, champs, statut="validee"):
        return TraductionContenu.objects.create(
            content_type=self.content_type, object_id=self.etape.pk,
            langue="sw", champs=champs, statut=statut,
        )

    def test_traduction_validee_complete_est_appliquee(self):
        self.ajouter_traduction({
            "titre": "Angalia", "contenu": "Maandishi",
            "objectifs": "Lengo", "points_cles": "Jambo muhimu",
        })
        appliquer_traduction_complete(
            self.etape, "sw", ("titre", "contenu", "objectifs", "points_cles")
        )
        self.assertEqual(self.etape.titre, "Angalia")
        self.assertTrue(self.etape._traduction_disponible)

    def test_traduction_non_validee_est_ignoree(self):
        self.ajouter_traduction({
            "titre": "Angalia", "contenu": "Maandishi",
            "objectifs": "Lengo", "points_cles": "Jambo muhimu",
        }, statut="revue")
        appliquer_traduction_complete(
            self.etape, "sw", ("titre", "contenu", "objectifs", "points_cles")
        )
        self.assertEqual(self.etape.titre, "Observer")
        self.assertFalse(self.etape._traduction_disponible)

    def test_traduction_partielle_ne_melange_pas_les_langues(self):
        self.ajouter_traduction({"titre": "Angalia"})
        appliquer_traduction_complete(
            self.etape, "sw", ("titre", "contenu", "objectifs", "points_cles")
        )
        self.assertEqual(self.etape.titre, "Observer")
        self.assertFalse(self.etape._traduction_disponible)

    def test_locale_audio_est_associee_a_la_langue(self):
        self.assertEqual(langue_voix("sw"), "sw-KE")
        self.assertEqual(langue_voix("fr"), "fr-FR")
