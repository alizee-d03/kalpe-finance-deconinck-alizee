from datetime import datetime, timezone
from io import BytesIO, StringIO, TextIOWrapper

from django.test import SimpleTestCase

from .lecteurs.banque import ENCODAGE, lire_banque
from .lecteurs.commun import ErreurLecture, fusionner

COLONNES = "Date opération;Libellé;Débit;Crédit\n"
LOYER = "04/01/2026;Prélèvement loyer;25 500,00;\n"
SALAIRE = "05/02/2026;Virement salaire;;126 000,00\n"
CAFE = "06/02/2026;CB Café;500,00;\n"


def releve(*lignes, compte="U1"):
    return f"RELEVE DE COMPTE;{compte}\nPériode;x\n\n" + COLONNES + "".join(lignes)


def lire(*lignes, **options):
    return lire_banque(StringIO(releve(*lignes, **options)))


def ids(lignes):
    return [ligne.transaction_id for ligne in lignes]


class LectureBanqueTests(SimpleTestCase):
    def test_lit_un_fichier_avec_bom_et_preambule(self):
        octets = BytesIO(releve(LOYER).encode("utf-8-sig"))
        ligne = lire_banque(TextIOWrapper(octets, encoding=ENCODAGE, newline=""))[0]
        self.assertEqual(ligne.libelle, "Prélèvement loyer")
        self.assertEqual((ligne.montant_fcfa, ligne.sens), (25500, "debit"))
        self.assertEqual(ligne.date_heure, datetime(2026, 1, 4, tzinfo=timezone.utc))

    def test_colonne_credit(self):
        ligne = lire(SALAIRE)[0]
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
            with self.subTest(mauvaise), self.assertRaisesMessage(ErreurLecture, "Ligne 6"):
                lire(LOYER, mauvaise)


class IdentifiantBanqueTests(SimpleTestCase):
    def test_importer_deux_fois_ne_compte_pas_double(self):
        lignes, doublons = fusionner(lire(LOYER, SALAIRE), lire(LOYER, SALAIRE))
        self.assertEqual((len(lignes), doublons), (2, 2))

    def test_releves_qui_se_chevauchent(self):
        lignes, doublons = fusionner(lire(LOYER, SALAIRE), lire(SALAIRE, CAFE))
        self.assertEqual((len(lignes), doublons), (3, 1))

    def test_deux_achats_identiques_le_meme_jour_sont_gardes(self):
        lignes, doublons = fusionner(lire(CAFE, CAFE), lire(CAFE, CAFE))
        self.assertEqual((len(lignes), doublons), (2, 2))

    def test_deux_comptes_ont_des_identifiants_differents(self):
        self.assertNotEqual(ids(lire(CAFE)), ids(lire(CAFE, compte="U2")))

    def test_identifiant_tient_dans_la_base(self):
        self.assertLessEqual(len(ids(lire(CAFE))[0]), 32)
