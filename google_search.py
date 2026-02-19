import os
import sys
import time
import random
import base64
import pandas as pd
from urllib.parse import urlparse, parse_qs,quote
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
import undetected_chromedriver as uc
from sqlalchemy import create_engine
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import pyautogui
from pyclick import HumanClicker
hc = HumanClicker()


db_202= create_engine("mysql://Shraddha:%s@192.168.0.202:3306/Rera_Listing_Data"% quote("Shraddha@2026"))

# -------------------------------
# Decode Bing redirect URLs
# -------------------------------
def get_real_bing_url(bing_url):
    parsed = urlparse(bing_url)
    qs = parse_qs(parsed.query)

    if "u" not in qs:
        return bing_url

    encoded_url = qs["u"][0]

    # Bing prefixes with "a1"
    if encoded_url.startswith("a1"):
        encoded_url = encoded_url[2:]

    # Fix Base64 padding
    padding = '=' * (-len(encoded_url) % 4)
    encoded_url += padding

    try:
        decoded = base64.b64decode(encoded_url).decode("utf-8")
        return decoded
    except Exception as e:
        print("Decode failed:", e)
        return bing_url

# -------------------------------
# Human-like scrolling
# -------------------------------
def human_scroll(driver):
    page_height = driver.execute_script("return document.body.scrollHeight")
    current_position = 0

    while current_position < page_height:
        scroll_step = random.randint(200, 600)
        driver.execute_script(f"window.scrollBy(0, {scroll_step});")
        current_position += scroll_step

        time.sleep(random.uniform(0.5, 2.0))

        if random.random() < 0.3:  # stop early sometimes
            break

    if random.random() < 0.4:  # scroll back up sometimes
        driver.execute_script("window.scrollBy(0, -300);")
        time.sleep(random.uniform(0.5, 1.5))

# -------------------------------
# mimic human click and type behavior
# -------------------------------

def click_and_type(driver, query):
    try:
        search_box = WebDriverWait(driver, 10).until(
            EC.visibility_of_element_located((By.NAME, "q"))
        )

        location = search_box.location_once_scrolled_into_view
        size = search_box.size

        x = location['x'] + random.randint(5, size['width'] - 5)
        y = location['y'] + random.randint(5, size['height'] - 5)

        # Add browser offset if using OS-level click
        browser_x = driver.execute_script("return window.screenX")
        browser_y = driver.execute_script("return window.screenY")

        real_x = browser_x + x
        real_y = browser_y + y

        hc.move((real_x, real_y), random.uniform(0.7, 1.6))
        hc.click()

        time.sleep(random.uniform(0.5, 1.2))

        search_box.clear()
        pyautogui.typewrite(query, interval=random.uniform(0.1, 0.3))
        pyautogui.press('enter')
        # search_box.send_keys(query)
        # search_box.send_keys(Keys.RETURN)

    except Exception as e:
        print("Click+Type failed:", e)

#-------------------------------
# Initialize WebDriver with random profile/incognito
#-------------------------------
def get_driver():
    options = uc.ChromeOptions()
    #options.add_argument("--start-maximized")
    options.add_argument("--start-fullscreen")

    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--lang=en-IN")

    # Randomly choose between normal mode and incognito
    if random.choice([True, False]):
        print("Launching in NORMAL user mode...")
        # Use your default Chrome profile
        # options.add_argument("--user-data-dir=C:/Users/pc/AppData/Local/Google/Chrome/User Data")
        # options.add_argument("--profile-directory=Default")
    else:
        print("Launching in INCOGNITO mode...")
        options.add_argument("--incognito")

    # Match your installed Chrome version (144 in your case)
    driver = uc.Chrome(options=options, version_main=144)
    return driver

# -------------------------------
# Main scraping loop
# -------------------------------
def main(driver, input_df):
    # initialize counters for restart logic
    counter = 0
    batch_size = 400 + random.randint(-30, 30)

    try:
        accept_btn = driver.find_element(By.XPATH, "//button[contains(text(),'I agree')]")
        accept_btn.click()
        time.sleep(random.uniform(2, 10))
    except:
        pass

    for index, row in input_df.iterrows():
        counter += 1   # increment each query

        # --- restart logic ---
        if counter >= batch_size:
            print(f"Restarting browser after {counter} queries...")
            driver.quit()
            driver = get_driver()  # relaunch UC
            driver.get("https://www.bing.com")
            time.sleep(random.uniform(3, 6))

            # reset counter and pick a new batch size
            counter = 0
            batch_size = 400 + random.randint(-30, 30)

        # --- noise queries ---
        if index % random.randint(3, 5) == 0:
            noise_query = random.choice([
                "weather in mumbai",
                "gold price today india",
                "cricket score",
                "news headlines"
            ])
            click_and_type(driver, noise_query)

            # search_box = driver.find_element(By.NAME, "q")
            # search_box.clear()
            # search_box.send_keys(noise_query)
            # search_box.send_keys(Keys.RETURN)
            # time.sleep(random.uniform(5, 10))

        # --- RERA queries ---
        try:
            rera_id = row['projectReraId']
            project_name = row['projectName']

            query = f"{rera_id } {project_name}"
            click_and_type(driver, query)
            time.sleep(random.uniform(2, 5))
            # search_box = driver.find_element(By.NAME, "q")
            # search_box.clear()
            # search_box.send_keys(query)
            # search_box.send_keys(Keys.RETURN)
            # time.sleep(random.uniform(3, 10))

            print("Searching for:", query)

            action_type = random.choice(["full", "partial", "none"])
            if action_type == "full":
                human_scroll(driver)
            elif action_type == "partial":
                driver.execute_script("window.scrollBy(0, 800);")
                time.sleep(random.uniform(1, 3))

            print("Current URL:", driver.current_url)

            # Collect search results
            result_links = []
            results = driver.find_elements(By.XPATH, "//li[@class='b_algo']")
            for res in results:
                try:
                    link = res.find_element(By.XPATH, ".//h2/a").get_attribute("href")
                    result_links.append(link)
                except:
                    pass

            decoded_links = [get_real_bing_url(x) for x in result_links]
            housing_link = next((url for url in decoded_links if "housing.com" in url), None)

            info = [{
                'referenceReraId': rera_id,
                'project_name': project_name,
                'housing_link': housing_link,
            }]

            df = pd.DataFrame(info)
            df.to_sql('tbl_bing_search2', con=db_202, if_exists='append', index=False)

            time.sleep(random.uniform(5, 10))

        except Exception as e:
            print(e)

# -------------------------------
# Entry point
# -------------------------------
if __name__ == '__main__':
    try:
        start = 0
        end = 7852-1

        # UC Chrome options
        # options = uc.ChromeOptions()
        # options.add_argument("--start-maximized")
        # options.add_argument("--disable-blink-features=AutomationControlled")
        # options.add_argument("--lang=en-IN")

        # Match your installed Chrome version (144 in your case)
        # driver = uc.Chrome(options=options, version_main=144)

        driver = get_driver()
        driver.get("https://www.bing.com/")
        time.sleep(random.uniform(5, 10))

        input_df = pd.read_sql(
            f'select projectReraId, projectName from tbl_input_rera_listing '
            f'where status is NULL and genId between {start} and {end}',
            con=db_202
        )

        main(driver, input_df)

    except Exception as e:
        print(e)