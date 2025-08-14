import time
import os
import logging
import csv
import traceback
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import Select

# ===============================
# CONFIGURATION
# ===============================
# Target URL
HUMANA_URL = "https://provider.humana.com/coverage-claims/prior-authorizations/prior-authorizations-search-tool"

# Form values
STATE_VALUE = "Indiana"
PLAN_VALUE = "Medicare"

# File paths
CSV_FILE_PATH = "cpt_codes.csv"

# Default timeouts
TIMEOUT = 20
LONG_TIMEOUT = 60

# ===============================
# SETUP LOGGING
# ===============================
# Create logs directory if it doesn't exist
os.makedirs("logs", exist_ok=True)
os.makedirs("screenshots", exist_ok=True)

# Configure logging
log_filename = f"logs/humana_bot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_filename),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("humana_bot")

# ===============================
# HELPER FUNCTIONS
# ===============================
def take_screenshot(driver, name):
    """Take a screenshot with a timestamp"""
    timestamp = time.strftime("%Y%m%d-%H%M%S")
    filename = f"screenshots/{name}_{timestamp}.png"
    try:
        driver.save_screenshot(filename)
        logger.info(f"Saved screenshot: {filename}")
    except Exception as e:
        logger.error(f"Failed to take screenshot: {str(e)}")
    return filename

def wait_for_page_load(driver, timeout=TIMEOUT):
    """Wait for page to load completely"""
    start_time = time.time()
    
    try:
        WebDriverWait(driver, timeout).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )
        logger.info("Document ready state complete")
    except Exception as e:
        logger.warning(f"Timed out waiting for readyState: {str(e)}")
    
    time.sleep(2)
    logger.info(f"Total page load wait: {time.time() - start_time:.2f} seconds")

def safe_click(driver, element, description="element", max_attempts=3):
    """Safely click an element using multiple methods"""
    logger.info(f"Attempting to click {description}...")
    
    # Scroll to element
    try:
        driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", element)
        time.sleep(1)
    except Exception as e:
        logger.warning(f"Failed to scroll to {description}: {str(e)}")
    
    methods = [
        {"name": "Regular click", "action": lambda: element.click()},
        {"name": "JavaScript click", "action": lambda: driver.execute_script("arguments[0].click();", element)},
        {"name": "ActionChains click", "action": lambda: ActionChains(driver).move_to_element(element).click().perform()},
    ]
    
    for attempt in range(max_attempts):
        for method in methods:
            try:
                method["action"]()
                logger.info(f"{method['name']} on {description} successful (attempt {attempt+1})")
                time.sleep(1)
                return True
            except Exception as e:
                logger.debug(f"{method['name']} failed on attempt {attempt+1}: {str(e)}")
                continue
    
    logger.error(f"All click methods failed for {description} after {max_attempts} attempts")
    take_screenshot(driver, f"click_failed_{description.replace(' ', '_')}")
    return False

def select_dropdown_option(driver, dropdown_element, option_text, description="dropdown"):
    """Select an option from a dropdown by visible text"""
    logger.info(f"Selecting '{option_text}' from {description}...")
    
    try:
        # Click to open dropdown
        safe_click(driver, dropdown_element, f"{description} dropdown")
        time.sleep(1)
        
        # Try to find the option by text
        option_locator = (By.XPATH, f"//option[contains(text(), '{option_text}')]")
        option_element = WebDriverWait(driver, TIMEOUT).until(
            EC.element_to_be_clickable(option_locator)
        )
        
        # Click the option
        safe_click(driver, option_element, f"{option_text} option")
        logger.info(f"Selected '{option_text}' from {description}")
        time.sleep(1)
        return True
        
    except Exception as e:
        logger.error(f"Failed to select '{option_text}' from {description}: {str(e)}")
        
        # Try using Select class as fallback
        try:
            logger.info(f"Trying Select class for {description}...")
            select = Select(dropdown_element)
            select.select_by_visible_text(option_text)
            logger.info(f"Selected '{option_text}' using Select class")
            return True
        except Exception as e2:
            logger.error(f"Select class also failed: {str(e2)}")
            take_screenshot(driver, f"dropdown_selection_failed_{description.replace(' ', '_')}")
            return False

