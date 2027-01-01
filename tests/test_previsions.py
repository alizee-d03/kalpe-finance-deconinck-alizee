from datetime import datetime, timezone

import pandas as pd
from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase

from ml.prevision import comparer, mediane_saisonniere, tableau_mensuel, wape

from transactions.models import Transaction
from transactions.previsions import depenses_mensuelles, prevoir_mois_suivant


class MethodeTests(SimpleTestCase):
    def test_un_mois_sans_depense_compte_zero(self):
        transactions = pd.DataFrame(
            [("U1", "ALIM", "2026-01", 100), ("U1", "ALIM", "2026-03", 300)],
            columns=["user_id", "categorie", "mois", "montant_fcfa"],
        )
        tableau = tableau_mensuel(transactions, ["ALIM", "SANTE"])
        self.assertEqual(tableau.loc[("U1", "ALIM")].tolist(), [100, 0, 300])
        self.assertEqual(tableau.loc[("U1", "SANTE")].tolist(), [0, 0, 0])

    def test_depense_exceptionnelle_sans_effet_et_saison_appliquee(self):
        index = pd.MultiIndex.from_tuples([("U1", "ALIM")], names=["user_id", "categorie"])
        passe = pd.DataFrame([[1000, 1000, 90000]], index=index)
        prevu = mediane_saisonniere(passe, pd.Series({"ALIM": 1.2}))
        self.assertEqual(prevu.iloc[0], 1200)

    def test_wape(self):
        self.assertEqual(wape(pd.Series([50, 150]), pd.Series([100, 100])), 0.5)

    def test_la_comparaison_n_utilise_jamais_le_futur(self):
        index = pd.MultiIndex.from_tuples([("U1", "ALIM")], names=["user_id", "categorie"])
        mois = pd.period_range("2025-01", "2026-06", freq="M").astype(str)
        depenses = pd.DataFrame([[1000] * 18], index=index, columns=mois)
        avant = comparer(depenses, ["2026-04"])
        depenses[["2026-05", "2026-06"]] = 999_999
        pd.testing.assert_frame_equal(avant, comparer(depenses, ["2026-04"]))


class PrevisionTests(TestCase):
    def setUp(self):
        self.awa = User.objects.create_user("awa")
        self.modou = User.objects.create_user("modou")
        self.client.force_login(self.awa)

    def depenser(self, mois, montant, categorie="LOGEM", sens="debit", annee=2026):
        Transaction.objects.create(
            transaction_id=f"{annee}{mois}{categorie}",
            proprietaire=self.awa,
            date_heure=datetime(annee, mois, 5, tzinfo=timezone.utc),
            source="Wave",
            montant_fcfa=montant,
            sens=sens,
            categorie=categorie,
        )

    def test_montant_par_categorie_et_total(self):
        for mois in (4, 5, 6):
            self.depenser(mois, 50000)
            self.depenser(mois, 250000, "REVENU", "credit")
            self.depenser(mois, 10000, "EPARGNE")
        prevision = prevoir_mois_suivant(depenses_mensuelles(self.awa))
        self.assertEqual(prevision.mois, "07/2026")
        self.assertEqual(prevision.lignes, [("Logement", 50000)])
        self.assertEqual(prevision.total, 50000)
        response = self.client.get("/prevision/")
        self.assertContains(response, "Logement")
        self.assertContains(response, "Prévision fragile")

    def test_passage_a_l_annee_suivante(self):
        self.depenser(12, 50000)
        self.assertEqual(prevoir_mois_suivant(depenses_mensuelles(self.awa)).mois, "01/2027")

    def test_cloisonnement_et_compte_vide(self):
        self.depenser(6, 50000)
        self.client.force_login(self.modou)
        self.assertContains(self.client.get("/prevision/"), "Importez d’abord un relevé")

    def test_visiteur_renvoye_vers_la_connexion(self):
        self.client.logout()
        self.assertRedirects(self.client.get("/prevision/"), "/connexion/?next=/prevision/")
