import hashlib
import json
from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from ai_integration.services import generate_recipes
from pantry.models import PantryItem, Product
from .models import RecipeSearch, SearchResult
from .services import MissingIngredient, RecipeMatch


def stored_matches(search):
    results = search.results.select_related("recipe").prefetch_related("recipe__ingredients__product")
    return [
        RecipeMatch(
            result.recipe,
            list(result.recipe.ingredients.all()),
            [
                MissingIngredient(
                    row["name"], Decimal(row["quantity"]) if row["quantity"] is not None else None,
                    row["unit"],
                )
                for row in result.missing_ingredients
            ],
        )
        for result in results
    ]


@transaction.atomic
def search_recipes(*, user, category="", time_filter=""):
    # Ta sama blokada jest używana podczas dodawania zapasów. Równoległe
    # identyczne żądanie poczeka na zapis i wykorzysta gotowy wynik.
    get_user_model().objects.select_for_update().get(pk=user.pk)
    snapshot = [
        {"product_id": product_id, "quantity": str(quantity.normalize()), "unit": unit}
        for product_id, quantity, unit in PantryItem.objects.filter(user=user)
        .order_by("product_id").values_list("product_id", "quantity", "unit")
    ]
    catalog = list(
        Product.objects.order_by("pk").values("id", "name", "aliases", "default_unit", "is_pantry_staple")
    )
    filters = {"category": category, "time_filter": time_filter}
    fingerprint = hashlib.sha256(json.dumps({
        "user": user.pk, "snapshot": snapshot, "filters": filters, "catalog": catalog,
        "model": settings.GEMINI_MODEL, "prompt": "recipe_prompt_v2",
        "schema": "recipe_schema_v1", "validation": "v2-min3",
    }, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    existing = RecipeSearch.objects.filter(user=user, fingerprint=fingerprint).first()
    if existing and existing.expires_at and existing.expires_at > timezone.now() and existing.results.count() >= 3:
        return existing, stored_matches(existing), True

    matches = generate_recipes(user=user, **filters)
    # Zachowujemy stare wyszukiwanie i jego wyniki również po wygaśnięciu cache.
    if existing:
        existing.fingerprint = hashlib.sha256(uuid4().bytes).hexdigest()
        existing.save(update_fields=["fingerprint"])
    search = RecipeSearch.objects.create(
        user=user, fingerprint=fingerprint, filters=filters, pantry_snapshot=snapshot,
        prompt_version="recipe_prompt_v2", schema_version="recipe_schema_v1",
        expires_at=timezone.now() + timedelta(seconds=settings.RECIPE_CACHE_TTL_SECONDS),
    )
    for rank, match in enumerate(matches, start=1):
        SearchResult.objects.create(
            search=search, recipe=match.recipe, rank=rank,
            missing_ingredients=[
                {"name": item.name, "quantity": str(item.quantity) if item.quantity is not None else None, "unit": item.unit}
                for item in match.missing
            ],
            match_status="missing" if match.missing else "available",
        )
    return search, matches, False
