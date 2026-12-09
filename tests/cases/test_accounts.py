from urllib.parse import parse_qs, urlparse

import pytest
from django.contrib.auth import get_user_model

from tests.data.accounts import (
    ACCOUNT, INVALID_LOGINS, NEW_ACCOUNT, PASSWORD_BOUNDARIES,
)
from tests.pages.accounts import AccountPage, LoginPage, RegisterPage


def test_tc01_registration(driver, app_url):
    page = RegisterPage(driver, app_url)
    page.register(**NEW_ACCOUNT)
    assert urlparse(driver.current_url).path == "/accounts/login/"
    content = driver.find_element("id", "content").text
    assert "Konto zostało utworzone" in content
    LoginPage(driver, app_url).login(
        NEW_ACCOUNT["username"], NEW_ACCOUNT["password"],
    )
    assert page.is_logged_in(NEW_ACCOUNT["username"])


def test_tc02_duplicate_email(driver, app_url, account):
    page = RegisterPage(driver, app_url)
    page.register(
        NEW_ACCOUNT["username"], ACCOUNT["email"], NEW_ACCOUNT["password"],
    )
    assert "email" in page.errors().lower()
    assert not get_user_model().objects.filter(
        username=NEW_ACCOUNT["username"],
    ).exists()


def test_tc03_password_mismatch(driver, app_url):
    page = RegisterPage(driver, app_url)
    page.register(**NEW_ACCOUNT, confirmation="Inne!Haslo932")
    assert page.errors()
    assert not get_user_model().objects.filter(
        username=NEW_ACCOUNT["username"],
    ).exists()


@pytest.mark.parametrize(
    "password,accepted", PASSWORD_BOUNDARIES,
    ids=["TC04-7-chars", "TC05-8-chars"],
)
def test_password_boundary(driver, app_url, password, accepted):
    page = RegisterPage(driver, app_url)
    page.register(NEW_ACCOUNT["username"], NEW_ACCOUNT["email"], password)
    exists = get_user_model().objects.filter(
        username=NEW_ACCOUNT["username"],
    ).exists()
    assert exists is accepted
    if accepted:
        assert urlparse(driver.current_url).path == "/accounts/login/"
    else:
        assert "8" in page.errors()


def test_tc06_login(driver, app_url, account):
    page = LoginPage(driver, app_url)
    page.login(ACCOUNT["username"], ACCOUNT["password"])
    assert urlparse(driver.current_url).path == "/pantry/"
    assert page.is_logged_in(ACCOUNT["username"])


@pytest.mark.parametrize(
    "username,password", INVALID_LOGINS,
    ids=["TC07-wrong-password", "TC08-unknown-user"],
)
def test_invalid_login(driver, app_url, account, username, password):
    page = LoginPage(driver, app_url)
    page.login(username, password)
    assert page.errors()
    page.open("/pantry/")
    assert urlparse(driver.current_url).path == "/accounts/login/"


def test_tc09_logout(driver, app_url, account):
    page = LoginPage(driver, app_url)
    page.login(ACCOUNT["username"], ACCOUNT["password"])
    assert page.is_logged_in(ACCOUNT["username"])
    page.logout()
    page.open("/pantry/")
    assert urlparse(driver.current_url).path == "/accounts/login/"


def test_tc10_anonymous_access(driver, app_url):
    AccountPage(driver, app_url).open("/pantry/")
    assert urlparse(driver.current_url).path == "/accounts/login/"
    query = parse_qs(urlparse(driver.current_url).query)
    assert query["next"] == ["/pantry/"]
