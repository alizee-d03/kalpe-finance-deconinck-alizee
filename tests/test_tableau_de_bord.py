from datetime import datetime, timezone

from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase

from transactions.models import Plafond, Transaction
from transactions.tableau_de_bord import choisir_periode


class PeriodeTests(SimpleTestCase):
    mois = [f"2026-{numero:02d}" for numero in range(1, 9)]

    def test_six_derniers_mois_par_defaut(self):
        self.assertEqual(choisir_periode(self.mois, None, None), ("2026-03", "2026-08"))

    def test_periode_inversee_ou_inconnue(self):
        self.assertEqual(
            choisir_periode(self.mois, "2026-05", "2026-02"), ("2026-02", "2026-05")
        )
        self.assertEqual(choisir_periode(self.mois, "abc", "xyz"), ("2026-03", "2026-08"))


class TableauDeBordTests(TestCase):
    def setUp(self):
        self.awa = User.objects.create_user("awa")
        self.modou = User.objects.create_user("modou")
        self.client.force_login(self.awa)
        for mois, montant in ((4, 10000), (5, 10000), (6, 30000)):
            self.operation(mois, montant, "ALIM")
        self.operation(6, 99000, "EPARGNE")

    def operation(self, mois, montant, categorie):
        Transaction.objects.create(
            transaction_id=f"{mois}{categorie}",
            proprietaire=self.awa,
            date_heure=datetime(2026, mois, 5, tzinfo=timezone.utc),
            source="Wave",
            montant_fcfa=montant,
            sens="debit",
            categorie=categorie,
        )

    def alertes(self, plafond):
        Plafond.objects.update_or_create(
            utilisateur=self.awa, categorie="ALIM", defaults={"montant_fcfa": plafond}
        )
        return self.client.get("/tableau-de-bord/").context["alertes"]

    def test_totaux_par_mois_et_par_categorie_sans_epargne(self):
        resume = self.client.get("/tableau-de-bord/").context["resume"]
        self.assertEqual(resume["total"], 50000)
        self.assertEqual([b.montant for b in resume["par_mois"]], [10000, 10000, 30000])
        self.assertEqual([b.nom for b in resume["par_categorie"]], ["Alimentation"])

    def test_filtre_de_periode(self):
        response = self.client.get(
            "/tableau-de-bord/", {"debut": "2026-04", "fin": "2026-05"}
        )
        self.assertEqual(response.context["resume"]["total"], 20000)

    def test_alerte_depasse_puis_proche(self):
        self.assertEqual([a.niveau for a in self.alertes(29999)], ["depasse"])
        self.assertEqual([a.niveau for a in self.alertes(30000)], ["proche"])
        self.assertEqual([a.niveau for a in self.alertes(37500)], ["proche"])
        self.assertEqual(self.alertes(37501), [])

    def test_alerte_de_depassement_prevu(self):
        # Juillet : rien dépensé en alimentation, mais la prévision reste d'environ 10 000.
        self.operation(7, 5000, "SANTE")
        self.assertEqual([a.niveau for a in self.alertes(8000)], ["prevu"])

    def test_plafonds_enregistres_modifies_puis_retires(self):
        self.client.post("/plafonds/", {"ALIM": "20000", "SANTE": "5000"})
        self.assertEqual(self.awa.plafonds.count(), 2)
        self.client.post("/plafonds/", {"ALIM": "25000", "SANTE": ""})
        self.assertEqual(self.awa.plafonds.get().montant_fcfa, 25000)

    def test_plafond_negatif_refuse(self):
        self.assertEqual(self.client.post("/plafonds/", {"ALIM": "-5"}).status_code, 200)
        self.assertEqual(self.awa.plafonds.count(), 0)

    def test_cloisonnement(self):
        self.alertes(1000)
        self.client.force_login(self.modou)
        response = self.client.get("/tableau-de-bord/")
        self.assertContains(response, "Importez d’abord un relevé")
        self.assertNotContains(response, "Alimentation")
        self.assertNotContains(self.client.get("/plafonds/"), 'value="1000"')

    def test_visiteur_renvoye_vers_la_connexion(self):
        self.client.logout()
        for adresse in ("/tableau-de-bord/", "/plafonds/"):
            self.assertRedirects(self.client.get(adresse), f"/connexion/?next={adresse}")
