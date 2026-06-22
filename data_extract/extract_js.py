import os
import re
import time
import platform
import unicodedata
import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
import chromedriver_autoinstaller

# --- Chrome setup ---
def make_driver():
    chromedriver_autoinstaller.install()
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--log-level=3")          # suppress Chrome console logs
    options.add_argument("--silent")
    options.add_argument("--disable-extensions")
    options.add_experimental_option("excludeSwitches", ["enable-logging"])  # hides DevTools warning
    # Keep the service (chromedriver.exe) window hidden
    svc = Service(service_log_path=os.devnull)
    if platform.system() == "Windows":
        from subprocess import CREATE_NO_WINDOW
        svc.creation_flags = CREATE_NO_WINDOW
    return webdriver.Chrome(options=options, service=svc)


# --- Phone cleaning ---
def clean_phones(phone_matches: list) -> list:
    cleaned = []
    for p in phone_matches:
        digits = re.sub(r'\D', '', p)
        if digits.startswith("91") and len(digits) == 12:
            digits = digits[2:]
        elif digits.startswith("0") and len(digits) == 11:
            digits = digits[1:]
        if len(digits) == 10:
            cleaned.append(digits)
    return list(set(cleaned))


# --- Fast scrape (requests + BS4) ---
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

def ext_data_fast(url):
    resp = requests.get(url, headers=HEADERS, timeout=10)
    soup = BeautifulSoup(resp.text, "lxml")
    text = unicodedata.normalize('NFKC', soup.get_text(separator=" "))

    link_emails = [
        a["href"].replace("mailto:", "").strip()
        for a in soup.find_all("a", href=True)
        if "mailto:" in a["href"]
    ]
    text_emails = re.findall(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+', text)
    emails = list(set(link_emails + text_emails))
    phones = clean_phones(re.findall(r'\+?\d[\d\s\-\(\)]{7,}', text))
    return phones, emails


# --- Selenium fallback (JS-heavy pages) ---
def ext_data_selenium(url):
    driver = make_driver()
    try:
        driver.set_page_load_timeout(15)
        driver.get(url)
        driver.implicitly_wait(5)
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(1)
        raw     = driver.execute_script("return document.body.innerText;")
        content = unicodedata.normalize('NFKC', raw)

        hrefs       = driver.execute_script("return Array.from(document.links).map(a => a.href);")
        link_emails = [h.replace("mailto:", "").strip() for h in hrefs if "mailto:" in h]
        text_emails = re.findall(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+', content)
        emails  = list(set(link_emails + text_emails))
        phones  = clean_phones(re.findall(r'\+?\d[\d\s\-\(\)]{7,}', content))
        return phones, emails
    except Exception as e:
        print(f"  [!] Selenium error on {url}: {type(e).__name__}")
        return [], []
    finally:
        driver.quit()


# --- Smart scraper: fast first, Selenium fallback ---
def ext_data(url):
    try:
        phones, emails = ext_data_fast(url)
        if not phones and not emails:
            phones, emails = ext_data_selenium(url)
        return phones, emails
    except Exception:
        return ext_data_selenium(url)