def setup_state_and_plan(driver):
    """Set up the state and plan selections - called for each CPT code"""
    logger.info("Setting up state and plan selections...")
    
    # Navigate to Humana URL (fresh start for each CPT code)
    logger.info(f"Navigating to {HUMANA_URL}")
    driver.get(HUMANA_URL)
    wait_for_page_load(driver, LONG_TIMEOUT)
    take_screenshot(driver, "humana_page_loaded")
    
    # Find and select State dropdown
    logger.info("Looking for State dropdown...")
    
    # Try multiple selectors for the state dropdown
    state_selectors = [
        (By.ID, "state"),
        (By.NAME, "state"),
        (By.XPATH, "//select[contains(@id, 'state') or contains(@name, 'state')]"),
        (By.XPATH, "//label[contains(text(), 'State')]/following-sibling::select"),
        (By.XPATH, "//label[contains(text(), 'State')]/..//select"),
        (By.CSS_SELECTOR, "select[data-testid*='state']"),
        (By.XPATH, "//select[preceding-sibling::label[contains(text(), 'State')]]")
    ]
    
    state_dropdown = None
    for selector in state_selectors:
        try:
            state_dropdown = WebDriverWait(driver, 5).until(
                EC.presence_of_element_located(selector)
            )
            logger.info(f"Found state dropdown using selector: {selector}")
            break
        except:
            continue
    
    if not state_dropdown:
        logger.error("Could not find state dropdown")
        take_screenshot(driver, "state_dropdown_not_found")
        return False
    
    # Select Indiana from state dropdown
    if not select_dropdown_option(driver, state_dropdown, STATE_VALUE, "State"):
        logger.error("Failed to select Indiana from state dropdown")
        return False
    
    take_screenshot(driver, "state_selected")
    
    # Find and select Plan dropdown
    logger.info("Looking for Plan dropdown...")
    
    # Try multiple selectors for the plan dropdown
    plan_selectors = [
        (By.ID, "plan"),
        (By.NAME, "plan"),
        (By.XPATH, "//select[contains(@id, 'plan') or contains(@name, 'plan')]"),
        (By.XPATH, "//label[contains(text(), 'Plan')]/following-sibling::select"),
        (By.XPATH, "//label[contains(text(), 'Plan')]/..//select"),
        (By.CSS_SELECTOR, "select[data-testid*='plan']"),
        (By.XPATH, "//select[preceding-sibling::label[contains(text(), 'Plan')]]")
    ]
    
    plan_dropdown = None
    for selector in plan_selectors:
        try:
            plan_dropdown = WebDriverWait(driver, 5).until(
                EC.presence_of_element_located(selector)
            )
            logger.info(f"Found plan dropdown using selector: {selector}")
            break
        except:
            continue
    
    if not plan_dropdown:
        logger.error("Could not find plan dropdown")
        take_screenshot(driver, "plan_dropdown_not_found")
        return False
    
    # Select Medicare from plan dropdown
    if not select_dropdown_option(driver, plan_dropdown, PLAN_VALUE, "Plan"):
        logger.error("Failed to select Medicare from plan dropdown")
        return False
    
    take_screenshot(driver, "plan_selected")
    return True

