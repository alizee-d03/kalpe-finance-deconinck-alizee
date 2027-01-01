import pandas as pd
from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase

from ml.rejeu import rejouer, taux_apprentissage

from transactions.commerces import categorie_apprise
from transactions.importation import importer_releve
from transactions.models import Correction, Transaction

ENTETE = "Transaction ID,Timestamp,Description,Amount,Currency\n"


class CommerceTests(SimpleTestCase):
    def reconnu(self, libelle, corrige):
        return categorie_apprise(libelle, [(corrige, "LOISIR")])[0] is not None

    def test_variantes_du_meme_commerce(self):
        for variante in (
            "ACHAT MBAYE SERVICES",
            "CB Mbaye Serv.",
            "Achat Mbaye Sevices",
            "PAIEMENT MARCHAND Mbaye Services",
            "Mbaye Services Liberté",
        ):
            with self.subTest(variante):
                self.assertTrue(self.reconnu(variante, "Achat Mbaye Services"))

    def test_commerces_differents(self):
        for autre, corrige in (
            ("Taxi Faye 3", "Taxi Faye 5"),
            ("Garage Yoff", "Garage Ngor"),
            ("Restaurant Babacar", "Achat Mbaye Services"),
            ("", "Achat Mbaye Services"),
        ):
            with self.subTest(autre):
                self.assertFalse(self.reconnu(autre, corrige))

    def test_la_correction_la_plus_recente_gagne(self):
        corrections = [("Mbaye Services", "LOISIR"), ("Mbaye Services", "EDUC")]
        self.assertEqual(categorie_apprise("Achat Mbaye Services", corrections)[0], "EDUC")


class CorrectionTests(TestCase):
    def setUp(self):
        self.awa = User.objects.create_user("awa")
        self.modou = User.objects.create_user("modou")
        self.client.force_login(self.awa)

    def importer(self, utilisateur, identifiant, libelle):
        ligne = f"{identifiant},2026-03-05T09:30:00Z,{libelle},-5000,XOF\n"
        importer_releve(utilisateur, (ENTETE + ligne).encode())
        return Transaction.objects.get(pk=f"{utilisateur.pk}-{identifiant}")

    def corriger(self, transaction, categorie="LOISIR"):
        return self.client.post(f"/transactions/{transaction.pk}/", {"categorie": categorie})

    def test_operation_suivante_prend_la_categorie_corrigee(self):
        premiere = self.importer(self.awa, "WV1", "Achat Mbaye Services")
        self.assertNotEqual(premiere.categorie, "LOISIR")
        self.corriger(premiere)
        premiere.refresh_from_db()
        self.assertEqual((premiere.categorie, premiere.origine), ("LOISIR", "corrigee"))

        suivante = self.importer(self.awa, "WV2", "CB MBAYE SERV.")
        self.assertEqual((suivante.categorie, suivante.origine), ("LOISIR", "apprise"))
        self.assertContains(self.client.get("/"), "apprise de vos corrections")

    def test_correction_sans_effet_sur_un_autre_utilisateur(self):
        self.corriger(self.importer(self.awa, "WV1", "Achat Mbaye Services"))
        chez_modou = self.importer(self.modou, "WV2", "Achat Mbaye Services")
        self.assertNotEqual(chez_modou.categorie, "LOISIR")
        self.assertEqual(chez_modou.origine, "")

    def test_impossible_de_corriger_la_transaction_d_un_autre(self):
        chez_modou = self.importer(self.modou, "WV1", "Achat Mbaye Services")
        self.assertEqual(self.corriger(chez_modou).status_code, 404)
        self.assertEqual(Correction.objects.count(), 0)

    def test_categorie_inconnue_refusee(self):
        transaction = self.importer(self.awa, "WV1", "Achat Mbaye Services")
        self.assertEqual(self.corriger(transaction, "PIRATE").status_code, 200)
        self.assertEqual(Correction.objects.count(), 0)

    def test_corriger_deux_fois_garde_le_dernier_choix(self):
        transaction = self.importer(self.awa, "WV1", "Achat Mbaye Services")
        self.corriger(transaction, "LOISIR")
        self.corriger(transaction, "EDUC")
        self.assertEqual(Correction.objects.get().categorie, "EDUC")
        suivante = self.importer(self.awa, "WV2", "Achat Mbaye Services")
        self.assertEqual(suivante.categorie, "EDUC")

    def test_deux_personnes_ressemblantes_ne_sont_pas_confondues(self):
        self.corriger(self.importer(self.awa, "WV1", "Transfert a Aminata T."))
        self.assertEqual(self.importer(self.awa, "WV2", "Transfert a Aminata F.").origine, "")
        self.assertEqual(
            self.importer(self.awa, "WV3", "TRANSFERT À AMINATA T.").origine, "apprise"
        )


class RejeuTests(SimpleTestCase):
    def test_rejeu_n_utilise_que_le_passe_du_meme_utilisateur(self):
        corrections = pd.DataFrame(
            [
                ("T3", "U1", "CB Mbaye Services", "ALIM", "LOISIR", "2026-01-03"),
                ("T1", "U1", "Mbaye Services", "ALIM", "LOISIR", "2026-01-01"),
                ("T2", "U2", "Mbaye Services", "ALIM", "EDUC", "2026-01-02"),
            ],
            columns=[
                "transaction_id", "user_id", "libelle",
                "categorie_initiale", "categorie_corrigee", "date_correction",
            ],
        )
        rejeu = rejouer(corrections)
        self.assertEqual(
            dict(zip(rejeu.transaction_id, rejeu.categorie_proposee)),
            {"T1": "ALIM", "T2": "ALIM", "T3": "LOISIR"},
        )
        self.assertEqual(taux_apprentissage(rejeu), (1.0, 1))
