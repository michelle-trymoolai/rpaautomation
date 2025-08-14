import time
import os
import logging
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
EMAIL = "MichelleP2026"  
PASSWORD = "Password12345#"  

# ===============================
# HARDCODED PATIENT INFO
# ===============================
MEMBER_ID = "GHP912846328"  #  Member ID
PATIENT_DOB = "04/02/2007"  # Patient DOB in mm/dd/yyyy format
SERVICE_FROM_DATE = "06/07/2025"  # Service from date
SERVICE_TO_DATE = "06/07/2025"  # Service to date
PATIENT_GENDER = "Male" 
PATIENT_FIRST_NAME = "JAMES"
PATIENT_LAST_NAME = "BROWNING"
PROVIDER_NAME = "KOLLIPARA"  # Provider to search for
PROVIDER_NPI = "1871523787"  # Provider NPI
PROVIDER_TAX_ID = "352073546"  # Provider Tax ID
CONTACT_NAME = "Michelle Prabhu"  # Contact name
CONTACT_PHONE = "(937) 369-5969"  # Contact phone
CONTACT_FAX = "(260) 459-2779"  # Contact secure fax

# ===============================
# HARDCODED FORM FIELD VALUES
# ===============================
SERVICE_TYPE = "1 - Medical Care"  # Service type
PLACE_OF_SERVICE = "11 - Office"  # Place of service
DIAGNOSIS_CODE = "G912"  # Diagnosis code
PROCEDURE_CODE = "A4719"  # Procedure code "y set" tubing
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
# SETUP LOGGING
# ===============================
# Create logs directory if it doesn't exist
os.makedirs("logs", exist_ok=True)
os.makedirs("screenshots", exist_ok=True)

# Configure logging
log_filename = f"logs/anthem_auth_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_filename),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("anthem_auth_bot")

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
    "sms_option": (By.XPATH, "//label[contains(., 'Text me at')]"),
    "continue_button": (By.XPATH, "//button[contains(text(), 'Continue')]"),
    "patient_registration": (By.XPATH, "//a[contains(text(), 'Patient Registration')]"),
    "auth_and_referrals": (By.XPATH, "//div[contains(@class, 'media-body') and contains(., 'Authorizations & Referrals')]"),
    "cookie_button": (By.XPATH, "//button[contains(text(), 'Accept All Cookies')]"),
    "new_request_button": (By.XPATH, "//button[contains(@class, 'btn-primary') and contains(text(), 'New Request')]"),
    "authorization_request_link": (By.ID, "navigation-authorizations"),
    # Member ID and Patient DOB fields
    "member_id_input": (By.XPATH, "//input[contains(@id, 'subscriber.memberId') or contains(@name, 'memberId')]"),
    "patient_dob_input": (By.XPATH, "//input[contains(@id, 'patient.birthDate') or contains(@placeholder, 'mm/dd/yyyy')]"),
    "service_from_date_input": (By.XPATH, "//input[contains(@id, 'fromDate')]"),
    "provider_dropdown": (By.XPATH, "//span[contains(@id, 'select2-chosen') and contains(@class, 'select2-chosen')]"),
    "provider_search_input": (By.CSS_SELECTOR, "input.select2-input"),
    "next_button": (By.XPATH, "//button[contains(text(), 'Next')]"),
    # specific locators
    "continue_with_submission_button": (By.XPATH, "//button[contains(text(), 'Continue with Submission')]"),
    "provider_npi_input": (By.XPATH, "//input[contains(@id, 'npi')]"),
    "provider_first_name_input": (By.XPATH, "//input[contains(@id, 'firstName')]"),
    "provider_last_name_input": (By.XPATH, "//input[contains(@id, 'lastName')]"),
    "provider_tax_id_input": (By.XPATH, "//input[contains(@id, 'taxId')]"),
    "contact_name_input": (By.XPATH, "//input[contains(@id, 'contactName')]"),
    "contact_phone_input": (By.XPATH, "//input[contains(@id, 'contactPhone')]"),
    "contact_fax_input": (By.XPATH, "//input[contains(@id, 'contactFax')]"),
    # Service details fields
    "service_type_dropdown": (By.XPATH, "//span[contains(text(), 'Service Type')]"),
    "place_of_service_dropdown": (By.XPATH, "//span[contains(text(), 'Place of Service')]"),
    "diagnosis_code_dropdown": (By.XPATH, "//span[contains(text(), 'Diagnosis Code')]"),
    "procedure_code_dropdown": (By.XPATH, "//span[contains(text(), 'Procedure Code')]"),
    "procedure_quantity_input": (By.XPATH, "//input[contains(@id, 'quantity')]"),
    "procedure_quantity_type_dropdown": (By.XPATH, "//span[contains(text(), 'Quantity Type')]"),
    # Rendering provider fields
    "specialty_dropdown": (By.XPATH, "//span[contains(text(), 'Specialty / Taxonomy')]"),
    "city_input": (By.XPATH, "//input[contains(@id, 'city') or contains(@placeholder, 'City')]"),
    "state_dropdown": (By.XPATH, "//span[contains(text(), 'State')]"),
    "zip_input": (By.XPATH, "//input[contains(@id, 'zip') or contains(@placeholder, 'ZIP')]"),
    "retrieve_provider_info_button": (By.XPATH, "//button[contains(text(), 'Retrieve Provider Info')]"),
    "select_button": (By.XPATH, "//button[contains(text(), 'Select')]"),

    # Rendering facility field
    "specialty_dropdown1": (By.XPATH, '//*[@id="select2-chosen-575"]'),
    "specialty_input1": (By.XPATH, '//*[@id="s2id_autogen575_search"]'),
    "npi_input1": (By.XPATH, '//*[@id="search.renderingProviders.facility.0.npi"]'),
    "city_input1": (By.XPATH, '//*[@id="search.renderingProviders.facility.0.city"]'),
    "state_dropdown1": (By.XPATH, '//*[@id="s2id_search.renderingProviders.facility.0.stateCode"]/a'),
    "state_input1": (By.XPATH, '//*[@id="s2id_autogen576_search"]'),
    "zip_input1": (By.XPATH, '//*[@id="search.renderingProviders.facility.0.zipCode"]'),
    "retrieve_provider_info_button1": (By.XPATH, '//*[@id="renderingProvidersForm"]/div[4]/div/div/div/fieldset/div[2]/div[3]/div[1]/input'),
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

def wait_for_page_load(driver, timeout=20):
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

def handle_select2_dropdown(driver, field_label, value_to_select):
    """
    Generic function to handle Select2 dropdown fields in the Availity form
    using typing approach instead of direct selection
    """
    logger.info(f" Handling Select2 dropdown for {field_label}...")
    
    try:
        # Find all select2-chosen elements (the dropdown triggers)
        select2_elements = driver.find_elements(By.CSS_SELECTOR, "span.select2-chosen")
        logger.info(f" Found {len(select2_elements)} select2-chosen elements")
        
        take_screenshot(driver, f"all_select2_elements_for_{field_label.replace(' ', '_').lower()}")
        
        # Find the dropdown for our field based on parent text
        field_element = None
        for i, element in enumerate(select2_elements):
            try:
                parent_text = driver.execute_script("return arguments[0].parentElement.parentElement.textContent || '';", element)
                logger.info(f" Element {i} parent text: {parent_text}")
                
                if field_label in parent_text:
                    field_element = element
                    logger.info(f" Found {field_label} dropdown with parent text: {parent_text}")
                    break
            except:
                logger.info(f" Couldn't get text for element {i}")
        
        # If we couldn't find it by parent text, try using JavaScript
        if not field_element:
            logger.info(f" Trying JavaScript to find {field_label} dropdown")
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
            logger.error(f" Could not find dropdown for {field_label}")
            take_screenshot(driver, f"{field_label.replace(' ', '_').lower()}_dropdown_not_found")
            return False
        
        # Click the dropdown to open it
        safe_click(driver, field_element, f"{field_label} dropdown")
        logger.info(f" Clicked {field_label} dropdown")
        time.sleep(1)
        take_screenshot(driver, f"after_{field_label.replace(' ', '_').lower()}_dropdown_click")
        
        # Look for any visible search input
        try:
            logger.info(" Looking for any visible search input")
            search_inputs = driver.find_elements(By.CSS_SELECTOR, "input.select2-input, div.select2-search input")
            
            search_input = None
            for input_elem in search_inputs:
                if input_elem.is_displayed():
                    search_input = input_elem
                    logger.info(" Found visible search input")
                    break
        except Exception as e:
            logger.info(f" Could not find any visible search input: {str(e)}")
        
        # If we found the search input, type into it and press Enter
        if search_input:
            # Click to focus the input
            ActionChains(driver).move_to_element(search_input).click().perform()
            logger.info(" Clicked search input")
            time.sleep(0.5)
            
            # Clear any existing value
            search_input.clear()
            
            # Type the value with a delay between characters
            logger.info(f" Typing '{value_to_select}' in search field")
            for char in value_to_select:
                search_input.send_keys(char)
                time.sleep(0.2)  # Slower typing to ensure stability
            
            time.sleep(1)  # Wait for search results
            take_screenshot(driver, f"after_typing_{field_label.replace(' ', '_').lower()}")
            
            # Press Enter to select the first matching option
            search_input.send_keys(Keys.ENTER)
            logger.info(" Pressed Enter to select option")
            time.sleep(1)
            take_screenshot(driver, f"after_{field_label.replace(' ', '_').lower()}_selection")
            return True
        else:
            logger.error(f" Could not find search input for {field_label}")
            return False
            
    except Exception as e:
        logger.error(f" Error handling Select2 dropdown for {field_label}: {str(e)}")
        take_screenshot(driver, f"{field_label.replace(' ', '_').lower()}_error")
        return False

def click_authorization_request(driver):
    """Click on the Authorization Request link after navigating to Auth & Referrals page"""
    logger.info(" Looking for Authorization Request link...")
    
    try:
        # Find all iframes
        frames = driver.find_elements(By.TAG_NAME, "iframe")
        logger.info(f" Found {len(frames)} iframes")
        
        # Check if we have at least 2 iframes
        if len(frames) >= 2:
            # Switch directly to iframe 2 (index 1)
            driver.switch_to.frame(frames[1])
            logger.info(" Switched to iframe 2")
            
            # Look for the Authorization Request link in iframe 2
            auth_link = WebDriverWait(driver, TIMEOUT).until(
                EC.element_to_be_clickable((By.ID, "navigation-authorizations"))
            )
            
            # Click the link
            if safe_click(driver, auth_link, "Authorization Request link in iframe 2"):
                logger.info(" Clicked on Authorization Request link in iframe 2")
                wait_for_page_load(driver)
                take_screenshot(driver, "after_auth_request_click_iframe_2")
                return True
            else:
                logger.error(" Failed to click Authorization Request link in iframe 2")
        else:
            logger.error(f" Not enough iframes found. Found only {len(frames)} iframes.")
    except Exception as e:
        logger.error(f" Error finding Authorization Request link in iframe 2: {str(e)}")
        take_screenshot(driver, "auth_request_link_not_found")
        
    # Make sure we're back to default content if there was an error
    try:
        driver.switch_to.default_content()
    except:
        pass
        
    return False

