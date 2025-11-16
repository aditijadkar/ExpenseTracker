# tests/test_full_flow.py
import os, re, time, uuid, pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

BASE_URL = "http://127.0.0.1:5000"
HEADLESS = os.getenv("HEADLESS", "true").lower() in ("1", "true", "yes")

def log(step):
    """Print readable log step to console."""
    print(f"\n🔹 {step}")

def parse_amount(txt): 
    return float(re.sub(r"[^\d.\-]", "", txt) or 0)

@pytest.fixture(scope="module")
def driver():
    opts = webdriver.ChromeOptions()
    if HEADLESS:
        opts.add_argument("--headless=new")
    opts.add_argument("--window-size=1280,900")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    service = Service(ChromeDriverManager().install())
    drv = webdriver.Chrome(service=service, options=opts)
    yield drv
    drv.quit()

def wait_for_text(driver, text, timeout=10):
    WebDriverWait(driver, timeout).until(
        EC.text_to_be_present_in_element((By.TAG_NAME, "body"), text)
    )

# ------------------------- Helper Steps ----------------------------

def register_user(driver, user, email, pwd):
    log("Step 1️: Registering new user...")
    driver.get(f"{BASE_URL}/register")
    driver.find_element(By.ID, "username").send_keys(user)
    driver.find_element(By.ID, "email").send_keys(email)
    driver.find_element(By.ID, "password").send_keys(pwd)
    driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()
    wait_for_text(driver, "Login")

def login(driver, email, pwd):
    log("Step 2️: Logging in...")
    driver.get(f"{BASE_URL}/login")
    driver.find_element(By.ID, "email").send_keys(email)
    driver.find_element(By.ID, "password").send_keys(pwd)
    driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()
    wait_for_text(driver, "Dashboard")

def get_totals(driver):
    cards = WebDriverWait(driver,10).until(
        EC.presence_of_all_elements_located((By.CSS_SELECTOR,".card .card-text"))
    )
    vals = [parse_amount(c.text) for c in cards[:2]]
    return vals[0], vals[1]

def add_txn(driver, title, amt, cat, ttype):
    log(f"Step 3: Adding {ttype.upper()} transaction: '{title}' ({amt})")
    driver.get(f"{BASE_URL}/add")
    WebDriverWait(driver,10).until(EC.presence_of_element_located((By.ID,"title")))
    driver.find_element(By.ID,"title").send_keys(title)
    driver.find_element(By.ID,"amount").send_keys(str(amt))
    driver.find_element(By.ID,"category").send_keys(cat)
    Select(driver.find_element(By.ID,"type")).select_by_value(ttype)
    driver.find_element(By.CSS_SELECTOR,"button[type='submit']").click()
    wait_for_text(driver,"Dashboard")

def open_txn_page(driver):
    driver.get(f"{BASE_URL}/transactions")
    WebDriverWait(driver,10).until(EC.presence_of_element_located((By.CSS_SELECTOR,"table.table")))

def find_txn(driver, title, retries=5):
    for _ in range(retries):
        open_txn_page(driver)
        rows = driver.find_elements(By.CSS_SELECTOR, "table.table tbody tr")
        for r in rows:
            if title.lower() in r.text.lower():
                return r
        time.sleep(1)
    return None

def edit_txn(driver, row, new_amt):
    log(f"Step 4 : Editing transaction amount to {new_amt}")
    row.find_element(By.LINK_TEXT, "Edit").click()
    wait_for_text(driver, "Edit Transaction")
    amt = driver.find_element(By.ID, "amount")
    amt.clear()
    amt.send_keys(str(new_amt))
    driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()
    wait_for_text(driver, "All Transactions")

def delete_txn(driver, row):
    log("Step 5: Deleting expense transaction...")
    row.find_element(By.CSS_SELECTOR, "button.btn-danger").click()
    try:
        WebDriverWait(driver,2).until(EC.alert_is_present())
        driver.switch_to.alert.accept()
    except:
        pass
    time.sleep(1)
    wait_for_text(driver,"All Transactions")

def take_shot(driver,name):
    os.makedirs("test_artifacts",exist_ok=True)
    path = f"test_artifacts/{name}.png"
    driver.save_screenshot(path)
    print(f" Screenshot saved: {path}")

# ----------------------- Main Test Case ----------------------------

def test_full_expense_flow(driver):
    suffix = uuid.uuid4().hex[:4]
    user = f"user_{suffix}"
    email = f"{user}@mail.com"
    pwd = "Test@1234"

    try:
        register_user(driver,user,email,pwd)
        login(driver,email,pwd)

        inc_before, exp_before = get_totals(driver)

        # Add Income
        income = f"Salary_{suffix}"
        add_txn(driver,income,1000,"Income","income")
        time.sleep(1)
        inc_after, exp_mid = get_totals(driver)
        assert inc_after >= inc_before + 1000, "Income total not updated!"
        assert find_txn(driver,income), "Income transaction not found!"

        # Add Expense
        expense = f"Groceries_{suffix}"
        add_txn(driver,expense,200,"Food","expense")
        time.sleep(1)
        inc2, exp_after = get_totals(driver)
        assert exp_after >= exp_mid + 200, "Expense total not updated!"
        assert find_txn(driver,expense), "Expense transaction not found!"

        # Edit Expense
        row_exp = find_txn(driver,expense)
        edit_txn(driver,row_exp,250)
        row_updated = find_txn(driver,expense)
        new_amt = parse_amount(row_updated.find_elements(By.TAG_NAME,"td")[1].text)
        assert new_amt == 250, "Expense edit not applied!"

        # Delete Expense
        delete_txn(driver,row_updated)
        assert find_txn(driver,expense) is None, "Expense still visible after delete!"

        # Logout
        log("Step 6: Logging out...")
        driver.find_element(By.LINK_TEXT,"Logout").click()
        wait_for_text(driver,"Login")

        log(" All steps completed successfully!")

    except Exception as e:
        take_shot(driver, f"failure_{suffix}")
        raise e
