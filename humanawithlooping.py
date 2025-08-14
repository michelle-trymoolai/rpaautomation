import time
import os
import logging
import pandas as pd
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

def format_date_for_form(date_obj):
    """Format date object to MM/DD/YYYY string for form input"""
    if not date_obj:
        return ''
    
    if isinstance(date_obj, str):
        try:
            parsed_date = datetime.strptime(date_obj, '%Y-%m-%d')
            return parsed_date.strftime('%m/%d/%Y')
        except:
            return date_obj
    
    return date_obj.strftime('%m/%d/%Y')
# ===============================
# HARDCODED CREDENTIALS
# ===============================
EMAIL = "MichelleP2026"  
PASSWORD = "Password12345#"  

# ===============================
# HARDCODED STATIC DATA (UNCHANGED)
# ===============================
PROVIDER_NAME = "KOLLIPARA"  # Provider to search for
PROVIDER_NPI = "1871523787"  # Provider NPI
PROVIDER_TAX_ID = "352073546"  # Provider Tax ID
CONTACT_NAME = "Michelle Prabhu"  # Contact name
CONTACT_PHONE = "(937) 369-5969"  # Contact phone
CONTACT_FAX = "(260) 459-2779"  # Contact secure fax

# ===============================
# HARDCODED FORM FIELD VALUES (UNCHANGED)
# ===============================
PROCEDURE_QUANTITY = "1"  # Procedure quantity
PROCEDURE_QUANTITY_TYPE = "Units"  # Procedure quantity type

# Provider info form values
PROVIDER_SPECIALTY = "Internal Medicine"
PROVIDER_CITY = "Fort Wayne"
PROVIDER_STATE = "Indiana"
PROVIDER_ZIP = "46804"

PROVIDER_SPECIALTY1 = "Internal Medicine"
PROVIDER_CITY1 = "Fort Wayne"
PROVIDER_STATE1 = "Indiana"
PROVIDER_ZIP1 = "46804"
PROVIDER_NPI1 = "1871523787"  # Provider NPI

# ===============================
# CSV DATA INTEGRATION
# ===============================
def load_csv_data():
    """Load CSV data from automation folder"""
    try:
        base_path = os.path.dirname(os.path.abspath(__file__))
        csv_file_path = os.path.join(base_path, "humanadata.csv")

        if not os.path.exists(csv_file_path):
            logger.error(f"CSV file not found at: {csv_file_path}")
            logger.error("Please make sure 'humanadata.csv' is in the same folder as the script")
            return None

        
        df = pd.read_csv(csv_file_path)
        
        # Validate required columns
        required_columns = [
            'Member ID', 'Patient Date of Birth', 'Service From Date', 
            'Procedure Code', 'Service Type', 'From Date', 'To Date', 'Diagnosis Code'
        ]
        
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            logger.error(f"Missing required columns: {missing_columns}")
            return None
        
        # Convert date columns to proper format (MM/DD/YYYY)
        date_columns = ['Patient Date of Birth', 'Service From Date', 'From Date', 'To Date']
        for col in date_columns:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors='coerce').dt.strftime('%m/%d/%Y')
        
        logger.info(f"Successfully loaded {len(df)} records from CSV")
        logger.info(f"CSV file location: {csv_file_path}")
        
        # Display first few records for verification
        logger.info("First 3 records:")
        for idx, row in df.head(3).iterrows():
            logger.info(f"Record {idx + 1}: Member ID={row['Member ID']}, DOB={row['Patient Date of Birth']}")
        
        return df.to_dict('records')  # Convert to list of dictionaries
        
    except Exception as e:
        logger.error(f"Error loading CSV data: {str(e)}")
        return None

def get_current_record_data(record):
    """Extract data for current record from CSV"""
    return {
        'MEMBER_ID': str(record['Member ID']),
        'PATIENT_DOB': str(record['Patient Date of Birth']),
        'SERVICE_FROM_DATE': str(record['Service From Date']),
        'SERVICE_TO_DATE': str(record['To Date']),
        'SERVICE_TYPE': str(record['Service Type']),
        'DIAGNOSIS_CODE': str(record['Diagnosis Code']),
        'PROCEDURE_CODE': str(record['Procedure Code'])
    }

# ===============================
# SETUP LOGGING
# ===============================
os.makedirs("logs", exist_ok=True)
os.makedirs("screenshots", exist_ok=True)

log_filename = f"logs/humana_auth_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_filename),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("humana_auth_bot")

# ===============================
# CONFIGURATION
# ===============================
TIMEOUT = 20
LONG_TIMEOUT = 60
VERY_LONG_TIMEOUT = 120

# Element locators
LOCATORS = {
    "login_link": (By.CSS_SELECTOR, "a[href='https://apps.availity.com/web/onboarding/availity-fr-ui/']"),
    "username_input": (By.ID, "userId"),
    "password_input": (By.ID, "password"),
    "sign_in_button": (By.XPATH, "//button[contains(text(), 'Sign In')]"),
    "sms_option": (By.XPATH, "//label[contains(., 'Text me at')]"),
    "continue_button": (By.XPATH, "//button[contains(text(), 'Continue')]"),
    "patient_registration": (By.XPATH, "//a[contains(text(), 'Patient Registration')]"),
    "auth_and_referrals": (By.XPATH, "//div[contains(@class, 'media-body') and contains(., 'Authorizations & Referrals')]"),
    "cookie_button": (By.XPATH, "//button[contains(text(), 'Accept All Cookies')]"),
    "new_request_button": (By.XPATH, "//button[contains(@class, 'btn-primary') and contains(text(), 'New Request')]"),
    "authorization_request_link": (By.ID, "navigation-authorizations"),
    "continue_with_submission_button": (By.XPATH, "//button[contains(text(), 'Continue with Submission')]"),
    "next_button": (By.XPATH, "//button[contains(text(), 'Next')]"),
}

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

def wait_for_page_load(driver, timeout=20):
    """Enhanced page load waiting"""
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

def wait_for_and_find_element(driver, locator, description="element", timeout=TIMEOUT):
    """Wait for an element to be present and return it"""
    logger.info(f"Looking for {description}...")
    try:
        element = WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located(locator)
        )
        logger.info(f"Found {description}")
        return element
    except Exception as e:
        logger.error(f"Failed to find {description}: {str(e)}")
        take_screenshot(driver, f"element_not_found_{description.replace(' ', '_')}")
        return None

def navigate_to_url(driver, url, description="page"):
    """Navigate to a URL with enhanced error handling"""
    logger.info(f"Navigating to {description} at {url}")
    try:
        driver.get(url)
        wait_for_page_load(driver)
        logger.info(f"Successfully loaded {description}")
        return True
    except Exception as e:
        logger.error(f"Failed to navigate to {description}: {str(e)}")
        take_screenshot(driver, f"navigation_failed_{description.replace(' ', '_')}")
        return False

