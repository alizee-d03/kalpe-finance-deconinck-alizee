"""Lecteur des exports Orange Money : CSV cp1252, point-virgule, dates JJ/MM/AAAA,
montants « 8 600 FCFA » et sens écrit en toutes lettres."""
import csv
from datetime import datetime, timezone

from .commun import ErreurLecture, LigneReleve, lire_montant

ENCODAGE = "cp1252"  # à utiliser pour ouvrir le fichier
COLONNES = ("Référence", "Date", "Opération", "Libellé", "Sens", "Montant")
SENS = {"Débit": "debit", "Crédit": "credit"}
TYPES = {
    "paiement_marchand", "transfert_envoye", "transfert_recu",
    "paiement_facture", "achat_credit", "retrait", "frais",
}


def lire_orange_money(flux):
    """Lit un export Orange Money ouvert en mode texte et renvoie une liste de LigneReleve."""
    lecteur = csv.DictReader(flux, delimiter=";")
    manquantes = [c for c in COLONNES if c not in (lecteur.fieldnames or [])]
    if manquantes:
        raise ErreurLecture("Colonnes Orange Money absentes : " + ", ".join(manquantes))

    lignes = []
    for ligne in lecteur:
        try:
            lignes.append(_convertir(ligne))
        except (ValueError, AttributeError, TypeError) as erreur:
            raise ErreurLecture(f"Ligne {lecteur.line_num} : {erreur}") from erreur
    return lignes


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

    # Le fichier n'indique pas de fuseau : c'est l'heure de Dakar, identique à UTC.
    date_heure = datetime.strptime(ligne["Date"].strip(), "%d/%m/%Y %H:%M")

    return LigneReleve(
        transaction_id=reference,
        date_heure=date_heure.replace(tzinfo=timezone.utc),
        source="Orange Money",
        libelle=ligne["Libellé"].strip(),
        montant_fcfa=lire_montant(ligne["Montant"], "FCFA"),
        sens=sens,
        type_operation=type_operation,
    )