def fill_cpt_code_and_select_option(driver, cpt_code):
    """Fill CPT code and select the dropdown suggestion that appears"""
    logger.info(f"Filling CPT code: {cpt_code}...")
    
    # Try multiple selectors for the CPT code input
    cpt_selectors = [
        (By.ID, "cpt"),
        (By.NAME, "cpt"),
        (By.XPATH, "//input[contains(@placeholder, 'CPT') or contains(@placeholder, 'HCPCS')]"),
        (By.XPATH, "//input[contains(@placeholder, 'code')]"),
        (By.XPATH, "//label[contains(text(), 'CPT')]/following-sibling::input"),
        (By.XPATH, "//label[contains(text(), 'CPT')]/..//input"),
        (By.CSS_SELECTOR, "input[data-testid*='cpt']"),
        (By.XPATH, "//input[@type='text'][contains(@placeholder, 'procedure')]"),
        (By.XPATH, "//input[@type='text'][contains(@placeholder, 'drug')]"),
        (By.XPATH, "//input[contains(@placeholder, 'Enter a CPT/HCPCS code')]")
    ]
    
    cpt_input = None
    for selector in cpt_selectors:
        try:
            cpt_input = WebDriverWait(driver, 5).until(
                EC.presence_of_element_located(selector)
            )
            logger.info(f"Found CPT input using selector: {selector}")
            break
        except:
            continue
    
    if not cpt_input:
        logger.error("Could not find CPT/HCPCS code input field")
        take_screenshot(driver, "cpt_input_not_found")
        return False
    
    try:
        # Click to focus the input field
        safe_click(driver, cpt_input, "CPT/HCPCS code field")
        time.sleep(0.5)
        
        # Clear any existing text
        cpt_input.clear()
        time.sleep(0.5)
        
        # Type the CPT code slowly to trigger the dropdown
        logger.info(f"Typing CPT code: {cpt_code}")
        for char in cpt_code:
            cpt_input.send_keys(char)
            time.sleep(0.3)  # Slow typing to ensure dropdown appears
        
        # Wait a moment for the dropdown to appear
        time.sleep(3)
        take_screenshot(driver, f"after_typing_cpt_code_{cpt_code}")
        
        # Now look for the dropdown suggestion that contains the CPT code
        logger.info("Looking for dropdown suggestion with CPT code...")
        
        # Try multiple selectors for the dropdown suggestion
        suggestion_selectors = [
            (By.XPATH, f"//div[contains(text(), '{cpt_code}')]"),
            (By.XPATH, f"//li[contains(text(), '{cpt_code}')]"),
            (By.XPATH, f"//div[contains(@class, 'suggestion') and contains(text(), '{cpt_code}')]"),
            (By.XPATH, f"//div[contains(@class, 'dropdown') and contains(text(), '{cpt_code}')]"),
            (By.XPATH, f"//div[contains(@class, 'option') and contains(text(), '{cpt_code}')]"),
            (By.XPATH, f"//span[contains(text(), '{cpt_code}')]"),
            (By.CSS_SELECTOR, f"[data-testid*='result'][data-resultcode='{cpt_code}']"),
            (By.CSS_SELECTOR, f"li[data-resultcode='{cpt_code}']"),
            (By.XPATH, f"//*[contains(text(), '{cpt_code}')]")
        ]
        
        suggestion_element = None
        for selector in suggestion_selectors:
            try:
                suggestion_element = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable(selector)
                )
                logger.info(f"Found dropdown suggestion using selector: {selector}")
                break
            except:
                continue
        
        if not suggestion_element:
            logger.error("Could not find dropdown suggestion")
            take_screenshot(driver, "dropdown_suggestion_not_found")
            return False
        
        # Click the suggestion
        if safe_click(driver, suggestion_element, f"CPT code {cpt_code} suggestion"):
            logger.info(f"Successfully selected CPT code {cpt_code} from dropdown")
            time.sleep(2)
            take_screenshot(driver, f"cpt_suggestion_selected_{cpt_code}")
            return True
        else:
            logger.error("Failed to click the dropdown suggestion")
            return False
            
    except Exception as e:
        logger.error(f"Error filling CPT code and selecting suggestion: {str(e)}")
        logger.error(traceback.format_exc())
        take_screenshot(driver, "cpt_code_selection_error")
        return False

def click_search_button(driver):
    """Find and click the Search button"""
    logger.info("Looking for Search button...")
    
    # Try multiple selectors for the search button
    search_selectors = [
        (By.XPATH, "//button[contains(text(), 'Search')]"),
        (By.XPATH, "//input[@type='submit' and contains(@value, 'Search')]"),
        (By.ID, "search"),
        (By.NAME, "search"),
        (By.CSS_SELECTOR, "button[data-testid*='search']"),
        (By.XPATH, "//button[@type='submit']"),
        (By.XPATH, "//input[@type='button' and contains(@value, 'Search')]")
    ]
    
    search_button = None
    for selector in search_selectors:
        try:
            search_button = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable(selector)
            )
            logger.info(f"Found search button using selector: {selector}")
            break
        except:
            continue
    
    if not search_button:
        logger.error("Could not find Search button")
        take_screenshot(driver, "search_button_not_found")
        return False
    
    # Click search button
    if not safe_click(driver, search_button, "Search button"):
        logger.error("Failed to click Search button")
        return False
    
    # Wait for search results
    logger.info("Waiting for search results...")
    wait_for_page_load(driver, LONG_TIMEOUT)
    time.sleep(3)  # Additional wait for results to load
    take_screenshot(driver, "search_results")
    return True

