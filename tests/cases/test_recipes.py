from decimal import Decimal
from hashlib import sha256
from unittest.mock import patch

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from ai_integration.services import GenerationError
from pantry.models import PantryItem, Product
from recipes.models import Favorite, Recipe, RecipeIngredient, RecipeSearch
from tests.data.accounts import ACCOUNT
from tests.data.pantry import PRODUCT
from tests.data.recipes import (
    GENERATION_ERROR, INSTRUCTION, RECIPES, STOCK_CASES, TIME_CASES,
)
from tests.pages.accounts import LoginPage
from tests.pages.recipes import RecipesPage


@pytest.fixture
def recipe_data(transactional_db):
    product = Product.objects.create(**PRODUCT)
    recipes = []
    for title, category, minutes in RECIPES:
        recipe = Recipe.objects.create(
            title=title, description="Przepis testowy z ryżem.",
            category=category, total_time_minutes=minutes, servings=1,
            instructions=[{"step": 1, "text": INSTRUCTION}],
            content_hash=sha256(title.encode()).hexdigest(),
        )
        RecipeIngredient.objects.create(
            recipe=recipe, product=product, name=product.name,
            quantity=Decimal("200"), unit="g",
        )
        recipes.append(recipe)
    return product, recipes


@pytest.fixture
def recipes_page(driver, app_url, account, recipe_data):
    login = LoginPage(driver, app_url)
    login.login(ACCOUNT["username"], ACCOUNT["password"])
    assert login.is_logged_in(ACCOUNT["username"])
    return RecipesPage(driver, app_url)


def test_tc16_category(recipes_page):
    recipes_page.search(category="soup")
    assert recipes_page.titles() == [RECIPES[1][0], RECIPES[2][0]]


@pytest.mark.parametrize(
    "time_filter,expected", TIME_CASES,
    ids=["TC17-short-20", "TC18-medium-21-45", "TC19-long-46"],
)
def test_time_boundary(recipes_page, time_filter, expected):
    recipes_page.search(time_filter=time_filter)
    assert recipes_page.titles() == expected


def test_tc20_no_matches(recipes_page):
    recipes_page.search(category="soup", time_filter="short")
    assert recipes_page.titles() == []
    assert "Brak przepisów dla wybranych filtrów." in (
        recipes_page.driver.find_element(By.ID, "content").text
    )


@pytest.mark.parametrize(
    "quantity,expected", STOCK_CASES,
    ids=["TC21-missing-50", "TC22-exact-stock"],
)
def test_missing_ingredients(
    recipes_page, recipe_data, account, quantity, expected,
):
    product, _ = recipe_data
    PantryItem.objects.create(
        user=account, product=product, quantity=Decimal(quantity), unit="g",
    )
    recipes_page.search(category="breakfast")
    assert expected in recipes_page.card(RECIPES[0][0]).text


def test_tc23_add_favorite(recipes_page, account, recipe_data):
    recipes_page.search(category="breakfast")
    recipes_page.change_favorite(RECIPES[0][0])
    assert "Usuń z ulubionych" in recipes_page.card(RECIPES[0][0]).text
    recipes_page.open("/recipes/favorites/")
    assert recipes_page.titles() == [RECIPES[0][0]]
    assert Favorite.objects.filter(
        user=account, recipe=recipe_data[1][0],
    ).count() == 1


def test_tc24_remove_favorite(recipes_page, account, recipe_data):
    recipe = recipe_data[1][0]
    Favorite.objects.create(user=account, recipe=recipe)
    recipes_page.open("/recipes/favorites/")
    recipes_page.change_favorite(recipe.title)
    assert recipes_page.titles() == []
    assert "Nie masz jeszcze ulubionych przepisów." in (
        recipes_page.driver.find_element(By.ID, "content").text
    )
    assert not Favorite.objects.filter(user=account, recipe=recipe).exists()
    assert Recipe.objects.filter(pk=recipe.pk).exists()


def test_tc25_generation_error_dialog(recipes_page, recipe_data, account):
    product, _ = recipe_data
    PantryItem.objects.create(
        user=account, product=product, quantity=Decimal("150"), unit="g",
    )
    with patch(
        "ai_integration.services.request_candidates",
        side_effect=GenerationError(GENERATION_ERROR),
    ) as api:
        recipes_page.open("/recipes/")
        state = recipes_page.start_generation()
        assert state == {"open": True, "disabled": True}
        recipes_page.wait.until(EC.visibility_of_element_located(
            (By.CSS_SELECTOR, "main .errorlist"),
        ))
        assert GENERATION_ERROR in recipes_page.errors()
        assert not recipes_page.driver.find_element(
            By.ID, "generation-loading",
        ).is_displayed()
        assert not recipes_page.buttons_disabled()
        api.assert_called_once()
    assert not RecipeSearch.objects.filter(user=account).exists()
