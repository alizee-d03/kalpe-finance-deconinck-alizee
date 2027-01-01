"""Compare deux prévisions sur trois mois passés, puis prévoit juillet 2026.
Usage, depuis la racine du projet : python -m ml.prevision"""
import json
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parent.parent
TRANSACTIONS = RACINE / "donnees" / "propre" / "train_propre.csv"
CATEGORIES = RACINE / "kalpe_datasets" / "categories.csv"
MODELE = RACINE / "ml" / "modele_categories.joblib"
FICHIER_SAISON = RACINE / "ml" / "saisonnalite.json"
SORTIE = RACINE / "predictions" / "budget_juillet_2026.csv"

MOIS_TESTES = ("2026-04", "2026-05", "2026-06")
MOIS_CIBLE = "2026-07"


def mois_suivant(mois, ecart=1):
    """« 2026-12 » devient « 2027-01 »."""
    return str(pd.Period(mois, freq="M") + ecart)


def tableau_mensuel(transactions, categories):
    """Une ligne par utilisateur et catégorie, une colonne par mois, 0 si rien n'est dépensé."""
    mois = pd.period_range(transactions.mois.min(), transactions.mois.max(), freq="M").astype(str)
    lignes = pd.MultiIndex.from_product(
        [sorted(transactions.user_id.unique()), categories], names=["user_id", "categorie"]
    )
    sommes = transactions.groupby(["user_id", "categorie", "mois"]).montant_fcfa.sum()
    return sommes.unstack(fill_value=0).reindex(index=lignes, columns=mois, fill_value=0)


def coefficients_saison(passe, mois):
    """Par catégorie : dépenses du même mois l'an dernier / mois médian des 12 derniers mois."""
    totaux = passe.groupby(level="categorie").sum()
    return totaux[mois_suivant(mois, -12)] / totaux.iloc[:, -12:].median(axis=1)


def moyenne_12_mois(passe):
    return passe.iloc[:, -12:].mean(axis=1)


def mediane_saisonniere(passe, coefficients):
    """Mois médian de l'utilisateur, ajusté à la saison. Une dépense exceptionnelle compte peu."""
    return passe.median(axis=1).mul(coefficients, level="categorie")


def wape(prevu, reel):
    return (prevu - reel).abs().sum() / reel.sum()


def comparer(depenses, mois_testes=MOIS_TESTES):
    """Erreur de chaque méthode. Pour chaque mois testé, seuls les mois d'avant sont utilisés."""
    erreurs = {}
    for mois in mois_testes:
        passe = depenses.loc[:, depenses.columns < mois]
        erreurs[mois] = {
            "moyenne 12 mois": wape(moyenne_12_mois(passe), depenses[mois]),
            "médiane saisonnière": wape(
                mediane_saisonniere(passe, coefficients_saison(passe, mois)), depenses[mois]
            ),
        }
    return pd.DataFrame(erreurs)


def charger_depenses():
    import joblib

    transactions = pd.read_csv(TRANSACTIONS, keep_default_na=False)
    # 2 % des transactions n'ont pas de catégorie : le modèle la complète.
    vides = transactions.categorie == ""
    transactions.loc[vides, "categorie"] = joblib.load(MODELE).predict(transactions[vides])
    transactions["mois"] = transactions.date_heure.str[:7]
    categories = pd.read_csv(CATEGORIES).query("type == 'depense'").code.tolist()
    depenses = transactions[
        transactions.categorie.isin(categories) & (transactions.sens == "debit")
    ]
    return tableau_mensuel(depenses, categories)


def main():
    depenses = charger_depenses()
    erreurs = comparer(depenses)
    erreurs["moyenne"] = erreurs.mean(axis=1)
    print("WAPE (plus petit = meilleur)")
    print(erreurs.round(4).to_string())

    prevision = mediane_saisonniere(depenses, coefficients_saison(depenses, MOIS_CIBLE))
    SORTIE.parent.mkdir(exist_ok=True)
    prevision.round().astype(int).rename("montant_prevu").reset_index().to_csv(SORTIE, index=False)
    print(f"{len(prevision)} lignes écrites dans {SORTIE.relative_to(RACINE)}")

    # Le site relit ces coefficients, un jeu par mois de l'année (« 01 » à « 12 »).
    saison = {
        mois[-2:]: coefficients_saison(depenses, mois).round(3).to_dict()
        for mois in (mois_suivant(depenses.columns[-1], i) for i in range(1, 13))
    }
    FICHIER_SAISON.write_text(json.dumps(saison, indent=1, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
