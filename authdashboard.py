import time
import os
import csv
import logging
import re
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
import traceback
from datetime import datetime

# ===============================
# HARDCODED CREDENTIALS
# ===============================
EMAIL = "GabrielleP2025"  
PASSWORD = "Password12345#"  

# ===============================
# HARDCODED PATIENT INFO
# ===============================
MEMBER_ID = "12345678"  # Example member ID
PATIENT_DOB = "01/01/1980"  # Example DOB in mm/dd/yyyy format
PROVIDER_NAME = "KOLLIPARA, ANURADHA"  # Example provider name

# ===============================
# HARDCODED FORM FIELD VALUES
# ===============================
PLACE_OF_SERVICE = "11 - Office"
DIAGNOSIS_CODE = "G912"
PROCEDURE_CODE = "A4719"
FROM_DATE = "01/02/2025"
PROCEDURE_QUANTITY = "1"
PROCEDURE_QUANTITY_TYPE = "Days"

# ===============================
# SETUP LOGGING
# ===============================
# Create logs directory if it doesn't exist
os.makedirs("logs", exist_ok=True)
os.makedirs("screenshots", exist_ok=True)

# Configure logging
log_filename = f"logs/availity_bot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_filename),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("availity_bot")

# ===============================
# CONFIGURATION
# ===============================
# Default timeouts
TIMEOUT = 20
LONG_TIMEOUT = 60  # Longer timeout for dashboard loading
VERY_LONG_TIMEOUT = 120  # Even longer timeout for submission processing

# Element locators - centralized for easy maintenance
LOCATORS = {
    "login_link": (By.CSS_SELECTOR, "a[href='https://apps.availity.com/web/onboarding/availity-fr-ui/']"),
    "username_input": (By.ID, "userId"),
    "password_input": (By.ID, "password"),
    "sign_in_button": (By.XPATH, "//button[contains(text(), 'Sign In')]"),
    "sms_option": (By.XPATH, "//label[contains(., 'Authenticate me using my Authenticator app')]"),
    "continue_button": (By.XPATH, "//button[contains(text(), 'Continue')]"),
    "patient_registration": (By.XPATH, "//a[contains(text(), 'Patient Registration')]"),
    "auth_and_referrals": (By.XPATH, "//div[contains(@class, 'media-body') and contains(., 'Authorizations & Referrals')]"),
    "cookie_button": (By.XPATH, "//button[contains(text(), 'Accept All Cookies')]"),
    "new_request_button": (By.XPATH, "//button[contains(@class, 'btn-primary') and contains(text(), 'New Request')]"),
    "authorization_request_link": (By.ID, "navigation-authorizations"),
    # Updated locators for Member ID and Patient DOB
    "member_id_input": (By.XPATH, "//input[contains(@id, 'subscriber.memberId') or contains(@name, 'memberId')]"),
    "patient_dob_input": (By.XPATH, "//input[contains(@id, 'patient.birthDate') or contains(@placeholder, 'mm/dd/yyyy')]"),
    "provider_dropdown": (By.XPATH, "//span[contains(@id, 'select2-chosen') and contains(@class, 'select2-chosen')]"),
    "provider_search_input": (By.CSS_SELECTOR, "input.select2-input"),
    "next_button": (By.XPATH, "//button[contains(text(), 'Next')]"),
    # New locators for the specific form fields
    "place_of_service_input": (By.CSS_SELECTOR, "input#zid_autogen52_search"),
    "diagnosis_code_input": (By.CSS_SELECTOR, "input#zid_autogen59_search"),
    "procedure_code_input": (By.CSS_SELECTOR, "input#zid_autogen60_search"),
    "from_date_input": (By.CSS_SELECTOR, "input[id*='procedures'][id*='fromDate']"),
    "procedure_quantity_input": (By.CSS_SELECTOR, "input[id*='procedures'][id*='serviceQuantity']"),
    "procedure_quantity_type_select": (By.CSS_SELECTOR, "select[id*='procedures'][id*='serviceQuantityType']"),
    "procedure_quantity_type_option": (By.XPATH, "//option[contains(text(), 'Days')]"),
    # New locators for additional buttons from screenshots
    "next_steps_button": (By.ID, "nextStepsButton"),
    "next_steps_button_alt": (By.XPATH, "//button[contains(@class, 'btn btn-lg btn-info ng-scope') and contains(text(), 'Next Steps')]"),
    "submit_button": (By.ID, "authWizardNextButton"),
    "submit_button_alt": (By.XPATH, "//button[contains(@class, 'btn btn-lg btn-info ng-binding ng-scope') and contains(text(), 'Submit')]"),
    # New locator for the final New Request button
    "final_new_request_button": (By.XPATH, "//button[contains(@class, 'btn-primary') and contains(text(), 'New Request')]"),
    "final_new_request_button_alt": (By.CSS_SELECTOR, "button.btn.btn-primary.ng-scope[ng-click='header.showNewRequest()']"),
    # New locator for the submission result message
    "submission_result_message": (By.XPATH, "//div[contains(@class, 'alert') and contains(text(), 'Patient Not Found') or contains(text(), 'Please Correct')]"),
    "submission_result_message_alt": (By.XPATH, "//div[contains(text(), 'Subscriber') and contains(text(), 'Patient Not Found')]")
}

