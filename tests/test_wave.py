from datetime import datetime, timezone
from io import StringIO

from django.test import SimpleTestCase

from transactions.lecteurs.commun import ErreurLecture
from transactions.lecteurs.wave import lire_wave

ENTETE = "Transaction ID,Timestamp,Description,Amount,Currency\n"
FEVRIER = "WV1,2026-02-10T08:00:00Z,Achat Boutique,-2500,XOF\n"
MARS = "WV2,2026-03-05T09:30:00Z,VIR SALAIRE mars,126000,XOF\n"
AVRIL = "WV3,2026-04-01T10:00:00Z,Senelec,-9000,XOF\n"


def lire(*lignes):
    return lire_wave(StringIO(ENTETE + "".join(lignes)))


class LectureWaveTests(SimpleTestCase):
    def test_montant_negatif_devient_un_debit_positif(self):
        ligne = lire(FEVRIER)[0][0]
        self.assertEqual((ligne.montant_fcfa, ligne.sens), (2500, "debit"))
        self.assertEqual(ligne.date_heure, datetime(2026, 2, 10, 8, tzinfo=timezone.utc))
        self.assertEqual((ligne.source, ligne.libelle), ("Wave", "Achat Boutique"))

    def test_montant_positif_devient_un_credit(self):
        ligne = lire(MARS)[0][0]
        self.assertEqual((ligne.montant_fcfa, ligne.sens), (126000, "credit"))

    def test_colonnes_absentes(self):
        with self.assertRaisesMessage(ErreurLecture, "Amount"):
            lire_wave(StringIO("Transaction ID,Timestamp\nWV1,x\n"))

    def test_lignes_invalides_signalees_avec_leur_numero(self):
        for mauvaise in (
            "WV9,2026-02-10T08:00:00Z,Achat,abc,XOF\n",
            "WV9,2026-02-10T08:00:00Z,Achat,0,XOF\n",
            "WV9,2026-02-10T08:00:00Z,Achat,-5,EUR\n",
            "WV9,10/02/2026,Achat,-5,XOF\n",
            "WV9,2026-02-10T08:00:00,Achat,-5,XOF\n",
            ",2026-02-10T08:00:00Z,Achat,-5,XOF\n",
            "WV9,2026-02-10T08:00:00Z\n",
        ):
            with self.subTest(mauvaise):
                lignes, rejets = lire(FEVRIER, mauvaise)
                self.assertEqual(len(lignes), 1)
                self.assertEqual([rejet.numero for rejet in rejets], [3])