def handle_select2_dropdown(driver, field_label, value_to_select):
    """Generic function to handle Select2 dropdown fields"""
    logger.info(f"Handling Select2 dropdown for {field_label}...")
    
    try:
        select2_elements = driver.find_elements(By.CSS_SELECTOR, "span.select2-chosen")
        logger.info(f"Found {len(select2_elements)} select2-chosen elements")
        
        field_element = None
        for i, element in enumerate(select2_elements):
            try:
                parent_text = driver.execute_script("return arguments[0].parentElement.parentElement.textContent || '';", element)
                logger.info(f"Element {i} parent text: {parent_text}")
                
                if field_label in parent_text:
                    field_element = element
                    logger.info(f"Found {field_label} dropdown with parent text: {parent_text}")
                    break
            except:
                logger.info(f"Couldn't get text for element {i}")
        
        if not field_element:
            logger.info(f"Trying JavaScript to find {field_label} dropdown")
            field_element = driver.execute_script(f"""
                var labels = document.querySelectorAll('label');
                for (let label of labels) {{
                    if (label.textContent.includes('{field_label}')) {{
                        let container = label.closest('div').querySelector('.select2-container');
                        if (container) {{
                            return container.querySelector('span.select2-chosen') || container;
                        }}
                    }}
                }}
                return null;
            """)
        
        if not field_element:
            logger.error(f"Could not find dropdown for {field_label}")
            return False
        
        safe_click(driver, field_element, f"{field_label} dropdown")
        time.sleep(1)
        
        try:
            search_inputs = driver.find_elements(By.CSS_SELECTOR, "input.select2-input, div.select2-search input")
            
            search_input = None
            for input_elem in search_inputs:
                if input_elem.is_displayed():
                    search_input = input_elem
                    break
        except Exception as e:
            logger.info(f"Could not find any visible search input: {str(e)}")
        
        if search_input:
            ActionChains(driver).move_to_element(search_input).click().perform()
            time.sleep(0.5)
            search_input.clear()
            
            logger.info(f"Typing '{value_to_select}' in search field")
            for char in value_to_select:
                search_input.send_keys(char)
                time.sleep(0.2)
            
            time.sleep(1)
            search_input.send_keys(Keys.ENTER)
            logger.info("Pressed Enter to select option")
            time.sleep(1)
            return True
        else:
            logger.error(f"Could not find search input for {field_label}")
            return False
            
    except Exception as e:
        logger.error(f"Error handling Select2 dropdown for {field_label}: {str(e)}")
        return False

# ===============================
# MAIN WORKFLOW FUNCTIONS
# ===============================
def perform_login_sequence(driver):
    """Perform the complete login sequence"""
    try:
        # Step 1: Navigate to Availity
        logger.info("Step 1: Navigating to Availity")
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
        logger.info("Step 2: Clicking on Essentials Login")
        driver.execute_script("window.scrollTo(0, 0);")
        login_link = wait_for_and_find_element(driver, LOCATORS["login_link"], "login link")
        if not login_link or not safe_click(driver, login_link, "Essentials Login link"):
            return False
        
        wait_for_page_load(driver)
        
        # Step 3: Login with credentials
        logger.info("Step 3: Entering login credentials")
        username_field = wait_for_and_find_element(driver, LOCATORS["username_input"], "username field")
        password_field = wait_for_and_find_element(driver, LOCATORS["password_input"], "password field")
        sign_in_button = wait_for_and_find_element(driver, LOCATORS["sign_in_button"], "sign in button")
        
        if not all([username_field, password_field, sign_in_button]):
            return False
        
        username_field.clear()
        username_field.send_keys(EMAIL)
        password_field.clear()
        password_field.send_keys(PASSWORD)
        
        if not safe_click(driver, sign_in_button, "Sign In button"):
            return False
        
        # Step 4: Handle 2FA selection
        logger.info("Step 4: Setting up 2FA")
        try:
            sms_option = WebDriverWait(driver, TIMEOUT).until(
                EC.presence_of_element_located(LOCATORS["sms_option"])
            )
            safe_click(driver, sms_option, "SMS option")
            
            continue_button = WebDriverWait(driver, TIMEOUT).until(
                EC.element_to_be_clickable(LOCATORS["continue_button"])
            )
            safe_click(driver, continue_button, "Continue button")
        except Exception as e:
            logger.warning(f"2FA method selection failed: {str(e)}")
        
        # Step 5: Manual 2FA entry
        logger.info("Step 5: Waiting for manual 2FA entry")
        input("Enter 2FA code manually, click 1st Continue, wait for second screen to load, then press ENTER...")
        
        try:
            final_continue = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "//button[text()='Continue']"))
            )
            safe_click(final_continue, "final Continue button")
        except Exception as e:
            logger.warning(f"Final Continue click failed: {str(e)}")
        
        # Step 6: Wait for dashboard and navigate to Auth & Referrals
        logger.info("Step 6: Navigating to Authorizations & Referrals")
        wait_for_page_load(driver, LONG_TIMEOUT)
        take_screenshot(driver, "dashboard")
        
        # Navigate to Patient Registration
        patient_reg_element = wait_for_and_find_element(
            driver, LOCATORS["patient_registration"], "Patient Registration", TIMEOUT
        )
        if not patient_reg_element:
            return False
        
        ActionChains(driver).move_to_element(patient_reg_element).perform()
        time.sleep(2)
        
        if not safe_click(driver, patient_reg_element, "Patient Registration"):
            return False
        
        time.sleep(3)
        wait_for_page_load(driver)
        
        # Click on Authorizations & Referrals
        auth_ref_element = wait_for_and_find_element(
            driver, LOCATORS["auth_and_referrals"], "Authorizations & Referrals", TIMEOUT
        )
        if not auth_ref_element:
            try:
                auth_ref_element = WebDriverWait(driver, TIMEOUT).until(
                    EC.element_to_be_clickable((By.XPATH, "//a[contains(text(), 'Authorizations & Referrals')]"))
                )
            except Exception as e:
                logger.error(f"Could not find Authorizations & Referrals: {str(e)}")
                return False
        
        if not safe_click(driver, auth_ref_element, "Authorizations & Referrals"):
            return False
        
        time.sleep(3)
        wait_for_page_load(driver, LONG_TIMEOUT)
        
        # Click on Authorization Request link
        if not click_authorization_request(driver):
            return False
        
        return True
        
    except Exception as e:
        logger.error(f"Login sequence failed: {str(e)}")
        return False

def click_authorization_request(driver):
    """Click on the Authorization Request link"""
    logger.info("Looking for Authorization Request link...")
    
    try:
        frames = driver.find_elements(By.TAG_NAME, "iframe")
        logger.info(f"Found {len(frames)} iframes")
        
        if len(frames) >= 2:
            driver.switch_to.frame(frames[1])
            logger.info("Switched to iframe 2")
            
            auth_link = WebDriverWait(driver, TIMEOUT).until(
                EC.element_to_be_clickable((By.ID, "navigation-authorizations"))
            )
            
            if safe_click(driver, auth_link, "Authorization Request link in iframe 2"):
                logger.info("Clicked on Authorization Request link")
                wait_for_page_load(driver)
                return True
    except Exception as e:
        logger.error(f"Error finding Authorization Request link: {str(e)}")
    
    try:
        driver.switch_to.default_content()
    except:
        pass
    return False

def fill_authorization_form(driver):
    """Fill out the Authorization Request form with HUMANA"""
    logger.info("Starting to fill Authorization Request form...")
    
    try:
        driver.switch_to.default_content()
    except Exception as e:
        logger.warning(f"Error switching to default content: {str(e)}")

    time.sleep(3)
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    
    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])
            logger.info("Switched to iframe 2")
            
            # Select HUMANA as payer
            select2_elements = driver.find_elements(By.CSS_SELECTOR, "span.select2-chosen")
            payer_element = None
            
            for i, element in enumerate(select2_elements):
                try:
                    text = element.text
                    if "Select a Payer" in text:
                        payer_element = element
                        break
                except:
                    continue
            
            if not payer_element and len(select2_elements) >= 3:
                payer_element = select2_elements[2]
            
            if payer_element:
                safe_click(driver, payer_element, "Payer dropdown")
                time.sleep(1)
                
                search_inputs = driver.find_elements(By.CSS_SELECTOR, "input.select2-input, div.select2-search input")
                search_input = None
                for input_elem in search_inputs:
                    if input_elem.is_displayed():
                        search_input = input_elem
                        break
                
                if search_input:
                    ActionChains(driver).move_to_element(search_input).click().perform()
                    time.sleep(0.5)
                    search_input.clear()
                    
                    for char in "HUMANA":
                        search_input.send_keys(char)
                        time.sleep(0.2)
                    
                    time.sleep(1)
                    search_input.send_keys(Keys.ENTER)
                    time.sleep(2)
            
            # Select Outpatient Authorization as request type
            select2_elements = driver.find_elements(By.CSS_SELECTOR, "span.select2-chosen")
            request_type_element = None
            
            for i, element in enumerate(select2_elements):
                try:
                    text = element.text
                    if "Select Authorization Type" in text or "Request Type" in text:
                        request_type_element = element
                        break
                except:
                    continue
            
            if not request_type_element and len(select2_elements) >= 4:
                request_type_element = select2_elements[3]
            
            if request_type_element:
                safe_click(driver, request_type_element, "Request Type dropdown")
                time.sleep(1)
                
                try:
                    outpatient_option = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, "//div[contains(text(), 'Outpatient Authorization')]"))
                    )
                    safe_click(driver, outpatient_option, "Outpatient Authorization option")
                    time.sleep(2)
                except Exception as e:
                    driver.execute_script("""
                        var options = document.querySelectorAll('.select2-results div');
                        for (var i = 0; i < options.length; i++) {
                            if (options[i].textContent.includes('Outpatient')) {
                                options[i].click();
                                break;
                            }
                        }
                    """)
                    time.sleep(2)
            
            driver.switch_to.default_content()
            return True
            
        except Exception as e:
            logger.error(f"Error in iframe 2: {str(e)}")
            driver.switch_to.default_content()
    
    return False