def fill_authorization_form(driver):
    """Fill out the Authorization Request form with Anthem as payer and Outpatient Authorization as request type"""
    logger.info(" Starting to fill Authorization Request form...")
    take_screenshot(driver, "before_auth_form_fill")

    # Make sure we're in the default content first
    try:
        driver.switch_to.default_content()
        logger.info(" Switched to default content")
    except Exception as e:
        logger.warning(f" Error switching to default content: {str(e)}")

    # Wait for the form to be fully loaded
    time.sleep(3)
    
    # Switch to iframe 2 as per screenshots
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    logger.info(f" Found {len(frames)} iframes on the page")
    
    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])  # Switch to iframe 2 (index 1)
            logger.info(" Switched to iframe 2")
            take_screenshot(driver, "iframe_2_content")
            
            # ===== PAYER SELECTION =====
            try:
                logger.info(" Looking for Payer dropdown in iframe 2...")
                
                # Find all select2-chosen elements (the dropdown triggers)
                select2_elements = driver.find_elements(By.CSS_SELECTOR, "span.select2-chosen")
                logger.info(f" Found {len(select2_elements)} select2-chosen elements")
                
                take_screenshot(driver, "all_select2_elements")
                
                # Find the Payer dropdown - it should be the one with "Select a Payer" text
                payer_element = None
                for i, element in enumerate(select2_elements):
                    try:
                        text = element.text
                        logger.info(f" Element {i} text: {text}")
                        if "Select a Payer" in text:
                            payer_element = element
                            logger.info(f" Found Payer dropdown with text: {text}")
                            break
                    except:
                        logger.info(f" Couldn't get text for element {i}")
                
                # If we couldn't find it by text, try using the third select2-chosen element (based on form structure)
                if not payer_element and len(select2_elements) >= 3:
                    payer_element = select2_elements[2]  # The third element (index 2) is likely the Payer dropdown
                    logger.info(" Using the third select2-chosen element as Payer dropdown")
                
                if not payer_element:
                    logger.error(" Could not find Payer dropdown")
                    take_screenshot(driver, "payer_dropdown_not_found")
                    return False
                
                # Click the Payer dropdown to open it
                safe_click(driver, payer_element, "Payer dropdown")
                logger.info(" Clicked Payer dropdown")
                time.sleep(1)
                take_screenshot(driver, "after_payer_dropdown_click")
                
                # Look for the search input field
                try:
                    logger.info(" Looking for Payer search input")
                    search_inputs = driver.find_elements(By.CSS_SELECTOR, "input.select2-input, div.select2-search input")
                    
                    search_input = None
                    for input_elem in search_inputs:
                        if input_elem.is_displayed():
                            search_input = input_elem
                            logger.info(" Found visible Payer search input")
                            break
                    
                    if search_input:
                        # Click to focus the input
                        ActionChains(driver).move_to_element(search_input).click().perform()
                        logger.info(" Clicked Payer search input")
                        time.sleep(0.5)
                        
                        # Clear any existing value
                        search_input.clear()
                        
                        # Type "ANTHEM" with delay between characters
                        logger.info(" Typing 'ANTHEM' in Payer search field")
                        for char in "ANTHEM":
                            search_input.send_keys(char)
                            time.sleep(0.2)  # Slower typing to ensure stability
                        
                        time.sleep(1)  # Wait for search results
                        take_screenshot(driver, "after_typing_anthem")
                        
                        # Press Enter to select the first matching option
                        search_input.send_keys(Keys.ENTER)
                        logger.info(" Pressed Enter to select ANTHEM")
                        time.sleep(2)  # Wait for selection to register
                        take_screenshot(driver, "after_anthem_selection")
                    else:
                        logger.error(" Could not find Payer search input")
                        return False
                except Exception as e:
                    logger.error(f" Error selecting ANTHEM via search: {str(e)}")
                    take_screenshot(driver, "anthem_selection_error")
                    return False
                
            except Exception as e:
                logger.error(f" Error selecting Payer: {str(e)}")
                take_screenshot(driver, "payer_selection_error")
                return False
            
            # ===== REQUEST TYPE SELECTION =====
            try:
                logger.info(" Looking for Request Type dropdown...")
                
                # Find all select2-chosen elements again (after selecting payer)
                select2_elements = driver.find_elements(By.CSS_SELECTOR, "span.select2-chosen")
                logger.info(f" Found {len(select2_elements)} select2-chosen elements after payer selection")
                
                # Find the Request Type dropdown - it should be the one with "Select Authorization Type" text
                request_type_element = None
                for i, element in enumerate(select2_elements):
                    try:
                        text = element.text
                        logger.info(f" Element {i} text: {text}")
                        if "Select Authorization Type" in text or "Request Type" in text:
                            request_type_element = element
                            logger.info(f" Found Request Type dropdown with text: {text}")
                            break
                    except:
                        logger.info(f" Couldn't get text for element {i}")
                
                # If we couldn't find it by text, try using the fourth select2-chosen element (based on form structure)
                if not request_type_element and len(select2_elements) >= 4:
                    request_type_element = select2_elements[3]  # The fourth element (index 3) is likely the Request Type dropdown
                    logger.info(" Using the fourth select2-chosen element as Request Type dropdown")
                
                if not request_type_element:
                    logger.error(" Could not find Request Type dropdown")
                    take_screenshot(driver, "request_type_dropdown_not_found")
                    return False
                
                # Click the Request Type dropdown
                safe_click(driver, request_type_element, "Request Type dropdown")
                logger.info(" Clicked Request Type dropdown")
                time.sleep(1)
                take_screenshot(driver, "after_request_type_dropdown_click")
                
                # DIRECT SELECTION: Now that the dropdown is open, directly select Outpatient Authorization
                try:
                    logger.info(" Looking for Outpatient Authorization option in dropdown")
                    # Try to find the Outpatient Authorization option directly
                    outpatient_option = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, "//div[contains(text(), 'Outpatient Authorization')]"))
                    )
                    
                    # Click the Outpatient Authorization option
                    safe_click(driver, outpatient_option, "Outpatient Authorization option")
                    logger.info(" Selected Outpatient Authorization")
                    time.sleep(2)  # Wait for selection to register
                    take_screenshot(driver, "after_outpatient_selection")
                except Exception as e:
                    logger.error(f" Failed to select Outpatient Authorization option: {str(e)}")
                    
                    # Fallback: Try using JavaScript to select Outpatient Authorization
                    try:
                        logger.info(" Trying JavaScript to select Outpatient Authorization")
                        driver.execute_script("""
                            var options = document.querySelectorAll('.select2-results div');
                            for (var i = 0; i < options.length; i++) {
                                if (options[i].textContent.includes('Outpatient')) {
                                    options[i].click();
                                    break;
                                }
                            }
                        """)
                        logger.info(" Selected Outpatient Authorization using JavaScript")
                        time.sleep(2)
                        take_screenshot(driver, "after_outpatient_selection_js")
                    except Exception as e:
                        logger.error(f" JavaScript selection failed: {str(e)}")
                        return False
                
            except Exception as e:
                logger.error(f" Error selecting Request Type: {str(e)}")
                take_screenshot(driver, "request_type_selection_error")
                return False
            
            # Switch back to default content
            driver.switch_to.default_content()
            logger.info(" Switched back to default content")
            logger.info(" Successfully filled Authorization form")
            return True
            
        except Exception as e:
            logger.error(f" Error in iframe 2: {str(e)}")
            driver.switch_to.default_content()
    else:
        logger.error(f" Not enough iframes found. Found only {len(frames)} iframes.")
    
    return False

