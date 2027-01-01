"""Prévoit les dépenses du mois suivant, à partir des opérations d'un utilisateur."""
import json
from dataclasses import dataclass
from functools import lru_cache

import pandas as pd
from django.conf import settings

from ml.prevision import mediane_saisonniere, mois_suivant, tableau_mensuel

from .models import Categorie, Transaction

FICHIER_SAISON = settings.BASE_DIR / "ml" / "saisonnalite.json"
HORS_DEPENSES = {Categorie.EPARGNE, Categorie.RETRAIT, Categorie.REVENU}
CATEGORIES_DEPENSE = [c.value for c in Categorie if c not in HORS_DEPENSES]
MOIS_CONSEILLES = 6  # en dessous, la prévision est signalée comme fragile


@dataclass
class Prevision:
    mois: str  # « 07/2026 »
    nombre_mois: int
    lignes: list  # (nom de la catégorie, montant prévu), du plus grand au plus petit
    total: int

    @property
    def fragile(self):
        return self.nombre_mois < MOIS_CONSEILLES


@lru_cache(maxsize=1)
def _saisons():
    return json.loads(FICHIER_SAISON.read_text(encoding="utf-8"))


def prevoir_mois_suivant(utilisateur):
    """Renvoie une Prevision, ou None si l'utilisateur n'a aucune dépense."""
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
    tableau = tableau_mensuel(depenses, CATEGORIES_DEPENSE)
    mois = mois_suivant(tableau.columns[-1])
    montants = mediane_saisonniere(tableau, pd.Series(_saisons()[mois[-2:]]))

    lignes = [
        (Categorie(categorie).label, round(montant))
        for (_, categorie), montant in montants.sort_values(ascending=False).items()
        if round(montant) > 0
    ]
    return Prevision(
        mois=f"{mois[-2:]}/{mois[:4]}",
        nombre_mois=len(tableau.columns),
        lignes=lignes,
        total=sum(montant for _, montant in lignes),
    )
