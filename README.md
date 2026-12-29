# Kalpé Finance

Application web qui importe des relevés Wave, Orange Money et banque, classe les transactions par catégorie,
apprend des corrections de l'utilisateur et prévoit le budget du mois suivant. Données entièrement synthétiques.

**État : en construction.** Voir [docs/plan.md](docs/plan.md).

## Données
Décompresser `kalpe_datasets.zip` de façon à obtenir `donnees/brut/transactions_train.csv`.
Le dossier `donnees/` est ignoré par Git.

## Nettoyage
    pip install -r requirements.txt
    python ml/nettoyage.py donnees/brut donnees/propre

## Dossiers
- `app/` : application web
- `ml/` : nettoyage, entraînement, prévision, rejeu des corrections
- `notebooks/` : exploration et analyse d'erreurs
- `tests/` : tests pytest
- `predictions/` : les trois fichiers CSV notés
- `docs/` : plan et rapport

## Outils d'IA utilisés
| Outil | Usage | Parties concernées |
|---|---|---|
| Claude Code (Anthropic) | Structure du projet, écriture de code, explications | structure du dépôt, `ml/nettoyage.py`, `ml/modele_reference.py` |