# ===============================
# HELPER FUNCTIONS
# ===============================
def take_screenshot(driver, name):
    """Take a screenshot with a timestamp and organize in folders"""
    timestamp = time.strftime("%Y%m%d-%H%M%S")
    filename = f"screenshots/{name}_{timestamp}.png"
    try:
        driver.save_screenshot(filename)
        logger.info(f"Saved screenshot: {filename}")
    except Exception as e:
        logger.error(f"Failed to take screenshot: {str(e)}")
    return filename

def wait_for_page_load(driver, timeout=TIMEOUT):
    """Enhanced page load waiting with multiple checks"""
    start_time = time.time()
    
    # Wait for readyState complete
    try:
        WebDriverWait(driver, timeout).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )
        logger.info("Document ready state complete")
    except Exception as e:
        logger.warning(f"Timed out waiting for readyState: {str(e)}")
    
    # Additional buffer time
    time.sleep(2)
    logger.info(f"Total page load wait: {time.time() - start_time:.2f} seconds")

def safe_click(driver, element, description="element", max_attempts=3):
    """Safely click an element using multiple methods with retry logic"""
    logger.info(f" Attempting to click {description}...")
    
    # First scroll to the element and wait for it to be clickable
    try:
        driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", element)
        time.sleep(1)  # Wait for scroll to complete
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
                time.sleep(1)  # Wait for click to take effect
                return True
            except Exception as e:
                logger.debug(f" {method['name']} failed on attempt {attempt+1}: {str(e)}")
                continue
    
    logger.error(f" All click methods failed for {description} after {max_attempts} attempts")
    take_screenshot(driver, f"click_failed_{description.replace(' ', '_')}")
    return False

def wait_for_and_find_element(driver, locator, description="element", timeout=TIMEOUT):
    """Wait for an element to be present and return it"""
    logger.info(f" Looking for {description}...")
    try:
        element = WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located(locator)
        )
        logger.info(f" Found {description}")
        return element
    except Exception as e:
        logger.error(f" Failed to find {description}: {str(e)}")
        take_screenshot(driver, f"element_not_found_{description.replace(' ', '_')}")
        return None

def navigate_to_url(driver, url, description="page"):
    """Navigate to a URL with enhanced error handling"""
    logger.info(f" Navigating to {description} at {url}")
    try:
        driver.get(url)
        wait_for_page_load(driver)
        logger.info(f" Successfully loaded {description}")
        return True
    except Exception as e:
        logger.error(f" Failed to navigate to {description}: {str(e)}")
        take_screenshot(driver, f"navigation_failed_{description.replace(' ', '_')}")
        return False

