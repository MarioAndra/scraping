import os
import time
import datetime
import random
from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import NoSuchElementException, TimeoutException, WebDriverException, ElementClickInterceptedException, StaleElementReferenceException
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.firefox.service import Service as FirefoxService
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.firefox import GeckoDriverManager
import undetected_chromedriver as uc
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Load environment variables
load_dotenv()

# Configuration
KEYWORD = os.getenv('keyword', '盗難車追跡')
TARGET_WEBSITE = os.getenv('website', 'yahoo.co.jp')
DELAY_MINUTES = int(os.getenv('delay', 1))
REPEAT_COUNT = int(os.getenv('repeat', 3))
BROWSER = os.getenv('browser', 'chromium').lower()
SEARCH_ENGINE = os.getenv('engine', 'yahoo').lower()

from pg_utils import log_search, log_visit

# Setup webdriver
def setup_driver(browser_choice):
    if browser_choice in ['chrome', 'chromium']:
        try:
            options = uc.ChromeOptions()
            options.add_argument("--headless")
            options.add_argument("--disable-extensions")
            options.add_argument("--disable-popup-blocking")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--window-size=1920,1080")
            driver = uc.Chrome(options=options, use_subprocess=True)
            return driver
        except Exception as e:
            print(f"Failed to initialize Chrome with undetected_chromedriver: {e}")
            print("Falling back to Firefox...")
            options = FirefoxOptions()
            options.add_argument("--headless")
            options.add_argument("--window-size=1920,1080")
            service = FirefoxService(GeckoDriverManager().install())
            driver = webdriver.Firefox(service=service, options=options)
            return driver
    elif browser_choice == 'firefox':
        options = FirefoxOptions()
        options.add_argument("--headless")
        options.add_argument("--window-size=1920,1080")
        service = FirefoxService(GeckoDriverManager().install())
        driver = webdriver.Firefox(service=service, options=options)
        return driver
    else:
        raise ValueError(f"Unsupported browser: {browser_choice}")

# Search function
def perform_search(driver, keyword, search_engine):
    if search_engine == 'yahoo':
        driver.get("https://search.yahoo.co.jp/")
        search_box = driver.find_element(By.NAME, "p")
    elif search_engine == 'google':
        driver.get("https://www.google.com/")
        search_box = driver.find_element(By.NAME, "q")
    elif search_engine == 'bing':
        driver.get("https://www.bing.com/")
        search_box = driver.find_element(By.NAME, "q")
    else:
        raise ValueError(f"Unsupported search engine: {search_engine}")

    search_box.send_keys(keyword)
    search_box.send_keys(Keys.RETURN)

    print(f"Searching for '{keyword}' on {search_engine}...")
    time.sleep(3)

# Find target website (collect ALL pages)
def find_target_website(driver, target_website, search_engine):
    target_links = []
    page = 1

    while True:
        print(f"Scanning page {page} for {target_website}...")

        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2)

        links = driver.find_elements(By.XPATH, "//a[@href]")
        for link in links:
            href = link.get_attribute("href")
            if href and target_website in href:
                # نتأكد ما نكرر نفس الرابط
                if not any(url == href for _, url in target_links):
                    target_links.append((link, href))
                    print(f"Found target website: {href}")

        # حاول تروح للصفحة التالية
        try:
            if search_engine == 'yahoo':
                next_button = driver.find_element(By.XPATH, "//a[span[text()='次へ']]")
            elif search_engine == 'google':
                next_button = driver.find_element(By.ID, "pnnext")
            elif search_engine == 'bing':
                next_button = driver.find_element(By.XPATH, "//a[@title='Next page']")
            else:
                break

            next_button.click()
            page += 1
            time.sleep(3)

        except NoSuchElementException:
            print("No more pages or next button not found. Stopping search.")
            break

    return target_links

