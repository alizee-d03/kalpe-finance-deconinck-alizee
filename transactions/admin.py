from django.contrib import admin
from .models import Correction, Plafond, Transaction


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = (
        "transaction_id",
        "date_heure",
        "user_id",
        "source",
        "type_operation",
        "montant_fcfa",
        "sens",
        "categorie",
    )
    raw_id_fields = ("proprietaire",)
    list_filter = ("source", "sens", "categorie")
    search_fields = ("transaction_id", "user_id", "libelle")
    date_hierarchy = "date_heure"


@admin.register(Correction)
class CorrectionAdmin(admin.ModelAdmin):
    list_display = ("transaction", "categorie", "date")
    raw_id_fields = ("transaction",)


@admin.register(Plafond)
class PlafondAdmin(admin.ModelAdmin):
    list_display = ("utilisateur", "categorie", "montant_fcfa")
    raw_id_fields = ("utilisateur",)
