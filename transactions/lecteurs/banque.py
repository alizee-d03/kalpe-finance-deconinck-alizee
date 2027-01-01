"""Lecteur des relevés bancaires : CSV UTF-8 avec BOM, point-virgule, 3 lignes avant les
colonnes, débit et crédit séparés, montants « 8 600,00 », ni heure ni identifiant."""
import csv
import hashlib
from collections import Counter
from datetime import datetime, timezone

from .commun import ErreurLecture, LigneReleve, lire_montant

ENCODAGE = "utf-8-sig"  # à utiliser pour ouvrir le fichier : retire le BOM
LIGNES_AVANT_COLONNES = 3
COLONNES = ("Date opération", "Libellé", "Débit", "Crédit")


def lire_banque(flux):
    """Lit un relevé bancaire ouvert en mode texte et renvoie une liste de LigneReleve."""
    preambule = [flux.readline().strip() for _ in range(LIGNES_AVANT_COLONNES)]
    titre, _, compte = preambule[0].partition(";")
    if titre != "RELEVE DE COMPTE" or not compte:
        raise ErreurLecture("La première ligne doit être « RELEVE DE COMPTE;<compte> »")

    lecteur = csv.DictReader(flux, delimiter=";")
    manquantes = [c for c in COLONNES if c not in (lecteur.fieldnames or [])]
    if manquantes:
        raise ErreurLecture("Colonnes banque absentes : " + ", ".join(manquantes))

    lignes = []
    deja_vues = Counter()
    for ligne in lecteur:
        try:
            lignes.append(_convertir(ligne, compte, deja_vues))
        except (ValueError, AttributeError, TypeError) as erreur:
            numero = lecteur.line_num + LIGNES_AVANT_COLONNES
            raise ErreurLecture(f"Ligne {numero} : {erreur}") from erreur
    return lignes


def _convertir(ligne, compte, deja_vues):
    debit, credit = ligne["Débit"].strip(), ligne["Crédit"].strip()
    if bool(debit) == bool(credit):
        raise ValueError("il faut un débit ou un crédit, et un seul")

    sens = "debit" if debit else "credit"
    montant = lire_montant(debit or credit, ",00")
    libelle = ligne["Libellé"].strip()
    # La banque ne donne pas l'heure : minuit est une valeur par défaut, pas une information.
    date_heure = datetime.strptime(ligne["Date opération"].strip(), "%d/%m/%Y")

    contenu = (compte, date_heure.date().isoformat(), libelle, sens, str(montant))
    deja_vues[contenu] += 1

    return LigneReleve(
        transaction_id=_identifiant(contenu, rang=deja_vues[contenu]),
        date_heure=date_heure.replace(tzinfo=timezone.utc),
        source="Banque",
        libelle=libelle,
        montant_fcfa=montant,
        sens=sens,
    )


def _identifiant(contenu, rang):
    """Même opération, même identifiant, à chaque import.

    `rang` distingue les opérations identiques d'un même jour : 1re, 2e, etc.
    """
    texte = ";".join((*contenu, str(rang)))
    return "BQ" + hashlib.sha256(texte.encode("utf-8")).hexdigest()[:20]
