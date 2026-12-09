from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import DetailView, ListView, TemplateView
from ai_integration.services import GenerationError
from .search_history import search_recipes, stored_matches
from .models import Favorite, Recipe, RecipeSearch
from .favorites import add_favorite, remove_favorite
from .services import RecipeMatch, calculate_missing
from pantry.models import PantryItem

from .forms import RecipeSearchForm
from .services import find_recipes


class FavoriteContextMixin:
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["favorite_ids"] = set(
            Favorite.objects.filter(user=self.request.user).values_list("recipe_id", flat=True)
        )
        return context


class RecipeSearchView(LoginRequiredMixin, FavoriteContextMixin, TemplateView):
    template_name = "recipes/search.html"

    def post(self, request, *args, **kwargs):
        form = RecipeSearchForm(request.POST)
        context = self.get_context_data()
        context.update(form=form, matches=None)
        if form.is_valid():
            try:
                context["search"], context["matches"], context["cached"] = search_recipes(user=request.user, **form.cleaned_data)
            except GenerationError as error:
                form.add_error(None, str(error))
        return self.render_to_response(context)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = RecipeSearchForm(self.request.GET or None)
        context["form"] = form
        context["matches"] = None
        if self.request.GET and form.is_valid():
            context["matches"] = find_recipes(user=self.request.user, **form.cleaned_data)
        return context


class SearchHistoryView(LoginRequiredMixin, ListView):
    template_name = "recipes/history.html"
    context_object_name = "searches"
    paginate_by = 20

    def get_queryset(self):
        return RecipeSearch.objects.filter(user=self.request.user).prefetch_related("results__recipe")


class SearchHistoryDetailView(LoginRequiredMixin, FavoriteContextMixin, DetailView):
    template_name = "recipes/search.html"

    def get_queryset(self):
        return RecipeSearch.objects.filter(user=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["form"] = RecipeSearchForm(initial=self.object.filters)
        context["matches"] = stored_matches(self.object)
        context["historical"] = True
        context["search"] = self.object
        return context


class FavoriteListView(LoginRequiredMixin, FavoriteContextMixin, ListView):
    template_name = "recipes/favorites.html"
    paginate_by = 12

    def get_queryset(self):
        return Recipe.objects.filter(favorites__user=self.request.user).prefetch_related(
            "ingredients__product"
        ).order_by("-favorites__created_at", "-pk")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        stock = {
            (product_id, unit): quantity
            for product_id, unit, quantity in PantryItem.objects.filter(user=self.request.user)
            .values_list("product_id", "unit", "quantity")
        }
        context["matches"] = []
        for recipe in context["object_list"]:
            ingredients = list(recipe.ingredients.all())
            context["matches"].append(
                RecipeMatch(recipe, ingredients, calculate_missing(ingredients, stock))
            )
        return context


class FavoriteChangeView(LoginRequiredMixin, View):
    def post(self, request, pk):
        recipe = get_object_or_404(Recipe, pk=pk)
        if request.POST.get("operation") == "remove":
            remove_favorite(user=request.user, recipe=recipe)
            messages.success(request, "Usunięto przepis z ulubionych.")
        else:
            add_favorite(user=request.user, recipe=recipe)
            messages.success(request, "Zapisano przepis w ulubionych.")
        destination = request.POST.get("next", "")
        if not url_has_allowed_host_and_scheme(
            destination, allowed_hosts={request.get_host()}, require_https=request.is_secure(),
        ):
            destination = reverse("recipes:favorites")
        return redirect(destination)
