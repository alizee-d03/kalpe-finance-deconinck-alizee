"""Donne une catégorie et un score de confiance aux transactions, avec le modèle sauvegardé."""
from functools import lru_cache

import joblib
import pandas as pd
from django.conf import settings

FICHIER_MODELE = settings.BASE_DIR / "ml" / "modele_categories.joblib"
COLONNES = ("source", "type_operation", "libelle", "montant_fcfa")


@lru_cache(maxsize=1)
def _modele():
    """Le fichier est lu une seule fois, à la première utilisation."""
    return joblib.load(FICHIER_MODELE)


def categoriser(transactions):
    """Remplit `categorie` et `confiance`, sans enregistrer en base."""
    if not transactions:
        return
    tableau = pd.DataFrame(
        [[getattr(t, colonne) for colonne in COLONNES] for t in transactions],
        columns=COLONNES,
    )
    categories, confiances = _modele().predict_avec_confiance(tableau)
    for transaction, categorie, confiance in zip(transactions, categories, confiances):
        transaction.categorie = str(categorie)
        transaction.confiance = float(confiance)