def click_authorization_referral_dashboard(driver):
    """Click on the Authorization/Referral Dashboard link after navigating to Auth & Referrals page"""
    logger.info(" Looking for Authorization/Referral Dashboard link...")
    
    try:
        # Find all iframes
        frames = driver.find_elements(By.TAG_NAME, "iframe")
        logger.info(f" Found {len(frames)} iframes")
        
        # Check if we have at least 2 iframes
        if len(frames) >= 2:
            # Switch directly to iframe 2 (index 1)
            driver.switch_to.frame(frames[1])
            logger.info(" Switched to iframe 2")
            
            # Look for the Authorization/Referral Dashboard link in iframe 2
            # Trying multiple possible selectors for the dashboard link
            dashboard_selectors = [
                "//a[contains(text(), 'Authorization/Referral Dashboard')]",
                "//div[contains(text(), 'Authorization/Referral Dashboard')]//parent::a",
                "//div[contains(@class, 'card') and contains(., 'Authorization/Referral Dashboard')]",
                "//*[contains(text(), 'Dashboard') and contains(text(), 'Authorization')]",
                "//a[@href*='dashboard' or @href*='Dashboard']"
            ]
            
            dashboard_link = None
            for selector in dashboard_selectors:
                try:
                    dashboard_link = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, selector))
                    )
                    logger.info(f" Found dashboard link using selector: {selector}")
                    break
                except:
                    continue
            
            if dashboard_link:
                # Click the link
                if safe_click(driver, dashboard_link, "Authorization/Referral Dashboard link in iframe 2"):
                    logger.info(" Clicked on Authorization/Referral Dashboard link in iframe 2")
                    wait_for_page_load(driver)
                    take_screenshot(driver, "after_dashboard_click_iframe_2")
                    return True
                else:
                    logger.error(" Failed to click Authorization/Referral Dashboard link in iframe 2")
            else:
                logger.error(" Could not find Authorization/Referral Dashboard link with any selector")
        else:
            logger.error(f" Not enough iframes found. Found only {len(frames)} iframes.")
    except Exception as e:
        logger.error(f" Error finding Authorization/Referral Dashboard link in iframe 2: {str(e)}")
        take_screenshot(driver, "dashboard_link_not_found")
        
    
    try:
        driver.switch_to.default_content()
    except:
        pass
        
    return False

def extract_authorization_dashboard_to_csv(driver, output_dir="./reports"):
    """Extract all authorization/referral dashboard data to CSV"""
    logger.info(" Starting extraction of Authorization/Referral Dashboard data...")
    
    try:
        
        try:
            driver.switch_to.default_content()  # First go back to default content
            frames = driver.find_elements(By.TAG_NAME, "iframe")
            if len(frames) >= 2:
                driver.switch_to.frame(frames[1])
                logger.info(" Switched to iframe for data extraction")
        except Exception as e:
            logger.warning(f" Error switching to iframe: {str(e)}")
        
        # Wait for the table to load
        WebDriverWait(driver, TIMEOUT).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "table, .table, [role='table'], div[class*='row']"))
        )
        
        # Create output directory if it doesn't exist
        os.makedirs(output_dir, exist_ok=True)
        
        # Generate filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_filename = os.path.join(output_dir, f"authorization_dashboard_{timestamp}.csv")
        
        # Define CSV headers based on the table structure
        headers = [
            "Status",
            "Last_Updated", 
            "Certificate_Number",
            "Patient_Name",
            "Patient_ID",
            "Date_of_Birth",
            "Payer",
            "Type",
            "Subtype",
            "Submitted_Date",
            "Has_Alert",
            "Row_Index"
        ]
        
        # Initialize data collection
        all_data = []
        
        # Get total number of results if pagination exists
        try:
            results_text = driver.find_element(By.XPATH, "//*[contains(text(), 'Results') or contains(text(), 'results')]").text
            logger.info(f" Found results indicator: {results_text}")
        except:
            logger.info(" No results indicator found, proceeding with current page")
        
        # Extract data from current page
        page_number = 1
        
        while True:
            logger.info(f" Extracting data from page {page_number}...")
            
            # Take screenshot of the current page for debugging
            take_screenshot(driver, f"page_{page_number}_before_extraction")
            
            # Find all table rows (try multiple selectors)
            row_selectors = [
                "//div[contains(@class, 'table-row') or contains(@class, 'row')]",
                "//tr[contains(@class, 'row') or contains(@class, 'table-row')]",
                "//tr[td]",
                "//tbody/tr",
                "//table//tr[position()>1]"  # Skip header row
            ]
            
            rows = []
            for selector in row_selectors:
                try:
                    rows = driver.find_elements(By.XPATH, selector)
                    if rows:
                        logger.info(f" Found {len(rows)} rows using selector: {selector}")
                        break
                except:
                    continue
            
            if not rows:
                logger.warning(" No table rows found on current page")
                take_screenshot(driver, "no_rows_found")
                break
            
            # Extract data from each row
            for idx, row in enumerate(rows):
                try:
                    
                    if not row.text.strip():
                        continue
                        
                    row_data = extract_row_data(row, idx + 1)
                    if row_data:  # Only add if we got valid data
                        all_data.append(row_data)
                        if idx < 5 or idx % 50 == 0:  # Log only a few rows to avoid excessive logging
                            logger.debug(f" Extracted row {idx + 1}: {row_data.get('Patient_Name', 'Unknown')}")
                except Exception as e:
                    logger.warning(f" Error extracting row {idx + 1}: {str(e)}")
                    continue
            
            # Check for next page button 
            try:
                next_button = driver.find_element(By.XPATH, "//button[contains(text(), 'Next') or contains(@aria-label, 'Next')]")
                if next_button.is_enabled() and "disabled" not in next_button.get_attribute("class"):
                    next_button.click()
                    wait_for_page_load(driver)
                    page_number += 1
                    logger.info(f" Navigated to page {page_number}")
                else:
                    logger.info(" Next button disabled, reached last page")
                    break
            except:
                logger.info(" No next button found, assuming single page")
                break
        
        # Write data to CSV
        if all_data:
            try:
                with open(csv_filename, 'w', newline='', encoding='utf-8') as csvfile:
                    writer = csv.DictWriter(csvfile, fieldnames=headers)
                    writer.writeheader()
                    writer.writerows(all_data)
                
                logger.info(f" Successfully exported {len(all_data)} records to {csv_filename}")
                logger.info(f" CSV file path: {os.path.abspath(csv_filename)}")
                take_screenshot(driver, "after_csv_export")
                return csv_filename
            except Exception as e:
                logger.error(f" Error writing to CSV file: {str(e)}")
                return None
        else:
            logger.warning(" No data extracted to export")
            return None
            
    except Exception as e:
        logger.error(f" Error during CSV extraction: {str(e)}")
        take_screenshot(driver, "csv_extraction_error")
        return None
    finally:
        # Return to default content
        try:
            driver.switch_to.default_content()
        except:
            pass