def fill_patient_info_form_with_data(driver, record_data):
    """Fill out the Patient Information form with CSV data"""
    logger.info(f"Filling patient info form with data: {record_data}")
    
    try:
        driver.switch_to.default_content()
    except Exception as e:
        logger.warning(f"Error switching to default content: {str(e)}")

    time.sleep(3)
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    
    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])
            logger.info("Switched to iframe 2")
            
            # Fill Member ID
            try:
                member_id_field = driver.execute_script("""
                    var inputs = document.querySelectorAll('input[type="text"]');
                    for (let input of inputs) {
                        let parentDiv = input.closest('div');
                        if (parentDiv) {
                            let errorMsg = parentDiv.querySelector('.invalid-feedback');
                            if (errorMsg && errorMsg.textContent.includes('Member ID')) {
                                return input;
                            }
                        }
                        let nearbyText = input.parentElement.textContent || '';
                        if (nearbyText.includes('Member ID')) {
                            return input;
                        }
                        if (input.id.includes('memberId') || 
                            input.name.includes('memberId')) {
                            return input;
                        }
                    }
                    return null;
                """)
                
                if member_id_field:
                    driver.execute_script("arguments[0].style.border='5px solid green'", member_id_field)
                    member_id_field.clear()
                    time.sleep(0.5)
                    ActionChains(driver).move_to_element(member_id_field).click().perform()
                    time.sleep(0.5)
                    
                    for char in record_data['MEMBER_ID']:
                        member_id_field.send_keys(char)
                        time.sleep(0.1)
                    
                    logger.info(f"Filled Member ID: {record_data['MEMBER_ID']}")
            except Exception as e:
                logger.error(f"Error filling Member ID: {str(e)}")
            
            # Fill Patient DOB - MODIFIED to ensure it uses CSV data and types slowly
            try:
                dob_field = driver.execute_script("""
                    var inputs = document.querySelectorAll('input[type="text"]');
                    for (let input of inputs) {
                        if (input.placeholder && input.placeholder.includes('mm/dd/yyyy')) {
                            return input;
                        }
                        let nearbyText = input.parentElement.textContent || '';
                        if (nearbyText.includes('Date of Birth') || nearbyText.includes('DOB')) {
                            return input;
                        }
                        if (input.id.includes('birthDate') || 
                            input.name.includes('birthDate') ||
                            input.id.includes('patient.birthDate')) {
                            return input;
                        }
                    }
                    return null;
                """)
                
                if dob_field:
                    driver.execute_script("arguments[0].style.border='5px solid green'", dob_field)
                    dob_field.clear()
                    time.sleep(0.5)
                    ActionChains(driver).move_to_element(dob_field).click().perform()
                    time.sleep(0.5)
                    
                    # Make sure we have a valid DOB from CSV
                    if record_data['PATIENT_DOB'] and record_data['PATIENT_DOB'] != 'nan':
                        # Type each character slowly
                        for char in record_data['PATIENT_DOB']:
                            dob_field.send_keys(char)
                            time.sleep(0.2)  # Slightly longer delay for DOB field
                        
                        logger.info(f"Filled Patient DOB from CSV: {record_data['PATIENT_DOB']}")
                    else:
                        logger.error("Missing DOB in CSV data")
                    
                    dob_field.send_keys(Keys.TAB)
                else:
                    logger.error("Could not find DOB field")
            except Exception as e:
                logger.error(f"Error filling Patient DOB: {str(e)}")
            
            # Fill Service From Date
            try:
                service_from_date_field = driver.execute_script("""
                    var inputs = document.querySelectorAll('input[type="text"]');
                    for (let input of inputs) {
                        let nearbyText = input.parentElement.textContent || '';
                        if (nearbyText.includes('Service From Date')) {
                            return input;
                        }
                        if (input.id && input.id.includes('fromDate')) {
                            return input;
                        }
                    }
                    return null;
                """)
                
                if service_from_date_field:
                    driver.execute_script("arguments[0].style.border='5px solid green'", service_from_date_field)
                    service_from_date_field.clear()
                    time.sleep(0.5)
                    ActionChains(driver).move_to_element(service_from_date_field).click().perform()
                    time.sleep(0.5)
                    
                    for char in record_data['SERVICE_FROM_DATE']:
                        service_from_date_field.send_keys(char)
                        time.sleep(0.1)
                    
                    service_from_date_field.send_keys(Keys.TAB)
                    logger.info(f"Filled Service From Date: {record_data['SERVICE_FROM_DATE']}")
            except Exception as e:
                logger.error(f"Error filling Service From Date: {str(e)}")
            
            # Fill Procedure Code dropdown
            try:
                if handle_select2_dropdown(driver, "Procedure Code", record_data['PROCEDURE_CODE']):
                    logger.info(f"Filled Procedure Code: {record_data['PROCEDURE_CODE']}")
            except Exception as e:
                logger.error(f"Error filling Procedure Code: {str(e)}")
            
            # Fill Provider NPI
            try:
                provider_npi_field = driver.execute_script("""
                    var inputs = document.querySelectorAll('input[type="text"]');
                    for (let input of inputs) {
                        let nearbyText = input.parentElement.textContent || '';
                        if (nearbyText.includes('Provider NPI') || nearbyText.includes('Requesting Provider NPI')) {
                            return input;
                        }
                        if (input.id.includes('npi') || 
                            input.name.includes('npi')) {
                            return input;
                        }
                    }
                    return null;
                """)
                
                if provider_npi_field:
                    driver.execute_script("arguments[0].style.border='5px solid green'", provider_npi_field)
                    provider_npi_field.clear()
                    time.sleep(0.5)
                    ActionChains(driver).move_to_element(provider_npi_field).click().perform()
                    time.sleep(0.5)
                    
                    for char in PROVIDER_NPI:
                        provider_npi_field.send_keys(char)
                        time.sleep(0.1)
                    
                    provider_npi_field.send_keys(Keys.TAB)
                    logger.info(f"Filled Provider NPI: {PROVIDER_NPI}")
            except Exception as e:
                logger.error(f"Error filling Provider NPI: {str(e)}")
            
            # Click Next button
            try:
                next_button = WebDriverWait(driver, TIMEOUT).until(
                    EC.element_to_be_clickable((By.ID, "authWizardNextButton"))
                )
                driver.execute_script("arguments[0].style.border='5px solid blue'", next_button)
                time.sleep(1)
                
                safe_click(driver, next_button, "Next button")
                wait_for_page_load(driver)
                logger.info("Successfully completed patient information form")
            except Exception as e:
                logger.error(f"Failed to click Next button: {str(e)}")
                try:
                    driver.execute_script("""
                        var nextButton = document.getElementById('authWizardNextButton');
                        if (!nextButton) {
                            var buttons = document.querySelectorAll('button');
                            for (var i = 0; i < buttons.length; i++) {
                                if (buttons[i].textContent.includes('Next')) {
                                    nextButton = buttons[i];
                                    break;
                                }
                            }
                        }
                        if (nextButton) {
                            nextButton.click();
                            return true;
                        }
                        return false;
                    """)
                    time.sleep(3)
                except Exception as e:
                    logger.error(f"All attempts to click Next button failed: {str(e)}")
                    return False
            
            driver.switch_to.default_content()
            return True
            
        except Exception as e:
            logger.error(f"Error in iframe 2: {str(e)}")
            driver.switch_to.default_content()
    
    return False

