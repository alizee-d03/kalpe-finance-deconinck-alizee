# Kalpé Finance

Application web qui importe des relevés Wave, Orange Money et banque, classe les transactions par catégorie,
apprend des corrections de l'utilisateur et prévoit le budget du mois suivant. Données entièrement synthétiques.

**État : en construction.** Voir [docs/plan.md](docs/plan.md).

## Données
Décompresser `kalpe_datasets.zip` de façon à obtenir `donnees/brut/transactions_train.csv`.
Le dossier `donnees/` est ignoré par Git.

## Installation et lancement (Windows / PowerShell)

Créer et activer un environnement Python, puis installer les dépendances :

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Copier les réglages, puis remplacer chaque `a_remplacer` dans `.env` :

```powershell
Copy-Item .env.example .env
```

Démarrer PostgreSQL (Docker Desktop doit être ouvert), préparer la base et lancer le site :

```powershell
docker compose up -d --wait
python manage.py migrate
python manage.py runserver
```

Le tableau de bord est disponible sur http://127.0.0.1:8000/ et l’administration sur
http://127.0.0.1:8000/admin/. Créer un compte administrateur avec
`python manage.py createsuperuser`.

## Préparation et import des données

Décompresser `kalpe_datasets.zip` de façon à obtenir `donnees/brut/transactions_train.csv`.
Les données ne sont pas suivies par Git.

```powershell
python ml/nettoyage.py donnees/brut donnees/propre
python manage.py import_transactions
```

## Tests

PostgreSQL doit être démarré (`docker compose up -d --wait`). Les tests utilisent une base temporaire.

```powershell
pytest
```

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
