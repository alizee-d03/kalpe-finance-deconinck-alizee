from django.test import SimpleTestCase

from transactions.types_operation import deduire_type


class TypeOperationTests(SimpleTestCase):
    def verifier(self, cas):
        for source, sens, libelle, attendu in cas:
            with self.subTest(libelle):
                self.assertEqual(deduire_type(source, sens, libelle), attendu)

    def test_wave(self):
        self.verifier((
            ("Wave", "debit", "Transfert à Mamadou F. loyer", "transfert_envoye"),
            ("Wave", "debit", "Baptême Aminata F.", "transfert_envoye"),
            ("Wave", "debit", "Recharge Woyofal", "paiement_facture"),
            ("Wave", "debit", "Facture eau", "paiement_facture"),
            ("Wave", "debit", "Facture fibre", "achat_credit"),
            ("Wave", "debit", "Pass internet 25 Go", "achat_credit"),
            ("Wave", "debit", "Achat Café Médina", "paiement_marchand"),
            ("Wave", "debit", "Retrait DAB Ngor", "retrait"),
            ("Wave", "credit", "Paiement client Awa D.", "transfert_recu"),
            ("Wave", "credit", "VIR SALAIRE mars", "virement_recu"),
        ))

    def test_banque(self):
        self.verifier((
            ("Banque", "debit", "AGIOS", "frais"),
            ("Banque", "debit", "Commission retrait", "frais"),
            ("Banque", "debit", "Prélèvement loyer", "virement_emis"),
            ("Banque", "debit", "Paiement Billet bus Colobane", "paiement_marchand"),
            ("Banque", "credit", "Virement salaire", "virement_recu"),
        ))

    def test_fautes_de_frappe(self):
        self.verifier((
            ("Wave", "debit", "Retarit agent", "retrait"),
            ("Wave", "debit", "Retraitagent 76*****14", "retrait"),
            ("Wave", "debit", "Transfret a Awa S. tresses", "transfert_envoye"),
        ))

    def test_libelle_vide_a_quand_meme_un_type(self):
        self.verifier((
            ("Wave", "debit", "", "paiement_marchand"),
            ("Wave", "credit", "", "transfert_recu"),
        ))
