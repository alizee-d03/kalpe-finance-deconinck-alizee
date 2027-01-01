from datetime import datetime, timezone
from io import BytesIO, StringIO, TextIOWrapper

from django.test import SimpleTestCase

from transactions.lecteurs.banque import ENCODAGE, lire_banque
from transactions.lecteurs.commun import ErreurLecture

COLONNES = "Date opération;Libellé;Débit;Crédit\n"
LOYER = "04/01/2026;Prélèvement loyer;25 500,00;\n"
SALAIRE = "05/02/2026;Virement salaire;;126 000,00\n"
CAFE = "06/02/2026;CB Café;500,00;\n"


def releve(*lignes, compte="U1"):
    return f"RELEVE DE COMPTE;{compte}\nPériode;x\n\n" + COLONNES + "".join(lignes)


def lire(*lignes, **options):
    return lire_banque(StringIO(releve(*lignes, **options)))


def ids(resultat):
    lignes, _ = resultat
    return [ligne.transaction_id for ligne in lignes]


class LectureBanqueTests(SimpleTestCase):
    def test_lit_un_fichier_avec_bom_et_preambule(self):
        octets = BytesIO(releve(LOYER).encode("utf-8-sig"))
        ligne = lire_banque(TextIOWrapper(octets, encoding=ENCODAGE, newline=""))[0][0]
        self.assertEqual(ligne.libelle, "Prélèvement loyer")
        self.assertEqual((ligne.montant_fcfa, ligne.sens), (25500, "debit"))
        self.assertEqual(ligne.date_heure, datetime(2026, 1, 4, tzinfo=timezone.utc))

    def test_colonne_credit(self):
        ligne = lire(SALAIRE)[0][0]
        self.assertEqual((ligne.montant_fcfa, ligne.sens), (126000, "credit"))

    def test_mauvais_fichier(self):
        with self.assertRaisesMessage(ErreurLecture, "RELEVE DE COMPTE"):
            lire_banque(StringIO("Transaction ID,Timestamp\n"))

    def test_lignes_invalides_signalees_avec_leur_numero(self):
        for mauvaise in (
            "04/01/2026;Achat;;\n",
            "04/01/2026;Achat;5,00;5,00\n",
            "04/01/2026;Achat;5,50;\n",
            "04/01/2026;Achat;-5,00;\n",
            "04/01/2026;Achat;0,00;\n",
            "2026-01-04;Achat;5,00;\n",
            "04/01/2026;Achat\n",
        ):
            # 3 lignes de préambule + colonnes + LOYER = la mauvaise est en ligne 6
            with self.subTest(mauvaise):
                lignes, rejets = lire(LOYER, mauvaise)
                self.assertEqual(len(lignes), 1)
                self.assertEqual([rejet.numero for rejet in rejets], [6])


class IdentifiantBanqueTests(SimpleTestCase):
    def test_meme_releve_memes_identifiants(self):
        self.assertEqual(ids(lire(LOYER, SALAIRE)), ids(lire(LOYER, SALAIRE)))

    def test_releves_qui_se_chevauchent(self):
        self.assertEqual(ids(lire(LOYER, SALAIRE))[1], ids(lire(SALAIRE, CAFE))[0])

    def test_deux_achats_identiques_le_meme_jour_sont_distincts(self):
        premier, second = ids(lire(CAFE, CAFE))
        self.assertNotEqual(premier, second)

    def test_deux_comptes_ont_des_identifiants_differents(self):
        self.assertNotEqual(ids(lire(CAFE)), ids(lire(CAFE, compte="U2")))
