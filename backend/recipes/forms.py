from django import forms

from .models import Recipe


class RecipeSearchForm(forms.Form):
    category = forms.ChoiceField(
        label="Kategoria", required=False,
        choices=[("", "Wszystkie kategorie"), *Recipe.Category.choices],
    )
    time_filter = forms.ChoiceField(
        label="Czas przygotowania", required=False,
        choices=[
            ("", "Dowolny czas"),
            ("short", "Do 20 minut"),
            ("medium", "21–45 minut"),
            ("long", "Powyżej 45 minut"),
        ],
    )
