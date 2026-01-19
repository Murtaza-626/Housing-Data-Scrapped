from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
import requests
import pandas as pd
import time

headers = {
"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
"(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
"Accept-Language": "en-US,en;q=0.9",
"Referer": "https://www.zameen.com/",
"Connection": "keep-alive",
}


options = Options()
options.add_argument("--disable-gpu")
options.add_argument("--no-sandbox")
options.add_argument("--disable-gpu")
options.add_argument("--disable-software-rasterizer")
options.add_argument("--headless")  

driver = webdriver.Chrome(options=options)
# Home page
url = 'https://www.zameen.com' 
driver.get(url)
dropdowns = driver.find_elements(By.CSS_SELECTOR, 'path.cls-1') 
time.sleep(5)
city = dropdowns[0].click()

# Click on Lahore:
lahore = driver.find_element(By.CSS_SELECTOR, "button[aria-label='Lahore']")
lahore.click()
time.sleep(5)

location_input = driver.find_element(By.CSS_SELECTOR, 'input.c5ccf0e1')
time.sleep(5)

# Click on Find:
find = driver.find_element(By.CSS_SELECTOR, "a[aria-label='Find button']")
find.click()

#Scrape Each Property with Requests + BS4 
def scrape_property(url):
    features_cleaned = {}
    try:
        r = requests.get(url, headers=headers)
        if r.status_code != 200:
            print(f"Failed to load {url}")
            return None

        soup = BeautifulSoup(r.text, "html.parser")

        # Extract main details
        details = soup.select('ul[aria-label="Property details"] li')
        features = {}
        for item in details:
            key = item.select_one("span.ed0db22a")
            value = item.select_one("span._2fdf7fc5")
            if key and value:
                features[key.text.strip()] = value.text.strip()

        # Clean only required keys
        required_keys = {
            "Location": "Location",
            "Type": "Property Type",
            "Bedroom(s)": "Bedrooms",
            "Bath(s)": "Bathrooms",
            "Area": "Area Size",
            "Price": "Price"
        }

        for key, label in required_keys.items():
            value = features.get(key, "N/A")
            features_cleaned[label] = " ".join(value.split()) if isinstance(value, str) else value

        # Amenities/Additional features:
        amenities_list = soup.select("ul._3efd3392 li")
        amenities = [a.get_text(strip=True) for a in amenities_list]

        additional_features = {
            "Built in year": "Built in year",
            "Parking Spaces": "Parking Spaces",
            "Floors": "Floors",
            "Kitchens": "Kitchens",
            "Furnished": "Furnished",
            "Electricity Backup": "Electricity Backup"
        }

        for feature in additional_features:
            match = [f for f in amenities if feature in f]
            if match:
                if ":" in match[0]:
                    features_cleaned[feature] = match[0].split(":", 1)[1].strip()
                else:
                    features_cleaned[feature] = "Available"
            else:
                features_cleaned[feature] = "Not Available"

        return features_cleaned

    except Exception as e:
        print(f"Error scraping {url}: {e}")
        return None


# Collecting links using Selenium
def scrape_page(page_url):
    driver.get(page_url)
    try:
        houses = WebDriverWait(driver, 10).until(
            EC.presence_of_all_elements_located((By.CSS_SELECTOR, 'article._5b98ebdf a.d870ae17'))
        )
    except:
        return []

    links = [house.get_attribute("href") for house in houses]
    data_batch = []
    for link in links:
        # Parsing links to scrap property function to extract properties
        data = scrape_property(link)
        if data:
            data_batch.append(data)
        time.sleep(1)  # polite delay

    return data_batch


# Main Part:
homes_url = "https://www.zameen.com/Homes/Lahore-1-"
all_properties_data = []
for page in range(1, 101):  # scrapping 100 pages
    page_url = f"{homes_url}{page}.html"
    print(f"Scraping page {page}...")
    batch = scrape_page(page_url)
    all_properties_data.extend(batch)

    # saving every 10 pages to avoid losing data if script crashes
    if page % 10 == 0:
        pd.DataFrame(all_properties_data).to_csv("Properties.csv", index=False)