def fill_patient_info_form(driver):
    """Fill out the Patient Information form with Member ID, DOB, Review Type, Service From Date, and Provider NPI"""
    logger.info("Starting to fill Patient Information form...")
    take_screenshot(driver, "before_patient_info_fill")

    # Make sure we're in the default content first
    try:
        driver.switch_to.default_content()
        logger.info("Switched to default content")
    except Exception as e:
        logger.warning(f"Error switching to default content: {str(e)}")

    # Wait for the form to be fully loaded
    time.sleep(3)
    
    # Switch to iframe 2 as per instructions
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    logger.info(f"Found {len(frames)} iframes on the page")
    
    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])  # Switch to iframe 2 (index 1)
            logger.info("Switched to iframe 2")
            take_screenshot(driver, "iframe_2_content")
            
            # ===== MEMBER ID FIELD =====
            try:
                logger.info("Looking for Member ID field...")
                
                # Try to find the Member ID input field
                member_id_field = None
                
                # Try different approaches to find the Member ID field
                try:
                    member_id_field = driver.find_element(By.CSS_SELECTOR, "input#subscriber\\.memberId")
                    logger.info("Found Member ID field by ID")
                except:
                    logger.info("Could not find Member ID field by ID, trying other methods")
                
                if not member_id_field:
                    try:
                        member_id_field = driver.find_element(By.XPATH, "//input[contains(@aria-labelledby, 'subscriber.memberId')]")
                        logger.info("Found Member ID field by aria-labelledby")
                    except:
                        logger.info("Could not find Member ID field by aria-labelledby")
                
                # If still not found, use JavaScript to find by nearby text or attributes
                if not member_id_field:
                    logger.info("Using JavaScript to find Member ID field")
                    member_id_field = driver.execute_script("""
                        // Find all input fields
                        var inputs = document.querySelectorAll('input[type="text"]');
                        
                        // Look for the input field that's near a label with "Member ID"
                        for (let input of inputs) {
                            // Check if this input has an error message about Member ID
                            let parentDiv = input.closest('div');
                            if (parentDiv) {
                                let errorMsg = parentDiv.querySelector('.invalid-feedback');
                                if (errorMsg && errorMsg.textContent.includes('Member ID')) {
                                    return input;
                                }
                            }
                            
                            // Check if this input is near a label with "Member ID"
                            let nearbyText = input.parentElement.textContent || '';
                            if (nearbyText.includes('Member ID')) {
                                return input;
                            }
                            
                            // Check attributes
                            if (input.id.includes('memberId') || 
                                input.name.includes('memberId') || 
                                input.getAttribute('aria-label')?.includes('Member ID')) {
                                return input;
                            }
                        }
                        
                        return null;
                    """)
                
                if member_id_field:
                    logger.info("Found Member ID field")
                    
                    # Highlight the field to confirm in screenshots
                    driver.execute_script("arguments[0].style.border='5px solid green'", member_id_field)
                    time.sleep(1)
                    
                    # Clear field first
                    member_id_field.clear()
                    time.sleep(0.5)
                    
                    # Click to focus
                    ActionChains(driver).move_to_element(member_id_field).click().perform()
                    time.sleep(0.5)
                    
                    # Send keys with delay
                    for char in MEMBER_ID:
                        member_id_field.send_keys(char)
                        time.sleep(0.1)
                    
                    logger.info(f"Filled Member ID: {MEMBER_ID}")
                    take_screenshot(driver, "member_id_filled")
                else:
                    logger.error("Could not find Member ID field")
                    return False
            except Exception as e:
                logger.error(f"Error filling Member ID: {str(e)}")
                take_screenshot(driver, "member_id_error")
                return False
            
            # ===== PATIENT DATE OF BIRTH FIELD =====
            try:
                logger.info("Looking for Patient Date of Birth field...")
                
                # Try to find the DOB input field
                dob_field = None
                
                # Try different approaches to find the DOB field
                try:
                    dob_field = driver.find_element(By.CSS_SELECTOR, "input#patient\\.birthDate")
                    logger.info("Found Patient DOB field by ID")
                except:
                    logger.info("Could not find Patient DOB field by ID, trying other methods")
                
                if not dob_field:
                    try:
                        dob_field = driver.find_element(By.XPATH, "//input[contains(@placeholder, 'mm/dd/yyyy')]")
                        logger.info("Found Patient DOB field by placeholder")
                    except:
                        logger.info("Could not find Patient DOB field by placeholder")
                
                # If still not found, use JavaScript to find by nearby text or attributes
                if not dob_field:
                    logger.info("Using JavaScript to find Patient DOB field")
                    dob_field = driver.execute_script("""
                        // Find all input fields
                        var inputs = document.querySelectorAll('input[type="text"]');
                        
                        // Look for the input field that's near a label with "Date of Birth" or "DOB"
                        for (let input of inputs) {
                            // Check if this input has a date format placeholder
                            if (input.placeholder && input.placeholder.includes('mm/dd/yyyy')) {
                                return input;
                            }
                            
                            // Check if this input is near a label with "Date of Birth" or "DOB"
                            let nearbyText = input.parentElement.textContent || '';
                            if (nearbyText.includes('Date of Birth') || nearbyText.includes('DOB')) {
                                return input;
                            }
                            
                            // Check attributes
                            if (input.id.includes('birthDate') || 
                                input.name.includes('birthDate') || 
                                input.getAttribute('aria-label')?.includes('Date of Birth')) {
                                return input;
                            }
                        }
                        
                        return null;
                    """)
                
                if dob_field:
                    logger.info("Found Patient DOB field")
                    
                    # Highlight the field to confirm in screenshots
                    driver.execute_script("arguments[0].style.border='5px solid green'", dob_field)
                    time.sleep(1)
                    
                    # Clear field first
                    dob_field.clear()
                    time.sleep(0.5)
                    
                    # Click to focus
                    ActionChains(driver).move_to_element(dob_field).click().perform()
                    time.sleep(0.5)
                    
                    # Send keys with delay
                    for char in PATIENT_DOB:
                        dob_field.send_keys(char)
                        time.sleep(0.1)
                    
                    # Press Tab to trigger any validation
                    dob_field.send_keys(Keys.TAB)
                    
                    logger.info(f"Filled Patient DOB: {PATIENT_DOB}")
                    take_screenshot(driver, "dob_filled")
                else:
                    logger.error("Could not find Patient DOB field")
                    return False
            except Exception as e:
                logger.error(f"Error filling Patient DOB: {str(e)}")
                take_screenshot(driver, "dob_error")
                return False
            
            # ===== REVIEW TYPE SELECTION (MOVED HERE - AFTER DOB, BEFORE FROM DATE) =====
            try:
                logger.info("Looking for Review Type dropdown...")
                
                # Wait a moment for the form to update after DOB entry
                time.sleep(2)
                
                # Find the Review Type dropdown - look for the dropdown that comes after DOB
                review_type_dropdown = None
                
                # Try to find by looking for the Review Type label and associated dropdown
                try:
                    # Look for the dropdown near "Review Type" text
                    review_type_dropdown = driver.find_element(By.XPATH, "//label[contains(text(), 'Review Type')]/following-sibling::*//span[contains(@class, 'select2-chosen')]")
                    logger.info("Found Review Type dropdown by label association")
                except:
                    logger.info("Could not find Review Type dropdown by label, trying other methods")
                
                # Alternative: Find all select2 dropdowns and identify the Review Type one
                if not review_type_dropdown:
                    try:
                        select2_elements = driver.find_elements(By.CSS_SELECTOR, "span.select2-chosen")
                        logger.info(f"Found {len(select2_elements)} select2-chosen elements")
                        
                        # The Review Type dropdown should be the one that's empty or has placeholder text
                        for i, element in enumerate(select2_elements):
                            try:
                                text = element.text.strip()
                                logger.info(f"Dropdown {i} text: '{text}'")
                                # Look for empty dropdown or one with review type related text
                                if not text or "Select" in text or "Review" in text or "Type" in text:
                                    # Verify this is the Review Type dropdown by checking nearby elements
                                    parent = element.find_element(By.XPATH, "./ancestor::div[contains(@class, 'form-group') or contains(@class, 'field')]")
                                    if "Review Type" in parent.text or "reviewType" in parent.get_attribute("innerHTML"):
                                        review_type_dropdown = element
                                        logger.info(f"Found Review Type dropdown at index {i}")
                                        break
                            except:
                                continue
                    except Exception as e:
                        logger.info(f"Error finding select2 elements: {str(e)}")
                
                # JavaScript fallback to find Review Type dropdown
                if not review_type_dropdown:
                    logger.info("Using JavaScript to find Review Type dropdown")
                    review_type_dropdown = driver.execute_script("""
                        // Look for Review Type dropdown by examining form structure
                        var dropdowns = document.querySelectorAll('span.select2-chosen');
                        
                        for (var i = 0; i < dropdowns.length; i++) {
                            var dropdown = dropdowns[i];
                            var container = dropdown.closest('.form-group, .field, .control-group');
                            
                            if (container) {
                                var labelText = container.textContent || container.innerHTML;
                                if (labelText.includes('Review Type') || labelText.includes('reviewType')) {
                                    return dropdown;
                                }
                            }
                        }
                        
                        // Fallback: look for empty dropdown that might be Review Type
                        for (var i = 0; i < dropdowns.length; i++) {
                            var text = dropdowns[i].textContent.trim();
                            if (!text || text.includes('Select')) {
                                return dropdowns[i];
                            }
                        }
                        
                        return null;
                    """)
                
                if not review_type_dropdown:
                    logger.error("Could not find Review Type dropdown")
                    take_screenshot(driver, "review_type_dropdown_not_found")
                    return False
                
                # Highlight and click the Review Type dropdown
                driver.execute_script("arguments[0].style.border='5px solid orange'", review_type_dropdown)
                time.sleep(1)
                take_screenshot(driver, "review_type_dropdown_highlighted")
                
                # Click the Review Type dropdown
                safe_click(driver, review_type_dropdown, "Review Type dropdown")
                logger.info("Clicked Review Type dropdown")
                time.sleep(2)
                take_screenshot(driver, "after_review_type_dropdown_click")
                
                # Now select "Medical Services" from the dropdown options
                try:
                    logger.info("Looking for Medical Services option in Review Type dropdown")
                    
                    # Wait for dropdown options to appear
                    medical_services_option = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, "//div[contains(@class, 'select2-result') and contains(text(), 'Medical Services')]"))
                    )
                    
                    # Click the Medical Services option
                    safe_click(driver, medical_services_option, "Medical Services option")
                    logger.info("Selected Medical Services from Review Type dropdown")
                    time.sleep(2)
                    take_screenshot(driver, "after_medical_services_selection")
                    
                except Exception as e:
                    logger.error(f"Failed to select Medical Services option: {str(e)}")
                    
                    # Fallback: Try using JavaScript to select Medical Services
                    try:
                        logger.info("Trying JavaScript to select Medical Services")
                        driver.execute_script("""
                            var options = document.querySelectorAll('.select2-results .select2-result, .select2-drop .select2-result');
                            for (var i = 0; i < options.length; i++) {
                                if (options[i].textContent.includes('Medical Services')) {
                                    options[i].click();
                                    break;
                                }
                            }
                        """)
                        logger.info("Selected Medical Services using JavaScript")
                        time.sleep(2)
                        take_screenshot(driver, "after_medical_services_selection_js")
                    except Exception as e:
                        logger.error(f"JavaScript selection failed: {str(e)}")
                        return False
                
            except Exception as e:
                logger.error(f"Error selecting Review Type: {str(e)}")
                take_screenshot(driver, "review_type_selection_error")
                return False
            
            # ===== SERVICE FROM DATE FIELD =====
            try:
                logger.info("Looking for Service From Date field...")
                
                # Try to find the Service From Date input field
                service_from_date_field = None
                
                # Try different approaches to find the Service From Date field
                try:
                    service_from_date_field = driver.find_element(By.XPATH, "//input[contains(@id, 'fromDate')]")
                    logger.info("Found Service From Date field by ID")
                except:
                    logger.info("Could not find Service From Date field by ID, trying other methods")
                
                # If still not found, use JavaScript to find by nearby text
                if not service_from_date_field:
                    logger.info("Using JavaScript to find Service From Date field")
                    service_from_date_field = driver.execute_script("""
                        // Find all input fields
                        var inputs = document.querySelectorAll('input[type="text"]');
                        
                        // Look for the input field that's near a label with "From Date"
                        for (let input of inputs) {
                            let nearbyText = input.parentElement.textContent || '';
                            if (nearbyText.includes('From Date')) {
                                return input;
                            }
                            
                            // Check attributes
                            if (input.id.includes('fromDate') || 
                                input.name.includes('fromDate')) {
                                return input;
                            }
                        }
                        
                        return null;
                    """)
                
                if service_from_date_field:
                    logger.info("Found Service From Date field")
                    
                    # Highlight the field to confirm in screenshots
                    driver.execute_script("arguments[0].style.border='5px solid green'", service_from_date_field)
                    time.sleep(1)
                    
                    # Clear field first
                    service_from_date_field.clear()
                    time.sleep(0.5)
                    
                    # Click to focus
                    ActionChains(driver).move_to_element(service_from_date_field).click().perform()
                    time.sleep(0.5)
                    
                    # Send keys with delay
                    for char in SERVICE_FROM_DATE:
                        service_from_date_field.send_keys(char)
                        time.sleep(0.1)
                    
                    # Press Tab to trigger any validation
                    service_from_date_field.send_keys(Keys.TAB)
                    
                    logger.info(f"Filled Service From Date: {SERVICE_FROM_DATE}")
                    take_screenshot(driver, "service_from_date_filled")
                else:
                    logger.error("Could not find Service From Date field")
                    # Continue anyway as this field might be optional
            except Exception as e:
                logger.error(f"Error filling Service From Date: {str(e)}")
                take_screenshot(driver, "service_from_date_error")
                # Continue anyway as this field might be optional
            
            # ===== CLICK NEXT BUTTON =====
            try:
                logger.info("Looking for Next button...")
                
                # Try to find the Next button by ID first
                next_button = None
                try:
                    next_button = WebDriverWait(driver, TIMEOUT).until(
                        EC.element_to_be_clickable((By.ID, "authWizardNextButton"))
                    )
                    logger.info("Found Next button by ID: authWizardNextButton")
                except:
                    logger.info("Could not find Next button by ID, trying other methods")
                    
                    # Try to find by class and text
                    try:
                        next_button = WebDriverWait(driver, TIMEOUT).until(
                            EC.element_to_be_clickable((By.XPATH, "//button[contains(@class, 'btn') and contains(text(), 'Next')]"))
                        )
                        logger.info("Found Next button by class and text")
                    except:
                        logger.info("Could not find Next button by class and text, trying more generic selector")
                        
                        # Try more generic selector
                        next_button = WebDriverWait(driver, TIMEOUT).until(
                            EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Next')]"))
                        )
                        logger.info("Found Next button by text")
                
                # Highlight the Next button in screenshots
                driver.execute_script("arguments[0].style.border='5px solid blue'", next_button)
                time.sleep(1)
                take_screenshot(driver, "next_button_highlighted")
                
                # Click the Next button
                safe_click(driver, next_button, "Next button")
                logger.info("Clicked Next button")
                
                # Wait for the next page to load
                wait_for_page_load(driver)
                take_screenshot(driver, "after_next_button_click")
                
                logger.info("✓ Successfully completed patient information form and proceeded to next step")
            except Exception as e:
                logger.error(f"Failed to click Next button: {str(e)}")
                take_screenshot(driver, "next_button_failed")
                
                # Try with JavaScript as a fallback
                try:
                    logger.info("Trying JavaScript to click Next button...")
                    driver.execute_script("""
                        // Try to find by ID first
                        var nextButton = document.getElementById('authWizardNextButton');
                        
                        // If not found by ID, try other methods
                        if (!nextButton) {
                            // Try to find by text content
                            var buttons = document.querySelectorAll('button');
                            for (var i = 0; i < buttons.length; i++) {
                                if (buttons[i].textContent.includes('Next')) {
                                    nextButton = buttons[i];
                                    break;
                                }
                            }
                        }
                        
                        // If found, click it
                        if (nextButton) {
                            nextButton.click();
                            return true;
                        }
                        
                        return false;
                    """)
                    logger.info("Clicked Next button using JavaScript")
                    time.sleep(3)
                    take_screenshot(driver, "after_js_next_button_click")
                except Exception as e:
                    logger.error(f"All attempts to click Next button failed: {str(e)}")
                    return False
            
            logger.info("Successfully filled Patient Information form")
            return True
            
        except Exception as e:
            logger.error(f"Error in iframe 2: {str(e)}")
            return False
        finally:
            # Always switch back to default content
            driver.switch_to.default_content()
            logger.info("Switched back to default content")
    else:
        logger.error(f"Not enough iframes found. Found only {len(frames)} iframes.")
        return False


