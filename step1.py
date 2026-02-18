# -------------------------------
# 1️⃣ Setup Selenium
# -------------------------------
import os
import random
import sys
from selenium import webdriver
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
import pandas as pd
import time
from urllib.parse import quote, urlparse, parse_qs
import base64

from sqlalchemy import create_engine
db_202= create_engine("mysql://Shraddha:%s@192.168.0.202:3306/Rera_Listing_Data"% quote("Shraddha@2026"))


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
    
def clear_cache_and_cookies(driver):
    driver.delete_all_cookies()
    if isinstance(driver, webdriver.Chrome):
        driver.execute_cdp_cmd('Network.clearBrowserCache', {})

bing_website = "https://www.bing.com/"


def main(driver,input_df):

    # Accept cookies if prompted
    try:
        accept_btn = driver.find_element(By.XPATH, "//button[contains(text(),'I agree')]")
        accept_btn.click()
        time.sleep(1)
    except:
        pass

    for index, row in input_df.iterrows():

        print(index)
        try:
            # Clear cookies every 15 searches
            if (index + 1) % 15 == 0:
                driver.delete_all_cookies()
                time.sleep(2)

            rera_id = row['projectReraId']
            project_name = row['projectName']

            # Enter search query
            search_box = driver.find_element(By.NAME, "q")
            search_box.clear()
            search_box.send_keys(f"{rera_id} site:housing.com")
            search_box.send_keys(Keys.RETURN)
            time.sleep(random.uniform(3, 10))

            # Get search results links
            result_links = []
            results = driver.find_elements(By.XPATH, "//li[@class='b_algo']")
            for res in results:
                try:
                    link = res.find_element(By.CLASS_NAME,'tilk').get_attribute("href")
                    result_links.append(link)
                except:
                    pass

            decoded_links = [get_real_bing_url(x) for x in result_links]
            housing_link = next(
                (url for url in decoded_links if "housing.com" in url),
                None
            )

            info = [{
                'referenceReraId': rera_id,
                'project_name': project_name,
                'housing_link': housing_link,
            }]

            # file_path = "info_link.csv"
            # file_exists = os.path.exists(file_path)

            df = pd.DataFrame(info)
            # df.to_csv(
            #     file_path,
            #     index=False,
            #     mode="a",
            #     header=not file_exists
            # )

            time.sleep(random.uniform(3, 10))
            df.to_sql('tbl_bing_search2', con=db_202, if_exists='append', index=False)

        except Exception as e:
            print(e)

if __name__=='__main__':

    try:
        # start = int(sys.argv[1])  # First command line argument
        # end = int(sys.argv[2]) 
        start = 1
        end = 7852
        # -------------------------------
        # Firefox options
        # -------------------------------
        firefox_options = Options()
        firefox_options.add_argument("--start-maximized")
        firefox_options.set_preference("general.useragent.override",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/118.0.0.0 Safari/537.36"
        )

        firefox_options.set_preference("browser.cache.disk.enable", False)
        firefox_options.set_preference("browser.cache.memory.enable", False)
        firefox_options.set_preference("browser.cache.offline.enable", False)
        firefox_options.set_preference("privacy.clearOnShutdown.cookies", True)
        firefox_options.set_preference("privacy.clearOnShutdown.cache", True)
        # Initialize Firefox driver
        driver = webdriver.Firefox(options=firefox_options)

        # -------------------------------
        # 3️⃣ Open Bing
        # -------------------------------
        driver.get(bing_website)
        time.sleep(2)

        input_df = pd.read_sql(f'select projectReraId,projectName from tbl_input_rera_listing where status is NULL and genId between {start} and {end}',con = db_202)
        main(driver,input_df)
    except Exception as e:
        print(e)