def click_continue_with_submission(driver):
    """Click the 'Continue with Submission' button"""
    logger.info("Clicking Continue with Submission button...")
    
    try:
        driver.switch_to.default_content()
    except Exception as e:
        logger.warning(f"Error switching to default content: {str(e)}")

    time.sleep(3)
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    
    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])
            
            try:
                continue_button = WebDriverWait(driver, TIMEOUT).until(
                    EC.element_to_be_clickable(LOCATORS["continue_with_submission_button"])
                )
                driver.execute_script("arguments[0].style.border='5px solid blue'", continue_button)
                time.sleep(1)
                
                safe_click(driver, continue_button, "Continue with Submission button")
                wait_for_page_load(driver)
                driver.switch_to.default_content()
                return True
            except Exception as e:
                try:
                    driver.execute_script("""
                        var buttons = document.querySelectorAll('button');
                        for (var i = 0; i < buttons.length; i++) {
                            if (buttons[i].textContent.includes('Continue with Submission')) {
                                buttons[i].click();
                                return true;
                            }
                        }
                        return false;
                    """)
                    time.sleep(3)
                    driver.switch_to.default_content()
                    return True
                except Exception as e:
                    logger.error(f"All attempts failed: {str(e)}")
                    driver.switch_to.default_content()
                    return False
        except Exception as e:
            logger.error(f"Error in iframe 2: {str(e)}")
            try:
                driver.switch_to.default_content()
            except:
                pass
            return False
    
    return False

def fill_provider_details(driver):
    """Fill out the provider details page"""
    logger.info("Starting to fill provider details...")
    
    try:
        driver.switch_to.default_content()
    except Exception as e:
        logger.warning(f"Error switching to default content: {str(e)}")

    time.sleep(3)
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    
    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])
            
            # Select provider from dropdown
            provider_dropdown_elements = driver.find_elements(By.CSS_SELECTOR, "span.select2-chosen")
            provider_dropdown = None
            
            for i, element in enumerate(provider_dropdown_elements):
                try:
                    text = element.text
                    if "Select Provider" in text or "Provider" in text:
                        provider_dropdown = element
                        break
                except:
                    continue
            
            if provider_dropdown:
                safe_click(driver, provider_dropdown, "Provider dropdown")
                time.sleep(2)
                
                # Try to select KOLLIPARA or first available option
                try:
                    kollipara_option = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, "//div[contains(text(), 'KOLLIPARA')]"))
                    )
                    safe_click(driver, kollipara_option, "KOLLIPARA option")
                    time.sleep(2)
                except:
                    # Select first available option
                    first_option = driver.execute_script("""
                        var options = document.querySelectorAll('.select2-results div');
                        return options.length > 0 ? options[0] : null;
                    """)
                    if first_option:
                        safe_click(driver, first_option, "First available option")
                        time.sleep(2)
            
            # Fill provider details
            fields_to_fill = [
                ("firstName", "ANURADHA"),
                ("lastName", "KOLLIPARA"),
                ("npi", PROVIDER_NPI),
                ("taxId", PROVIDER_TAX_ID),
                ("contactName", CONTACT_NAME),
                ("contactPhone", CONTACT_PHONE),
                ("contactFax", CONTACT_FAX)
            ]
            
            for field_id, value in fields_to_fill:
                try:
                    field = driver.find_element(By.XPATH, f"//input[contains(@id, '{field_id}')]")
                    driver.execute_script("arguments[0].style.border='5px solid green'", field)
                    field.clear()
                    time.sleep(0.5)
                    ActionChains(driver).move_to_element(field).click().perform()
                    time.sleep(0.5)
                    
                    for char in value:
                        field.send_keys(char)
                        time.sleep(0.1)
                    
                    field.send_keys(Keys.TAB)
                    logger.info(f"Filled {field_id}: {value}")
                except Exception as e:
                    logger.error(f"Error filling {field_id}: {str(e)}")
            
            # Click Next button
            try:
                next_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Next')]"))
                )
                driver.execute_script("arguments[0].style.border='5px solid blue'", next_button)
                time.sleep(1)
                
                safe_click(driver, next_button, "Next button after provider details")
                wait_for_page_load(driver)
                driver.switch_to.default_content()
                return True
            except Exception as e:
                try:
                    driver.execute_script("""
                        var buttons = document.querySelectorAll('button');
                        for (var i = 0; i < buttons.length; i++) {
                            if (buttons[i].textContent.includes('Next')) {
                                buttons[i].click();
                                return true;
                            }
                        }
                        return false;
                    """)
                    time.sleep(3)
                    driver.switch_to.default_content()
                    return True
                except Exception as e:
                    logger.error(f"All attempts to click Next button failed: {str(e)}")
                    driver.switch_to.default_content()
                    return False
        except Exception as e:
            logger.error(f"Error in iframe 2: {str(e)}")
            try:
                driver.switch_to.default_content()
            except:
                pass
            return False
    
    return False