# Visit website (scroll + wait for data load)
def visit_website(driver, link_element, url, search_id):
    try:
        # Try to make element clickable first
        WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, f"//a[@href='{url}']"))
        )
        
        # Try JavaScript click if normal click fails
        try:
            link_element.click()
        except (ElementClickInterceptedException, StaleElementReferenceException):
            driver.execute_script("arguments[0].click();", link_element)
        
        start_time = time.time()

        # Wait for page load
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
        print(f"Opened {url}, waiting for content to load...")
        time.sleep(5)

        # Progressive scroll with dynamic wait
        scroll_height = driver.execute_script("return document.body.scrollHeight")
        current_position = 0
        while current_position < scroll_height:
            driver.execute_script(f"window.scrollTo(0, {current_position});")
            time.sleep(random.uniform(1, 3))
            current_position += 500
            new_height = driver.execute_script("return document.body.scrollHeight")
            if new_height > scroll_height:
                scroll_height = new_height

        time.sleep(5)

        duration = int(time.time() - start_time)
        log_visit(search_id, url, "success", duration)
        print(f"Successfully visited and browsed {url} for {duration} seconds")

        driver.back()
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
        time.sleep(3)
        return True

    except ElementClickInterceptedException as e:
        error_details = "Element was intercepted by another element"
        log_visit(search_id, url, "failed", 0, "click_intercepted", error_details)
        print(f"Failed to click {url}: {error_details}")
        return False
    except TimeoutException as e:
        error_details = "Page load timeout"
        log_visit(search_id, url, "failed", 0, "timeout", error_details)
        print(f"Timeout while loading {url}: {error_details}")
        return False
    except WebDriverException as e:
        error_details = str(e)
        log_visit(search_id, url, "failed", 0, "webdriver_error", error_details)
        print(f"WebDriver error for {url}: {error_details}")
        return False
    except Exception as e:
        error_details = str(e)
        log_visit(search_id, url, "failed", 0, "unknown_error", error_details)
        print(f"Unexpected error for {url}: {error_details}")
        return False

# Main scraper
def run_scraper():
    successful_visits = 0

    for attempt in range(1, REPEAT_COUNT + 1):
        print(f"\n--- Attempt {attempt} of {REPEAT_COUNT} ---")

        try:
            driver = setup_driver(BROWSER)
            search_id = log_search(KEYWORD, TARGET_WEBSITE, SEARCH_ENGINE, BROWSER, "started", f"Attempt {attempt} of {REPEAT_COUNT}")
        except Exception as e:
            log_search(KEYWORD, TARGET_WEBSITE, SEARCH_ENGINE, BROWSER, "failed", f"Driver setup failed: {str(e)}")
            print(f"Failed to setup driver: {str(e)}")
            continue

        try:
            perform_search(driver, KEYWORD, SEARCH_ENGINE)
            target_links = find_target_website(driver, TARGET_WEBSITE, SEARCH_ENGINE)

            if not target_links:
                log_search(KEYWORD, TARGET_WEBSITE, SEARCH_ENGINE, BROWSER, "failed", "Target website not found in search results")
                print(f"Target website {TARGET_WEBSITE} not found in search results.")
                driver.quit()
                continue

            # visit all found links
            for link_element, url in target_links:
                success = visit_website(driver, link_element, url, search_id)
                if success:
                    successful_visits += 1

            log_search(KEYWORD, TARGET_WEBSITE, SEARCH_ENGINE, BROWSER, "completed", f"Visited {len(target_links)} links successfully")

            print(f"Waiting for {DELAY_MINUTES} minutes before next attempt...")
            time.sleep(DELAY_MINUTES * 60)

        except Exception as e:
            log_search(KEYWORD, TARGET_WEBSITE, SEARCH_ENGINE, BROWSER, "failed", f"Unexpected error: {str(e)}")
            print(f"An error occurred: {str(e)}")

        finally:
            driver.quit()

    print(f"\n--- Scraping Complete ---")
    print(f"Successful visits: {successful_visits} out of {REPEAT_COUNT} attempts")

if __name__ == "__main__":
    from pg_setup import setup_database
    setup_database()
    run_scraper()
