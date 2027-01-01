from django import forms

from .lecteurs.commun import MONTANT_MAXIMAL
from .models import Categorie
from .previsions import CATEGORIES_DEPENSE

TAILLE_MAXIMALE = 5 * 1024 * 1024  # 5 Mo


class ImportForm(forms.Form):
    fichier = forms.FileField(label="Relevé Wave, Orange Money ou banque (CSV)")

    def clean_fichier(self):
        fichier = self.cleaned_data["fichier"]
        if fichier.size > TAILLE_MAXIMALE:
            raise forms.ValidationError("Le fichier dépasse 5 Mo.")
        return fichier


class CorrectionForm(forms.Form):
    categorie = forms.ChoiceField(label="Bonne catégorie", choices=Categorie.choices)


class PlafondsForm(forms.Form):
    """Un champ par catégorie de dépense ; un champ vide veut dire « pas de plafond »."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for code in CATEGORIES_DEPENSE:
            self.fields[code] = forms.IntegerField(
                label=Categorie(code).label,
                required=False,
                min_value=1,
                max_value=MONTANT_MAXIMAL,
            )