def fill_service_details_with_data(driver, record_data):
    """Fill out the service details page with CSV data"""
    logger.info(f"Filling service details with data: {record_data}")
    
    try:
        driver.switch_to.default_content()
    except Exception as e:
        logger.warning(f"Error switching to default content: {str(e)}")

    time.sleep(3)
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    
    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])
            
            # Fill Service Type dropdown
            try:
                if handle_select2_dropdown(driver, "Service Type", record_data['SERVICE_TYPE']):
                    logger.info(f"Successfully filled Service Type: {record_data['SERVICE_TYPE']}")
            except Exception as e:
                logger.error(f"Error with Service Type field: {str(e)}")
            
            # Fill Place of Service dropdown
            try:
                if handle_select2_dropdown(driver, "Place of Service", "11 - Office"):
                    logger.info("Successfully filled Place of Service")
            except Exception as e:
                logger.error(f"Error with Place of Service field: {str(e)}")
            
            # Fill From Date
            try:
                from_date_field = driver.execute_script("""
                    var inputs = document.querySelectorAll('input[type="text"]');
                    for (let input of inputs) {
                        let nearbyText = input.parentElement.textContent || '';
                        if (nearbyText.includes('From Date')) {
                            return input;
                        }
                        if (input.id && input.id.includes('fromDate')) {
                            return input;
                        }
                    }
                    return null;
                """)
                
                if from_date_field:
                    driver.execute_script("arguments[0].style.border='5px solid green'", from_date_field)
                    from_date_field.clear()
                    time.sleep(0.5)
                    ActionChains(driver).move_to_element(from_date_field).click().perform()
                    time.sleep(0.5)
                    
                    for char in record_data['SERVICE_FROM_DATE']:
                        from_date_field.send_keys(char)
                        time.sleep(0.1)
                    
                    from_date_field.send_keys(Keys.TAB)
                    logger.info(f"Filled From Date: {record_data['SERVICE_FROM_DATE']}")
            except Exception as e:
                logger.error(f"Error with From Date field: {str(e)}")
            
            # Fill To Date
            try:
                to_date_field = driver.execute_script("""
                    var inputs = document.querySelectorAll('input[type="text"]');
                    for (let input of inputs) {
                        let nearbyText = input.parentElement.textContent || '';
                        if (nearbyText.includes('To Date')) {
                            return input;
                        }
                        if (input.id && input.id.includes('toDate')) {
                            return input;
                        }
                    }
                    return null;
                """)
                
                if to_date_field:
                    driver.execute_script("arguments[0].style.border='5px solid green'", to_date_field)
                    to_date_field.clear()
                    time.sleep(0.5)
                    ActionChains(driver).move_to_element(to_date_field).click().perform()
                    time.sleep(0.5)
                    
                    for char in record_data['SERVICE_TO_DATE']:
                        to_date_field.send_keys(char)
                        time.sleep(0.1)
                    
                    to_date_field.send_keys(Keys.TAB)
                    logger.info(f"Filled To Date: {record_data['SERVICE_TO_DATE']}")
            except Exception as e:
                logger.error(f"Error with To Date field: {str(e)}")
            
            # Fill Quantity field
            try:
                quantity_input = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.ID, "quantity"))
                )
                driver.execute_script("arguments[0].style.border='5px solid green'", quantity_input)
                quantity_input.clear()
                time.sleep(1)
                quantity_input.send_keys("1")
                quantity_input.send_keys(Keys.TAB)
                logger.info("Filled Quantity field: 1")
            except Exception as e:
                logger.error(f"Error with Quantity field: {str(e)}")
            
            # Fill Diagnosis Code dropdown
            try:
                if handle_select2_dropdown(driver, "Diagnosis Code", record_data['DIAGNOSIS_CODE']):
                    logger.info(f"Successfully filled Diagnosis Code: {record_data['DIAGNOSIS_CODE']}")
            except Exception as e:
                logger.error(f"Error with Diagnosis Code field: {str(e)}")
            
            # Fill Procedure Code dropdown
            try:
                if handle_select2_dropdown(driver, "Procedure Code", record_data['PROCEDURE_CODE']):
                    logger.info(f"Successfully filled Procedure Code: {record_data['PROCEDURE_CODE']}")
            except Exception as e:
                logger.error(f"Error with Procedure Code field: {str(e)}")
            
            # Fill Procedure Quantity field
            try:
                procedure_quantity_input = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.ID, "procedures.0.quantity"))
                )
                driver.execute_script("arguments[0].style.border='5px solid green'", procedure_quantity_input)
                procedure_quantity_input.clear()
                time.sleep(1)
                procedure_quantity_input.send_keys("1")
                procedure_quantity_input.send_keys(Keys.TAB)
                logger.info("Filled Procedure Quantity field: 1")
            except Exception as e:
                logger.error(f"Error with Procedure Quantity field: {str(e)}")
            
            # Fill Procedure Quantity Type dropdown
            try:
                if handle_select2_dropdown(driver, "Quantity Type", PROCEDURE_QUANTITY_TYPE):
                    logger.info("Successfully filled Procedure Quantity Type")
            except Exception as e:
                logger.error(f"Error with Procedure Quantity Type field: {str(e)}")
            
            # Click Next button
            try:
                next_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Next')]"))
                )
                driver.execute_script("arguments[0].style.border='5px solid blue'", next_button)
                time.sleep(1)
                
                safe_click(driver, next_button, "Next button after service details")
                wait_for_page_load(driver)
                driver.switch_to.default_content()
                return True
            except Exception as e:
                try:
                    driver.execute_script("""
                        var buttons = document.querySelectorAll('button');
                        for (var i = 0; i < buttons.length; i++) {
                            if (buttons[i].textContent.includes('Next')) {
                                buttons[i].click();
                                return true;
                            }
                        }
                        return false;
                    """)
                    time.sleep(3)
                    driver.switch_to.default_content()
                    return True
                except Exception as e:
                    logger.error(f"All attempts to click Next button failed: {str(e)}")
                    driver.switch_to.default_content()
                    return False
        except Exception as e:
            logger.error(f"Error in iframe 2: {str(e)}")
            try:
                driver.switch_to.default_content()
            except:
                pass
            return False
    
    return False

def fill_provider_info(driver):
    """Fill out the Provider Info form"""
    logger.info("Starting to fill Provider Info form...")
    
    try:
        driver.switch_to.default_content()
    except Exception as e:
        logger.warning(f"Error switching to default content: {str(e)}")

    time.sleep(3)
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    
    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])
            
            # Fill NPI field
            try:
                npi_field = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.XPATH, "//input[contains(@id, 'npi')]"))
                )
                npi_field.clear()
                for char in PROVIDER_NPI:
                    npi_field.send_keys(char)
                    time.sleep(0.1)
                logger.info(f"Filled NPI: {PROVIDER_NPI}")
            except Exception as e:
                logger.error(f"Error filling NPI: {str(e)}")
                return False
            
            # Fill Specialty/Taxonomy field
            try:
                if handle_select2_dropdown(driver, "Specialty / Taxonomy", PROVIDER_SPECIALTY):
                    logger.info("Successfully filled Specialty/Taxonomy")
                else:
                    return False
            except Exception as e:
                logger.error(f"Error with Specialty/Taxonomy field: {str(e)}")
                return False
            
            # Fill City field
            try:
                city_field = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.XPATH, "//input[contains(@id, 'city') or contains(@placeholder, 'City')]"))
                )
                city_field.clear()
                for char in PROVIDER_CITY:
                    city_field.send_keys(char)
                    time.sleep(0.1)
                logger.info(f"Filled City: {PROVIDER_CITY}")
            except Exception as e:
                logger.error(f"Error filling City: {str(e)}")
                return False
            
            # Fill State field
            try:
                if handle_select2_dropdown(driver, "State", PROVIDER_STATE):
                    logger.info("Successfully filled State")
                else:
                    return False
            except Exception as e:
                logger.error(f"Error with State field: {str(e)}")
                return False
            
            # Fill ZIP Code field
            try:
                zip_field = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.XPATH, "//input[contains(@id, 'zip') or contains(@placeholder, 'ZIP')]"))
                )
                zip_field.clear()
                for char in PROVIDER_ZIP:
                    zip_field.send_keys(char)
                    time.sleep(0.1)
                logger.info(f"Filled ZIP Code: {PROVIDER_ZIP}")
            except Exception as e:
                logger.error(f"Error filling ZIP Code: {str(e)}")
                return False
            
            # Click Retrieve Provider Info button
            try:
                retrieve_button = WebDriverWait(driver, 15).until(
                    EC.element_to_be_clickable((By.XPATH, '/html/body/div[1]/app/main/div/div[2]/div[2]/div/div/form/div[3]/div/div/div/fieldset/div[2]/div[3]/div[1]/input'))
                )
                retrieve_button.click()
                logger.info("Clicked 'Retrieve Provider Info'")

                WebDriverWait(driver, 15).until(
                    EC.presence_of_element_located((By.XPATH, '/html/body/div[1]/app/main/div/div[2]/div[2]/div/div/form/div[3]/div/div/div/fieldset/div[2]/div[4]/div/div/fieldset/div/table'))
                )
                logger.info("Provider search results loaded")
            except Exception as e:
                logger.error(f"Error during 'Retrieve Provider Info': {e}")
                return False
            
            # Click Select button
            try:
                select_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, '/html/body/div[1]/app/main/div/div[2]/div[2]/div/div/form/div[3]/div/div/div/fieldset/div[2]/div[4]/div/div/fieldset/div/table/tbody/tr/td[4]/input'))
                )
                select_button.click()
                logger.info("Clicked first 'Select' button for initial provider")
                time.sleep(2)
            except Exception as e:
                logger.error(f"Error clicking first Select button: {e}")
                return False 

            driver.switch_to.default_content()
            return True
            
        except Exception as e:
            logger.error(f"Error in iframe 2: {str(e)}")
            try:
                driver.switch_to.default_content()
            except:
                pass
            return False
    
    return False

