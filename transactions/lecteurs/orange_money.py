"""Lecteur des exports Orange Money : CSV cp1252, point-virgule, dates JJ/MM/AAAA,
montants « 8 600 FCFA » et sens écrit en toutes lettres."""
import csv

from .commun import ErreurLecture, LigneReleve, lire_date, lire_lignes, lire_montant

ENCODAGE = "cp1252"  # à utiliser pour ouvrir le fichier
COLONNES = ("Référence", "Date", "Opération", "Libellé", "Sens", "Montant")
SENS = {"Débit": "debit", "Crédit": "credit"}
TYPES = {
    "paiement_marchand", "transfert_envoye", "transfert_recu",
    "paiement_facture", "achat_credit", "retrait", "frais",
}


def lire_orange_money(flux):
    """Lit un export Orange Money ouvert en mode texte et renvoie (lignes, rejets)."""
    lecteur = csv.DictReader(flux, delimiter=";")
    manquantes = [c for c in COLONNES if c not in (lecteur.fieldnames or [])]
    if manquantes:
        raise ErreurLecture("Colonnes Orange Money absentes : " + ", ".join(manquantes))

    return lire_lignes(lecteur, _convertir)


def _convertir(ligne):
    reference = ligne["Référence"].strip()
    if not reference:
        raise ValueError("référence vide")

    sens = SENS.get(ligne["Sens"].strip())
    if sens is None:
        raise ValueError(f"sens inconnu : {ligne['Sens']}")

    type_operation = ligne["Opération"].strip()
    if type_operation not in TYPES:
        raise ValueError(f"opération inconnue : {type_operation}")

    return LigneReleve(
        transaction_id=reference,
        date_heure=lire_date(ligne["Date"], "%d/%m/%Y %H:%M"),
        source="Orange Money",
        libelle=ligne["Libellé"].strip(),
        montant_fcfa=lire_montant(ligne["Montant"], "FCFA"),
        sens=sens,
        type_operation=type_operation,
    )
