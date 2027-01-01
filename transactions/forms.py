from django import forms

TAILLE_MAXIMALE = 5 * 1024 * 1024  # 5 Mo


class ImportForm(forms.Form):
    fichier = forms.FileField(label="Relevé Wave, Orange Money ou banque (CSV)")

    def clean_fichier(self):
        fichier = self.cleaned_data["fichier"]
        if fichier.size > TAILLE_MAXIMALE:
            raise forms.ValidationError("Le fichier dépasse 5 Mo.")
        return fichier
