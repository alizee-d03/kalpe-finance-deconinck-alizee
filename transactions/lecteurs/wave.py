"""Lecteur des exports Wave : CSV UTF-8, virgule, dates ISO, montants signés."""
import csv
from datetime import datetime

from .commun import ErreurLecture, LigneReleve

COLONNES = ("Transaction ID", "Timestamp", "Description", "Amount", "Currency")


def lire_wave(flux):
    """Lit un export Wave ouvert en mode texte et renvoie une liste de LigneReleve."""
    lecteur = csv.DictReader(flux)
    manquantes = [c for c in COLONNES if c not in (lecteur.fieldnames or [])]
    if manquantes:
        raise ErreurLecture("Colonnes Wave absentes : " + ", ".join(manquantes))

    lignes = []
    for ligne in lecteur:
        try:
            lignes.append(_convertir(ligne))
        except (ValueError, AttributeError, TypeError) as erreur:
            raise ErreurLecture(f"Ligne {lecteur.line_num} : {erreur}") from erreur
    return lignes


def _convertir(ligne):
    identifiant = ligne["Transaction ID"].strip()
    if not identifiant:
        raise ValueError("identifiant vide")
    if ligne["Currency"].strip() != "XOF":
        raise ValueError(f"devise inattendue : {ligne['Currency']}")

    date_heure = datetime.fromisoformat(ligne["Timestamp"].strip())
    if date_heure.tzinfo is None:
        raise ValueError("date sans fuseau horaire")

    montant = int(ligne["Amount"])
    if montant == 0:
        raise ValueError("montant nul")

    return LigneReleve(
        transaction_id=identifiant,
        date_heure=date_heure,
        source="Wave",
        libelle=ligne["Description"].strip(),
        montant_fcfa=abs(montant),
        sens="debit" if montant < 0 else "credit",
    )
