from datetime import datetime, timezone
from io import BytesIO, StringIO, TextIOWrapper

from django.test import SimpleTestCase

from transactions.lecteurs.commun import ErreurLecture
from transactions.lecteurs.orange_money import ENCODAGE, lire_orange_money

ENTETE = "Référence;Date;Opération;Libellé;Sens;Montant\n"
ACHAT = "OM1;04/01/2026 20:50;paiement_marchand;Café Médina;Débit;8 600 FCFA\n"
RECU = "OM2;05/01/2026 09:00;transfert_recu;Reçu de Awa;Crédit;1 250 000 FCFA\n"


def lire(*lignes):
    return lire_orange_money(StringIO(ENTETE + "".join(lignes)))


class LectureOrangeMoneyTests(SimpleTestCase):
    def test_lit_un_fichier_cp1252_avec_ses_accents(self):
        octets = BytesIO((ENTETE + ACHAT).encode("cp1252"))
        ligne = lire_orange_money(TextIOWrapper(octets, encoding=ENCODAGE, newline=""))[0][0]
        self.assertEqual(ligne.libelle, "Café Médina")
        self.assertEqual((ligne.montant_fcfa, ligne.sens), (8600, "debit"))
        self.assertEqual((ligne.source, ligne.type_operation), ("Orange Money", "paiement_marchand"))

    def test_le_jour_est_lu_avant_le_mois(self):
        self.assertEqual(
            lire(ACHAT)[0][0].date_heure,
            datetime(2026, 1, 4, 20, 50, tzinfo=timezone.utc),
        )

    def test_formes_de_montant(self):
        for texte, attendu in (
            ("500 FCFA", 500),
            ("8 600 FCFA", 8600),
            ("8\u00a0600 FCFA", 8600),
            ("1 250 000 FCFA", 1250000),
        ):
            with self.subTest(texte):
                self.assertEqual(lire(ACHAT.replace("8 600 FCFA", texte))[0][0].montant_fcfa, attendu)

    def test_credit(self):
        self.assertEqual(lire(RECU)[0][0].sens, "credit")

    def test_colonnes_absentes(self):
        with self.assertRaisesMessage(ErreurLecture, "Montant"):
            lire_orange_money(StringIO("Référence;Date\nOM1;x\n"))

    def test_lignes_invalides_signalees_avec_leur_numero(self):
        for avant, apres in (
            ("8 600 FCFA", "8 600 EUR"),
            ("8 600 FCFA", "-8 600 FCFA"),
            ("8 600 FCFA", "8 60 FCFA"),
            ("8 600 FCFA", "0 FCFA"),
            ("04/01/2026 20:50", "2026-01-04 20:50"),
            ("Débit", "Autre"),
            ("paiement_marchand", "inconnu"),
            ("OM1", ""),
            (";Débit;8 600 FCFA", ""),
        ):
            with self.subTest(apres):
                lignes, rejets = lire(RECU, ACHAT.replace(avant, apres))
                self.assertEqual(len(lignes), 1)
                self.assertEqual([rejet.numero for rejet in rejets], [3])