def rendering_facility_info_precision_specialty(driver):
    """Fill rendering facility info with precision targeting"""
    logger.info("Starting Rendering Facility Info...")
    
    try:
        driver.switch_to.default_content()
    except Exception as e:
        logger.warning(f"Error switching to default content: {str(e)}")

    time.sleep(3)
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    
    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])
            
            # Find rendering facility section
            rendering_facility_section = None
            try:
                rendering_facility_section = driver.find_element(By.XPATH, "//fieldset[.//input[contains(@id, 'renderingProviders.facility')]]")
                driver.execute_script("arguments[0].style.border='5px solid red'", rendering_facility_section)
            except:
                logger.error("Could not find rendering facility section")
                return False
            
            # Fill NPI field
            try:
                npi_field = driver.find_element(By.ID, "search.renderingProviders.facility.0.npi")
                driver.execute_script("arguments[0].style.border='5px solid green'", npi_field)
                npi_field.clear()
                time.sleep(0.5)
                
                for char in PROVIDER_NPI1:
                    npi_field.send_keys(char)
                    time.sleep(0.1)
                
                logger.info(f"Filled NPI: {PROVIDER_NPI1}")
            except Exception as e:
                logger.error(f"Error filling NPI: {str(e)}")
                return False
            
            # Handle Specialty dropdown
            specialty_success = False
            try:
                specialty_candidates = rendering_facility_section.find_elements(By.XPATH, ".//span[contains(@id, 'select2-chosen-') and contains(@class, 'select2-chosen')]")
                
                specialty_dropdown = None
                for candidate in specialty_candidates:
                    try:
                        parent_div = candidate.find_element(By.XPATH, "./ancestor::div[contains(@class, 'form-group') or contains(@class, 'field')]")
                        parent_text = parent_div.text.lower()
                        
                        if 'specialty' in parent_text or 'taxonomy' in parent_text:
                            specialty_dropdown = candidate
                            break
                    except:
                        continue
                
                if not specialty_dropdown and specialty_candidates:
                    for candidate in specialty_candidates:
                        candidate_id = candidate.get_attribute('id')
                        if 'npi' not in candidate_id.lower():
                            specialty_dropdown = candidate
                            break
                
                if specialty_dropdown:
                    driver.execute_script("arguments[0].style.border='5px solid blue'", specialty_dropdown)
                    safe_click(driver, specialty_dropdown, "Specialty dropdown")
                    time.sleep(3)
                    
                    search_inputs = driver.find_elements(By.XPATH, "//input[contains(@id, 's2id_autogen') and contains(@id, '_search') and contains(@class, 'select2-input')]")
                    search_input = None
                    for inp in search_inputs:
                        if inp.is_displayed():
                            search_input = inp
                            break
                    
                    if not search_input:
                        search_inputs = driver.find_elements(By.CSS_SELECTOR, "input.select2-input")
                        for inp in search_inputs:
                            if inp.is_displayed() and inp.is_enabled():
                                search_input = inp
                                break
                    
                    if search_input:
                        driver.execute_script("arguments[0].style.border='5px solid orange'", search_input)
                        search_input.click()
                        search_input.clear()
                        time.sleep(0.5)
                        
                        for char in PROVIDER_SPECIALTY1:
                            search_input.send_keys(char)
                            time.sleep(0.2)
                        
                        time.sleep(2)
                        search_input.send_keys(Keys.ENTER)
                        time.sleep(2)
                        
                        logger.info("Successfully filled Specialty")
                        specialty_success = True
                    else:
                        logger.error("Could not find search input after opening dropdown")
                else:
                    logger.error("Could not find specialty dropdown")
                    
            except Exception as e:
                logger.error(f"Error with specialty dropdown: {str(e)}")
            
            if not specialty_success:
                logger.error("All specialty strategies failed")
                return False
            
            # Fill City field
            try:
                city_field = driver.find_element(By.ID, "search.renderingProviders.facility.0.city")
                driver.execute_script("arguments[0].style.border='5px solid green'", city_field)
                city_field.clear()
                time.sleep(0.5)
                
                for char in PROVIDER_CITY1:
                    city_field.send_keys(char)
                    time.sleep(0.1)
                
                logger.info(f"Filled City: {PROVIDER_CITY1}")
            except Exception as e:
                logger.error(f"Error filling City: {str(e)}")
                return False
            
            # Handle State dropdown
            try:
                state_container = driver.find_element(By.ID, "s2id_search.renderingProviders.facility.0.stateCode")
                state_dropdown = state_container.find_element(By.CSS_SELECTOR, "a.select2-choice")
                driver.execute_script("arguments[0].style.border='5px solid purple'", state_dropdown)
                
                safe_click(driver, state_dropdown, "State dropdown")
                time.sleep(3)
                
                search_inputs = driver.find_elements(By.XPATH, "//input[contains(@id, 's2id_autogen') and contains(@id, '_search')]")
                search_input = None
                for inp in search_inputs:
                    if inp.is_displayed():
                        search_input = inp
                        break
                
                if search_input:
                    search_input.click()
                    search_input.clear()
                    time.sleep(0.5)
                    
                    for char in PROVIDER_STATE1:
                        search_input.send_keys(char)
                        time.sleep(0.2)
                    
                    time.sleep(2)
                    search_input.send_keys(Keys.ENTER)
                    time.sleep(2)
                    
                    logger.info("Successfully filled State")
                else:
                    logger.error("Could not find state search input")
                    return False
                    
            except Exception as e:
                logger.error(f"Error with state dropdown: {str(e)}")
                return False
            
            # Fill ZIP Code field
            try:
                zip_field = driver.find_element(By.ID, "search.renderingProviders.facility.0.zipCode")
                driver.execute_script("arguments[0].style.border='5px solid green'", zip_field)
                zip_field.clear()
                time.sleep(0.5)
                
                for char in PROVIDER_ZIP1:
                    zip_field.send_keys(char)
                    time.sleep(0.1)
                
                logger.info(f"Filled ZIP Code: {PROVIDER_ZIP1}")
            except Exception as e:
                logger.error(f"Error filling ZIP: {str(e)}")
                return False
            
            # Click Retrieve Provider Info button
            try:
                retrieve_button = driver.find_element(By.XPATH, '//*[@id="renderingProvidersForm"]/div[4]/div/div/div/fieldset/div[2]/div[3]/div[1]/input')
                driver.execute_script("arguments[0].style.border='5px solid gold'", retrieve_button)
                
                safe_click(driver, retrieve_button, "Retrieve Provider Info button")
                logger.info("Clicked Retrieve Provider Info")
                
                try:
                    WebDriverWait(driver, 20).until(
                        EC.presence_of_element_located((By.XPATH, "//table[.//th[contains(text(), 'Provider Info')] or .//th[contains(text(), 'Taxonomy')] or .//th[contains(text(), 'Address')] or .//td[contains(text(), 'Select')]]"))
                    )
                    logger.info("Provider search results loaded")
                except Exception as e:
                    logger.warning(f"Timeout waiting for results table: {str(e)}")
                
            except Exception as e:
                logger.error(f"Error clicking Retrieve Provider Info: {str(e)}")
                return False
            
            # Click Select button
            try:
                select_button = None
                
                selectors = [
                    "//table//input[@type='button' and contains(@value, 'Select')]",
                    "//table//button[contains(text(), 'Select')]",
                    "//input[@value='Select']",
                    "//button[text()='Select']"
                ]
                
                for selector in selectors:
                    try:
                        select_button = WebDriverWait(driver, 10).until(
                            EC.element_to_be_clickable((By.XPATH, selector))
                        )
                        break
                    except:
                        continue
                
                if select_button:
                    driver.execute_script("arguments[0].style.border='5px solid lime'", select_button)
                    safe_click(driver, select_button, "Select button")
                    logger.info("Selected provider")
                    time.sleep(2)
                else:
                    logger.error("Could not find Select button")
                    return False
                
            except Exception as e:
                logger.error(f"Error clicking Select button: {str(e)}")
                return False
            
            driver.switch_to.default_content()
            return True
            
        except Exception as e:
            logger.error(f"Error in iframe 2: {str(e)}")
            try:
                driver.switch_to.default_content()
            except:
                pass
            return False
    
    return False

