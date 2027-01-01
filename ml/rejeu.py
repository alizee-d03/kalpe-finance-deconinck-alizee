"""Rejoue les corrections dans l'ordre et écrit predictions/corrections_rejeu.csv.
Usage, depuis la racine du projet : python -m ml.rejeu"""
from collections import defaultdict
from pathlib import Path

import pandas as pd

from transactions.commerces import categorie_apprise

RACINE = Path(__file__).resolve().parent.parent
CORRECTIONS = RACINE / "kalpe_datasets" / "corrections_utilisateurs.csv"
SORTIE = RACINE / "predictions" / "corrections_rejeu.csv"


def rejouer(corrections):
    """Propose une catégorie avant chaque correction, avec les seules corrections passées
    du même utilisateur. Renvoie la table complétée, dans l'ordre des dates."""
    corrections = corrections.sort_values("date_correction", kind="stable").copy()
    passees = defaultdict(list)
    propositions = []
    for ligne in corrections.itertuples():
        categorie, _ = categorie_apprise(ligne.libelle, passees[ligne.user_id])
        propositions.append(categorie or ligne.categorie_initiale)
        # La réponse n'est ajoutée qu'après la proposition : on n'utilise jamais le futur.
        passees[ligne.user_id].append((ligne.libelle, ligne.categorie_corrigee))
    corrections["categorie_proposee"] = propositions
    return corrections


def taux_apprentissage(rejeu):
    """La première correction de chaque couple n'est pas devinable : elle ne compte pas."""
    devinables = rejeu[
        rejeu.duplicated(["user_id", "categorie_initiale", "categorie_corrigee"])
    ]
    return (devinables.categorie_proposee == devinables.categorie_corrigee).mean(), len(devinables)


def main():
    rejeu = rejouer(pd.read_csv(CORRECTIONS, keep_default_na=False))
    taux, nombre = taux_apprentissage(rejeu)
    SORTIE.parent.mkdir(exist_ok=True)
    rejeu[["transaction_id", "categorie_proposee"]].to_csv(SORTIE, index=False)
    print(f"Taux d'apprentissage : {taux:.4f} sur {nombre} corrections devinables")
    print(f"{len(rejeu)} lignes écrites dans {SORTIE.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
