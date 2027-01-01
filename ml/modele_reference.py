"""Évalue le modèle par GroupKFold, puis écrit les catégories du fichier de test.
Usage, depuis la racine du projet : python -m ml.modele_reference <dossier_donnees> <dossier_sortie>"""
import sys, time
import numpy as np, pandas as pd
from sklearn.model_selection import GroupKFold
from sklearn.metrics import classification_report, f1_score, accuracy_score

from ml.modele import Modele

if __name__ == '__main__':
    src, out = sys.argv[1:3]; t0 = time.time()
    t = pd.read_csv(f'{out}/train_propre.csv', keep_default_na=False)
    t = t[t.categorie != ''].reset_index(drop=True)

    # Validation croisée : chaque utilisateur est entièrement dans un seul pli.
    splitter = GroupKFold(n_splits=5)
    predictions = np.empty(len(t), dtype=object)
    predictions_triviales = np.empty(len(t), dtype=object)

    for numero_pli, (indices_train, indices_validation) in enumerate(
        splitter.split(t, groups=t.user_id),
        start=1,
    ):
        train = t.iloc[indices_train]
        validation = t.iloc[indices_validation]

        assert not set(train.user_id) & set(validation.user_id)

        categorie_par_type = train.groupby("type_operation").categorie.agg(
            lambda categories: categories.mode().iloc[0]
        )
        categorie_par_defaut = train.categorie.mode().iloc[0]

        predictions_triviales[indices_validation] = (
            validation.type_operation
            .map(categorie_par_type)
            .fillna(categorie_par_defaut)
            .to_numpy()
        )
        predictions[indices_validation] = Modele().fit(train).predict(validation)

        print(f"pli {numero_pli}/5 terminé")

    for nom, resultat in (
        ("règle triviale (type)", predictions_triviales),
        ("modèle", predictions),
    ):
        print(
            f"{nom:24s} exactitude "
            f"{accuracy_score(t.categorie, resultat):.4f}  "
            f"macro-F1 {f1_score(t.categorie, resultat, average='macro'):.4f}"
        )

    print(classification_report(t.categorie, predictions, digits=3, zero_division=0))

    erreurs = t.assign(categorie_predite=predictions)
    erreurs = erreurs[erreurs.categorie != erreurs.categorie_predite]

    print("\nErreurs les plus fréquentes :")
    print(
        erreurs.groupby(["categorie", "categorie_predite"])
        .size()
        .nlargest(10)
        .to_string()
    )

    print("\nExemples d'erreurs :")
    if len(erreurs):
        colonnes = [
            "transaction_id",
            "user_id",
            "type_operation",
            "libelle",
            "categorie",
            "categorie_predite",
        ]
        print(
            erreurs.sample(min(20, len(erreurs)), random_state=0)[colonnes]
            .to_string(index=False)
        )
    else:
        print("Aucune erreur.")

    print(f"validation GroupKFold : {time.time()-t0:.0f} s")

    s = pd.read_csv(f'{src}/transactions_test.csv', keep_default_na=False)
    g = pd.read_csv(f'{src}/modele_soumission_categories.csv')[['transaction_id']]
    s['categorie_predite'] = Modele().fit(t).predict(s)
    r = g.merge(s[['transaction_id', 'categorie_predite']], on='transaction_id', how='left')
    assert r.categorie_predite.notna().all() and len(r) == len(s)
    r.to_csv(f'{out}/soumission_categories.csv', index=False); print('soumission :', r.shape, f'{time.time()-t0:.0f} s')
