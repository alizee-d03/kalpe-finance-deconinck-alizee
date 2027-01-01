"""Compare les dépenses et la prévision d'un utilisateur à ses plafonds."""
from dataclasses import dataclass

from .models import Categorie

PART_PROCHE = 0.8  # on prévient dès 80 % du plafond


@dataclass
class Alerte:
    niveau: str  # "depasse", "proche" ou "prevu", du plus grave au moins grave
    categorie: str
    mois: str
    montant: int
    plafond: int

    @property
    def pourcentage(self):
        return int(100 * self.montant / self.plafond)


def calculer_alertes(utilisateur, tableau, prevision):
    """Une alerte au plus par catégorie, pour le dernier mois connu ou le mois à venir."""
    alertes = []
    dernier = tableau.columns[-1]
    for code, plafond in utilisateur.plafonds.values_list("categorie", "montant_fcfa"):
        depense = int(tableau.loc[code, dernier])
        prevu = prevision.par_categorie.get(code, 0)
        if depense > plafond:
            niveau, mois, montant = "depasse", nom_mois(dernier), depense
        elif depense >= PART_PROCHE * plafond:
            niveau, mois, montant = "proche", nom_mois(dernier), depense
        elif prevu > plafond:
            niveau, mois, montant = "prevu", prevision.mois, prevu
        else:
            continue
        alertes.append(Alerte(niveau, Categorie(code).label, mois, montant, plafond))
    ordre = ("depasse", "proche", "prevu")
    return sorted(alertes, key=lambda a: (ordre.index(a.niveau), -a.pourcentage))


def nom_mois(mois):
    """« 2026-06 » devient « 06/2026 »."""
    return f"{mois[-2:]}/{mois[:4]}"
