"""Retient les corrections d'un utilisateur et les applique à ses opérations suivantes."""
from collections import defaultdict

from django.db import transaction as db_transaction

from .commerces import categorie_apprise, nom_commerce
from .models import Correction, Transaction


@db_transaction.atomic
def corriger(transaction, categorie):
    """Corrige une transaction et garde la correction pour la suite."""
    Correction.objects.update_or_create(
        transaction=transaction, defaults={"categorie": categorie}
    )
    transaction.categorie = categorie
    transaction.confiance = 1.0
    transaction.origine = Transaction.Origine.CORRIGEE
    transaction.save(update_fields=["categorie", "confiance", "origine"])


def appliquer_corrections(utilisateur, transactions):
    """Remplace la catégorie du modèle par celle apprise, sans enregistrer en base."""
    # Un dictionnaire par type d'opération : nom du commerce -> dernière catégorie choisie.
    apprises = defaultdict(dict)
    corrections = Correction.objects.filter(transaction__proprietaire=utilisateur)
    for type_operation, libelle, categorie in corrections.order_by("date").values_list(
        "transaction__type_operation", "transaction__libelle", "categorie"
    ):
        noms = apprises[type_operation]
        nom = nom_commerce(libelle)
        noms.pop(nom, None)  # la plus récente passe en dernier
        noms[nom] = categorie

    for transaction in transactions:
        noms = apprises.get(transaction.type_operation)
        nom = nom_commerce(transaction.libelle)
        if not noms or not nom:
            continue
        if transaction.type_operation == "paiement_marchand":
            categorie, ressemblance = categorie_apprise(nom, noms.items())
        else:
            # « Aminata T. » et « Aminata F. » se ressemblent, mais sont deux personnes.
            categorie, ressemblance = noms.get(nom), 1.0
        if categorie:
            transaction.categorie = categorie
            transaction.confiance = ressemblance
            transaction.origine = Transaction.Origine.APPRISE
