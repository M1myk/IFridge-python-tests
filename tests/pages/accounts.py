"""Obiekty stron kont; asercje biznesowe pozostają w testach."""
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


class AccountPage:
    def __init__(self, driver, base_url):
        self.driver = driver
        self.base_url = base_url
        self.wait = WebDriverWait(driver, 10)

    def open(self, path):
        self.driver.get(self.base_url + path)
        self.wait.until(EC.visibility_of_element_located((By.ID, "content")))
        return self

    def document_id(self):
        return self.driver.execute_script("return performance.timeOrigin;")

    def wait_for_navigation(self, previous_document):
        self.wait.until(lambda driver: driver.execute_script(
            "return performance.timeOrigin !== arguments[0] "
            "&& document.readyState === 'complete';",
            previous_document,
        ))
        self.wait.until(EC.visibility_of_element_located((By.ID, "content")))

    def fill(self, name, value):
        field = self.wait.until(EC.visibility_of_element_located(
            (By.ID, "id_" + name)))
        field.clear()
        field.send_keys(value)

    def submit(self):
        button = self.wait.until(EC.element_to_be_clickable(
            (By.CSS_SELECTOR, "main form button[type='submit']")))
        previous_document = self.document_id()
        button.click()
        self.wait_for_navigation(previous_document)

    def errors(self):
        return self.wait.until(EC.visibility_of_element_located(
            (By.CSS_SELECTOR, "main .errorlist"))).text

    def is_logged_in(self, username):
        self.wait.until(EC.visibility_of_element_located(
            (By.CSS_SELECTOR, "nav form[action='/accounts/logout/']")))
        name = self.driver.find_element(By.CSS_SELECTOR, "nav span").text
        return name == username

    def logout(self):
        self.driver.find_element(
            By.CSS_SELECTOR,
            "nav form[action='/accounts/logout/'] button",
        ).click()
        self.wait.until(EC.url_contains("/accounts/login/"))


class LoginPage(AccountPage):
    def login(self, username, password):
        self.open("/accounts/login/")
        self.fill("username", username)
        self.fill("password", password)
        self.submit()


class RegisterPage(AccountPage):
    def register(self, username, email, password, confirmation=None):
        self.open("/accounts/register/")
        self.fill("username", username)
        self.fill("email", email)
        self.fill("password1", password)
        repeated = password if confirmation is None else confirmation
        self.fill("password2", repeated)
        self.submit()
