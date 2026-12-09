from decimal import Decimal
from urllib.parse import urlparse

import pytest
from django.contrib.auth import get_user_model

from pantry.models import PantryItem, Product
from tests.data.accounts import ACCOUNT
from tests.data.pantry import (
    ADDED_QUANTITY, EDITED_QUANTITY, INITIAL_QUANTITY, INVALID_QUANTITIES,
    OTHER_ACCOUNT, PRODUCT, VALID_QUANTITIES,
)
from tests.pages.accounts import LoginPage
from tests.pages.pantry import PantryPage


@pytest.fixture
def product(transactional_db):
    return Product.objects.create(**PRODUCT)


@pytest.fixture
def pantry_page(driver, app_url, account):
    login = LoginPage(driver, app_url)
    login.login(ACCOUNT["username"], ACCOUNT["password"])
    assert login.is_logged_in(ACCOUNT["username"])
    return PantryPage(driver, app_url)


@pytest.fixture
def stock(account, product):
    return PantryItem.objects.create(
        user=account, product=product,
        quantity=Decimal(INITIAL_QUANTITY), unit=product.default_unit,
    )


def test_tc11_add_product(pantry_page, product, account):
    pantry_page.add(product.pk, INITIAL_QUANTITY)
    assert pantry_page.quantity(product.name) == "150g"
    item = PantryItem.objects.get(user=account, product=product)
    assert item.quantity == Decimal(INITIAL_QUANTITY)
    assert item.unit == product.default_unit


def test_tc12_add_existing(pantry_page, stock):
    pantry_page.add(stock.product_id, ADDED_QUANTITY)
    assert pantry_page.quantity(stock.product.name) == "200g"
    assert PantryItem.objects.filter(
        user=stock.user, product=stock.product,
    ).count() == 1
    stock.refresh_from_db()
    assert stock.quantity == Decimal("200")


def test_tc13_edit_quantity(pantry_page, stock):
    pantry_page.open("/pantry/")
    pantry_page.row(stock.product.name).find_element(
        "css selector", "a[href$='/edit/']",
    ).click()
    assert pantry_page.product_is_locked()
    pantry_page.fill("quantity", EDITED_QUANTITY)
    pantry_page.submit()
    assert pantry_page.quantity(stock.product.name) == "80g"
    stock.refresh_from_db()
    assert stock.quantity == Decimal(EDITED_QUANTITY)


@pytest.mark.parametrize(
    "quantity", INVALID_QUANTITIES,
    ids=["TC14-negative", "TC15-zero", "TC16-precision",
         "TC17-empty", "TC18-overflow"],
)
def test_invalid_quantity(pantry_page, product, quantity, account):
    assert pantry_page.invalid_quantity(product.pk, quantity)
    assert urlparse(pantry_page.driver.current_url).path == "/pantry/add/"
    assert not PantryItem.objects.filter(
        user=account, product=product,
    ).exists()


@pytest.mark.parametrize(
    "quantity", VALID_QUANTITIES,
    ids=["TC19-minimum", "TC20-maximum"],
)
def test_valid_quantity_boundary(pantry_page, product, quantity, account):
    pantry_page.add(product.pk, quantity)
    assert pantry_page.quantity(product.name) == quantity + "g"
    assert PantryItem.objects.get(
        user=account, product=product,
    ).quantity == Decimal(quantity)


def test_tc21_cancel_delete(pantry_page, stock):
    pantry_page.open("/pantry/")
    pantry_page.delete(stock.product.name, confirm=False)
    assert pantry_page.quantity(stock.product.name) == "150g"
    assert PantryItem.objects.filter(pk=stock.pk).exists()


def test_tc22_confirm_delete(pantry_page, stock):
    pantry_page.open("/pantry/")
    pantry_page.delete(stock.product.name, confirm=True)
    assert "Twoja lodówka jest pusta" in pantry_page.driver.find_element(
        "id", "content",
    ).text
    assert not PantryItem.objects.filter(pk=stock.pk).exists()
    assert Product.objects.filter(pk=stock.product_id).exists()


def test_tc23_empty_pantry(pantry_page):
    pantry_page.open("/pantry/")
    assert "Twoja lodówka jest pusta" in pantry_page.driver.find_element(
        "id", "content",
    ).text


def test_tc24_account_isolation(pantry_page, product, account):
    other = get_user_model().objects.create_user(**OTHER_ACCOUNT)
    PantryItem.objects.create(
        user=other, product=product, quantity=Decimal("300"), unit="g",
    )
    pantry_page.open("/pantry/")
    content = pantry_page.driver.find_element("id", "content").text
    assert "Twoja lodówka jest pusta" in content
    assert product.name not in content