def fill_provider_info(driver):
    """
    Fill out the Provider Info form with NPI, Specialty, City, State, and ZIP Code
    Then click "Retrieve Provider Info" and select the provider
    """
    logger.info("Starting to fill Provider Info form...")
    take_screenshot(driver, "before_provider_info_form")
    
    # Make sure we're in the default content first
    try:
        driver.switch_to.default_content()
        logger.info("Switched to default content")
    except Exception as e:
        logger.warning(f"Error switching to default content: {str(e)}")

    # Wait for the form to be fully loaded
    time.sleep(3)
    
    # Switch to iframe 2 as per previous pattern
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    logger.info(f"Found {len(frames)} iframes on the page")
    
    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])  # Switch to iframe 2 (index 1)
            logger.info("Switched to iframe 2")
            take_screenshot(driver, "iframe_2_content_provider_info")
            
            # ===== NPI FIELD =====
            try:
                logger.info("Looking for NPI field...")
                npi_field = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.XPATH, "//input[contains(@id, 'npi')]"))
                )
                
                # Clear and fill NPI field
                npi_field.clear()
                for char in PROVIDER_NPI:
                    npi_field.send_keys(char)
                    time.sleep(0.1)
                
                logger.info(f"Filled NPI: {PROVIDER_NPI}")
                take_screenshot(driver, "npi_filled")
            except Exception as e:
                logger.error(f"Error filling NPI: {str(e)}")
                take_screenshot(driver, "npi_error")
                return False
            
            # ===== CLICK RETRIEVE PROVIDER INFO BUTTON =====
            try:
                logger.info("Waiting for 'Retrieve Provider Info' button...")
                retrieve_button = WebDriverWait(driver, 15).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Retrieve Provider Info')] | //input[@value='Retrieve Provider Info']"))
                )
                retrieve_button.click()
                logger.info("Clicked 'Retrieve Provider Info'")

                # Wait for search results to load
                WebDriverWait(driver, 15).until(
                    EC.presence_of_element_located((By.XPATH, "//table | //div[contains(@class, 'search-results')] | //*[contains(text(), 'PROVIDER SEARCH RESULTS')]"))
                )
                logger.info("Provider search results loaded")
                take_screenshot(driver, "provider_search_results")
            except Exception as e:
                logger.error(f"Error during 'Retrieve Provider Info': {e}")
                take_screenshot(driver, "retrieve_provider_error")
                return False
            
            # ===== CLICK SELECT BUTTON =====
            try:
                logger.info("Waiting for first 'Select' button...")
                select_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Select')] | //input[@value='Select']"))
                )
                select_button.click()
                logger.info("Clicked first 'Select' button for provider")
                time.sleep(3)  # Wait for form to populate
                take_screenshot(driver, "after_provider_selected")
            except Exception as e:
                logger.error(f"Error clicking Select button: {e}")
                take_screenshot(driver, "select_provider_error")
                return False 

            # ===== CONTACT PHONE FIELD =====
            try:
                logger.info("Looking for Contact Phone field...")
                
                # Try to find the Contact Phone input field
                contact_phone_field = None
                
                # Try different approaches to find the field
                try:
                    contact_phone_field = driver.find_element(By.XPATH, "//input[contains(@id, 'contactPhone') or contains(@name, 'contactPhone')]")
                    logger.info("Found Contact Phone field by ID/name")
                except:
                    logger.info("Could not find Contact Phone field by ID, trying other methods")
                
                # If still not found, use JavaScript to find by nearby text
                if not contact_phone_field:
                    logger.info("Using JavaScript to find Contact Phone field")
                    contact_phone_field = driver.execute_script("""
                        // Find all input fields
                        var inputs = document.querySelectorAll('input[type="text"], input[type="tel"]');
                        
                        // Look for the input field that's near a label with "Contact Phone"
                        for (let input of inputs) {
                            let nearbyText = input.parentElement.textContent || '';
                            if (nearbyText.includes('Contact Phone')) {
                                return input;
                            }
                            
                            // Check attributes
                            if (input.id.includes('contactPhone') || 
                                input.name.includes('contactPhone') ||
                                input.placeholder.includes('phone')) {
                                return input;
                            }
                        }
                        
                        return null;
                    """)
                
                if contact_phone_field:
                    logger.info("Found Contact Phone field")
                    
                    # Highlight the field to confirm in screenshots
                    driver.execute_script("arguments[0].style.border='5px solid green'", contact_phone_field)
                    time.sleep(1)
                    
                    # Clear field first
                    contact_phone_field.clear()
                    time.sleep(0.5)
                    
                    # Click to focus
                    ActionChains(driver).move_to_element(contact_phone_field).click().perform()
                    time.sleep(0.5)
                    
                    # Send keys with delay
                    for char in CONTACT_PHONE:
                        contact_phone_field.send_keys(char)
                        time.sleep(0.1)
                    
                    # Press Tab to trigger any validation
                    contact_phone_field.send_keys(Keys.TAB)
                    
                    logger.info(f"Filled Contact Phone: {CONTACT_PHONE}")
                    take_screenshot(driver, "contact_phone_filled")
                else:
                    logger.warning("Could not find Contact Phone field - may be optional")
            except Exception as e:
                logger.error(f"Error filling Contact Phone: {str(e)}")
                take_screenshot(driver, "contact_phone_error")
            

            # ===== CLICK NEXT BUTTON =====
            try:
                logger.info("Looking for Next button...")
                
                # Try to find the Next button by ID first
                next_button = None
                try:
                    next_button = WebDriverWait(driver, TIMEOUT).until(
                        EC.element_to_be_clickable((By.ID, "authWizardNextButton"))
                    )
                    logger.info("Found Next button by ID: authWizardNextButton")
                except:
                    logger.info("Could not find Next button by ID, trying other methods")
                    
                    # Try to find by class and text
                    try:
                        next_button = WebDriverWait(driver, TIMEOUT).until(
                            EC.element_to_be_clickable((By.XPATH, "//button[contains(@class, 'btn') and contains(text(), 'Next')]"))
                        )
                        logger.info("Found Next button by class and text")
                    except:
                        logger.info("Could not find Next button by class and text, trying more generic selector")
                        
                        # Try more generic selector
                        next_button = WebDriverWait(driver, TIMEOUT).until(
                            EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Next')]"))
                        )
                        logger.info("Found Next button by text")
                
                # Highlight the Next button in screenshots
                driver.execute_script("arguments[0].style.border='5px solid blue'", next_button)
                time.sleep(1)
                take_screenshot(driver, "next_button_highlighted")
                
                # Click the Next button
                safe_click(driver, next_button, "Next button")
                logger.info("Clicked Next button")
                
                # Wait for the next page to load
                wait_for_page_load(driver)
                take_screenshot(driver, "after_next_button_click")
                
                logger.info("✓ Successfully completed provider information form and proceeded to next step")
            except Exception as e:
                logger.error(f"Failed to click Next button: {str(e)}")
                take_screenshot(driver, "next_button_failed")
                
                # Try with JavaScript as a fallback
                try:
                    logger.info("Trying JavaScript to click Next button...")
                    driver.execute_script("""
                        // Try to find by ID first
                        var nextButton = document.getElementById('authWizardNextButton');
                        
                        // If not found by ID, try other methods
                        if (!nextButton) {
                            // Try to find by text content
                            var buttons = document.querySelectorAll('button');
                            for (var i = 0; i < buttons.length; i++) {
                                if (buttons[i].textContent.includes('Next')) {
                                    nextButton = buttons[i];
                                    break;
                                }
                            }
                        }
                        
                        // If found, click it
                        if (nextButton) {
                            nextButton.click();
                            return true;
                        }
                        
                        return false;
                    """)
                    logger.info("Clicked Next button using JavaScript")
                    time.sleep(3)
                    take_screenshot(driver, "after_js_next_button_click")
                except Exception as e:
                    logger.error(f"All attempts to click Next button failed: {str(e)}")
                    return False
            
            logger.info("Successfully completed provider info section")
            return True
            
        except Exception as e:
            logger.error(f"Error in iframe 2 while filling provider info: {str(e)}")
            return False
        finally:
            # Always switch back to default content
            driver.switch_to.default_content()
            logger.info("Switched back to default content")
    else:
        logger.error(f"Not enough iframes found. Found only {len(frames)} iframes.")
        return False

def select_outpatient_authorization(driver):
    """
    Navigate to Outpatient Authorization using direct URL first, then fallback methods
    """
    logger.info("Starting to select Outpatient Authorization...")
    take_screenshot(driver, "before_outpatient_selection")
    
    # Make sure we're in the default content first
    try:
        driver.switch_to.default_content()
        logger.info("Switched to default content")
    except Exception as e:
        logger.warning(f"Error switching to default content: {str(e)}")

    # ===== METHOD 1: CHECK FOR IFRAMES AND SWITCH TO THEM =====
    try:
        logger.info("Method 1: Checking for iframes...")
        iframes = driver.find_elements(By.TAG_NAME, "iframe")
        logger.info(f"Found {len(iframes)} iframes on the page")
        
        # Try iframe 2 first as mentioned in your comment
        if len(iframes) >= 3:  # Check if iframe 2 (index 2) exists
            logger.info("Switching to iframe 2...")
            driver.switch_to.frame(2)
            take_screenshot(driver, "inside_iframe_2")
            
            # Look for the Outpatient Authorization element in this iframe
            try:
                outpatient_link = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, "//*[contains(text(), 'Outpatient Authorization')]"))
                )
                logger.info("Found Outpatient Authorization in iframe 2")
                
                # Highlight the element for debugging
                driver.execute_script("arguments[0].style.border='5px solid red'", outpatient_link)
                time.sleep(1)
                take_screenshot(driver, "outpatient_auth_highlighted_iframe2")
                
                # Click the element
                outpatient_link.click()
                logger.info("Clicked Outpatient Authorization in iframe 2")
                time.sleep(3)
                take_screenshot(driver, "after_click_iframe2")
                return True
            except Exception as e:
                logger.warning(f"Could not find Outpatient Authorization in iframe 2: {str(e)}")
                driver.switch_to.default_content()
        
        # Try all iframes systematically
        for i, iframe in enumerate(iframes):
            try:
                logger.info(f"Switching to iframe {i}...")
                driver.switch_to.frame(i)
                take_screenshot(driver, f"inside_iframe_{i}")
                
                # Look for the element by CSS selector - more specific targeting based on screenshots
                try:
                    # Based on your screenshots, the element has a blue background
                    outpatient_link = WebDriverWait(driver, 3).until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, "li a:contains('Outpatient Authorization'), .card-link:contains('Outpatient Authorization')"))
                    )
                except:
                    # Try by XPath with more specific targeting
                    try:
                        outpatient_link = WebDriverWait(driver, 3).until(
                            EC.element_to_be_clickable((By.XPATH, "//li[contains(@class, 'ng-scope')]//a[contains(text(), 'Outpatient Authorization')]"))
                        )
                    except:
                        # Try by class and text content
                        outpatient_link = driver.execute_script("""
                            return Array.from(document.querySelectorAll('a, li, div')).find(
                                el => el.textContent.includes('Outpatient Authorization') && 
                                (getComputedStyle(el).backgroundColor.includes('rgb(135, 206, 250)') || 
                                 getComputedStyle(el).backgroundColor.includes('rgb(30, 144, 255)') ||
                                 el.classList.contains('card-link'))
                            );
                        """)
                
                if outpatient_link:
                    logger.info(f"Found Outpatient Authorization in iframe {i}")
                    
                    # Highlight the element for debugging
                    driver.execute_script("arguments[0].style.border='5px solid red'", outpatient_link)
                    time.sleep(1)
                    take_screenshot(driver, f"outpatient_auth_highlighted_iframe{i}")
                    
                    # Click the element
                    outpatient_link.click()
                    logger.info(f"Clicked Outpatient Authorization in iframe {i}")
                    time.sleep(3)
                    take_screenshot(driver, f"after_click_iframe{i}")
                    return True
                
                # Switch back to default content to try the next iframe
                driver.switch_to.default_content()
            except Exception as e:
                logger.warning(f"Error in iframe {i}: {str(e)}")
                driver.switch_to.default_content()
                
    except Exception as e:
        logger.error(f"Method 1 failed: {str(e)}")
        driver.switch_to.default_content()

    # ===== METHOD 2: LOOK FOR OUTPATIENT AUTHORIZATION BY COLOR/STYLING =====
    try:
        logger.info("Method 2: Looking for Outpatient Authorization by styling...")
        
        # Based on screenshots, the element has a blue background
        outpatient_link = driver.execute_script("""
            // Find elements with blue background or specific styling
            var elements = [];
            var allElements = document.querySelectorAll('*');
            
            for (var i = 0; i < allElements.length; i++) {
                var el = allElements[i];
                var style = window.getComputedStyle(el);
                var text = el.textContent || '';
                
                // Check for blue background or specific styling that matches the highlighted element
                if (text.includes('Outpatient Authorization') && 
                    (style.backgroundColor.includes('rgb(135, 206, 250)') || 
                     style.backgroundColor.includes('rgb(30, 144, 255)') ||
                     el.classList.contains('card-link') ||
                     el.classList.contains('ng-binding'))) {
                    elements.push(el);
                }
            }
            
            // Return the first matching element
            return elements.length > 0 ? elements[0] : null;
        """)
        
        if outpatient_link:
            logger.info("Found Outpatient Authorization by styling")
            
            # Highlight the element for debugging
            driver.execute_script("arguments[0].style.border='5px solid orange'", outpatient_link)
            driver.execute_script("arguments[0].style.backgroundColor='yellow'", outpatient_link)
            time.sleep(1)
            take_screenshot(driver, "outpatient_auth_highlighted_by_style")
            
            # Click the element
            driver.execute_script("arguments[0].click();", outpatient_link)
            logger.info("Clicked Outpatient Authorization by styling")
            time.sleep(3)
            take_screenshot(driver, "after_click_by_style")
            return True
            
    except Exception as e:
        logger.error(f"Method 2 failed: {str(e)}")

    # Your existing methods (now as METHOD 3 and 4)
    # ===== METHOD 3: LOOK FOR OUTPATIENT AUTHORIZATION LINK ON CURRENT PAGE =====
    try:
        logger.info("Method 3: Looking for Outpatient Authorization link on current page...")
        
        # Wait a bit for any dynamic content to load
        time.sleep(3)
        take_screenshot(driver, "current_page_for_link_search")
        
        # Try multiple approaches to find the Outpatient Authorization link
        outpatient_link = None
        
        # Approach 3a: Direct text match
        try:
            outpatient_link = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, "//a[contains(text(), 'Outpatient Authorization')]"))
            )
            logger.info("Found Outpatient Authorization link by direct text match")
        except:
            logger.info("Could not find by direct text match")
        
        # Approach 3b: Case-insensitive and partial text match
        if not outpatient_link:
            try:
                outpatient_link = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, "//*[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'outpatient')]"))
                )
                logger.info("Found Outpatient Authorization by case-insensitive match")
            except:
                logger.info("Could not find by case-insensitive match")
        
        # Approach 3c: JavaScript search
        if not outpatient_link:
            logger.info("Using JavaScript to find Outpatient Authorization link")
            outpatient_link = driver.execute_script("""
                // Find all clickable elements
                var allElements = document.querySelectorAll('*');
                
                for (var i = 0; i < allElements.length; i++) {
                    var element = allElements[i];
                    var text = element.textContent || element.innerText || '';
                    
                    // Check if the text contains "Outpatient" (case insensitive)
                    if (text.toLowerCase().includes('outpatient')) {
                        // Check if it's clickable (has onclick, href, or is a button/link)
                        if (element.tagName === 'A' || element.tagName === 'BUTTON' || 
                            element.onclick || element.href || element.getAttribute('role') === 'button') {
                            return element;
                        }
                    }
                }
                
                return null;
            """)
        
        if outpatient_link:
            logger.info("Found Outpatient Authorization link")
            
            # Highlight the link
            driver.execute_script("arguments[0].style.border='5px solid orange'", outpatient_link)
            driver.execute_script("arguments[0].style.backgroundColor='yellow'", outpatient_link)
            time.sleep(2)
            take_screenshot(driver, "outpatient_authorization_highlighted")
            
            # Click the link
            try:
                driver.execute_script("arguments[0].scrollIntoView(true);", outpatient_link)
                time.sleep(1)
                outpatient_link.click()
                logger.info("Clicked Outpatient Authorization link")
            except:
                driver.execute_script("arguments[0].click();", outpatient_link)
                logger.info("Clicked Outpatient Authorization link using JavaScript")
            
            time.sleep(5)
            take_screenshot(driver, "after_outpatient_link_click")
            return True
            
    except Exception as e:
        logger.error(f"Method 3 failed: {str(e)}")
        take_screenshot(driver, "link_search_failed")

    # ===== METHOD 4: NAVIGATE TO AUTHORIZATION SECTION VIA MENU =====
    try:
        logger.info("Method 4: Looking for navigation menu or authorization section...")
        
        # Look for common navigation elements
        nav_elements = [
            "//nav//a[contains(text(), 'Authorization')]",
            "//menu//a[contains(text(), 'Authorization')]", 
            "//*[@class='nav']//a[contains(text(), 'Authorization')]",
            "//*[contains(@class, 'menu')]//a[contains(text(), 'Authorization')]",
            "//a[contains(@href, 'authorization')]",
            "//button[contains(text(), 'Authorization')]"
        ]
        
        for xpath in nav_elements:
            try:
                auth_element = WebDriverWait(driver, 3).until(
                    EC.element_to_be_clickable((By.XPATH, xpath))
                )
                logger.info(f"Found authorization element using xpath: {xpath}")
                
                # Highlight and click
                driver.execute_script("arguments[0].style.border='5px solid green'", auth_element)
                time.sleep(1)
                auth_element.click()
                logger.info("Clicked authorization navigation element")
                
                time.sleep(5)
                take_screenshot(driver, "after_auth_nav_click")
                return True
                
            except:
                continue
                
    except Exception as e:
        logger.error(f"Method 4 failed: {str(e)}")

    # ===== METHOD 5: REFRESH AND RETRY =====
    try:
        logger.info("Method 5: Refreshing page and retrying...")
        
        driver.refresh()
        time.sleep(5)
        take_screenshot(driver, "after_page_refresh")
        
        # Try to find any authorization-related content after refresh
        try:
            auth_element = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.XPATH, "//*[contains(text(), 'Authorization') or contains(text(), 'authorization')]"))
            )
            logger.info("Found authorization content after refresh")
            
            # If it's clickable, click it
            if auth_element.is_enabled():
                auth_element.click()
                logger.info("Clicked authorization element after refresh")
                time.sleep(5)
                return True
                
        except:
            logger.warning("No authorization content found after refresh")
            
    except Exception as e:
        logger.error(f"Method 5 failed: {str(e)}")

    # ===== FINAL FALLBACK: LOG CURRENT STATE =====
    logger.error("All methods failed to find/click Outpatient Authorization")
    logger.info(f"Current URL: {driver.current_url}")
    
    # Log available links for debugging
    try:
        all_links = driver.find_elements(By.TAG_NAME, "a")
        logger.info(f"Found {len(all_links)} links on current page:")
        for i, link in enumerate(all_links[:15]):  # Log first 15 links
            try:
                link_text = link.text.strip()
                link_href = link.get_attribute("href")
                if link_text or link_href:
                    logger.info(f"  Link {i+1}: '{link_text}' -> {link_href}")
            except:
                pass
    except Exception as e:
        logger.error(f"Error logging available links: {str(e)}")
    
    take_screenshot(driver, "final_state_all_methods_failed")
    return False
