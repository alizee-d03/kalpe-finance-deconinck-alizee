import csv
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction as db_transaction
from django.utils import timezone

from transactions.models import Transaction


class Command(BaseCommand):
    help = "Importe les transactions depuis le CSV nettoyé du projet."
    batch_size = 500

    def handle(self, *args, **options):
        csv_path = (
            Path(settings.BASE_DIR)
            / "donnees"
            / "propre"
            / "train_propre.csv"
        )

        if not csv_path.is_file():
            raise CommandError(f"Fichier CSV introuvable : {csv_path}")

        columns = (
            "transaction_id",
            "user_id",
            "date_heure",
            "source",
            "type_operation",
            "libelle",
            "montant_fcfa",
            "sens",
            "categorie",
            "montant_corrige",
        )

        processed = 0

        with csv_path.open("r", encoding="utf-8-sig", newline="") as csv_file:
            reader = csv.DictReader(csv_file)

            if reader.fieldnames is None:
                raise CommandError("Le CSV est vide ou ne contient pas d’en-tête.")

            missing = [column for column in columns if column not in reader.fieldnames]
            if missing:
                raise CommandError(
                    "Colonnes absentes du CSV : " + ", ".join(missing)
                )

            with db_transaction.atomic():
                batch = []

                for line_number, row in enumerate(reader, start=2):
                    try:
                        values = {
                            column: row[column].strip()
                            for column in columns
                        }

                        if not values["transaction_id"]:
                            raise ValueError("transaction_id est vide")

                        date_heure = datetime.fromisoformat(values["date_heure"])
                        if timezone.is_naive(date_heure):
                            date_heure = timezone.make_aware(
                                date_heure,
                                timezone.get_current_timezone(),
                            )

                        montant_fcfa = int(values["montant_fcfa"])
                        if montant_fcfa < 0:
                            raise ValueError("montant_fcfa ne peut pas être négatif")

                        sens = values["sens"].lower()
                        if sens not in {"debit", "credit"}:
                            raise ValueError(f"sens invalide : {sens}")

                        corrige_text = values["montant_corrige"].lower()
                        if corrige_text not in {"true", "false"}:
                            raise ValueError(
                                f"montant_corrige invalide : {corrige_text}"
                            )

                        batch.append(
                            Transaction(
                                transaction_id=values["transaction_id"],
                                user_id=values["user_id"],
                                date_heure=date_heure,
                                source=values["source"],
                                type_operation=values["type_operation"],
                                libelle=values["libelle"],
                                montant_fcfa=montant_fcfa,
                                sens=sens,
                                categorie=values["categorie"],
                                montant_corrige=(corrige_text == "true"),
                            )
                        )

                    except (AttributeError, KeyError, ValueError) as error:
                        raise CommandError(
                            f"Erreur à la ligne {line_number} du CSV : {error}"
                        ) from error

                    if len(batch) == self.batch_size:
                        self._save_batch(batch)
                        processed += len(batch)
                        batch.clear()
                        self.stdout.write(
                            f"{processed} lignes traitées...",
                            ending="\r",
                        )
                        self.stdout.flush()

                if batch:
                    self._save_batch(batch)
                    processed += len(batch)

        self.stdout.write(
            self.style.SUCCESS(
                f"Import terminé : {processed} lignes importées ou actualisées."
            )
        )

    def _save_batch(self, batch):
        Transaction.objects.bulk_create(
            batch,
            batch_size=self.batch_size,
            update_conflicts=True,
            unique_fields=["transaction_id"],
            update_fields=[
                "user_id",
                "date_heure",
                "source",
                "type_operation",
                "libelle",
                "montant_fcfa",
                "sens",
                "categorie",
                "montant_corrige",
            ],
        )