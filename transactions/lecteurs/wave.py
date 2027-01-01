"""Lecteur des exports Wave : CSV UTF-8, virgule, dates ISO, montants signés."""
import csv
import re

from .commun import ErreurLecture, LigneReleve, lire_date, lire_lignes

ENCODAGE = "utf-8-sig"  # UTF-8, avec ou sans BOM
COLONNES = ("Transaction ID", "Timestamp", "Description", "Amount", "Currency")


def lire_wave(flux):
    """Lit un export Wave ouvert en mode texte et renvoie (lignes, rejets)."""
    lecteur = csv.DictReader(flux)
    manquantes = [c for c in COLONNES if c not in (lecteur.fieldnames or [])]
    if manquantes:
        raise ErreurLecture("Colonnes Wave absentes : " + ", ".join(manquantes))

    return lire_lignes(lecteur, _convertir)


def _convertir(ligne):
    identifiant = ligne["Transaction ID"].strip()
    if not identifiant:
        raise ValueError("identifiant vide")
    if ligne["Currency"].strip() != "XOF":
        raise ValueError(f"devise inattendue : {ligne['Currency']}")

    date_heure = lire_date(ligne["Timestamp"], "%Y-%m-%dT%H:%M:%SZ")

    montant = _lire_montant_signe(ligne["Amount"])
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


def _lire_montant_signe(texte):
    if not re.fullmatch(r"-?\d+", texte.strip()):
        raise ValueError(f"montant illisible : {texte}")
    return int(texte)
