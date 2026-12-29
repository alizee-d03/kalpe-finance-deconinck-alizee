"""Nettoie transactions_train.csv. Usage : python -I nettoyage.py <dossier_donnees> <dossier_sortie>"""
import sys, os
import numpy as np, pandas as pd

SOURCES = {'wave': 'Wave', 'om': 'Orange Money', 'orange money': 'Orange Money',
           'banque': 'Banque', 'especes': 'Espèces', 'espèces': 'Espèces'}
SEUIL_X100 = 25  # montant / médiane habituelle de l'utilisateur au-delà duquel on suspecte un facteur 100

def nettoyer(t):
    bilan = {'lignes brutes': len(t)}
    # 1. doublons exacts
    n = len(t); t = t.drop_duplicates().copy(); bilan['doublons supprimés'] = n - len(t)
    # 2. deux formats de date
    fr = t.date_heure.str.contains('/')
    d = pd.to_datetime(t.date_heure.where(~fr), format='%Y-%m-%d %H:%M:%S')
    t['date_heure'] = d.fillna(pd.to_datetime(t.date_heure.where(fr), format='%d/%m/%Y %H:%M'))
    assert t.date_heure.notna().all(); bilan['dates JJ/MM/AAAA converties'] = int(fr.sum())
    # 3. libellés de source
    s = t.source.str.strip().str.lower().map(SOURCES); assert s.notna().all()
    bilan['sources harmonisées'] = int((s != t.source).sum()); t['source'] = s
    # 4. montants négatifs : le sens est déjà donné par la colonne `sens`
    neg = t.montant_fcfa < 0; bilan['montants négatifs mis en positif'] = int(neg.sum())
    t['montant_fcfa'] = t.montant_fcfa.abs()
    # 5. montants x100 : comparés à la médiane utilisateur x catégorie (x type si catégorie vide)
    groupe = t.categorie.where(t.categorie != '', t.type_operation)
    ratio = t.montant_fcfa / t.groupby(['user_id', groupe]).montant_fcfa.transform('median')
    x100 = (ratio > SEUIL_X100) & (t.montant_fcfa % 500 == 0)
    t['montant_corrige'] = x100
    t.loc[x100, 'montant_fcfa'] //= 100
    bilan['montants divisés par 100'] = int(x100.sum())
    # 6. non corrigeables : signalés, conservés
    bilan['libellés vides (gardés)'] = int((t.libelle == '').sum())
    bilan['catégories vides (exclues de l\'entraînement)'] = int((t.categorie == '').sum())
    bilan['lignes finales'] = len(t)
    return t, bilan, ratio

if __name__ == '__main__':
    src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
    t, bilan, ratio = nettoyer(pd.read_csv(f'{src}/transactions_train.csv', keep_default_na=False))
    for k, v in bilan.items(): print(f'{k:50s}{v:>9,}')
    bins = [5, 8, 10, 13, 16, 20, 25, 32, 40, 50, 65, 80, 100, 130, 160, 200, 300, 1e9]
    print('\nrépartition du ratio au-dessus de 5 (creux = seuil) :')
    print(pd.cut(ratio, bins).value_counts(sort=False).to_string())
    t.to_csv(f'{out}/train_propre.csv', index=False)