def fill_details(driver):
    """Fill out the provider details page with provider information - IMPROVED VERSION"""
    logger.info("Starting to fill provider details...")
    take_screenshot(driver, "before_provider_details")

    # Make sure we're in the default content first
    try:
        driver.switch_to.default_content()
        logger.info("Switched to default content")
    except Exception as e:
        logger.warning(f"Error switching to default content: {str(e)}")

    # Wait for the form to be fully loaded
    time.sleep(3)
    
    # Switch to iframe 2 as per previous pattern
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    logger.info(f"Found {len(frames)} iframes on the page")
    
    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])  # Switch to iframe 2 (index 1)
            logger.info("Switched to iframe 2")
            take_screenshot(driver, "iframe_2_content_provider_details")
            
            # ===== ENHANCED PATIENT FIRST NAME FIELD =====
            try:
                logger.info("Looking for Patient First Name field with enhanced targeting...")
                
                first_name_field = None
                
                # Method 1: Direct ID targeting with multiple variations
                id_selectors = [
                    "input#patient\\.firstName",
                    "input[id*='firstName']",
                    "input[id*='patient.firstName']",
                    "input[name*='firstName']",
                    "input[name*='patient.firstName']"
                ]
                
                for selector in id_selectors:
                    try:
                        first_name_field = driver.find_element(By.CSS_SELECTOR, selector)
                        logger.info(f"Found Patient First Name field using selector: {selector}")
                        break
                    except:
                        continue
                
                # Method 2: Enhanced JavaScript targeting with visual highlighting
                if not first_name_field:
                    logger.info("Using enhanced JavaScript to find and highlight Patient First Name field")
                    first_name_field = driver.execute_script("""
                        // First, highlight all text input fields to see what we're working with
                        var allInputs = document.querySelectorAll('input[type="text"]');
                        console.log('Found ' + allInputs.length + ' text input fields');
                        
                        // Temporarily highlight all inputs with different colors
                        allInputs.forEach(function(input, index) {
                            input.style.border = '2px solid purple';
                            input.style.backgroundColor = 'lightyellow';
                        });
                        
                        // Now find the first name field using multiple strategies
                        var firstNameField = null;
                        
                        // Strategy 1: Look for fields with firstName in ID or name
                        for (let input of allInputs) {
                            if (input.id && (input.id.includes('firstName') || input.id.includes('patient.firstName'))) {
                                firstNameField = input;
                                console.log('Found by ID: ' + input.id);
                                break;
                            }
                            if (input.name && (input.name.includes('firstName') || input.name.includes('patient.firstName'))) {
                                firstNameField = input;
                                console.log('Found by name: ' + input.name);
                                break;
                            }
                        }
                        
                        // Strategy 2: Look for fields near "First Name" text
                        if (!firstNameField) {
                            for (let input of allInputs) {
                                var container = input.closest('div, fieldset, form');
                                if (container) {
                                    var containerText = container.textContent || container.innerHTML;
                                    if (containerText.includes('Patient First Name') || 
                                        (containerText.includes('First Name') && containerText.includes('Patient'))) {
                                        firstNameField = input;
                                        console.log('Found by container text');
                                        break;
                                    }
                                }
                            }
                        }
                        
                        // Strategy 3: Look for fields with specific positioning (first field in patient info section)
                        if (!firstNameField) {
                            var patientSection = document.querySelector('*[id*="patient"], *[class*="patient"]');
                            if (patientSection) {
                                var inputsInSection = patientSection.querySelectorAll('input[type="text"]');
                                if (inputsInSection.length > 0) {
                                    // Look for the first input that's not Member ID or DOB
                                    for (let input of inputsInSection) {
                                        var inputContext = input.parentElement.textContent || '';
                                        if (!inputContext.includes('Member') && !inputContext.includes('DOB') && 
                                            !inputContext.includes('Date') && !inputContext.includes('ID')) {
                                            firstNameField = input;
                                            console.log('Found by section positioning');
                                            break;
                                        }
                                    }
                                }
                            }
                        }
                        
                        // Strategy 4: Look by form order and validation messages
                        if (!firstNameField) {
                            for (let input of allInputs) {
                                var errorElement = input.parentElement.querySelector('.invalid-feedback, .error, .validation-error');
                                if (errorElement && errorElement.textContent.includes('First Name')) {
                                    firstNameField = input;
                                    console.log('Found by validation message');
                                    break;
                                }
                            }
                        }
                        
                        // Clear the purple highlighting from all inputs
                        allInputs.forEach(function(input) {
                            input.style.border = '';
                            input.style.backgroundColor = '';
                        });
                        
                        return firstNameField;
                    """)
                
                if first_name_field:
                    logger.info("Found Patient First Name field")
                    
                    # Enhanced highlighting with multiple colors and effects
                    driver.execute_script("""
                        arguments[0].style.border = '5px solid lime';
                        arguments[0].style.backgroundColor = 'lightgreen';
                        arguments[0].style.boxShadow = '0 0 10px lime';
                        arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});
                    """, first_name_field)
                    time.sleep(2)
                    take_screenshot(driver, "first_name_field_highlighted")
                    
                    # Enhanced clearing and filling process
                    try:
                        # Multiple clearing attempts
                        first_name_field.clear()
                        time.sleep(0.5)
                        first_name_field.send_keys(Keys.CONTROL + "a")
                        first_name_field.send_keys(Keys.DELETE)
                        time.sleep(0.5)
                        
                        # Focus with multiple methods
                        ActionChains(driver).move_to_element(first_name_field).click().perform()
                        time.sleep(0.5)
                        first_name_field.click()
                        time.sleep(0.5)
                        
                        # Type with enhanced timing
                        logger.info(f"Typing '{PATIENT_FIRST_NAME}' character by character")
                        for i, char in enumerate(PATIENT_FIRST_NAME):
                            first_name_field.send_keys(char)
                            time.sleep(0.15)  # Slower typing
                            logger.info(f"Typed character {i+1}/{len(PATIENT_FIRST_NAME)}: '{char}'")
                        
                        # Verify the value was entered
                        entered_value = first_name_field.get_attribute('value')
                        logger.info(f"Field value after typing: '{entered_value}'")
                        
                        if entered_value != PATIENT_FIRST_NAME:
                            logger.warning(f"Value mismatch! Expected: '{PATIENT_FIRST_NAME}', Got: '{entered_value}'")
                            # Try JavaScript input as fallback
                            driver.execute_script(f"arguments[0].value = '{PATIENT_FIRST_NAME}';", first_name_field)
                            driver.execute_script("arguments[0].dispatchEvent(new Event('input', {bubbles: true}));", first_name_field)
                            driver.execute_script("arguments[0].dispatchEvent(new Event('change', {bubbles: true}));", first_name_field)
                        
                        # Trigger validation
                        first_name_field.send_keys(Keys.TAB)
                        time.sleep(1)
                        
                        # Final verification
                        final_value = first_name_field.get_attribute('value')
                        logger.info(f"Final field value: '{final_value}'")
                        
                        # Change highlighting to indicate success
                        driver.execute_script("""
                            arguments[0].style.border = '5px solid green';
                            arguments[0].style.backgroundColor = 'lightblue';
                        """, first_name_field)
                        
                        take_screenshot(driver, "patient_first_name_filled_verified")
                        
                    except Exception as e:
                        logger.error(f"Error during first name input process: {str(e)}")
                        take_screenshot(driver, "first_name_input_error")
                else:
                    logger.error("Could not find Patient First Name field with any method")
                    take_screenshot(driver, "first_name_field_not_found")
                    
            except Exception as e:
                logger.error(f"Error filling Patient First Name: {str(e)}")
                take_screenshot(driver, "patient_first_name_error")
            
            # ===== ENHANCED PATIENT LAST NAME FIELD =====
            try:
                logger.info("Looking for Patient Last Name field with enhanced targeting...")
                
                last_name_field = None
                
                # Method 1: Direct ID targeting with multiple variations
                id_selectors = [
                    "input#patient\\.lastName",
                    "input[id*='lastName']",
                    "input[id*='patient.lastName']",
                    "input[name*='lastName']",
                    "input[name*='patient.lastName']"
                ]
                
                for selector in id_selectors:
                    try:
                        last_name_field = driver.find_element(By.CSS_SELECTOR, selector)
                        logger.info(f"Found Patient Last Name field using selector: {selector}")
                        break
                    except:
                        continue
                
                # Method 2: Enhanced JavaScript targeting with visual highlighting
                if not last_name_field:
                    logger.info("Using enhanced JavaScript to find and highlight Patient Last Name field")
                    last_name_field = driver.execute_script("""
                        // Get all text input fields
                        var allInputs = document.querySelectorAll('input[type="text"]');
                        console.log('Searching through ' + allInputs.length + ' text input fields for Last Name');
                        
                        // Temporarily highlight all inputs
                        allInputs.forEach(function(input, index) {
                            input.style.border = '2px solid orange';
                            input.style.backgroundColor = 'lightyellow';
                        });
                        
                        var lastNameField = null;
                        
                        // Strategy 1: Look for fields with lastName in ID or name
                        for (let input of allInputs) {
                            if (input.id && (input.id.includes('lastName') || input.id.includes('patient.lastName'))) {
                                lastNameField = input;
                                console.log('Found by ID: ' + input.id);
                                break;
                            }
                            if (input.name && (input.name.includes('lastName') || input.name.includes('patient.lastName'))) {
                                lastNameField = input;
                                console.log('Found by name: ' + input.name);
                                break;
                            }
                        }
                        
                        // Strategy 2: Look for fields near "Last Name" text
                        if (!lastNameField) {
                            for (let input of allInputs) {
                                var container = input.closest('div, fieldset, form');
                                if (container) {
                                    var containerText = container.textContent || container.innerHTML;
                                    if (containerText.includes('Patient Last Name') || 
                                        (containerText.includes('Last Name') && containerText.includes('Patient'))) {
                                        lastNameField = input;
                                        console.log('Found by container text');
                                        break;
                                    }
                                }
                            }
                        }
                        
                        // Strategy 3: Look for the second input field in patient section (after first name)
                        if (!lastNameField) {
                            var patientSection = document.querySelector('*[id*="patient"], *[class*="patient"]');
                            if (patientSection) {
                                var inputsInSection = patientSection.querySelectorAll('input[type="text"]');
                                if (inputsInSection.length >= 2) {
                                    // Skip Member ID, DOB, and First Name fields
                                    for (let i = 0; i < inputsInSection.length; i++) {
                                        var input = inputsInSection[i];
                                        var inputContext = input.parentElement.textContent || '';
                                        if (!inputContext.includes('Member') && !inputContext.includes('DOB') && 
                                            !inputContext.includes('Date') && !inputContext.includes('ID') &&
                                            !inputContext.includes('First')) {
                                            lastNameField = input;
                                            console.log('Found by section positioning (index ' + i + ')');
                                            break;
                                        }
                                    }
                                }
                            }
                        }
                        
                        // Strategy 4: Look by validation messages
                        if (!lastNameField) {
                            for (let input of allInputs) {
                                var errorElement = input.parentElement.querySelector('.invalid-feedback, .error, .validation-error');
                                if (errorElement && errorElement.textContent.includes('Last Name')) {
                                    lastNameField = input;
                                    console.log('Found by validation message');
                                    break;
                                }
                            }
                        }
                        
                        // Clear the orange highlighting from all inputs
                        allInputs.forEach(function(input) {
                            input.style.border = '';
                            input.style.backgroundColor = '';
                        });
                        
                        return lastNameField;
                    """)
                
                if last_name_field:
                    logger.info("Found Patient Last Name field")
                    
                    # Enhanced highlighting with multiple colors and effects
                    driver.execute_script("""
                        arguments[0].style.border = '5px solid cyan';
                        arguments[0].style.backgroundColor = 'lightcyan';
                        arguments[0].style.boxShadow = '0 0 10px cyan';
                        arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});
                    """, last_name_field)
                    time.sleep(2)
                    take_screenshot(driver, "last_name_field_highlighted")
                    
                    # Enhanced clearing and filling process
                    try:
                        # Multiple clearing attempts
                        last_name_field.clear()
                        time.sleep(0.5)
                        last_name_field.send_keys(Keys.CONTROL + "a")
                        last_name_field.send_keys(Keys.DELETE)
                        time.sleep(0.5)
                        
                        # Focus with multiple methods
                        ActionChains(driver).move_to_element(last_name_field).click().perform()
                        time.sleep(0.5)
                        last_name_field.click()
                        time.sleep(0.5)
                        
                        # Type with enhanced timing
                        logger.info(f"Typing '{PATIENT_LAST_NAME}' character by character")
                        for i, char in enumerate(PATIENT_LAST_NAME):
                            last_name_field.send_keys(char)
                            time.sleep(0.15)  # Slower typing
                            logger.info(f"Typed character {i+1}/{len(PATIENT_LAST_NAME)}: '{char}'")
                        
                        # Verify the value was entered
                        entered_value = last_name_field.get_attribute('value')
                        logger.info(f"Field value after typing: '{entered_value}'")
                        
                        if entered_value != PATIENT_LAST_NAME:
                            logger.warning(f"Value mismatch! Expected: '{PATIENT_LAST_NAME}', Got: '{entered_value}'")
                            # Try JavaScript input as fallback
                            driver.execute_script(f"arguments[0].value = '{PATIENT_LAST_NAME}';", last_name_field)
                            driver.execute_script("arguments[0].dispatchEvent(new Event('input', {bubbles: true}));", last_name_field)
                            driver.execute_script("arguments[0].dispatchEvent(new Event('change', {bubbles: true}));", last_name_field)
                        
                        # Trigger validation
                        last_name_field.send_keys(Keys.TAB)
                        time.sleep(1)
                        
                        # Final verification
                        final_value = last_name_field.get_attribute('value')
                        logger.info(f"Final field value: '{final_value}'")
                        
                        # Change highlighting to indicate success
                        driver.execute_script("""
                            arguments[0].style.border = '5px solid green';
                            arguments[0].style.backgroundColor = 'lightblue';
                        """, last_name_field)
                        
                        take_screenshot(driver, "patient_last_name_filled_verified")
                        
                    except Exception as e:
                        logger.error(f"Error during last name input process: {str(e)}")
                        take_screenshot(driver, "last_name_input_error")
                else:
                    logger.error("Could not find Patient Last Name field with any method")
                    take_screenshot(driver, "last_name_field_not_found")
                    
            except Exception as e:
                logger.error(f"Error filling Patient Last Name: {str(e)}")
                take_screenshot(driver, "patient_last_name_error")
            
            # ===== PATIENT GENDER SELECTION (UNCHANGED AS REQUESTED) =====
            try:
                logger.info("Looking for Patient Gender dropdown...")
                
                # Wait a moment for the form to update
                time.sleep(2)
                
                # Find the Patient Gender dropdown
                gender_dropdown = None
                
                # Method 1: Try to find by looking for the Patient Gender label and associated dropdown
                try:
                    gender_dropdown = driver.find_element(By.XPATH, "//label[contains(text(), 'Patient Gender')]/following-sibling::*//span[contains(@class, 'select2-chosen')]")
                    logger.info("Found Patient Gender dropdown by label association")
                except:
                    logger.info("Could not find Patient Gender dropdown by label, trying other methods")
                
                # Method 2: Find all select2 dropdowns and identify the Patient Gender one
                if not gender_dropdown:
                    try:
                        select2_elements = driver.find_elements(By.CSS_SELECTOR, "span.select2-chosen")
                        logger.info(f"Found {len(select2_elements)} select2-chosen elements")
                        
                        # Look for the dropdown that's associated with Patient Gender
                        for i, element in enumerate(select2_elements):
                            try:
                                # Check the parent container for gender-related text
                                parent = element.find_element(By.XPATH, "./ancestor::div[contains(@class, 'form-group') or contains(@class, 'field') or contains(@class, 'control-group')]")
                                parent_text = parent.text or parent.get_attribute("innerHTML")
                                if "Patient Gender" in parent_text or "gender" in parent_text.lower():
                                    gender_dropdown = element
                                    logger.info(f"Found Patient Gender dropdown at index {i}")
                                    break
                            except:
                                continue
                    except Exception as e:
                        logger.info(f"Error finding select2 elements: {str(e)}")
                
                # Method 3: JavaScript fallback to find Patient Gender dropdown
                if not gender_dropdown:
                    logger.info("Using JavaScript to find Patient Gender dropdown")
                    gender_dropdown = driver.execute_script("""
                        // Look for Gender dropdown by examining form structure
                        var dropdowns = document.querySelectorAll('span.select2-chosen');
                        
                        for (var i = 0; i < dropdowns.length; i++) {
                            var dropdown = dropdowns[i];
                            var container = dropdown.closest('.form-group, .field, .control-group, div');
                            
                            if (container) {
                                var labelText = container.textContent || container.innerHTML;
                                if (labelText.includes('Patient Gender') || 
                                    labelText.includes('gender') || 
                                    labelText.includes('Gender')) {
                                    return dropdown;
                                }
                            }
                        }
                        
                        return null;
                    """)
                
                if not gender_dropdown:
                    logger.error("Could not find Patient Gender dropdown")
                    take_screenshot(driver, "gender_dropdown_not_found")
                    return False
                
                # Highlight and click the Patient Gender dropdown
                driver.execute_script("arguments[0].style.border='5px solid orange'", gender_dropdown)
                time.sleep(1)
                take_screenshot(driver, "gender_dropdown_highlighted")
                
                # Click the Patient Gender dropdown
                safe_click(driver, gender_dropdown, "Patient Gender dropdown")
                logger.info("Clicked Patient Gender dropdown")
                time.sleep(2)
                take_screenshot(driver, "after_gender_dropdown_click")
                
                # Now select the specified gender from the dropdown options
                try:
                    logger.info(f"Looking for '{PATIENT_GENDER}' option in Patient Gender dropdown")
                    
                    # Wait for dropdown options to appear and find the specified gender
                    gender_option = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, f"//div[contains(@class, 'select2-result') and contains(text(), '{PATIENT_GENDER}')]"))
                    )
                    
                    # Click the gender option
                    safe_click(driver, gender_option, f"{PATIENT_GENDER} option")
                    logger.info(f"Selected {PATIENT_GENDER} from Patient Gender dropdown")
                    time.sleep(2)
                    take_screenshot(driver, f"after_{PATIENT_GENDER.lower()}_selection")
                    
                except Exception as e:
                    logger.error(f"Failed to select {PATIENT_GENDER} option: {str(e)}")
                    
                    # Fallback: Try using JavaScript to select the gender
                    try:
                        logger.info(f"Trying JavaScript to select {PATIENT_GENDER}")
                        driver.execute_script(f"""
                            var options = document.querySelectorAll('.select2-results .select2-result, .select2-drop .select2-result');
                            for (var i = 0; i < options.length; i++) {{
                                if (options[i].textContent.includes('{PATIENT_GENDER}')) {{
                                    options[i].click();
                                    break;
                                }}
                            }}
                        """)
                        logger.info(f"Selected {PATIENT_GENDER} using JavaScript")
                        time.sleep(2)
                        take_screenshot(driver, f"after_{PATIENT_GENDER.lower()}_selection_js")
                    except Exception as e:
                        logger.error(f"JavaScript selection failed: {str(e)}")
                        return False
                
            except Exception as e:
                logger.error(f"Error selecting Patient Gender: {str(e)}")
                take_screenshot(driver, "gender_selection_error")
                return False
            
            # ===== CLICK NEXT BUTTON (UNCHANGED AS REQUESTED) =====
            try:
                logger.info("Looking for Next button after filling provider details...")
                
                # Try to find the Next button
                next_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Next')] | //input[@value='Next']"))
                )
                logger.info("Found Next button after provider details")
                
                # Highlight the button in screenshots
                driver.execute_script("arguments[0].style.border='5px solid blue'", next_button)
                time.sleep(1)
                take_screenshot(driver, "next_button_after_provider_details_highlighted")
                
                # Click the button
                safe_click(driver, next_button, "Next button after provider details")
                logger.info("Clicked Next button after provider details")
                
                # Wait for the next page to load
                wait_for_page_load(driver)
                take_screenshot(driver, "after_next_button_after_provider_details_click")
                
                logger.info("✓ Successfully filled provider details and proceeded to next page")
                return True
                
            except Exception as e:
                logger.error(f"Error finding or clicking Next button after provider details: {str(e)}")
                
                # Try with JavaScript as a fallback
                try:
                    logger.info("Trying JavaScript to find and click Next button...")
                    driver.execute_script("""
                        var buttons = document.querySelectorAll('button, input[type="button"], input[type="submit"]');
                        for (var i = 0; i < buttons.length; i++) {
                            if (buttons[i].textContent.includes('Next') || buttons[i].value.includes('Next')) {
                                buttons[i].click();
                                return true;
                            }
                        }
                        return false;
                    """)
                    logger.info("Clicked Next button using JavaScript")
                    time.sleep(3)
                    take_screenshot(driver, "after_js_next_button_click")
                    return True
                except Exception as e:
                    logger.error(f"All attempts to click Next button failed: {str(e)}")
                    return False
                    
        except Exception as e:
            logger.error(f"Error in iframe 2 while filling provider details: {str(e)}")
            return False
        finally:
            # Always switch back to default content
            driver.switch_to.default_content()
            logger.info("Switched back to default content")
    else:
        logger.error(f"Not enough iframes found. Found only {len(frames)} iframes.")
        return False