def extract_row_data(row_element, row_index):
    """Extract data from a single table row"""
    try:
        row_data = {
            "Status": "",
            "Last_Updated": "",
            "Certificate_Number": "",
            "Patient_Name": "",
            "Patient_ID": "",
            "Date_of_Birth": "",
            "Payer": "",
            "Type": "",
            "Subtype": "",
            "Submitted_Date": "",
            "Has_Alert": "No",
            "Row_Index": row_index
        }
        
        # Get the full text of the row for debugging
        row_text = row_element.text.strip()
        if not row_text:
            return None  # Skip empty rows
            
        # Extract status (look for status badges/labels)
        status_keywords = ["Error", "Pending", "Approved", "Review", "Action"]
        for keyword in status_keywords:
            if keyword in row_text:
                try:
                    status_element = row_element.find_element(By.XPATH, f".//*[contains(text(), '{keyword}')]")
                    row_data["Status"] = status_element.text.strip()
                    break
                except:
                    continue
        
        # Extract last updated (look for time indicators)
        time_keywords = ["ago", "week", "day", "Yesterday", "Today"]
        for keyword in time_keywords:
            if keyword in row_text:
                try:
                    time_element = row_element.find_element(By.XPATH, f".//*[contains(text(), '{keyword}')]")
                    row_data["Last_Updated"] = time_element.text.strip()
                    break
                except:
                    continue
        
        # Extract certificate number
        try:
            # Look for N/A or alphanumeric strings that could be certificate numbers
            cert_elements = row_element.find_elements(By.XPATH, ".//*")
            for element in cert_elements:
                text = element.text.strip()
                if text == "N/A":
                    row_data["Certificate_Number"] = "N/A"
                    break
                # Look for patterns that match certificate numbers
                elif text and text.isalnum() and len(text) >= 5 and len(text) <= 12:
                    # Skip if it looks like a patient ID (usually starts with H or W)
                    if not (text.startswith('H') or text.startswith('W')):
                        row_data["Certificate_Number"] = text
                        break
        except:
            pass
        
        # Extract patient information - look for names in ALL CAPS with comma
        try:
            name_pattern = r'([A-Z]+,\s*[A-Z]+)'
            matches = re.findall(name_pattern, row_text)
            if matches:
                row_data["Patient_Name"] = matches[0]
            else:
                # Try to find elements that might contain patient names
                name_elements = row_element.find_elements(By.XPATH, ".//*[contains(@class, 'patient') or contains(@class, 'name')]")
                for element in name_elements:
                    text = element.text.strip()
                    if text and "," in text and text.isupper():
                        row_data["Patient_Name"] = text
                        break
        except:
            pass
        
        # Extract patient ID 
        try:
            id_pattern = r'([HW][0-9]{5,10})'
            matches = re.findall(id_pattern, row_text)
            if matches:
                row_data["Patient_ID"] = matches[0]
        except:
            pass
        
        # Extract date of birth
        try:
            dob_pattern = r'DOB:\s*(\d{2}/\d{2}/\d{4})'
            matches = re.findall(dob_pattern, row_text)
            if matches:
                row_data["Date_of_Birth"] = matches[0]
            else:
                # Try to find elements with DOB label
                dob_elements = row_element.find_elements(By.XPATH, ".//*[contains(text(), 'DOB:')]")
                for element in dob_elements:
                    text = element.text.strip()
                    if "DOB:" in text:
                        row_data["Date_of_Birth"] = text.replace("DOB:", "").strip()
                        break
        except:
            pass
        
        # Extract payer information
        payer_keywords = ["AETNA", "HUMANA"]
        for keyword in payer_keywords:
            if keyword in row_text:
                row_data["Payer"] = keyword
                break
        
        # Extract type and subtype
        if "Authorization" in row_text:
            row_data["Type"] = "Authorization"
        elif "Referral" in row_text:
            row_data["Type"] = "Referral"
            
        if "Outpatient" in row_text:
            row_data["Subtype"] = "Outpatient"
        elif "Inpatient" in row_text:
            row_data["Subtype"] = "Inpatient"
        
        # Extract submitted date - look for date format MM/DD/YYYY
        try:
            date_pattern = r'(\d{2}/\d{2}/\d{4})'
            matches = re.findall(date_pattern, row_text)
            if matches and len(matches) > 0:
                # If we found multiple dates, the last one is likely the submitted date
                # (first one is often DOB)
                row_data["Submitted_Date"] = matches[-1]
        except:
            pass
        
        # Check for alerts/warnings - look for warning icons
        try:
            alert_element = row_element.find_element(By.XPATH, ".//*[contains(@class, 'alert') or contains(@class, 'warning') or contains(@class, 'triangle')]")
            if alert_element:
                row_data["Has_Alert"] = "Yes"
        except:
            pass
        
        # Only return row if we have at least some meaningful data
        if any([row_data["Patient_Name"], row_data["Patient_ID"], row_data["Status"]]):
            return row_data
        else:
            return None
            
    except Exception as e:
        logger.warning(f" Error extracting row data: {str(e)}")
        return None

