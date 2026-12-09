from pathlib import Path

import pytest
import pytest_html
from django.contrib.auth import get_user_model
from selenium import webdriver

from tests.data.accounts import ACCOUNT


def pytest_addoption(parser):
    parser.addoption(
        "--headed", action="store_true", help="Pokaż okno Chrome",
    )


@pytest.fixture
def driver(request):
    options = webdriver.ChromeOptions()
    if not request.config.getoption("--headed"):
        options.add_argument("--headless=new")
    options.add_argument("--window-size=1440,1000")
    browser = webdriver.Chrome(options=options)
    browser.set_page_load_timeout(30)
    yield browser
    browser.quit()


@pytest.fixture
def app_url(live_server):
    return live_server.url


@pytest.fixture
def account(transactional_db):
    return get_user_model().objects.create_user(**ACCOUNT)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    browser = item.funcargs.get("driver")
    if report.failed and browser is not None:
        directory = Path(__file__).parent / "screenshots"
        directory.mkdir(exist_ok=True)
        name = "".join(
            c if c.isalnum() or c in "-_" else "_" for c in item.name
        )
        try:
            path = directory / (name + "_" + report.when + ".png")
            browser.save_screenshot(str(path))
            extras = getattr(report, "extras", [])
            encoded = browser.get_screenshot_as_base64()
            extras.append(pytest_html.extras.png(encoded))
            report.extras = extras
        except Exception as error:
            report.sections.append(("Screenshot error", str(error)))
