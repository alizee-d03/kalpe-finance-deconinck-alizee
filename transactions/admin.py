from django.contrib import admin
from .models import Transaction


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