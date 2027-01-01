"""Format commun à toutes les sources."""
import csv
import re
from dataclasses import dataclass, replace
from datetime import datetime, timezone


MONTANT_MAXIMAL = 10**12
IDENTIFIANT_MAXIMAL = 22  # longueur des identifiants fabriqués pour la banque


class ErreurLecture(ValueError):
    """Le fichier entier est illisible (une seule ligne invalide donne un Rejet)."""


@dataclass(frozen=True)
class LigneReleve:
    transaction_id: str
    date_heure: datetime
    source: str
    libelle: str
    montant_fcfa: int  # toujours positif : la direction est dans `sens`
    sens: str  # "debit" ou "credit"
    type_operation: str = ""  # vide quand la source ne le fournit pas (Wave, banque)
    numero: int = 0  # numéro de la ligne dans le fichier

    def __post_init__(self):
        # L'identifiant sert dans l'adresse de la page de détail : pas de « / ».
        if not self.transaction_id.isalnum():
            raise ValueError(f"identifiant invalide : {self.transaction_id}")
        if len(self.transaction_id) > IDENTIFIANT_MAXIMAL:
            raise ValueError("identifiant trop long")
        if self.montant_fcfa > MONTANT_MAXIMAL:
            raise ValueError("montant trop grand")


@dataclass(frozen=True)
class Rejet:
    numero: int
    motif: str


def lire_lignes(lecteur, convertir, lignes_avant=0):
    """Convertit chaque ligne du CSV. Une ligne invalide est rejetée, les autres sont gardées.

    Renvoie (lignes, rejets).
    """
    lignes, rejets = [], []
    try:
        for brute in lecteur:
            numero = lecteur.line_num + lignes_avant
            try:
                if None in brute or None in brute.values():
                    raise ValueError("nombre de colonnes incorrect")
                lignes.append(replace(convertir(brute), numero=numero))
            except ValueError as erreur:
                rejets.append(Rejet(numero, str(erreur)))
    except csv.Error as erreur:
        raise ErreurLecture(f"CSV illisible : {erreur}") from erreur
    return lignes, rejets


def lire_date(texte, format_attendu):
    """Lit une date. Les relevés sont à l'heure de Dakar, identique à UTC."""
    try:
        date = datetime.strptime(texte.strip(), format_attendu)
    except ValueError:
        raise ValueError(f"date illisible : {texte}") from None
    return date.replace(tzinfo=timezone.utc)


def lire_montant(texte, fin):
    """Convertit « 8 600 FCFA » ou « 8 600,00 » en 8600. `fin` est le suffixe exigé."""
    trouve = re.fullmatch(r"(\d{1,3}(?:\s\d{3})*|\d+)\s*" + re.escape(fin), texte.strip())
    if trouve is None:
        raise ValueError(f"montant illisible : {texte}")
    montant = int(re.sub(r"\s", "", trouve[1]))
    if montant == 0:
        raise ValueError("montant nul")
    return montant
