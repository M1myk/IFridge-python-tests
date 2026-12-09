from decimal import Decimal

from django import forms

from .models import Product


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ("name", "default_unit")
        labels = {"name": "Nazwa produktu", "default_unit": "Jednostka"}
        error_messages = {"name": {"required": "Podaj nazwę produktu."}}

    def clean_name(self):
        name = " ".join(self.cleaned_data["name"].split())
        if Product.objects.filter(name__iexact=name).exists():
            raise forms.ValidationError("Produkt o tej nazwie jest już w katalogu.")
        return name


class NewPantryProductForm(ProductForm):
    quantity = forms.DecimalField(
        label="Ilość", min_value=Decimal("0.001"), max_digits=10, decimal_places=3,
        help_text="Podaj ilość w wybranej jednostce.",
        widget=forms.NumberInput(attrs={"step": "0.001"}),
    )


class ProductChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, product):
        return f"{product.name} ({product.default_unit})"


class PantryItemForm(forms.Form):
    product = ProductChoiceField(
        queryset=Product.objects.all(), label="Produkt", empty_label="Wybierz produkt",
    )
    quantity = forms.DecimalField(
        label="Ilość", min_value=Decimal("0.001"), max_digits=10, decimal_places=3,
        help_text="Podaj ilość w jednostce podanej obok nazwy produktu: g, ml lub pcs (sztuki).",
        widget=forms.NumberInput(attrs={"step": "0.001"}),
    )

    def __init__(self, *args, item=None, **kwargs):
        super().__init__(*args, **kwargs)
        if item is not None:
            self.fields["product"].disabled = True
            self.initial.update(product=item.product_id, quantity=item.quantity)
