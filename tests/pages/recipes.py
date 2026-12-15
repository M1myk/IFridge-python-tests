from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select

from tests.pages.accounts import AccountPage


class RecipesPage(AccountPage):
    def search(self, category="", time_filter=""):
        self.open("/recipes/")
        Select(self.driver.find_element(By.ID, "id_category")).select_by_value(
            category,
        )
        Select(self.driver.find_element(
            By.ID, "id_time_filter",
        )).select_by_value(time_filter)
        previous_document = self.document_id()
        self.driver.find_element(
            By.CSS_SELECTOR,
            "#recipe-search-form button:not([formmethod])",
        ).click()
        self.wait_for_navigation(previous_document)

    def titles(self):
        return [element.text for element in self.driver.find_elements(
            By.CSS_SELECTOR, "main .recipe-card h3",
        )]

    def card(self, title):
        return self.wait.until(lambda driver: next(
            (card for card in driver.find_elements(
                By.CSS_SELECTOR, "main .recipe-card",
            ) if card.find_element(By.CSS_SELECTOR, "h3").text == title),
            False,
        ))

    def details(self, title):
        card = self.card(title)
        card.find_element(By.CSS_SELECTOR, "summary").click()
        steps = card.find_element(By.CSS_SELECTOR, "details ol")
        return self.wait.until(EC.visibility_of(steps)).text

    def change_favorite(self, title):
        previous_document = self.document_id()
        self.card(title).find_element(By.CSS_SELECTOR, "form button").click()
        self.wait_for_navigation(previous_document)

    def start_generation(self):
        # Zapis stanu po submit, przed przejściem na odpowiedź POST.
        self.driver.execute_script(
            "sessionStorage.removeItem('generation-state');"
            "document.getElementById('recipe-search-form').addEventListener("
            "'submit', () => sessionStorage.setItem('generation-state',"
            "JSON.stringify({"
            "open: document.getElementById('generation-loading').open,"
            "disabled: Array.from(document.querySelectorAll("
            "'#recipe-search-form button')).every(button => button.disabled)"
            "})), {once: true});",
        )
        previous_document = self.document_id()
        self.wait.until(EC.element_to_be_clickable((
            By.CSS_SELECTOR, "#recipe-search-form button[formmethod=post]",
        ))).click()
        self.wait_for_navigation(previous_document)
        return self.driver.execute_script(
            "return JSON.parse(sessionStorage.getItem('generation-state'));",
        )

    def buttons_disabled(self):
        buttons = self.driver.find_elements(
            By.CSS_SELECTOR, "#recipe-search-form button",
        )
        return bool(buttons) and all(not item.is_enabled() for item in buttons)