def analyze_auth_status(driver, cpt_code):
    """Analyze the page to determine if prior authorization is required - FIXED VERSION"""
    logger.info(f"Analyzing prior authorization status for CPT code {cpt_code}...")
    
    try:
        # Take a screenshot of the results page
        take_screenshot(driver, f"results_page_{cpt_code}")
        
        # Initialize as unknown
        auth_required = None
        
        # Method 1: Check for specific images first (most reliable)
        try:
            # Check for the "not required" image first (more specific)
            not_required_img = driver.find_elements(By.XPATH, "//img[contains(@src, 'pa-not-required-visual')]")
            
            # Check for the "required" image
            required_img = driver.find_elements(By.XPATH, "//img[contains(@src, 'pa-required-visual')]")
            
            if not_required_img:
                auth_required = False
                logger.info(f"Found 'NOT REQUIRED' image for CPT code {cpt_code}")
            elif required_img:
                auth_required = True
                logger.info(f"Found 'REQUIRED' image for CPT code {cpt_code}")
            
        except Exception as e:
            logger.warning(f"Error checking authorization images: {str(e)}")
        
        # Method 2: Check for text indicators if image check didn't work
        if auth_required is None:
            try:
                # Look for "NOT REQUIRED" text first (more specific)
                not_required_text = driver.find_elements(By.XPATH, "//*[contains(text(), 'NOT REQUIRED')]")
                
                # Look for "REQUIRED" text but exclude "NOT REQUIRED"
                required_text_elements = driver.find_elements(By.XPATH, "//*[contains(text(), 'REQUIRED')]")
                required_only_text = []
                
                for element in required_text_elements:
                    element_text = element.text
                    if "NOT REQUIRED" not in element_text and "REQUIRED" in element_text:
                        required_only_text.append(element)
                
                if not_required_text:
                    auth_required = False
                    logger.info(f"Found 'NOT REQUIRED' text for CPT code {cpt_code}")
                elif required_only_text:
                    auth_required = True
                    logger.info(f"Found 'REQUIRED' text (without 'NOT') for CPT code {cpt_code}")
                
            except Exception as e:
                logger.warning(f"Error checking authorization text: {str(e)}")
        
        # Method 3: Check page source as last resort
        if auth_required is None:
            try:
                page_text = driver.page_source.upper()
                
                if "NOT REQUIRED" in page_text:
                    auth_required = False
                    logger.info(f"Found 'NOT REQUIRED' in page source for CPT code {cpt_code}")
                elif "REQUIRED" in page_text and "NOT REQUIRED" not in page_text:
                    auth_required = True
                    logger.info(f"Found 'REQUIRED' (without 'NOT') in page source for CPT code {cpt_code}")
                else:
                    logger.warning(f"Could not determine authorization status for CPT code {cpt_code}")
                    return "Unknown"
                    
            except Exception as e:
                logger.error(f"Error checking page source: {str(e)}")
                return "Error"
        
        # Return the final result
        if auth_required is True:
            logger.info(f"FINAL RESULT: Prior authorization IS required for CPT code {cpt_code}")
            return "Prior Auth Required"
        elif auth_required is False:
            logger.info(f"FINAL RESULT: Prior authorization is NOT required for CPT code {cpt_code}")
            return "Prior Auth Not Required"
        else:
            logger.warning(f"FINAL RESULT: Could not determine status for CPT code {cpt_code}")
            return "Unknown"
        
    except Exception as e:
        logger.error(f"Error analyzing authorization status: {str(e)}")
        logger.error(traceback.format_exc())
        return "Error"

def read_and_update_csv(csv_path):
    """Read CPT codes from CSV and return data structure for updating"""
    logger.info(f"Reading CPT codes from {csv_path}...")
    
    try:
        if not os.path.exists(csv_path):
            logger.error(f"CSV file not found: {csv_path}")
            # Create a sample CSV file with the correct format
            with open(csv_path, 'w', newline='') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(['CPT Code', 'Prior Auth Required/ Not Required'])
                writer.writerow(['50561', ''])
                writer.writerow(['50561', ''])
                writer.writerow(['50561', ''])
            logger.info(f"Created sample CSV file: {csv_path}")
        
        # Read the CSV file
        rows = []
        with open(csv_path, 'r') as csvfile:
            reader = csv.reader(csvfile)
            rows = list(reader)
        
        # Extract CPT codes (skip header row)
        cpt_codes = []
        if len(rows) > 1:
            for i in range(1, len(rows)):
                if len(rows[i]) > 0 and rows[i][0].strip():
                    cpt_codes.append((i, rows[i][0].strip()))  # Store row index and CPT code
        
        logger.info(f"Read {len(cpt_codes)} CPT codes from CSV")
        return rows, cpt_codes
        
    except Exception as e:
        logger.error(f"Error reading CSV file: {str(e)}")
        logger.error(traceback.format_exc())
        return [], []

