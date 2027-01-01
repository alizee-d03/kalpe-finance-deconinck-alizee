"""Format commun à toutes les sources, et fusion de plusieurs relevés."""
import re
from dataclasses import dataclass
from datetime import datetime


class ErreurLecture(ValueError):
    """Le fichier ne respecte pas le format attendu."""


@dataclass(frozen=True)
class LigneReleve:
    transaction_id: str
    date_heure: datetime
    source: str
    libelle: str
    montant_fcfa: int  # toujours positif : la direction est dans `sens`
    sens: str  # "debit" ou "credit"
    type_operation: str = ""  # vide quand la source ne le fournit pas (Wave, banque)


def lire_montant(texte, fin):
    """Convertit « 8 600 FCFA » ou « 8 600,00 » en 8600. `fin` est le suffixe exigé."""
    trouve = re.fullmatch(r"(\d{1,3}(?:\s\d{3})*|\d+)\s*" + re.escape(fin), texte.strip())
    if trouve is None:
        raise ValueError(f"montant illisible : {texte}")
    montant = int(re.sub(r"\s", "", trouve[1]))
    if montant == 0:
        raise ValueError("montant nul")
    return montant


def fusionner(*releves):
    """Réunit plusieurs relevés d'un même utilisateur sans compter deux fois une opération.

    Renvoie (lignes triées par date, nombre de doublons ignorés).
    """
    uniques = {}
    doublons = 0
    for releve in releves:
        for ligne in releve:
            connue = uniques.setdefault(ligne.transaction_id, ligne)
            if connue is ligne:
                continue
            if connue != ligne:
                raise ErreurLecture(
                    f"{ligne.transaction_id} apparaît deux fois avec un contenu différent"
                )
            doublons += 1
    return sorted(uniques.values(), key=lambda l: l.date_heure), doublons