def complete_submission_sequence(driver):
    """Complete the submission sequence"""
    try:
        # Click Next button after rendering facility
        if not click_next_button_after_rendering_facility(driver):
            return False
        
        # Click Continue to Auth Submission button
        if not click_continue_to_auth_submission_button(driver):
            return False
        
        # Click final Submit button
        if not click_submit_button_final(driver):
            return False
        
        return True
    except Exception as e:
        logger.error(f"Error in submission sequence: {str(e)}")
        return False

def click_next_button_after_rendering_facility(driver):
    """Click the NEXT button after rendering facility info"""
    logger.info("Clicking NEXT button after rendering facility info...")
    
    try:
        driver.switch_to.default_content()
    except Exception as e:
        logger.warning(f"Error switching to default content: {str(e)}")

    time.sleep(3)
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    
    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])
            
            try:
                next_button = WebDriverWait(driver, 15).until(
                    EC.element_to_be_clickable((By.ID, "authWizardNextButton"))
                )
                driver.execute_script("arguments[0].style.border='5px solid blue'", next_button)
                
                if safe_click(driver, next_button, "Next button (authWizardNextButton)"):
                    wait_for_page_load(driver)
                    driver.switch_to.default_content()
                    return True
                    
            except Exception as e:
                try:
                    next_button = WebDriverWait(driver, 10).until(
                        EC.element_to_be_clickable((By.XPATH, "//button[contains(@class, 'btn') and contains(text(), 'Next')]"))
                    )
                    
                    if safe_click(driver, next_button, "Next button (by text)"):
                        wait_for_page_load(driver)
                        driver.switch_to.default_content()
                        return True
                        
                except Exception as e:
                    try:
                        success = driver.execute_script("""
                            var nextButton = document.getElementById('authWizardNextButton');
                            if (!nextButton) {
                                var buttons = document.querySelectorAll('button');
                                for (var i = 0; i < buttons.length; i++) {
                                    if (buttons[i].textContent.includes('Next')) {
                                        nextButton = buttons[i];
                                        break;
                                    }
                                }
                            }
                            if (nextButton) {
                                nextButton.click();
                                return true;
                            }
                            return false;
                        """)
                        
                        if success:
                            time.sleep(3)
                            wait_for_page_load(driver)
                            driver.switch_to.default_content()
                            return True
                            
                    except Exception as e:
                        logger.error(f"All strategies failed: {str(e)}")
            
            driver.switch_to.default_content()
            return False
            
        except Exception as e:
            logger.error(f"Error in iframe 2: {str(e)}")
            try:
                driver.switch_to.default_content()
            except:
                pass
            return False
    
    return False

def click_continue_to_auth_submission_button(driver):
    """Click the 'Continue to Auth Submission' button"""
    logger.info("Clicking 'Continue to Auth Submission' button...")
    
    try:
        driver.switch_to.default_content()
    except Exception as e:
        logger.warning(f"Error switching to default content: {str(e)}")

    time.sleep(3)
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    
    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])
            
            try:
                continue_button = WebDriverWait(driver, 15).until(
                    EC.element_to_be_clickable((By.ID, "nextStepsButton"))
                )
                driver.execute_script("arguments[0].style.border='5px solid blue'", continue_button)
                
                if safe_click(driver, continue_button, "Continue to Auth Submission button (nextStepsButton)"):
                    wait_for_page_load(driver)
                    driver.switch_to.default_content()
                    return True
                    
            except Exception as e:
                try:
                    continue_button = WebDriverWait(driver, 10).until(
                        EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Continue to Auth Submission')]"))
                    )
                    
                    if safe_click(driver, continue_button, "Continue to Auth Submission button (by text)"):
                        wait_for_page_load(driver)
                        driver.switch_to.default_content()
                        return True
                        
                except Exception as e:
                    try:
                        success = driver.execute_script("""
                            var continueButton = document.getElementById('nextStepsButton');
                            if (!continueButton) {
                                var buttons = document.querySelectorAll('button');
                                for (var i = 0; i < buttons.length; i++) {
                                    if (buttons[i].textContent.includes('Continue to Auth Submission')) {
                                        continueButton = buttons[i];
                                        break;
                                    }
                                }
                            }
                            if (!continueButton) {
                                var buttons = document.querySelectorAll('button');
                                for (var i = 0; i < buttons.length; i++) {
                                    if (buttons[i].textContent.includes('Continue')) {
                                        continueButton = buttons[i];
                                        break;
                                    }
                                }
                            }
                            if (continueButton) {
                                continueButton.click();
                                return true;
                            }
                            return false;
                        """)
                        
                        if success:
                            time.sleep(3)
                            wait_for_page_load(driver)
                            driver.switch_to.default_content()
                            return True
                            
                    except Exception as e:
                        logger.error(f"All strategies failed: {str(e)}")
            
            driver.switch_to.default_content()
            return False
            
        except Exception as e:
            logger.error(f"Error in iframe 2: {str(e)}")
            try:
                driver.switch_to.default_content()
            except:
                pass
            return False
    
    return False

def click_submit_button_final(driver):
    """Click the final 'Submit' button"""
    logger.info("Clicking final 'Submit' button...")
    
    try:
        driver.switch_to.default_content()
    except Exception as e:
        logger.warning(f"Error switching to default content: {str(e)}")

    time.sleep(3)
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    
    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])
            
            try:
                submit_button = WebDriverWait(driver, 15).until(
                    EC.element_to_be_clickable((By.ID, "authWizardNextButton"))
                )
                button_text = submit_button.get_attribute('value') or submit_button.text
                logger.info(f"Button text: '{button_text}'")
                
                driver.execute_script("arguments[0].style.border='5px solid blue'", submit_button)
                
                if safe_click(driver, submit_button, f"Submit button ({button_text})"):
                    time.sleep(5)
                    driver.switch_to.default_content()
                    return True
                    
            except Exception as e:
                try:
                    submit_selectors = [
                        "//button[contains(text(), 'Submit')]",
                        "//input[@type='button' and contains(@value, 'Submit')]",
                        "//input[@type='submit' and contains(@value, 'Submit')]",
                        "//button[contains(@class, 'btn') and contains(text(), 'Submit')]"
                    ]
                    
                    submit_button = None
                    for selector in submit_selectors:
                        try:
                            submit_button = WebDriverWait(driver, 5).until(
                                EC.element_to_be_clickable((By.XPATH, selector))
                            )
                            break
                        except:
                            continue
                    
                    if submit_button:
                        driver.execute_script("arguments[0].style.border='5px solid green'", submit_button)
                        
                        if safe_click(driver, submit_button, "Submit button (by text)"):
                            time.sleep(5)
                            driver.switch_to.default_content()
                            return True
                        
                except Exception as e:
                    try:
                        success = driver.execute_script("""
                            var submitButton = document.getElementById('authWizardNextButton');
                            if (submitButton) {
                                var buttonText = submitButton.value || submitButton.textContent || '';
                                console.log('Found button with text: ' + buttonText);
                                if (!buttonText.toLowerCase().includes('submit')) {
                                    submitButton = null;
                                }
                            }
                            if (!submitButton) {
                                var buttons = document.querySelectorAll('button, input[type="button"], input[type="submit"]');
                                for (var i = 0; i < buttons.length; i++) {
                                    var text = buttons[i].textContent || buttons[i].value || '';
                                    if (text.toLowerCase().includes('submit')) {
                                        submitButton = buttons[i];
                                        console.log('Found Submit button by text: ' + text);
                                        break;
                                    }
                                }
                            }
                            if (submitButton) {
                                submitButton.click();
                                console.log('Clicked Submit button');
                                return true;
                            }
                            console.log('No Submit button found');
                            return false;
                        """)
                        
                        if success:
                            time.sleep(5)
                            driver.switch_to.default_content()
                            return True
                            
                    except Exception as e:
                        logger.error(f"All strategies failed: {str(e)}")
            
            driver.switch_to.default_content()
            return False
            
        except Exception as e:
            logger.error(f"Error in iframe 2: {str(e)}")
            try:
                driver.switch_to.default_content()
            except:
                pass
            return False
    
    return False

