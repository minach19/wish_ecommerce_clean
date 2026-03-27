import os
import threading
import uuid

import pytest
from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from werkzeug.serving import make_server


@pytest.fixture
def live_server(app):
    server = make_server("127.0.0.1", 0, app)
    port = server.socket.getsockname()[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        thread.join(timeout=5)


@pytest.fixture
def browser():
    if os.getenv("RUN_SELENIUM", "0") != "1":
        pytest.skip("Set RUN_SELENIUM=1 to run Selenium tests.")

    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1400,1000")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")

    try:
        driver = webdriver.Chrome(options=options)
    except WebDriverException as exc:
        pytest.skip(f"Chrome WebDriver is not available: {exc}")

    try:
        yield driver
    finally:
        driver.quit()


@pytest.mark.selenium
def test_login_page_displays_main_form_elements(live_server, browser):
    browser.get(f"{live_server}/login")

    assert "Wish | Login" in browser.title
    assert browser.find_element(By.ID, "email").is_displayed()
    assert browser.find_element(By.ID, "password").is_displayed()
    submit_button = browser.find_element(By.CSS_SELECTOR, ".login_form .login_btn")
    assert submit_button.is_displayed()
    assert submit_button.text.strip().lower() == "sign in"


@pytest.mark.selenium
def test_login_form_authenticates_and_redirects_to_home(live_server, browser, sample_user):
    browser.get(f"{live_server}/login")

    browser.find_element(By.ID, "email").send_keys(sample_user.email)
    browser.find_element(By.ID, "password").send_keys("secret")
    browser.find_element(By.CSS_SELECTOR, ".login_form .login_btn").click()

    wait = WebDriverWait(browser, 10)
    wait.until(EC.url_to_be(f"{live_server}/"))
    success_flash = wait.until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, ".global-flash-container .alert"))
    )

    assert browser.current_url == f"{live_server}/"
    assert "welcome back" in success_flash.text.strip().lower()


@pytest.mark.selenium
def test_register_form_creates_account_and_redirects_to_home(live_server, browser):
    browser.get(f"{live_server}/register")

    unique_email = f"selenium-{uuid.uuid4().hex[:8]}@example.com"
    browser.find_element(By.ID, "full_name").send_keys("Selenium User")
    browser.find_element(By.ID, "email").send_keys(unique_email)
    browser.find_element(By.ID, "password").send_keys("test1!")
    browser.find_element(By.ID, "confirm_password").send_keys("test1!")
    browser.find_element(By.CSS_SELECTOR, "input[name='terms']").click()
    browser.find_element(By.CSS_SELECTOR, ".register-form button[type='submit']").click()

    wait = WebDriverWait(browser, 10)
    wait.until(EC.url_to_be(f"{live_server}/"))
    success_flash = wait.until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, ".global-flash-container .alert"))
    )

    assert browser.current_url == f"{live_server}/"
    assert "account created successfully" in success_flash.text.strip().lower()


@pytest.mark.selenium
def test_add_to_cart_updates_cart_badge(live_server, browser, sample_user, sample_product):
    browser.get(f"{live_server}/login")

    browser.find_element(By.ID, "email").send_keys(sample_user.email)
    browser.find_element(By.ID, "password").send_keys("secret")
    browser.find_element(By.CSS_SELECTOR, ".login_form .login_btn").click()

    wait = WebDriverWait(browser, 10)
    wait.until(EC.url_to_be(f"{live_server}/"))

    cart_badge = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".cart_num")))
    assert cart_badge.text.strip() == "0"

    add_to_cart_button = wait.until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, f".js-add-to-cart[data-product-id='{sample_product.id}']"))
    )
    add_to_cart_button.click()

    wait.until(lambda driver: driver.find_element(By.CSS_SELECTOR, ".cart_num").text.strip() == "1")
    assert browser.find_element(By.CSS_SELECTOR, ".cart_num").text.strip() == "1"