def fill_service_info(driver):
    """Fill out the service information form with Service Type, Place of Service, Diagnosis Code, and Procedure Code"""
    logger.info("Starting to fill service information form...")
    take_screenshot(driver, "before_service_info_fill")

    # Make sure we're in the default content first
    try:
        driver.switch_to.default_content()
        logger.info("Switched to default content")
    except Exception as e:
        logger.warning(f"Error switching to default content: {str(e)}")

    # Wait for the form to be fully loaded
    time.sleep(3)
    
    # Switch to iframe 2 as per previous pattern
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    logger.info(f"Found {len(frames)} iframes on the page")
    
    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])  # Switch to iframe 2 (index 1)
            logger.info("Switched to iframe 2")
            take_screenshot(driver, "iframe_2_content_service_info")
            
            # ===== SERVICE TYPE SELECTION =====
            try:
                logger.info("Looking for Service Type dropdown...")

                # Find all select2-chosen elements
                select2_elements = driver.find_elements(By.CSS_SELECTOR, "span.select2-chosen")
                logger.info(f"Found {len(select2_elements)} select2-chosen elements")

                service_type_element = None
                
                # Try to find the Service Type dropdown by ID (from your screenshot)
                try:
                    service_type_element = driver.find_element(By.ID, "select2-chosen-116")
                    logger.info("Found Service Type dropdown by ID: select2-chosen-116")
                except:
                    service_type_element = None
                    logger.warning("Could not find dropdown by ID, falling back to text search")
                    
                    # Search through select2 elements for Service Type
                    for i, element in enumerate(select2_elements):
                        try:
                            # Check parent container for Service Type text
                            parent = element.find_element(By.XPATH, "./ancestor::div[contains(@class, 'form-group') or contains(@class, 'field')]")
                            parent_text = parent.text or parent.get_attribute("innerHTML")
                            if "Service Type" in parent_text:
                                service_type_element = element
                                logger.info(f"Found Service Type dropdown with parent text: {parent_text}")
                                break
                        except:
                            logger.info(f"Couldn't get text for element {i}")

                # Fallback if dropdown still not found
                if not service_type_element and len(select2_elements) >= 4:
                    service_type_element = select2_elements[3]
                    logger.info("Using the fourth select2-chosen element as Service Type dropdown")

                if not service_type_element:
                    logger.error("Could not find Service Type dropdown")
                    take_screenshot(driver, "service_type_dropdown_not_found")
                    return False

                # Click the Service Type dropdown
                safe_click(driver, service_type_element, "Service Type dropdown")
                logger.info("Clicked Service Type dropdown")
                time.sleep(1)
                take_screenshot(driver, "after_service_type_dropdown_click")

                # Try selecting "1 - Medical Care" directly
                try:
                    logger.info("Looking for '1 - Medical Care' option in dropdown")
                    medical_care_option = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, "//div[contains(@class, 'select2-result-label') and contains(text(), '1 - Medical Care')]"))
                    )
                    safe_click(driver, medical_care_option, "'1 - Medical Care' option")
                    logger.info("Selected '1 - Medical Care'")
                    time.sleep(2)
                    take_screenshot(driver, "after_medical_care_selection")
                except Exception as e:
                    logger.error(f"Failed to select '1 - Medical Care' option: {str(e)}")

                    # JavaScript fallback
                    try:
                        logger.info("Trying JavaScript to select '1 - Medical Care'")
                        driver.execute_script("""
                            var options = document.querySelectorAll('.select2-result-label');
                            for (var i = 0; i < options.length; i++) {
                                if (options[i].textContent.includes('1 - Medical Care')) {
                                    options[i].click();
                                    break;
                                }
                            }
                        """)
                        logger.info("Selected '1 - Medical Care' using JavaScript fallback")
                        time.sleep(2)
                        take_screenshot(driver, "after_medical_care_selection_js")
                    except Exception as e:
                        logger.error(f"JavaScript selection failed: {str(e)}")
                        return False

            except Exception as e:
                logger.error(f"Error selecting Service Type: {str(e)}")
                take_screenshot(driver, "service_type_selection_error")
                return False

            # ===== PLACE OF SERVICE SELECTION =====
            try:
                logger.info("Handling Place of Service field...")
                if not handle_select2_dropdown(driver, "Place of Service", PLACE_OF_SERVICE):
                    logger.error("Failed to select Place of Service")
                    return False
            except Exception as e:
                logger.error(f"Error with Place of Service: {str(e)}")
                return False

            # ===== DIAGNOSIS CODE SELECTION =====
            try:
                logger.info("Handling Diagnosis Code field...")
                if not handle_select2_dropdown(driver, "Diagnosis Code", DIAGNOSIS_CODE):
                    logger.error("Failed to select Diagnosis Code")
                    return False
            except Exception as e:
                logger.error(f"Error with Diagnosis Code: {str(e)}")
                return False

            # ===== PROCEDURE CODE SELECTION =====
            try:
                logger.info("Handling Procedure Code field...")
                if not handle_select2_dropdown(driver, "Procedure Code", PROCEDURE_CODE):
                    logger.error("Failed to select Procedure Code")
                    return False
            except Exception as e:
                logger.error(f"Error with Procedure Code: {str(e)}")
                return False

            # ===== CLICK NEXT BUTTON =====
            try:
                logger.info("Looking for Next button after filling service info...")
                
                # Try to find the Next button by ID first (from the screenshot)
                next_button = None
                try:
                    next_button = WebDriverWait(driver, TIMEOUT).until(
                        EC.element_to_be_clickable((By.ID, "authWizardNextButton"))
                    )
                    logger.info("Found Next button by ID: authWizardNextButton")
                except Exception as e:
                    logger.info(f"Could not find Next button by ID: {str(e)}")
                    
                    # Try to find by class and text
                    try:
                        next_button = WebDriverWait(driver, TIMEOUT).until(
                            EC.element_to_be_clickable((By.XPATH, "//button[contains(@class, 'btn') and contains(text(), 'Next')]"))
                        )
                        logger.info("Found Next button by class and text")
                    except Exception as e:
                        logger.info(f"Could not find Next button by class and text: {str(e)}")
                        
                    # Try more generic selector
                    next_button = WebDriverWait(driver, TIMEOUT).until(
                        EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Next')]"))
                    )
                    logger.info("Found Next button by text")
                
                # Highlight the Next button in screenshots
                driver.execute_script("arguments[0].style.border='5px solid blue'", next_button)
                time.sleep(1)
                take_screenshot(driver, "next_button_highlighted")
                
                # Click the Next button
                safe_click(driver, next_button, "Next button after filling service info")
                logger.info("Clicked Next button after filling service info")
                
                # Wait for the next page to load
                wait_for_page_load(driver)
                take_screenshot(driver, "after_next_button_click")
                
                logger.info(" Successfully proceeded to next page after filling service info")
            except Exception as e:
                logger.error(f"Failed to click Next button: {str(e)}")
                take_screenshot(driver, "next_button_click_failed")
                
                # Try with JavaScript as a fallback
                try:
                    logger.info("Trying JavaScript to click Next button...")
                    driver.execute_script("""
                        // Try to find by ID first
                        var nextButton = document.getElementById('authWizardNextButton');
                        
                        // If not found by ID, try other methods
                        if (!nextButton) {
                            // Try to find by text content
                            var buttons = document.querySelectorAll('button');
                            for (var i = 0; i < buttons.length; i++) {
                                if (buttons[i].textContent.includes('Next')) {
                                    nextButton = buttons[i];
                                    break;
                                }
                            }
                        }
                        
                        // If found, click it
                        if (nextButton) {
                            nextButton.click();
                            return true;
                        }
                        
                        return false;
                    """)
                    logger.info("Clicked Next button using JavaScript")
                    time.sleep(3)
                    take_screenshot(driver, "after_js_next_button_click")
                except Exception as e:
                    logger.error(f"All attempts to click Next button failed: {str(e)}")
                    return False
            
            # Switch back to default content
            driver.switch_to.default_content()
            logger.info("Switched back to default content after filling service info")
            
            logger.info("Successfully filled all service information fields")
            return True
            
        except Exception as e:
            logger.error(f"Error in iframe 2 while filling service info: {str(e)}")
            logger.error(traceback.format_exc())
            driver.switch_to.default_content()
            return False
    else:
        logger.error(f"Not enough iframes found. Found only {len(frames)} iframes.")
        return False