def click_new_request_button(driver):
    """Start a new authorization request - IMPROVED VERSION with page refresh fallback"""
    logger.info("\nStarting new authorization request...")
    take_screenshot(driver, "before_new_request_button")

    # Wait for the page to fully load after submission
    wait_for_page_load(driver, LONG_TIMEOUT)
    
    # Wait for any submission result message to appear
    try:
        logger.info("Waiting for submission result message...")
        
        # Generic locator for any result message
        result_message_locator = (By.XPATH, "//div[contains(@class, 'alert') or contains(@class, 'message')]")
        
        # Wait for any result message
        result_message = WebDriverWait(driver, VERY_LONG_TIMEOUT).until(
            EC.visibility_of_element_located(result_message_locator)
        )
        
        if result_message:
            message_text = result_message.text
            logger.info(f"Submission result message: {message_text}")
            take_screenshot(driver, "submission_result_message")
            
            # Additional wait after seeing the result message
            time.sleep(5)
    except Exception as e:
        logger.warning(f"Error waiting for submission result message: {str(e)}")
        logger.warning("Continuing anyway...")
    
    # Make sure we're in the default content (not in an iframe)
    try:
        driver.switch_to.default_content()
        logger.info("Switched to default content")
    except Exception as e:
        logger.warning(f"Error switching to default content: {str(e)}")
    
    # IMPROVED: Try multiple approaches to find and click the New Request button
    success = False
    
    
    # Approach 4: If all approaches failed, try page refresh (YOUR WORKING SOLUTION)
    if not success:
        try:
            logger.info("Approach 4: Trying page refresh to reset form...")
            driver.refresh()
            wait_for_page_load(driver, LONG_TIMEOUT)
            logger.info("Approach 4: Page refresh completed")
            take_screenshot(driver, "after_page_refresh")
            success = True
        except Exception as e:
            logger.error(f"Approach 4 failed: {str(e)}")
    
    # Final verification
    if success:
        # Wait for form to be ready for next iteration
        time.sleep(4)
        take_screenshot(driver, "ready_for_next_iteration")
        logger.info("✓ Successfully prepared for next CSV row")
        return True
    else:
        logger.error("All approaches to start new request failed")
        take_screenshot(driver, "all_new_request_approaches_failed")
        return False

def process_single_record(driver, record_data, is_last_record=False):
    """Process a single record through the entire workflow"""
    try:
        # Fill authorization form with HUMANA
        if not fill_authorization_form(driver):
            return False
        
        # Fill patient info with CSV data
        if not fill_patient_info_form_with_data(driver, record_data):
            return False
        
        # Continue with submission
        if not click_continue_with_submission(driver):
            return False
        
        # Fill provider details (static data)
        if not fill_provider_details(driver):
            return False
        
        # Fill service details with CSV data
        if not fill_service_details_with_data(driver, record_data):
            return False
        
        # Fill provider info
        if not fill_provider_info(driver):
            return False
        
        # Fill rendering facility info
        if not rendering_facility_info_precision_specialty(driver):
            return False
        
        # Complete submission sequence
        if not complete_submission_sequence(driver):
            return False
        
        # Click "New Request" for next iteration (except for last record)
        if not is_last_record:
            if not click_new_request_button(driver):
                logger.warning("Failed to click New Request button, but submission was successful")
        
        return True
        
    except Exception as e:
        logger.error(f"Error in process_single_record: {str(e)}")
        return False

# ===============================
# MAIN FUNCTION WITH CSV INTEGRATION
# ===============================
def run_bot_with_csv():
    """Main function to run the Humana prior authorization bot with CSV data"""
    logger.info("Starting Availity Authorization Workflow Script for Humana with CSV Integration")
    
    # Load CSV data from desktop
    csv_records = load_csv_data()
    if not csv_records:
        logger.error("Failed to load CSV data. Exiting.")
        return
    
    logger.info(f"Processing {len(csv_records)} records from CSV")
    
    try:
        base_path = os.path.dirname(os.path.abspath(__file__))
        chromedriver_path = os.path.join(base_path, "chromedriver")
        service = Service(chromedriver_path)

        options = Options()
        options.add_argument("--start-maximized")
        options.add_argument("--disable-extensions")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")

        driver = webdriver.Chrome(service=service, options=options)
        logger.info("Chrome driver initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize Chrome driver: {str(e)}")
        logger.error("Make sure chromedriver is in the same folder as the script and matches your Chrome version")
        return
    
    successful_submissions = 0
    failed_submissions = 0
    
    try:
        # Perform login once
        if not perform_login_sequence(driver):
            logger.error("Login sequence failed")
            return
        
        # Process each record from CSV
        for record_index, record in enumerate(csv_records, 1):
            logger.info(f"\n{'='*60}")
            logger.info(f"PROCESSING RECORD {record_index} of {len(csv_records)}")
            logger.info(f"{'='*60}")
            
            # Get current record data
            current_data = get_current_record_data(record)
            logger.info(f"Record data: {current_data}")
            
            try:
                # CONDITIONAL PROCESSING BASED ON RECORD INDEX
                if record_index == 1:
                    # For FIRST record: Full process already completed during login
                    logger.info(f"[Record {record_index}] FIRST RECORD - Authorization form already loaded from login")
                else:
                    # For SUBSEQUENT records: Start new request, form will be ready
                    logger.info(f"[Record {record_index}] SUBSEQUENT RECORD - Starting new request")
                    if not click_new_request_button(driver):
                        logger.error(f"Failed to start new request for record {record_index}")
                        failed_submissions += 1
                        continue
        
                # Process the current record (same for all records)
                is_last_record = (record_index == len(csv_records))
                if not process_single_record(driver, current_data, is_last_record):
                    logger.error(f"Failed to process record {record_index}")
                    failed_submissions += 1
                    continue
        
                successful_submissions += 1
                logger.info(f"✅ Successfully processed record {record_index}")
        
                # Add delay between records
                time.sleep(2)
        
            except Exception as e:
                logger.error(f"Error processing record {record_index}: {str(e)}")
                failed_submissions += 1
                continue
        
        # Final summary
        logger.info(f"\n{'='*60}")
        logger.info(f"PROCESSING COMPLETE")
        logger.info(f"{'='*60}")
        logger.info(f"Total records: {len(csv_records)}")
        logger.info(f"Successful submissions: {successful_submissions}")
        logger.info(f"Failed submissions: {failed_submissions}")
        logger.info(f"Success rate: {(successful_submissions/len(csv_records)*100):.1f}%")
        
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        logger.error(traceback.format_exc())
        take_screenshot(driver, "unexpected_error")
    
    logger.info("\nScript execution completed. Browser will remain open for inspection.")
    input("Press Enter to close the browser and exit...")
    driver.quit()

if __name__ == "__main__":
    run_bot_with_csv()
