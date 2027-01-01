from django.conf import settings
from django.db import models


class Transaction(models.Model):
    class Sens(models.TextChoices):
        DEBIT = "debit", "Débit"
        CREDIT = "credit", "Crédit"

    transaction_id = models.CharField(max_length=32, primary_key=True)
    user_id = models.CharField(max_length=32, db_index=True)
    proprietaire = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="transactions",
    )
    date_heure = models.DateTimeField(db_index=True)
    source = models.CharField(max_length=32)
    type_operation = models.CharField(max_length=64)
    libelle = models.TextField(blank=True)
    montant_fcfa = models.PositiveBigIntegerField()
    sens = models.CharField(max_length=6, choices=Sens.choices)
    categorie = models.CharField(max_length=100, blank=True)
    montant_corrige = models.BooleanField(default=False)

    class Meta:
        ordering = ["-date_heure"]

    def __str__(self):
        return f"{self.transaction_id} - {self.libelle[:40]}"