"""Entraîne le modèle sur toutes les transactions étiquetées et le sauvegarde.
Usage, depuis la racine du projet : python -m ml.entrainer"""
from pathlib import Path

import joblib
import pandas as pd

from ml.modele import Modele

RACINE = Path(__file__).resolve().parent.parent
DONNEES = RACINE / "donnees" / "propre" / "train_propre.csv"
FICHIER_MODELE = RACINE / "ml" / "modele_categories.joblib"


def main():
    transactions = pd.read_csv(DONNEES, keep_default_na=False)
    transactions = transactions[transactions.categorie != ""]
    modele = Modele().fit(transactions)
    joblib.dump(modele, FICHIER_MODELE, compress=3)
    taille = FICHIER_MODELE.stat().st_size / 1_000_000
    print(f"{len(transactions)} transactions apprises, modèle de {taille:.1f} Mo : {FICHIER_MODELE.name}")


if __name__ == "__main__":
    main()