def update_csv_with_result(csv_path, rows, row_index, result):
    """Update a specific row in the CSV with the result"""
    logger.info(f"Updating CSV row {row_index} with result: {result}")
    
    try:
        # Ensure the row has at least 2 columns
        if len(rows[row_index]) < 2:
            rows[row_index].append('')
        
        # Update the result in column B (index 1)
        rows[row_index][1] = result
        
        # Write the updated data back to the CSV
        with open(csv_path, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerows(rows)
        
        logger.info(f"Successfully updated CSV with result for row {row_index}")
        return True
        
    except Exception as e:
        logger.error(f"Error updating CSV: {str(e)}")
        logger.error(traceback.format_exc())
        return False

def process_single_cpt_code(driver, cpt_code, row_index, csv_path, rows):
    """Process a single CPT code with complete flow restart"""
    logger.info(f"Processing CPT code: {cpt_code} (Row {row_index})")
    
    try:
        # Step 1: Setup state and plan (fresh start for each code)
        if not setup_state_and_plan(driver):
            logger.error(f"Failed to set up state and plan for CPT code {cpt_code}")
            update_csv_with_result(csv_path, rows, row_index, "Error: Setup failed")
            return False
        
        # Step 2: Fill CPT code and select from dropdown
        if not fill_cpt_code_and_select_option(driver, cpt_code):
            logger.error(f"Failed to select CPT code {cpt_code} from dropdown")
            update_csv_with_result(csv_path, rows, row_index, "Error: CPT selection failed")
            return False
        
        # Step 3: Click search button
        if not click_search_button(driver):
            logger.error(f"Failed to click Search button for CPT code {cpt_code}")
            update_csv_with_result(csv_path, rows, row_index, "Error: Search failed")
            return False
        
        # Step 4: Analyze authorization status
        auth_status = analyze_auth_status(driver, cpt_code)
        logger.info(f"Authorization status for CPT code {cpt_code}: {auth_status}")
        
        # Step 5: Update CSV with result
        update_csv_with_result(csv_path, rows, row_index, auth_status)
        
        logger.info(f"Successfully processed CPT code {cpt_code}")
        return True
        
    except Exception as e:
        logger.error(f"Error processing CPT code {cpt_code}: {str(e)}")
        logger.error(traceback.format_exc())
        take_screenshot(driver, f"error_processing_{cpt_code}")
        update_csv_with_result(csv_path, rows, row_index, "Error: Exception occurred")
        return False

def humana_prior_auth_automation():
    """Main automation function for Humana prior authorization search"""
    logger.info("Starting Humana Prior Authorization automation...")
    
    # Initialize Chrome webdriver
    options = Options()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-extensions")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    
    # Create driver
    try:
        # Try to use chromedriver from current directory first
        service = Service("./chromedriver")
        driver = webdriver.Chrome(service=service, options=options)
        logger.info("Chrome driver initialized successfully")
    except Exception as e:
        try:
            # Fallback to system PATH chromedriver
            driver = webdriver.Chrome(options=options)
            logger.info("Chrome driver initialized from system PATH")
        except Exception as e2:
            logger.error(f"Failed to initialize Chrome driver: {str(e2)}")
            logger.error("Make sure chromedriver is installed and in PATH or current directory")
            return False
    
    try:
        # Read CPT codes from CSV
        rows, cpt_codes = read_and_update_csv(CSV_FILE_PATH)
        
        if not cpt_codes:
            logger.error("No CPT codes found in CSV file")
            return False
        
        # Process each CPT code with complete flow restart
        success_count = 0
        for row_index, cpt_code in cpt_codes:
            logger.info(f"\n{'='*50}")
            logger.info(f"Processing CPT Code {cpt_code} (Row {row_index})")
            logger.info(f"{'='*50}")
            
            if process_single_cpt_code(driver, cpt_code, row_index, CSV_FILE_PATH, rows):
                success_count += 1
            
            # Small delay between codes
            time.sleep(2)
        
        logger.info(f"\n{'='*50}")
        logger.info(f"Processing Complete!")
        logger.info(f"Successfully processed: {success_count}/{len(cpt_codes)} CPT codes")
        logger.info(f"Results saved to: {CSV_FILE_PATH}")
        logger.info(f"{'='*50}")
        
        return True
        
    except Exception as e:
        logger.error(f"Unexpected error in automation: {str(e)}")
        logger.error(traceback.format_exc())
        take_screenshot(driver, "unexpected_error")
        return False
    finally:
        # Close the browser
        driver.quit()
        logger.info("Browser closed")

def main():
    """Main function to run the Humana automation"""
    logger.info("Starting Humana Prior Authorization RPA Script")
    
    success = humana_prior_auth_automation()
    
    if success:
        logger.info("✓ Script completed successfully!")
        logger.info(f"Check {CSV_FILE_PATH} for results")
    else:
        logger.error("✗ Script failed!")
    
    logger.info("Script execution completed.")

if __name__ == "__main__":
    main()