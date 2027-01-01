from django.conf import settings
from django.db import models


CONFIANCE_A_VERIFIER = 0.7  # en dessous, le modèle se trompe environ une fois sur deux


class Categorie(models.TextChoices):
    ALIM = "ALIM", "Alimentation"
    RESTO = "RESTO", "Restauration"
    TRANSP = "TRANSP", "Transport"
    LOGEM = "LOGEM", "Logement"
    FACTURE = "FACTURE", "Eau et électricité"
    TELECOM = "TELECOM", "Téléphone et internet"
    SANTE = "SANTE", "Santé"
    EDUC = "EDUC", "Éducation et formation"
    LOISIR = "LOISIR", "Loisirs et abonnements"
    HABILL = "HABILL", "Habillement et beauté"
    FAMILLE = "FAMILLE", "Famille et cérémonies"
    FRAIS = "FRAIS", "Frais financiers"
    EPARGNE = "EPARGNE", "Épargne et tontine"
    RETRAIT = "RETRAIT", "Retrait d'espèces"
    REVENU = "REVENU", "Revenus"


class Transaction(models.Model):
    class Sens(models.TextChoices):
        DEBIT = "debit", "Débit"
        CREDIT = "credit", "Crédit"

    class Origine(models.TextChoices):
        CORRIGEE = "corrigee", "corrigée par vous"
        APPRISE = "apprise", "apprise de vos corrections"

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
    categorie = models.CharField(max_length=100, blank=True, choices=Categorie.choices)
    confiance = models.FloatField(null=True, blank=True)  # de 0 à 1
    # Vide quand la catégorie vient du modèle.
    origine = models.CharField(max_length=10, blank=True, choices=Origine.choices)
    montant_corrige = models.BooleanField(default=False)

    class Meta:
        # L'identifiant départage deux opérations de même date, pour des pages stables.
        ordering = ["-date_heure", "transaction_id"]
        indexes = [
            models.Index(fields=["proprietaire", "-date_heure"], name="proprietaire_et_date")
        ]

    @property
    def confiance_pourcent(self):
        """Arrondi vers le bas et limité à 99 : le modèle n'est jamais certain."""
        return None if self.confiance is None else min(int(self.confiance * 100), 99)

    @property
    def a_verifier(self):
        return self.confiance is not None and self.confiance < CONFIANCE_A_VERIFIER

    def __str__(self):
        return f"{self.transaction_id} - {self.libelle[:40]}"


class Correction(models.Model):
    """Catégorie choisie par le propriétaire d'une transaction, à retenir pour la suite."""

    transaction = models.OneToOneField(
        Transaction, on_delete=models.CASCADE, related_name="correction"
    )
    categorie = models.CharField(max_length=10, choices=Categorie.choices)
    date = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.transaction.libelle[:40]} -> {self.categorie}"


class Plafond(models.Model):
    """Montant mensuel qu'un utilisateur ne veut pas dépasser dans une catégorie."""

    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="plafonds"
    )
    categorie = models.CharField(max_length=10, choices=Categorie.choices)
    montant_fcfa = models.PositiveBigIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["utilisateur", "categorie"], name="un_plafond_par_categorie"
            )
        ]

    def __str__(self):
        return f"{self.utilisateur} - {self.categorie} : {self.montant_fcfa}"
