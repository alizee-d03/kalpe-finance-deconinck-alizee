from datetime import datetime, timezone

from django.test import TestCase

from .models import Transaction


class AccueilTests(TestCase):
    def setUp(self):
        date_heure = datetime(2026, 1, 1, tzinfo=timezone.utc)
        Transaction.objects.create(
            transaction_id="T-DEBIT",
            user_id="U-1",
            date_heure=date_heure,
            source="Wave",
            type_operation="transfert",
            libelle="Loyer janvier",
            montant_fcfa=25000,
            sens="debit",
            categorie="Logement",
        )
        Transaction.objects.create(
            transaction_id="T-CREDIT",
            user_id="U-2",
            date_heure=date_heure,
            source="Banque",
            type_operation="salaire",
            libelle="Salaire janvier",
            montant_fcfa=100000,
            sens="credit",
            categorie="Revenu",
        )

    def test_accueil_affiche_les_totaux_et_les_transactions(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["nombre_transactions"], 2)
        self.assertEqual(response.context["total_debits"], 25000)
        self.assertEqual(response.context["total_credits"], 100000)
        self.assertContains(response, "Loyer janvier")
        self.assertContains(response, "Salaire janvier")

    def test_filtres_recherche_source_et_sens(self):
        response = self.client.get(
            "/",
            {"q": "Loyer", "source": "Wave", "sens": "debit"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page"].paginator.count, 1)
        self.assertContains(response, "Loyer janvier")
        self.assertNotContains(response, "Salaire janvier")