#start from here 

def fill_provider_details_kollipara(driver):
    """
    Select KOLLIPARA from provider dropdown and click Next
    - Explicitly switches to iframe 2 first
    - Highlights elements for visual confirmation
    """
    logger.info("🎯 Starting provider selection flow...")
    
    try:
        # ===== STEP 0: SWITCH TO IFRAME 2 =====
        logger.info("🔄 Step 0: Switching to iframe 2...")
        
        # First switch to default content to ensure we're starting fresh
        driver.switch_to.default_content()
        take_screenshot(driver, "default_content")
        
        # Find all iframes and switch to iframe 2 (index 1)
        frames = driver.find_elements(By.TAG_NAME, "iframe")
        logger.info(f"Found {len(frames)} iframes on page")
        
        if len(frames) < 2:
            logger.error(f"❌ Not enough iframes found (only {len(frames)})")
            return False
        
        # Switch to iframe 2
        driver.switch_to.frame(frames[1])
        logger.info("✅ Successfully switched to iframe 2")
        take_screenshot(driver, "inside_iframe_2")
        
        # ===== STEP 1: FIND AND CLICK "SELECT PROVIDER" BOX =====
        logger.info("🔍 Step 1: Looking for 'Select Provider' box in iframe 2...")
        
        # Wait a moment for iframe content to fully load
        time.sleep(2)
        
        provider_box = None
        
        # Try multiple methods to find the Select Provider box
        try:
            # Method 1: Find by CSS selector for select2 container
            provider_box = driver.find_element(By.CSS_SELECTOR, ".select2-container .select2-choice .select2-chosen")
            logger.info("✅ Found provider box by CSS selector")
        except:
            # Method 2: Find by XPath with text content
            try:
                provider_box = driver.find_element(By.XPATH, "//span[contains(text(), 'Select Provider')]")
                logger.info("✅ Found provider box by text content")
            except:
                # Method 3: Find by JavaScript - most flexible approach
                try:
                    provider_box = driver.execute_script("""
                        // Look for select2 elements
                        var selectBoxes = document.querySelectorAll('.select2-container');
                        console.log('Found ' + selectBoxes.length + ' select2 containers');
                        
                        // Look for the one related to provider selection
                        for (let box of selectBoxes) {
                            // Check if it's near text about providers
                            let containerText = box.parentElement ? box.parentElement.textContent : '';
                            if (containerText.includes('Provider') || 
                                containerText.includes('Select a Provider')) {
                                let chosen = box.querySelector('.select2-chosen');
                                if (chosen) return chosen;
                                return box;
                            }
                            
                            // Check if it has the placeholder text
                            let chosen = box.querySelector('.select2-chosen');
                            if (chosen && chosen.textContent.includes('Select Provider')) {
                                return chosen;
                            }
                        }
                        
                        // If still not found, return the first select2-chosen
                        return document.querySelector('.select2-chosen');
                    """)
                    
                    if provider_box:
                        logger.info("✅ Found provider box using JavaScript")
                    else:
                        logger.error("❌ JavaScript search returned null")
                        
                except Exception as e:
                    logger.error(f"JavaScript search failed: {str(e)}")
        
        if not provider_box:
            logger.error("❌ Could not find 'Select Provider' box in iframe 2")
            take_screenshot(driver, "provider_box_not_found")
            return False
        
        # HIGHLIGHT the provider box with bright colors for visibility
        driver.execute_script("""
            arguments[0].style.border = '5px solid red';
            arguments[0].style.backgroundColor = 'yellow';
            arguments[0].style.color = 'black';
            arguments[0].style.padding = '10px';
            arguments[0].style.boxShadow = '0 0 10px #f00';
        """, provider_box)
        
        logger.info("✅ Highlighted provider box")
        take_screenshot(driver, "provider_box_highlighted")
        
        # Click the provider box to open dropdown
        logger.info("🖱️ Clicking provider box...")
        
        # Try multiple click methods to ensure it works
        try:
            # Method 1: Standard click
            provider_box.click()
            logger.info("✅ Clicked provider box with standard click")
        except:
            # Method 2: JavaScript click
            try:
                driver.execute_script("arguments[0].click();", provider_box)
                logger.info("✅ Clicked provider box with JavaScript click")
            except:
                # Method 3: Action chains
                try:
                    ActionChains(driver).move_to_element(provider_box).click().perform()
                    logger.info("✅ Clicked provider box with ActionChains")
                except Exception as e:
                    logger.error(f"All click methods failed: {str(e)}")
                    return False
        
        # Wait for dropdown to open
        time.sleep(2)
        take_screenshot(driver, "dropdown_opened")
        
        # ===== STEP 2: CLICK "KOLLIPARA" FROM DROPDOWN =====
        logger.info("🔍 Step 2: Looking for 'KOLLIPARA' in dropdown options...")
        
        kollipara_found = False
        
        # Try different methods to find and click KOLLIPARA
        try:
            # Method 1: Direct XPath search
            kollipara_option = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, "//*[contains(text(), 'KOLLIPARA')]"))
            )
            
            # Highlight KOLLIPARA option
            driver.execute_script("""
                arguments[0].style.border = '3px solid blue';
                arguments[0].style.backgroundColor = 'lightgreen';
                arguments[0].style.fontWeight = 'bold';
            """, kollipara_option)
            
            take_screenshot(driver, "kollipara_highlighted")
            
            # Click KOLLIPARA
            kollipara_option.click()
            logger.info("✅ Clicked KOLLIPARA option with standard click")
            kollipara_found = True
            
        except Exception as e:
            logger.info(f"Direct search failed: {str(e)}")
            
            # Method 2: JavaScript search and click
            try:
                logger.info("🔍 Using JavaScript to find and click KOLLIPARA...")
                success = driver.execute_script("""
                    // Look for KOLLIPARA in dropdown options
                    var options = document.querySelectorAll('.select2-results *');
                    console.log('Found ' + options.length + ' potential dropdown options');
                    
                    for (let option of options) {
                        if (option.textContent && option.textContent.includes('KOLLIPARA')) {
                            console.log('Found KOLLIPARA option: ' + option.textContent);
                            
                            // Highlight it
                            option.style.border = '3px solid blue';
                            option.style.backgroundColor = 'lightgreen';
                            option.style.fontWeight = 'bold';
                            
                            // Click it
                            option.click();
                            return true;
                        }
                    }
                    
                    return false;
                """)
                
                if success:
                    logger.info("✅ Selected KOLLIPARA using JavaScript")
                    kollipara_found = True
                else:
                    logger.error("❌ JavaScript search failed to find KOLLIPARA")
                    
            except Exception as e:
                logger.error(f"JavaScript search failed: {str(e)}")
        
        if not kollipara_found:
            logger.error("❌ Could not find or click KOLLIPARA")
            take_screenshot(driver, "kollipara_not_found")
            return False
        
        # ===== STEP 3: WAIT FOR FORM TO PREFILL =====
        logger.info("⏳ Step 3: Waiting for form to prefill...")
        time.sleep(3)  # Give time for form to prefill
        take_screenshot(driver, "form_prefilled")
        
        # ===== STEP 4: CLICK NEXT BUTTON =====
        logger.info("🔍 Step 4: Looking for Next button...")
        
        next_button = None
        try:
            # Look for Next button by ID first (from your screenshots)
            next_button = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.ID, "authWizardNextButton"))
            )
            logger.info("✅ Found Next button by ID")
            
        except Exception as e:
            logger.info(f"ID search failed: {str(e)}")
            
            # Try by text content
            try:
                next_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Next')]"))
                )
                logger.info("✅ Found Next button by text content")
                
            except Exception as e:
                logger.info(f"Text search failed: {str(e)}")
                
                # JavaScript fallback
                try:
                    next_button = driver.execute_script("""
                        // Look for buttons with 'Next' text
                        var buttons = document.querySelectorAll('button');
                        for (let button of buttons) {
                            if (button.textContent.includes('Next')) {
                                return button;
                            }
                        }
                        
                        // Look for the specific Next button by class/style
                        var nextBtn = document.querySelector('.btn-info, .btn-primary, .btn-next');
                        if (nextBtn) return nextBtn;
                        
                        return null;
                    """)
                    
                    if next_button:
                        logger.info("✅ Found Next button using JavaScript")
                    else:
                        logger.error("❌ JavaScript search returned null")
                        
                except Exception as e:
                    logger.error(f"JavaScript search failed: {str(e)}")
        
        if not next_button:
            logger.error("❌ Could not find Next button")
            take_screenshot(driver, "next_button_not_found")
            return False
        
        # Highlight Next button
        driver.execute_script("""
            arguments[0].style.border = '5px solid blue';
            arguments[0].style.backgroundColor = 'lightgreen';
            arguments[0].style.boxShadow = '0 0 10px #00f';
        """, next_button)
        
        take_screenshot(driver, "next_button_highlighted")
        
        # Click Next button
        logger.info("🖱️ Clicking Next button...")
        next_button.click()
        logger.info("✅ Clicked Next button")
        
        # Wait for page transition
        time.sleep(3)
        take_screenshot(driver, "after_next_click")
        
        # Switch back to default content
        driver.switch_to.default_content()
        logger.info("🔄 Switched back to default content")
        
        logger.info("🎉 SUCCESS: Completed provider selection flow!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Error in provider selection flow: {str(e)}")
        logger.error(traceback.format_exc())
        take_screenshot(driver, "provider_selection_error")
        
        # Make sure we're back to default content
        try:
            driver.switch_to.default_content()
        except:
            pass
            
        return False

