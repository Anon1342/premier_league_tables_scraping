import os
import logging
from fastapi import FastAPI, HTTPException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.chrome.options import Options
from selenium import webdriver
from webdriver_manager.chrome import ChromeDriverManager
import pandas as pd
import time
from lxml import html

app = FastAPI()



# Function to create a new Chrome driver instance
def create_driver():
    options = Options()
    options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--window-size=1920,1080')
    driver = webdriver.Chrome(service=ChromeService(ChromeDriverManager().install()), options=options)
    return driver

# Function to select a Premier League season and fetch table data
def fetch_premier_league_table(driver, season):
    try:
        url = 'https://www.premierleague.com/tables'
        driver.get(url)
        

        # Accept cookies
        accept_cookies = WebDriverWait(driver, 20).until(
            EC.element_to_be_clickable((By.XPATH, '//*[@id="onetrust-accept-btn-handler"]'))
        )
        accept_cookies.click()
        

        # Close the pop-up
        remove_popup = WebDriverWait(driver, 20).until(
            EC.element_to_be_clickable((By.XPATH, '//*[@id="advertClose"]'))
        )
        remove_popup.click()
        

        
        # Locate the dropdown menu using XPath
        dropdown = WebDriverWait(driver, 20).until(
            EC.element_to_be_clickable((By.XPATH, '//div[@data-dropdown-current="compSeasons"]'))
        )
        

        # Click on the dropdown to activate it
        dropdown.click()
        

        # Find all options inside the dropdown
        options = WebDriverWait(driver, 20).until(
            EC.presence_of_all_elements_located((By.XPATH, '//ul[@data-dropdown-list="compSeasons"]//li'))
        )
        
        # Iterate through options and select the one matching user input
        for option in options:
            if option.text.strip() == season:
                driver.execute_script("arguments[0].click();", option)
                time.sleep(5)  # Adjust as needed based on page load time
                break

        # Extract table data
        
        tbody = driver.find_element(By.XPATH, '//*[@id="mainContent"]/div[3]/div[1]/div[5]/div/div/div/table/tbody')
        
        data = []

        # Select all <tr> elements
        trs = tbody.find_elements(By.XPATH, './/tr')

        # Iterate over even-indexed rows only
        for i in range(0, len(trs), 2):
            tr = trs[i]
            row = [item.text for item in tr.find_elements(By.XPATH, './/td')]
            data.append(row)

        # Create DataFrame
        df = pd.DataFrame(data, columns=["Position", "Club", "Played", "Won", "Drawn", "Lost", "GF", "GA", "GD", "Points", "Form", "More"])

        df.drop(columns=['More'], inplace=True)
        # Clean up the 'Form' column
        df['Form'] = df['Form'].astype(str).str.replace('\n', ',')

        
        return df.to_dict(orient='records')

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        driver.quit()

# FastAPI endpoint to fetch Premier League table data for a specific season
@app.get('/premier-league-table/{season_date}')
def premier_league_table(season: str):
    driver = create_driver()  # Create a new Chrome driver instance
    try:
        return fetch_premier_league_table(driver, season)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        driver.quit()
