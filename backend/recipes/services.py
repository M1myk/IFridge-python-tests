from dataclasses import dataclass
from decimal import Decimal
from heapq import nsmallest

from django.db.models import Prefetch

from pantry.models import PantryItem

from .models import Recipe, RecipeIngredient


TIME_FILTERS = {
    "short": {"total_time_minutes__lte": 20},
    "medium": {"total_time_minutes__range": (21, 45)},
    "long": {"total_time_minutes__gt": 45},
}


@dataclass
class MissingIngredient:
    name: str
    quantity: Decimal | None
    unit: str


@dataclass
class RecipeMatch:
    recipe: Recipe
    ingredients: list[RecipeIngredient]
    missing: list[MissingIngredient]


def calculate_missing(ingredients, stock):
    required = {}
    missing = []
    for ingredient in ingredients:
        if ingredient.is_optional:
            continue

        product = ingredient.product
        matching_unit = product is not None and product.default_unit == ingredient.unit
        if ingredient.quantity is None:
            missing.append(MissingIngredient(ingredient.name, None, ingredient.unit))
        elif not matching_unit:
            missing.append(
                MissingIngredient(ingredient.name, ingredient.quantity, ingredient.unit)
            )
        elif not product.is_pantry_staple:
            # Ten sam produkt może pojawić się kilka razy w jednym przepisie.
            key = (product.pk, ingredient.unit)
            required[key] = required.get(key, Decimal(0)) + ingredient.quantity

    products = {item.product_id: item.product for item in ingredients if item.product_id}
    for (product_id, unit), quantity in required.items():
        shortfall = quantity - stock.get((product_id, unit), Decimal(0))
        if shortfall > 0:
            missing.append(MissingIngredient(products[product_id].name, shortfall, unit))
    return missing


def find_recipes(*, user, category="", time_filter=""):
    recipes = Recipe.objects.filter(**TIME_FILTERS.get(time_filter, {}))
    if category:
        recipes = recipes.filter(category=category)
    recipes = recipes.prefetch_related(
        Prefetch(
            "ingredients",
            queryset=RecipeIngredient.objects.select_related("product").order_by("pk"),
            to_attr="search_ingredients",
        )
    )
    stock = {
        (product_id, unit): quantity
        for product_id, unit, quantity in PantryItem.objects.filter(user=user)
        .order_by()
        .values_list("product_id", "unit", "quantity")
    }
    matches = (
        RecipeMatch(
            recipe, recipe.search_ingredients,
            calculate_missing(recipe.search_ingredients, stock),
        )
        for recipe in recipes.iterator(chunk_size=100)
        if recipe.search_ingredients
    )
    return nsmallest(
        5, matches,
        key=lambda match: (len(match.missing), match.recipe.total_time_minutes, match.recipe.pk),
    )
