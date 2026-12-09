from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.views.generic import DeleteView, FormView, ListView

from .forms import NewPantryProductForm, PantryItemForm, ProductForm
from .models import PantryItem, Product
from .services import add_item


class ProductListView(ListView):
    """Publiczny katalog produktów, bez prywatnych zapasów użytkowników."""

    model = Product
    template_name = "pantry/product_list.html"
    context_object_name = "products"
    ordering = ["name", "pk"]
    paginate_by = 20


class ProductCreateView(LoginRequiredMixin, FormView):
    form_class = ProductForm
    template_name = "pantry/product_form.html"
    success_url = reverse_lazy("pantry:product-list")
    success_message = "Produkt został dodany do katalogu."

    def save_product(self, form):
        return form.save()

    def form_valid(self, form):
        try:
            with transaction.atomic():
                product = self.save_product(form)
        except (ValidationError, IntegrityError) as error:
            if Product.objects.filter(name__iexact=form.cleaned_data["name"]).exists():
                form.add_error("name", "Produkt o tej nazwie jest już w katalogu.")
            elif isinstance(error, ValidationError):
                form.add_error(None, error.messages)
            else:
                raise
            return self.form_invalid(form)
        messages.success(self.request, f"{self.success_message} ({product.name})")
        return super().form_valid(form)


class PantryProductCreateView(ProductCreateView):
    form_class = NewPantryProductForm
    success_url = reverse_lazy("pantry:item-list")
    success_message = "Produkt został dodany do katalogu i do Twojej lodówki."
    extra_context = {"from_pantry": True}

    def save_product(self, form):
        product = super().save_product(form)
        add_item(user=self.request.user, product=product, quantity=form.cleaned_data["quantity"])
        return product


class PantryListView(LoginRequiredMixin, ListView):
    template_name = "pantry/item_list.html"
    context_object_name = "items"

    def get_queryset(self):
        return PantryItem.objects.filter(user=self.request.user).select_related("product")


class PantryItemCreateView(LoginRequiredMixin, FormView):
    form_class = PantryItemForm
    template_name = "pantry/item_form.html"
    success_url = reverse_lazy("pantry:item-list")

    def form_valid(self, form):
        try:
            add_item(user=self.request.user, **form.cleaned_data)
        except ValidationError as error:
            form.add_error(None, error.messages)
            return self.form_invalid(form)
        messages.success(self.request, "Produkt został dodany do lodówki.")
        return super().form_valid(form)


class PantryItemUpdateView(LoginRequiredMixin, FormView):
    form_class = PantryItemForm
    template_name = "pantry/item_form.html"
    success_url = reverse_lazy("pantry:item-list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        self.item = get_object_or_404(
            PantryItem.objects.select_related("product"),
            pk=self.kwargs["pk"], user=self.request.user,
        )
        kwargs["item"] = self.item
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["editing"] = True
        return context

    def form_valid(self, form):
        self.item.quantity = form.cleaned_data["quantity"]
        self.item.unit = self.item.product.default_unit
        try:
            self.item.save()
        except ValidationError as error:
            form.add_error(None, error.messages)
            return self.form_invalid(form)
        messages.success(self.request, "Ilość produktu została zaktualizowana.")
        return super().form_valid(form)


class PantryItemDeleteView(LoginRequiredMixin, DeleteView):
    template_name = "pantry/item_confirm_delete.html"
    success_url = reverse_lazy("pantry:item-list")

    def get_queryset(self):
        return PantryItem.objects.filter(user=self.request.user).select_related("product")

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Produkt został usunięty z lodówki.")
        return response