def process_authorization_dashboard(driver):
    """Process the Authorization/Referral Dashboard page"""
    try:
        # First click to navigate to the dashboard
        if click_authorization_referral_dashboard(driver):
            # Then extract data to CSV
            csv_file = extract_authorization_dashboard_to_csv(driver)
            if csv_file:
                logger.info(f" Data successfully exported to: {os.path.abspath(csv_file)}")
                return True
            else:
                logger.error(" Failed to export data to CSV")
                return False
        else:
            logger.error(" Failed to navigate to Authorization/Referral Dashboard")
            return False
    except Exception as e:
        logger.error(f" Error processing Authorization Dashboard: {str(e)}")
        return False

# ===============================
# MAIN EXECUTION
# ===============================
def main():
    logger.info("Starting Availity Authorization Workflow Script")
    
    # Initialize Chrome webdriver
    options = Options()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-extensions")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    
    # Create driver with appropriate chromedriver path
    try:
        service = Service("./chromedriver")
        driver = webdriver.Chrome(service=service, options=options)
        logger.info("Chrome driver initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize Chrome driver: {str(e)}")
        logger.error("Make sure chromedriver is in the correct location and matches your Chrome version")
        return
    
    try:
        # Step 1: Navigate to Availity
        logger.info("\nStep 1: Navigating to Availity")
        navigate_to_url(driver, "https://www.availity.com/", "Availity homepage")
        
        # Handle cookie popup if present
        try:
            cookie_btn = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable(LOCATORS["cookie_button"])
            )
            cookie_btn.click()
            logger.info("Accepted cookies")
        except:
            logger.info("No cookie popup or already accepted")
        
        # Step 2: Click on Login link
        logger.info("\nStep 2: Clicking on Essentials Login")
        driver.execute_script("window.scrollTo(0, 0);")
        login_link = wait_for_and_find_element(driver, LOCATORS["login_link"], "login link")
        if not login_link:
            logger.error("Could not find login link")
            return
        
        if not safe_click(driver, login_link, "Essentials Login link"):
            logger.error("Failed to click login link")
            return
        
        # Wait for login page to load
        wait_for_page_load(driver)
        
        # Step 3: Login with credentials
        logger.info("\nStep 3: Entering login credentials")
        username_field = wait_for_and_find_element(driver, LOCATORS["username_input"], "username field")
        password_field = wait_for_and_find_element(driver, LOCATORS["password_input"], "password field")
        sign_in_button = wait_for_and_find_element(driver, LOCATORS["sign_in_button"], "sign in button")
        
        if not all([username_field, password_field, sign_in_button]):
            logger.error("Login form elements not found")
            return
        
        try:
            username_field.clear()
            username_field.send_keys(EMAIL)
            password_field.clear()
            password_field.send_keys(PASSWORD)
            
            if not safe_click(driver, sign_in_button, "Sign In button"):
                logger.error("Failed to click Sign In button")
                return
                
            logger.info("Login form submitted")
        except Exception as e:
            logger.error(f"Login failed: {str(e)}")
            take_screenshot(driver, "login_failed")
            return
        
        # Step 4: Handle 2FA selection
        logger.info("\nStep 4: Setting up 2FA")
        try:
            sms_option = WebDriverWait(driver, TIMEOUT).until(
                EC.presence_of_element_located(LOCATORS["sms_option"])
            )
            
            if not safe_click(driver, sms_option, "SMS option"):
                logger.warning("Failed to click SMS option, trying to continue anyway")
            
            continue_button = WebDriverWait(driver, TIMEOUT).until(
                EC.element_to_be_clickable(LOCATORS["continue_button"])
            )
            
            if not safe_click(driver, continue_button, "Continue button"):
                logger.error("Failed to click Continue button")
                return
                
            logger.info("Submitted 2FA method")
        except Exception as e:
            logger.warning(f"2FA method selection failed: {str(e)}")
            logger.warning("Continuing anyway - 2FA screens may vary")
        
        # Step 5: Manual 2FA entry - Automated detection
        # Store initial page state to detect changes
        initial_url = driver.current_url
        initial_source_length = len(driver.page_source)
        initial_title = driver.title

        logger.info(f"Initial URL: {initial_url}")
        logger.info(f"Initial Title: {initial_title}")

        # Function to check if page has changed significantly
        def page_has_changed():
            try:
                current_url = driver.current_url
                current_source_length = len(driver.page_source)
                current_title = driver.title
        
                # Check if URL has changed
                if current_url != initial_url:
                    logger.info(f"URL changed from {initial_url} to {current_url}")
                    return True
        
                # Check if title has changed
                if current_title != initial_title:
                    logger.info(f"Page title changed from '{initial_title}' to '{current_title}'")
                    return True
        
                # Check if page source length has changed significantly (>15%)
                source_diff_percent = abs(current_source_length - initial_source_length) / initial_source_length * 100
                if source_diff_percent > 15:
                    logger.info(f"Page source changed by {source_diff_percent:.2f}%")
                    return True
        
                # Check if 2FA elements are no longer present
                tfa_indicators = [
                    "//input[@placeholder='Code' or @name='code']",
                    "//button[contains(text(), 'Continue')]",
                    "//div[contains(text(), '2-Step Authentication')]",
                    "//div[contains(text(), 'Verify Your Account')]",
                    "//button[contains(text(), 'Resend Code')]"
                ]
        
                tfa_elements_present = False
                for selector in tfa_indicators:
                    try:
                        elements = driver.find_elements(By.XPATH, selector)
                        if elements and elements[0].is_displayed():
                            tfa_elements_present = True
                            break
                    except:
                        pass
        
                if not tfa_elements_present:
                    logger.info("2FA elements no longer present on page")
                    return True
        
                return False
            except Exception as e:
                logger.debug(f"Error checking page changes: {str(e)}")
                return False

        # Wait for page to change after user manually completes 2FA
        max_wait_time = 300  # 5 minutes
        poll_interval = 3  # Check every 3 seconds
        start_time = time.time()

        logger.info("Monitoring page for changes after 2FA completion...")

        while time.time() - start_time < max_wait_time:
            if page_has_changed():
                logger.info("Detected page change after 2FA completion!")
                break
            
            # Show progress every 30 seconds
            elapsed = time.time() - start_time
            if int(elapsed) % 30 == 0 and elapsed > 0:
                remaining = max_wait_time - elapsed
                logger.info(f"Still waiting for 2FA completion... {remaining:.0f} seconds remaining")
            
            time.sleep(poll_interval)
        else:
            logger.warning("Timeout waiting for 2FA completion, continuing anyway...")

        # Take screenshot after 2FA completion
        take_screenshot(driver, "after_2fa_completion")

        # Wait a bit more for page to stabilize
        time.sleep(3)
        wait_for_page_load(driver)

        # Check if there's a final continue button to click
        try:
            final_continue = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "//button[text()='Continue']"))
            )
            safe_click(driver, final_continue, "final Continue button")
            logger.info("Clicked final Continue")
        except Exception as e:
            logger.info(f"No final Continue button found or needed: {str(e)}")

        logger.info("2FA process completed!")
        
        # Step 6: Wait for dashboard to load
        logger.info("\nStep 6: Waiting for dashboard to load")
        wait_for_page_load(driver, LONG_TIMEOUT)
        logger.info(f"Current URL: {driver.current_url}")
        take_screenshot(driver, "dashboard")
        
        # Step 7: Navigate to Patient Registration
        logger.info("\nStep 7: Navigating to Patient Registration")
        patient_reg_element = wait_for_and_find_element(
            driver, LOCATORS["patient_registration"], "Patient Registration", TIMEOUT
        )
        
        if not patient_reg_element:
            logger.error("Could not find Patient Registration link")
            return
        
        # Hover and click
        ActionChains(driver).move_to_element(patient_reg_element).perform()
        logger.info("Hovered over Patient Registration")
        time.sleep(2)
        
        if safe_click(driver, patient_reg_element, "Patient Registration"):
            logger.info("Clicked on Patient Registration")
            time.sleep(3)
            wait_for_page_load(driver)
            take_screenshot(driver, "after_patient_reg_click")
            
            # Step 8: Click on Authorizations & Referrals
            logger.info("\nStep 8: Looking for Authorizations & Referrals")
            auth_ref_element = wait_for_and_find_element(
                driver, LOCATORS["auth_and_referrals"], "Authorizations & Referrals", TIMEOUT
            )
            
            if not auth_ref_element:
                logger.error("Could not find Authorizations & Referrals")
                # Try alternative locator
                try:
                    logger.info("Trying alternative locator for Authorizations & Referrals")
                    auth_ref_element = WebDriverWait(driver, TIMEOUT).until(
                        EC.element_to_be_clickable((By.XPATH, "//a[contains(text(), 'Authorizations & Referrals')]"))
                    )
                    logger.info("Found Authorizations & Referrals with alternative locator")
                except Exception as e:
                    logger.error(f"Alternative locator also failed: {str(e)}")
                    return
            
            if safe_click(driver, auth_ref_element, "Authorizations & Referrals"):
                logger.info("Clicked on Authorizations & Referrals")
                time.sleep(3)
                wait_for_page_load(driver, LONG_TIMEOUT)
                take_screenshot(driver, "auth_referrals_page")
                
                # Step 9: Process Authorization Dashboard
                logger.info("\nStep 9: Processing Authorization/Referral Dashboard")
                if process_authorization_dashboard(driver):
                    logger.info("Successfully processed Authorization/Referral Dashboard and exported data")
                else:
                    logger.error("Failed to process Authorization/Referral Dashboard")
        else:
            logger.error("Failed to click on Patient Registration")
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        logger.error(traceback.format_exc())
        take_screenshot(driver, "unexpected_error")
    
    logger.info("\nScript execution completed. Browser will remain open for inspection.")
    input("Press Enter to close the browser and exit...")
    driver.quit()

if __name__ == "__main__":
    main()
