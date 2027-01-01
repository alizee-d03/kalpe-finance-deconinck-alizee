from datetime import datetime, timezone

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase

from transactions.importation import importer_releve
from transactions.models import Transaction

RELEVE = (
    "Transaction ID,Timestamp,Description,Amount,Currency\n"
    "WV1,2026-02-10T08:00:00Z,Transfert a Mamadou F. loyer,-97500,XOF\n"
    "WV2,2026-03-05T09:30:00Z,Recharge Woyofal,-9000,XOF\n"
    "WV3,2026-03-30T09:30:00Z,VIR SALAIRE mars,250000,XOF\n"
)


class CategorisationTests(TestCase):
    def setUp(self):
        self.awa = User.objects.create_user("awa")
        self.client.force_login(self.awa)

    def creer(self, cle, **champs):
        valeurs = {
            "transaction_id": cle,
            "proprietaire": self.awa,
            "date_heure": datetime(2026, 1, 1, tzinfo=timezone.utc),
            "source": "Wave",
            "libelle": "Recharge Woyofal",
            "montant_fcfa": 9000,
            "sens": "debit",
        }
        return Transaction.objects.create(**(valeurs | champs))

    def test_chaque_operation_importee_a_une_categorie_et_une_confiance(self):
        importer_releve(self.awa, RELEVE.encode())
        categories = self.awa.transactions.order_by("transaction_id").values_list(
            "categorie", flat=True
        )
        self.assertEqual(list(categories), ["LOGEM", "FACTURE", "REVENU"])
        for transaction in self.awa.transactions.all():
            self.assertTrue(0 < transaction.confiance <= 1)

    def test_accueil_et_detail_affichent_le_nom_et_la_confiance(self):
        self.creer("X1", categorie="LOGEM", confiance=0.85)
        for adresse in ("/", "/transactions/X1/"):
            with self.subTest(adresse):
                response = self.client.get(adresse)
                self.assertContains(response, "Logement")
                self.assertContains(response, "85 %")
                self.assertNotContains(response, "à vérifier")

    def test_confiance_faible_signalee(self):
        self.creer("X1", categorie="RESTO", confiance=0.55)
        self.assertContains(self.client.get("/"), "à vérifier")

    def test_jamais_cent_pour_cent(self):
        self.assertEqual(self.creer("X1", confiance=1.0).confiance_pourcent, 99)

    def test_recherche_par_nom_de_categorie(self):
        self.creer("X1", categorie="LOGEM", confiance=0.9)
        self.creer("X2", categorie="RESTO", confiance=0.9)
        response = self.client.get("/", {"q": "logement"})
        self.assertEqual([t.pk for t in response.context["page"]], ["X1"])

    def test_commande_complete_seulement_les_imports_sans_categorie(self):
        self.creer("X1")
        self.creer("X2", categorie="RESTO", confiance=0.9)
        self.creer("X3", proprietaire=None)
        call_command("categoriser_imports", verbosity=0)
        lire = lambda cle: Transaction.objects.get(pk=cle)
        self.assertEqual(
            (lire("X1").type_operation, lire("X1").categorie),
            ("paiement_facture", "FACTURE"),
        )
        self.assertEqual(lire("X2").categorie, "RESTO")
        self.assertEqual(lire("X3").categorie, "")
