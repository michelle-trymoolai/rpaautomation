import time
import pandas as pd
import os
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

def get_automation_path():
    home = Path.home()
    automation_path = home / "Desktop" / "automation"
    return automation_path

def setup_chrome_driver():
    automation_path = get_automation_path()
    
    # Try different possible chromedriver locations
    possible_paths = [
        automation_path / "chromedriver",  # In automation folder
        automation_path / "chromedriver.exe",  # Windows
        "/usr/local/bin/chromedriver",  # Default macOS Homebrew
        "/opt/homebrew/bin/chromedriver",  # Apple Silicon macOS
        "chromedriver"  # In PATH
    ]
    
    chromedriver_path = None
    for path in possible_paths:
        if os.path.exists(str(path)):
            chromedriver_path = str(path)
            break
    
    if not chromedriver_path:
        raise FileNotFoundError("ChromeDriver not found. Please ensure it's in your automation folder or installed via Homebrew.")
    
    print(f"Using ChromeDriver at: {chromedriver_path}")
    
    options = Options()
    options.add_argument("--start-maximized")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    
    service = Service(chromedriver_path)
    return webdriver.Chrome(service=service, options=options)

def main():
    automation_path = get_automation_path()
    
    # File path to your dataset in the automation folder
    csv_path = automation_path / "npi_id_verification.csv"
    
    if not csv_path.exists():
        print(f"CSV file not found at: {csv_path}")
        print("Available CSV files in automation folder:")
        for csv_file in automation_path.glob("*.csv"):
            print(f"  - {csv_file.name}")
        return
    
    print(f"Reading CSV from: {csv_path}")
    df = pd.read_csv(csv_path)
    
    # Setup Chrome driver
    try:
        driver = setup_chrome_driver()
        wait = WebDriverWait(driver, 10)
    except Exception as e:
        print(f"Failed to setup Chrome driver: {e}")
        return
    
    npi_ids = []
    statuses = []
    
    try:
        for index, row in df.iterrows():
            provider = row.get("Provider", "")
            
            # Skip invalid or missing provider names
            if not isinstance(provider, str) or "," not in provider:
                npi_ids.append("NPI: Not found")
                statuses.append("Unknown")
                continue
        
            # Split into last and first name
            last_name, first_name = [part.strip() for part in provider.split(",")]
        
            try:
                print(f"\nSearching: {first_name} {last_name}")
                driver.get("https://npiregistry.cms.hhs.gov/search")
        
                # Fill search fields
                wait.until(EC.presence_of_element_located((By.ID, "aoFirstName"))).send_keys(first_name)
                driver.find_element(By.ID, "aoLastName").send_keys(last_name)
        
                # Click Search button
                search_btn = wait.until(EC.element_to_be_clickable((By.NAME, "search")))
                driver.execute_script("arguments[0].scrollIntoView(true);", search_btn)
                time.sleep(1)
                search_btn.click()
        
                # Wait for result button to appear
                npi_button = wait.until(EC.presence_of_element_located((
                    By.XPATH, "//table[contains(@class, 'table-hover')]//button[@class='btn btn-link']"
                )))
                npi_number = npi_button.text.strip()
                print(f"Found NPI: {npi_number}")
        
                # Click the NPI button to open details
                driver.execute_script("arguments[0].click();", npi_button)
                time.sleep(3)
        
                # Extract status from detail page
                page_text = driver.page_source.lower()
                if "active" in page_text:
                    status = "Active"
                elif "inactive" in page_text:
                    status = "Inactive"
                else:
                    status = "Unknown"
        
                print(f"Status: {status}")
                npi_ids.append(f"NPI: {npi_number}")
                statuses.append(status)
        
            except TimeoutException:
                print(f"Timeout for: {provider}")
                npi_ids.append("NPI: Not found")
                statuses.append("Unknown")
        
            except Exception as e:
                print(f"Error for {provider}: {e}")
                npi_ids.append("NPI: Not found")
                statuses.append("Unknown")
        
        # Add results to dataframe
        df["NPI ID"] = npi_ids
        df["Status"] = statuses
        
        # Save updated file
        output_path = automation_path / f"patientdataset_updated_{int(time.time())}.csv"
        df.to_csv(output_path, index=False)
        print(f"\nFile saved: {output_path}")
        
    finally:
        driver.quit()

if __name__ == "__main__":
    main()
