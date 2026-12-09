from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select

from tests.pages.accounts import AccountPage


class PantryPage(AccountPage):
    def add(self, product_id, quantity):
        self.open("/pantry/")
        self.driver.find_element(
            By.CSS_SELECTOR, "main a[href='/pantry/add/']",
        ).click()
        field = self.wait.until(EC.visibility_of_element_located(
            (By.ID, "id_product")))
        Select(field).select_by_value(str(product_id))
        self.fill("quantity", quantity)
        self.submit()

    def row(self, name):
        return self.wait.until(lambda driver: next(
            (row for row in driver.find_elements(
                By.CSS_SELECTOR, "main tbody tr",
            ) if row.find_element(By.CSS_SELECTOR, "th").text == name),
            False,
        ))

    def quantity(self, name):
        value = self.row(name).find_element(By.CSS_SELECTOR, "td").text
        return value.replace("\u00a0", "").replace(" ", "").replace(",", ".")

    def edit(self, name, quantity):
        self.row(name).find_element(
            By.CSS_SELECTOR, "a[href$='/edit/']",
        ).click()
        self.fill("quantity", quantity)
        self.submit()

    def delete(self, name, confirm):
        self.row(name).find_element(
            By.CSS_SELECTOR, "a[href$='/delete/']",
        ).click()
        self.wait.until(EC.visibility_of_element_located(
            (By.CSS_SELECTOR, "main form")))
        if confirm:
            self.submit()
        else:
            self.driver.find_element(
                By.CSS_SELECTOR, "main form a[href='/pantry/']",
            ).click()
            self.wait.until(EC.url_to_be(self.base_url + "/pantry/"))

    def invalid_quantity(self, product_id, quantity):
        self.open("/pantry/add/")
        Select(self.driver.find_element(By.ID, "id_product")).select_by_value(
            str(product_id),
        )
        self.fill("quantity", quantity)
        self.driver.find_element(
            By.CSS_SELECTOR, "main form button[type='submit']",
        ).click()
        return self.wait.until(lambda driver: driver.execute_script(
            "const field = document.getElementById('id_quantity');"
            "return (field && !field.validity.valid) || "
            "Array.from(document.querySelectorAll('main .errorlist'))"
            ".some(element => element.innerText.trim().length > 0);",
        ))

    def product_is_locked(self):
        return not self.driver.find_element(By.ID, "id_product").is_enabled()
