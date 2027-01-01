from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

ENTETE = "Transaction ID,Timestamp,Description,Amount,Currency\n"
FEVRIER = "WV1,2026-02-10T08:00:00Z,Achat Boutique,-2500,XOF\n"
MARS = "WV2,2026-03-05T09:30:00Z,Senelec,-9000,XOF\n"
AVRIL = "WV3,2026-04-01T10:00:00Z,Café,-500,XOF\n"
ORANGE = (
    "Référence;Date;Opération;Libellé;Sens;Montant\n"
    "OM1;04/01/2026 20:50;paiement_marchand;Café Médina;Débit;8 600 FCFA\n"
)
BANQUE = (
    "RELEVE DE COMPTE;U1\nPériode;x\n\nDate opération;Libellé;Débit;Crédit\n"
    "04/01/2026;Loyer;25 500,00;\n"
)


class ImportTests(TestCase):
    def setUp(self):
        self.awa = User.objects.create_user("awa")
        self.modou = User.objects.create_user("modou")
        self.client.force_login(self.awa)

    def envoyer(self, contenu, encodage="utf-8"):
        fichier = SimpleUploadedFile("releve.csv", contenu.encode(encodage))
        return self.client.post("/importer/", {"fichier": fichier})

    def test_visiteur_renvoye_vers_la_connexion(self):
        self.client.logout()
        self.assertRedirects(self.envoyer(ENTETE + MARS), "/connexion/?next=/importer/")
        self.assertEqual(self.awa.transactions.count(), 0)

    def test_les_trois_formats_sont_reconnus(self):
        for contenu, encodage, source in (
            (ENTETE + MARS, "utf-8", "Wave"),
            (ORANGE, "cp1252", "Orange Money"),
            (BANQUE, "utf-8-sig", "Banque"),
        ):
            with self.subTest(source):
                bilan = self.envoyer(contenu, encodage).context["bilan"]
                self.assertEqual((bilan.source, bilan.ajoutees), (source, 1))
        self.assertTrue(self.awa.transactions.filter(libelle="Café Médina").exists())

    def test_mars_present_dans_deux_fichiers_compte_une_fois(self):
        self.envoyer(ENTETE + FEVRIER + MARS)
        bilan = self.envoyer(ENTETE + MARS + AVRIL).context["bilan"]
        self.assertEqual((bilan.ajoutees, bilan.doublons), (1, 1))
        self.assertEqual(self.awa.transactions.count(), 3)

    def test_doublon_dans_un_meme_fichier(self):
        bilan = self.envoyer(ENTETE + MARS + MARS).context["bilan"]
        self.assertEqual((bilan.ajoutees, bilan.doublons), (1, 1))

    def test_ligne_invalide_listee_et_les_autres_importees(self):
        response = self.envoyer(ENTETE + FEVRIER + "WV9,hier,Achat,-5,XOF\n" + MARS)
        bilan = response.context["bilan"]
        self.assertEqual((bilan.ajoutees, len(bilan.rejets)), (2, 1))
        self.assertEqual(bilan.rejets[0].numero, 3)
        self.assertContains(response, "date illisible : hier")

    def test_identifiant_inutilisable_dans_une_adresse_est_rejete(self):
        bilan = self.envoyer(ENTETE + MARS.replace("WV2", "A/B")).context["bilan"]
        self.assertEqual((bilan.ajoutees, len(bilan.rejets)), (0, 1))

    def test_transaction_importee_ouvre_sa_page_de_detail(self):
        self.envoyer(ENTETE + MARS)
        adresse = f"/transactions/{self.awa.transactions.get().pk}/"
        self.assertContains(self.client.get("/"), adresse)
        self.assertContains(self.client.get(adresse), "Senelec")

    def test_type_deduit_pour_wave_et_lu_pour_orange_money(self):
        self.envoyer(ENTETE + MARS)
        self.envoyer(ORANGE, "cp1252")
        types = set(self.awa.transactions.values_list("source", "type_operation"))
        self.assertEqual(
            types,
            {("Wave", "paiement_facture"), ("Orange Money", "paiement_marchand")},
        )

    def test_meme_identifiant_contenu_different_est_rejete(self):
        self.envoyer(ENTETE + MARS)
        bilan = self.envoyer(ENTETE + MARS.replace("-9000", "-1")).context["bilan"]
        self.assertEqual((bilan.ajoutees, bilan.doublons, len(bilan.rejets)), (0, 0, 1))
        self.assertEqual(self.awa.transactions.get().montant_fcfa, 9000)

    def test_deux_comptes_peuvent_importer_le_meme_fichier(self):
        self.envoyer(ENTETE + MARS)
        self.client.force_login(self.modou)
        self.assertEqual(self.envoyer(ENTETE + MARS).context["bilan"].ajoutees, 1)
        self.assertEqual(self.awa.transactions.count(), 1)
        self.assertEqual(self.modou.transactions.count(), 1)

    def test_format_inconnu_affiche_une_erreur(self):
        response = self.envoyer("nom,prenom\nA,B\n")
        self.assertContains(response, "Format non reconnu")
        self.assertIsNone(response.context["bilan"])
