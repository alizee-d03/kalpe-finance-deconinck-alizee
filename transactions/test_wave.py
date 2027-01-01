from datetime import datetime, timezone
from io import StringIO

from django.test import SimpleTestCase

from .lecteurs.commun import ErreurLecture, fusionner
from .lecteurs.wave import lire_wave

ENTETE = "Transaction ID,Timestamp,Description,Amount,Currency\n"
FEVRIER = "WV1,2026-02-10T08:00:00Z,Achat Boutique,-2500,XOF\n"
MARS = "WV2,2026-03-05T09:30:00Z,VIR SALAIRE mars,126000,XOF\n"
AVRIL = "WV3,2026-04-01T10:00:00Z,Senelec,-9000,XOF\n"


def lire(*lignes):
    return lire_wave(StringIO(ENTETE + "".join(lignes)))


class LectureWaveTests(SimpleTestCase):
    def test_montant_negatif_devient_un_debit_positif(self):
        ligne = lire(FEVRIER)[0]
        self.assertEqual((ligne.montant_fcfa, ligne.sens), (2500, "debit"))
        self.assertEqual(ligne.date_heure, datetime(2026, 2, 10, 8, tzinfo=timezone.utc))
        self.assertEqual((ligne.source, ligne.libelle), ("Wave", "Achat Boutique"))

    def test_montant_positif_devient_un_credit(self):
        ligne = lire(MARS)[0]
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
            with self.subTest(mauvaise), self.assertRaisesMessage(ErreurLecture, "Ligne 3"):
                lire(FEVRIER, mauvaise)


class FusionTests(SimpleTestCase):
    def test_mars_present_dans_deux_fichiers_compte_une_fois(self):
        lignes, doublons = fusionner(lire(MARS, AVRIL), lire(FEVRIER, MARS))
        self.assertEqual([l.transaction_id for l in lignes], ["WV1", "WV2", "WV3"])
        self.assertEqual(doublons, 1)

    def test_deux_achats_semblables_mais_distincts_sont_gardes(self):
        lignes, doublons = fusionner(lire(FEVRIER, FEVRIER.replace("WV1", "WV8")))
        self.assertEqual((len(lignes), doublons), (2, 0))

    def test_meme_identifiant_contenu_different_est_refuse(self):
        with self.assertRaisesMessage(ErreurLecture, "WV2"):
            fusionner(lire(MARS), lire(MARS.replace("126000", "1")))
