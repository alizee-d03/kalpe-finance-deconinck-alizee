from django.core.management.base import BaseCommand

from transactions.categorisation import categoriser
from transactions.models import Transaction
from transactions.types_operation import deduire_type


class Command(BaseCommand):
    help = "Classe les transactions des comptes qui n'ont pas encore de catégorie."

    def handle(self, *args, **options):
        transactions = list(
            Transaction.objects.filter(proprietaire__isnull=False, categorie="")
        )
        for transaction in transactions:
            if not transaction.type_operation:
                transaction.type_operation = deduire_type(
                    transaction.source, transaction.sens, transaction.libelle
                )
        categoriser(transactions)
        Transaction.objects.bulk_update(
            transactions, ["type_operation", "categorie", "confiance"], batch_size=500
        )
        self.stdout.write(f"{len(transactions)} transaction(s) classée(s).")
