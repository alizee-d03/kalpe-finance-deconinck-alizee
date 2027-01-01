from datetime import datetime, timezone

from django.contrib.auth.models import User
from django.test import TestCase, override_settings

from transactions.models import Transaction


class AccueilTests(TestCase):
    def setUp(self):
        self.awa = User.objects.create_user("awa")
        self.modou = User.objects.create_user("modou")
        self.client.force_login(self.awa)
        date_heure = datetime(2026, 1, 1, tzinfo=timezone.utc)
        Transaction.objects.create(
            transaction_id="T-DEBIT",
            user_id="U-1",
            proprietaire=self.awa,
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
            user_id="U-1",
            proprietaire=self.awa,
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

    def test_visiteur_renvoye_vers_la_connexion(self):
        self.client.logout()
        self.assertRedirects(self.client.get("/"), "/connexion/?next=/")

    def test_chacun_ne_voit_que_ses_operations(self):
        self.client.force_login(self.modou)
        response = self.client.get("/", {"q": "Loyer"})
        self.assertEqual(response.context["nombre_transactions"], 0)
        self.assertEqual(response.context["total_debits"], 0)
        self.assertEqual(list(response.context["sources"]), [])
        self.assertNotContains(response, "Loyer janvier")

    def test_detail_visible_par_son_proprietaire(self):
        response = self.client.get("/transactions/T-DEBIT/")
        self.assertContains(response, "Loyer janvier")
        self.assertContains(self.client.get("/"), 'href="/transactions/T-DEBIT/"')

    def test_detail_d_un_autre_compte_repond_404(self):
        self.client.force_login(self.modou)
        autre = self.client.get("/transactions/T-DEBIT/")
        inexistante = self.client.get("/transactions/INCONNUE/")
        self.assertEqual((autre.status_code, inexistante.status_code), (404, 404))

    def test_detail_renvoie_un_visiteur_vers_la_connexion(self):
        self.client.logout()
        self.assertRedirects(
            self.client.get("/transactions/T-DEBIT/"),
            "/connexion/?next=/transactions/T-DEBIT/",
        )


# Hachage rapide, pour les tests seulement : le vrai est volontairement lent.
@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"]
)
class CompteTests(TestCase):
    mot_de_passe = "Test-kalpe-2026"

    def test_inscription_cree_le_compte_et_connecte(self):
        response = self.client.post(
            "/inscription/",
            {
                "username": "fatou",
                "password1": self.mot_de_passe,
                "password2": self.mot_de_passe,
            },
        )
        self.assertRedirects(response, "/")
        # Le mot de passe est enregistré haché, jamais en clair.
        self.assertNotIn(self.mot_de_passe, User.objects.get(username="fatou").password)

    def test_connexion_puis_deconnexion(self):
        User.objects.create_user("awa", password=self.mot_de_passe)
        response = self.client.post(
            "/connexion/", {"username": "awa", "password": self.mot_de_passe}
        )
        self.assertRedirects(response, "/")
        self.assertRedirects(self.client.post("/deconnexion/"), "/connexion/")
        self.assertEqual(self.client.get("/").status_code, 302)

    def test_mauvais_mot_de_passe_refuse(self):
        User.objects.create_user("awa", password=self.mot_de_passe)
        response = self.client.post("/connexion/", {"username": "awa", "password": "faux"})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)
