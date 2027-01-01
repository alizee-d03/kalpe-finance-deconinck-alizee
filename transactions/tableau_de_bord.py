"""Prépare les chiffres du tableau de bord pour une période choisie."""
from dataclasses import dataclass

from .alertes import nom_mois
from .models import Categorie

MOIS_AFFICHES = 6  # période par défaut


@dataclass
class Barre:
    nom: str
    montant: int
    largeur: int  # en % de la plus grande barre


def choisir_periode(mois_connus, debut, fin):
    """Ignore un mois inconnu et remet la période à l'endroit si elle est inversée."""
    if fin not in mois_connus:
        fin = mois_connus[-1]
    if debut not in mois_connus:
        position = mois_connus.index(fin)
        debut = mois_connus[max(0, position - MOIS_AFFICHES + 1)]
    return min(debut, fin), max(debut, fin)


def resumer(tableau, debut, fin):
    """Totaux de la période, par mois et par catégorie."""
    periode = tableau.loc[:, debut:fin]
    par_mois = periode.sum()
    par_categorie = periode.sum(axis=1).sort_values(ascending=False)
    par_categorie = par_categorie[par_categorie > 0]
    total = int(par_mois.sum())
    return {
        "total": total,
        "moyenne": round(total / len(par_mois)),
        "par_mois": en_barres((nom_mois(mois), montant) for mois, montant in par_mois.items()),
        "par_categorie": en_barres(
            (Categorie(code).label, montant) for code, montant in par_categorie.items()
        ),
        "entetes": [nom_mois(mois) for mois in periode.columns],
        "details": [
            (Categorie(code).label, [int(m) for m in periode.loc[code]], int(somme))
            for code, somme in par_categorie.items()
        ],
    }


def en_barres(valeurs):
    valeurs = [(nom, int(montant)) for nom, montant in valeurs]
    maximum = max((montant for _, montant in valeurs), default=0) or 1
    return [Barre(nom, montant, round(100 * montant / maximum)) for nom, montant in valeurs]