def click_new_request_button(driver):
    """
    Robust function to start a new authorization request
    Handles security warnings and uses direct URL navigation as primary strategy
    """
    logger.info("\n🎯 Step 20: Starting new authorization request (ROBUST)...")
    take_screenshot(driver, "before_new_request_robust")
    
    # ===== STRATEGY 1: DIRECT URL NAVIGATION (PRIMARY) =====
    try:
        logger.info("🔄 Strategy 1: Direct URL navigation to new authorization page...")
        
        # Navigate directly to the new authorization URL
        new_auth_url = "https://apps.availity.com/public/apps/home/#!/loadApp?appUrl=%2Fpublic%2Fapps%2Fclinical-278%2F%23!%2Fauthorization%2Fpick-a-payer"
        
        logger.info(f"🌐 Navigating to: {new_auth_url}")
        driver.get(new_auth_url)
        
        # Wait for initial page load
        time.sleep(3)
        take_screenshot(driver, "after_url_navigation_initial")
        
        # Check for security warning and handle it
        try:
            logger.info("🔍 Checking for security warnings...")
            
            # Look for "Continue to site" button (security warning)
            continue_buttons = driver.find_elements(By.XPATH, "//button[contains(text(), 'Continue to site')] | //a[contains(text(), 'Continue to site')]")
            
            if continue_buttons:
                logger.info("⚠️ Security warning detected, clicking 'Continue to site'...")
                safe_click(driver, continue_buttons[0], "Continue to site button")
                time.sleep(3)
                take_screenshot(driver, "after_continue_to_site")
            else:
                logger.info("✅ No security warning detected")
                
        except Exception as e:
            logger.info(f"No security warning handling needed: {str(e)}")
        
        # Wait for the page to fully load
        wait_for_page_load(driver)
        time.sleep(5)  # Extra wait for the app to initialize
        
        # Take screenshot to verify we're on the right page
        take_screenshot(driver, "after_direct_url_navigation_complete")
        
        # Verify we're on the authorization page by checking URL or page content
        current_url = driver.current_url
        logger.info(f"📍 Current URL: {current_url}")
        
        # Check if we're on the right page
        if ("authorization" in current_url.lower() or 
            "pick-a-payer" in current_url.lower() or
            "clinical-278" in current_url.lower()):
            logger.info("✅ Successfully navigated to new authorization page via direct URL")
            return True
        else:
            # Check page content for authorization-related elements
            try:
                # Look for common authorization page elements
                auth_elements = driver.find_elements(By.XPATH, 
                    "//text()[contains(., 'Authorization')] | " +
                    "//text()[contains(., 'Payer')] | " +
                    "//text()[contains(., 'HUMANA')] | " +
                    "//select | //span[contains(@class, 'select2')]"
                )
                
                if auth_elements:
                    logger.info("✅ Authorization page elements found - navigation successful")
                    return True
                else:
                    logger.warning("⚠️ URL navigation completed but page content unclear")
                    # Still return True as navigation worked
                    return True
                    
            except Exception as e:
                logger.info(f"Could not verify page content: {str(e)}")
                return True  # Assume success if we got this far
                
    except Exception as e:
        logger.error(f"❌ Strategy 1 (URL navigation) failed: {str(e)}")
        
        # ===== STRATEGY 2: TRY BUTTON CLICKING =====
        try:
            logger.info("🔄 Strategy 2: Looking for New Request button...")
            
            # Make sure we're in default content
            driver.switch_to.default_content()
            
            # Try multiple button selectors
            button_selectors = [
                "//button[contains(text(), 'New Request')]",
                "//a[contains(text(), 'New Request')]",
                "//input[@value='New Request']",
                "//button[contains(@class, 'btn') and contains(text(), 'New Request')]",
                "//*[contains(text(), 'New Request') and (self::button or self::a or self::input)]"
            ]
            
            new_request_button = None
            for selector in button_selectors:
                try:
                    new_request_button = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, selector))
                    )
                    logger.info(f"✅ Found New Request button with selector: {selector}")
                    break
                except:
                    continue
            
            if new_request_button:
                driver.execute_script("arguments[0].style.border='5px solid green'", new_request_button)
                take_screenshot(driver, "new_request_button_found")
                
                if safe_click(driver, new_request_button, "New Request button"):
                    logger.info("✅ Successfully clicked New Request button")
                    wait_for_page_load(driver)
                    take_screenshot(driver, "after_new_request_button_click")
                    return True
            else:
                logger.info("❌ No New Request button found")
                
        except Exception as e:
            logger.info(f"Strategy 2 failed: {str(e)}")
            
            # ===== STRATEGY 3: JAVASCRIPT BUTTON SEARCH =====
            try:
                logger.info("🔄 Strategy 3: JavaScript button search...")
                success = driver.execute_script("""
                    // Look for any element with "New Request" text
                    var allElements = document.querySelectorAll('*');
                    for (var i = 0; i < allElements.length; i++) {
                        var element = allElements[i];
                        var text = element.textContent || element.value || '';
                        
                        if (text.includes('New Request')) {
                            // Check if it's clickable
                            if (element.tagName === 'BUTTON' || 
                                element.tagName === 'A' || 
                                element.tagName === 'INPUT' ||
                                element.onclick ||
                                element.getAttribute('ng-click')) {
                                
                                element.click();
                                console.log('Clicked New Request element: ' + element.tagName);
                                return true;
                            }
                        }
                    }
                    
                    console.log('No clickable New Request element found');
                    return false;
                """)
                
                if success:
                    logger.info("✅ Successfully clicked New Request using JavaScript")
                    time.sleep(3)
                    wait_for_page_load(driver)
                    take_screenshot(driver, "after_javascript_new_request_click")
                    return True
                else:
                    logger.info("❌ JavaScript search failed")
                    
            except Exception as e:
                logger.info(f"Strategy 3 failed: {str(e)}")
                
                # ===== STRATEGY 4: PAGE REFRESH FALLBACK =====
                try:
                    logger.info("🔄 Strategy 4: Page refresh fallback...")
                    driver.refresh()
                    wait_for_page_load(driver)
                    time.sleep(3)
                    take_screenshot(driver, "after_page_refresh")
                    logger.info("✅ Page refresh completed")
                    return True
                    
                except Exception as e:
                    logger.error(f"Strategy 4 failed: {str(e)}")
    
    # If all strategies failed
    logger.error("❌ All strategies to start new request failed")
    take_screenshot(driver, "all_new_request_strategies_failed")
    return False


def run_bot():
    """Main function to run the Anthem prior authorization bot"""
    logger.info("Starting Availity Authorization Workflow Script for Anthem")
    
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
        
        # Step 5: Manual 2FA entry
        logger.info("\nStep 5: Waiting for manual 2FA entry")
        input("Enter 2FA code manually, click 1st Continue, wait for second screen to load, then press ENTER...")
        
        try:
            final_continue = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "//button[text()='Continue']"))
            )
            safe_click(driver, final_continue, "final Continue button")
            logger.info("Clicked final Continue")
        except Exception as e:
            logger.warning(f"Final Continue click failed: {str(e)}")
            logger.warning("Continuing anyway - this step may have been skipped")
        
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
        
        # Click on Patient Registration
        if not safe_click(driver, patient_reg_element, "Patient Registration"):
            logger.error("Failed to click on Patient Registration")
            return
            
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
        
        # Click on Authorizations & Referrals
        if not safe_click(driver, auth_ref_element, "Authorizations & Referrals"):
            logger.error("Failed to click on Authorizations & Referrals")
            return
            
        logger.info("Clicked on Authorizations & Referrals")
        time.sleep(3)
        wait_for_page_load(driver, LONG_TIMEOUT)
        take_screenshot(driver, "auth_referrals_page")
        
        # Step 9: Click on Authorization Request link
        logger.info("\nStep 9: Clicking on Authorization Request link")
        if not click_authorization_request(driver):
            logger.error("Failed to navigate to Authorization Request page")
            return
            
        logger.info("Successfully navigated to Authorization Request page")
        
        # Step 10: Fill out the Authorization form with Anthem
        logger.info("\nStep 10: Filling out Authorization form with ANTHEM")
        if not fill_authorization_form(driver):
            logger.error("Failed to fill Authorization form with ANTHEM")
            return
            
        logger.info("Authorization form filled successfully with ANTHEM")
        
        # Step 11: Fill out the Patient Information form
        logger.info("\nStep 11: Filling out Patient Information form")
        if not fill_patient_info_form(driver):
            logger.error("Failed to fill Patient Information form")
            return
            
        logger.info("Patient Information form filled successfully")
        
        
        
        # Step 15: Fill provider info form
        logger.info("\nStep 15: Filling provider info form")
        if not fill_provider_info(driver):
            logger.error("Failed to fill provider info form")
            return
            
        logger.info("Provider info form filled successfully")

           # Step 15: Fill provider info form
        logger.info("\nStep 15: Filling provider info form")
        if not select_outpatient_authorization(driver):
            logger.error("Failed to fill provider info form")
            return
            
        logger.info("Provider info form filled successfully")

           # Step 15: Fill provider info form
        logger.info("\nStep 15: Filling provider info form")
        if not fill_details(driver):
            logger.error("Failed to fill provider info form")
            return
            
        logger.info("Provider info form filled successfully")

         # Step 16: Fill provider info form
        logger.info("\nStep 15: Filling provider info form")
        if not fill_service_info(driver):
            logger.error("Failed to fill provider info form")
            return
            
        logger.info("Provider info form filled successfully")

        # Step 17: Fill provider info form
        logger.info("\nStep 15: Filling provider info form")
        if not fill_provider_details_kollipara(driver):
            logger.error("Failed to fill provider info form")
            return
            
        logger.info("Provider info form filled successfully")

        # Step 17: Fill provider info form
        logger.info("\nStep 15: Filling provider info form")
        if not click_new_request_button(driver):
            logger.error("Failed to fill provider info form")
            return
            
        logger.info("Provider info form filled successfully")
        
        
    
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        logger.error(traceback.format_exc())
        take_screenshot(driver, "unexpected_error")
    
    logger.info("\nScript execution completed. Browser will remain open for inspection.")
    input("Press Enter to close the browser and exit...")
    driver.quit()

if __name__ == "__main__":
    run_bot()

