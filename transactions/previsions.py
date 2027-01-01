"""Prévoit les dépenses du mois suivant, à partir des opérations d'un utilisateur."""
import json
from dataclasses import dataclass
from functools import lru_cache

import pandas as pd
from django.conf import settings

from ml.prevision import mediane_saisonniere, mois_suivant, tableau_mensuel

from .alertes import nom_mois
from .models import Categorie, Transaction

FICHIER_SAISON = settings.BASE_DIR / "ml" / "saisonnalite.json"
HORS_DEPENSES = {Categorie.EPARGNE, Categorie.RETRAIT, Categorie.REVENU}
CATEGORIES_DEPENSE = [c.value for c in Categorie if c not in HORS_DEPENSES]
MOIS_CONSEILLES = 6  # en dessous, la prévision est signalée comme fragile


@dataclass
class Prevision:
    mois: str  # « 07/2026 »
    nombre_mois: int
    par_categorie: dict  # code de la catégorie -> montant prévu, du plus grand au plus petit

    @property
    def lignes(self):
        return [(Categorie(code).label, montant) for code, montant in self.par_categorie.items()]

    @property
    def total(self):
        return sum(self.par_categorie.values())

    @property
    def fragile(self):
        return self.nombre_mois < MOIS_CONSEILLES


@lru_cache(maxsize=1)
def _saisons():
    return json.loads(FICHIER_SAISON.read_text(encoding="utf-8"))


def depenses_mensuelles(utilisateur):
    """Une ligne par catégorie de dépense, une colonne par mois. None sans aucune dépense."""
    depenses = pd.DataFrame(
        utilisateur.transactions.filter(
            sens=Transaction.Sens.DEBIT, categorie__in=CATEGORIES_DEPENSE
        ).values_list("categorie", "date_heure", "montant_fcfa"),
        columns=["categorie", "date_heure", "montant_fcfa"],
    )
    if depenses.empty:
        return None

    depenses["mois"] = [date.strftime("%Y-%m") for date in depenses.date_heure]
    depenses["user_id"] = utilisateur.pk
    return tableau_mensuel(depenses, CATEGORIES_DEPENSE).droplevel("user_id")


def prevoir_mois_suivant(tableau):
    """Prévoit le mois qui suit le dernier mois du tableau de `depenses_mensuelles`."""
    mois = mois_suivant(tableau.columns[-1])
    montants = mediane_saisonniere(tableau, pd.Series(_saisons()[mois[-2:]]))

    return Prevision(
        mois=nom_mois(mois),
        nombre_mois=len(tableau.columns),
        par_categorie={
            code: round(montant)
            for code, montant in montants.sort_values(ascending=False).items()
            if round(montant) > 0
        },
    )
