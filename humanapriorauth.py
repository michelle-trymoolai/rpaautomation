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
EMAIL = "GabrielleP2025"  
PASSWORD = "Password12345#"  

# ===============================
# HARDCODED PATIENT INFO
# ===============================
MEMBER_ID = "H60456491"  # Humana Member ID
PATIENT_DOB = "03/15/1946"  # Patient DOB in mm/dd/yyyy format
SERVICE_FROM_DATE = "05/21/2025"  # Service from date
SERVICE_TO_DATE = "05/28/2025"  # Service to date
PROVIDER_NAME = "KOLLIPARA"  # Provider to search for
PROVIDER_NPI = "1871523787"  # Provider NPI
PROVIDER_TAX_ID = "352073546"  # Provider Tax ID
CONTACT_NAME = "Michelle Prabhu"  # Contact name
CONTACT_PHONE = "(937) 369-5969"  # Contact phone
CONTACT_FAX = "(260) 459-2779"  # Contact secure fax

# ===============================
# HARDCODED FORM FIELD VALUES
# ===============================
SERVICE_TYPE = "78 - Chemotherapy"  # Service type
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
    # Member ID and Patient DOB fields
    "member_id_input": (By.XPATH, "//input[contains(@id, 'subscriber.memberId') or contains(@name, 'memberId')]"),
    "patient_dob_input": (By.XPATH, "//input[contains(@id, 'patient.birthDate') or contains(@placeholder, 'mm/dd/yyyy')]"),
    "service_from_date_input": (By.XPATH, "//input[contains(@id, 'fromDate')]"),
    "provider_dropdown": (By.XPATH, "//span[contains(@id, 'select2-chosen') and contains(@class, 'select2-chosen')]"),
    "provider_search_input": (By.CSS_SELECTOR, "input.select2-input"),
    "next_button": (By.XPATH, "//button[contains(text(), 'Next')]"),
    # Humana-specific locators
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
    """Fill out the Authorization Request form with Humana as payer and Outpatient Authorization as request type"""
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
                        
                        # Type "HUMANA" with delay between characters
                        logger.info(" Typing 'HUMANA' in Payer search field")
                        for char in "HUMANA":
                            search_input.send_keys(char)
                            time.sleep(0.2)  # Slower typing to ensure stability
                        
                        time.sleep(1)  # Wait for search results
                        take_screenshot(driver, "after_typing_humana")
                        
                        # Press Enter to select the first matching option
                        search_input.send_keys(Keys.ENTER)
                        logger.info(" Pressed Enter to select HUMANA")
                        time.sleep(2)  # Wait for selection to register
                        take_screenshot(driver, "after_humana_selection")
                    else:
                        logger.error(" Could not find Payer search input")
                        return False
                except Exception as e:
                    logger.error(f" Error selecting HUMANA via search: {str(e)}")
                    take_screenshot(driver, "humana_selection_error")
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
    """Fill out the Patient Information form with Member ID, DOB, Service From Date, Procedure Code, and Provider NPI"""
    logger.info(" Starting to fill Patient Information form...")
    take_screenshot(driver, "before_patient_info_fill")

    # Make sure we're in the default content first
    try:
        driver.switch_to.default_content()
        logger.info(" Switched to default content")
    except Exception as e:
        logger.warning(f" Error switching to default content: {str(e)}")

    # Wait for the form to be fully loaded
    time.sleep(3)
    
    # Switch to iframe 2 as per instructions
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    logger.info(f" Found {len(frames)} iframes on the page")
    
    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])  # Switch to iframe 2 (index 1)
            logger.info(" Switched to iframe 2")
            take_screenshot(driver, "iframe_2_content")
            
            # ===== MEMBER ID FIELD =====
            try:
                logger.info(" Looking for Member ID field...")
                
                # Try to find the Member ID input field
                member_id_field = None
                
                # Try different approaches to find the Member ID field
                try:
                    member_id_field = driver.find_element(By.CSS_SELECTOR, "input#subscriber\\.memberId")
                    logger.info(" Found Member ID field by ID")
                except:
                    logger.info(" Could not find Member ID field by ID, trying other methods")
                
                if not member_id_field:
                    try:
                        member_id_field = driver.find_element(By.XPATH, "//input[contains(@aria-labelledby, 'subscriber.memberId')]")
                        logger.info(" Found Member ID field by aria-labelledby")
                    except:
                        logger.info(" Could not find Member ID field by aria-labelledby")
                
                # If still not found, use JavaScript to find by nearby text or attributes
                if not member_id_field:
                    logger.info(" Using JavaScript to find Member ID field")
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
                    logger.info(" Found Member ID field")
                    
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
                    
                    logger.info(f" Filled Member ID: {MEMBER_ID}")
                    take_screenshot(driver, "member_id_filled")
                else:
                    logger.error(" Could not find Member ID field")
                    return False
            except Exception as e:
                logger.error(f" Error filling Member ID: {str(e)}")
                take_screenshot(driver, "member_id_error")
                return False
            
            # ===== PATIENT DATE OF BIRTH FIELD =====
            try:
                logger.info(" Looking for Patient Date of Birth field...")
                
                # Try to find the DOB input field
                dob_field = None
                
                # Try different approaches to find the DOB field
                try:
                    dob_field = driver.find_element(By.CSS_SELECTOR, "input#patient\\.birthDate")
                    logger.info(" Found Patient DOB field by ID")
                except:
                    logger.info(" Could not find Patient DOB field by ID, trying other methods")
                
                if not dob_field:
                    try:
                        dob_field = driver.find_element(By.XPATH, "//input[contains(@placeholder, 'mm/dd/yyyy')]")
                        logger.info(" Found Patient DOB field by placeholder")
                    except:
                        logger.info(" Could not find Patient DOB field by placeholder")
                
                # If still not found, use JavaScript to find by nearby text or attributes
                if not dob_field:
                    logger.info(" Using JavaScript to find Patient DOB field")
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
                    logger.info(" Found Patient DOB field")
                    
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
                    
                    logger.info(f" Filled Patient DOB: {PATIENT_DOB}")
                    take_screenshot(driver, "dob_filled")
                else:
                    logger.error(" Could not find Patient DOB field")
                    return False
            except Exception as e:
                logger.error(f" Error filling Patient DOB: {str(e)}")
                take_screenshot(driver, "dob_error")
                return False
            
            # ===== SERVICE FROM DATE FIELD =====
            try:
                logger.info(" Looking for Service From Date field...")
                
                # Try to find the Service From Date input field
                service_from_date_field = None
                
                # Try different approaches to find the Service From Date field
                try:
                    service_from_date_field = driver.find_element(By.XPATH, "//input[contains(@id, 'fromDate')]")
                    logger.info(" Found Service From Date field by ID")
                except:
                    logger.info(" Could not find Service From Date field by ID, trying other methods")
                
                # If still not found, use JavaScript to find by nearby text
                if not service_from_date_field:
                    logger.info(" Using JavaScript to find Service From Date field")
                    service_from_date_field = driver.execute_script("""
                        // Find all input fields
                        var inputs = document.querySelectorAll('input[type="text"]');
                        
                        // Look for the input field that's near a label with "Service From Date"
                        for (let input of inputs) {
                            let nearbyText = input.parentElement.textContent || '';
                            if (nearbyText.includes('Service From Date')) {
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
                    logger.info(" Found Service From Date field")
                    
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
                    
                    logger.info(f" Filled Service From Date: {SERVICE_FROM_DATE}")
                    take_screenshot(driver, "service_from_date_filled")
                else:
                    logger.error(" Could not find Service From Date field")
                    # Continue anyway as this field might be on a different page
            except Exception as e:
                logger.error(f" Error filling Service From Date: {str(e)}")
                take_screenshot(driver, "service_from_date_error")
                # Continue anyway as this field might be on a different page
            
            # ===== PROCEDURE CODE FIELD =====
            try:
                logger.info(" Looking for Procedure Code field...")
                
                # Try to find the Procedure Code dropdown
                procedure_code_element = None
                
                # Try different approaches to find the Procedure Code field
                try:
                    procedure_code_element = driver.find_element(By.XPATH, "//span[contains(@id, 'select2-chosen') and contains(text(), 'Procedure Code')]")
                    logger.info(" Found Procedure Code dropdown by text")
                except:
                    logger.info(" Could not find Procedure Code dropdown by text, trying other methods")
                
                # If still not found, try to find by parent text
                if not procedure_code_element:
                    select2_elements = driver.find_elements(By.CSS_SELECTOR, "span.select2-chosen")
                    for element in select2_elements:
                        try:
                            parent_text = driver.execute_script("return arguments[0].parentElement.parentElement.textContent || '';", element)
                            if "Procedure Code" in parent_text:
                                procedure_code_element = element
                                logger.info(" Found Procedure Code dropdown by parent text")
                                break
                        except:
                            continue
                
                if procedure_code_element:
                    logger.info(" Found Procedure Code dropdown")
                    
                    # Click the dropdown to open it
                    safe_click(driver, procedure_code_element, "Procedure Code dropdown")
                    logger.info(" Clicked Procedure Code dropdown")
                    time.sleep(1)
                    take_screenshot(driver, "after_procedure_code_dropdown_click")
                    
                    # Look for the search input
                    try:
                        search_input = WebDriverWait(driver, 5).until(
                            EC.visibility_of_element_located((By.CSS_SELECTOR, "input.select2-input"))
                        )
                        
                        # Type the procedure code
                        search_input.clear()
                        for char in PROCEDURE_CODE:
                            search_input.send_keys(char)
                            time.sleep(0.1)
                        
                        time.sleep(1)  # Wait for search results
                        take_screenshot(driver, "after_typing_procedure_code")
                        
                        # Press Enter to select
                        search_input.send_keys(Keys.ENTER)
                        logger.info(f" Selected Procedure Code: {PROCEDURE_CODE}")
                        time.sleep(1)
                        take_screenshot(driver, "after_procedure_code_selection")
                    except Exception as e:
                        logger.error(f" Error selecting Procedure Code: {str(e)}")
                        take_screenshot(driver, "procedure_code_selection_error")
                else:
                    logger.error(" Could not find Procedure Code dropdown")
                    # Continue anyway as this field might be on a different page
            except Exception as e:
                logger.error(f" Error with Procedure Code: {str(e)}")
                take_screenshot(driver, "procedure_code_error")
                # Continue anyway as this field might be on a different page
            
            # ===== REQUESTING PROVIDER NPI FIELD =====
            try:
                logger.info(" Looking for Requesting Provider NPI field...")
                
                # Try to find the Requesting Provider NPI input field
                provider_npi_field = None
                
                # Try different approaches to find the Provider NPI field
                try:
                    provider_npi_field = driver.find_element(By.XPATH, "//input[contains(@id, 'npi')]")
                    logger.info(" Found Provider NPI field by ID")
                except:
                    logger.info(" Could not find Provider NPI field by ID, trying other methods")
                
                # If still not found, use JavaScript to find by nearby text
                if not provider_npi_field:
                    logger.info(" Using JavaScript to find Provider NPI field")
                    provider_npi_field = driver.execute_script("""
                        // Find all input fields
                        var inputs = document.querySelectorAll('input[type="text"]');
                        
                        // Look for the input field that's near a label with "Provider NPI"
                        for (let input of inputs) {
                            // Check if this input is near a label with "Provider NPI"
                            let nearbyText = input.parentElement.textContent || '';
                            if (nearbyText.includes('Provider NPI') || nearbyText.includes('Requesting Provider NPI')) {
                                return input;
                            }
                            
                            // Check attributes
                            if (input.id.includes('npi') || 
                                input.name.includes('npi')) {
                                return input;
                            }
                        }
                        
                        return null;
                    """)
                
                if provider_npi_field:
                    logger.info(" Found Provider NPI field")
                    
                    # Highlight the field to confirm in screenshots
                    driver.execute_script("arguments[0].style.border='5px solid green'", provider_npi_field)
                    time.sleep(1)
                    
                    # Clear field first
                    provider_npi_field.clear()
                    time.sleep(0.5)
                    
                    # Click to focus
                    ActionChains(driver).move_to_element(provider_npi_field).click().perform()
                    time.sleep(0.5)
                    
                    # Send keys with delay
                    for char in PROVIDER_NPI:
                        provider_npi_field.send_keys(char)
                        time.sleep(0.1)
                    
                    # Press Tab to trigger any validation
                    provider_npi_field.send_keys(Keys.TAB)
                    
                    logger.info(f" Filled Provider NPI: {PROVIDER_NPI}")
                    take_screenshot(driver, "provider_npi_filled")
                else:
                    logger.error(" Could not find Provider NPI field")
                    # Continue anyway as this field might be on a different page
            except Exception as e:
                logger.error(f" Error filling Provider NPI: {str(e)}")
                take_screenshot(driver, "provider_npi_error")
                # Continue anyway as this field might be on a different page
            
            # ===== CLICK NEXT BUTTON =====
            try:
                logger.info(" Looking for Next button...")
                
                # Try to find the Next button by ID first
                next_button = None
                try:
                    next_button = WebDriverWait(driver, TIMEOUT).until(
                        EC.element_to_be_clickable((By.ID, "authWizardNextButton"))
                    )
                    logger.info(" Found Next button by ID: authWizardNextButton")
                except:
                    logger.info(" Could not find Next button by ID, trying other methods")
                    
                    # Try to find by class and text
                    try:
                        next_button = WebDriverWait(driver, TIMEOUT).until(
                            EC.element_to_be_clickable((By.XPATH, "//button[contains(@class, 'btn') and contains(text(), 'Next')]"))
                        )
                        logger.info(" Found Next button by class and text")
                    except:
                        logger.info(" Could not find Next button by class and text, trying more generic selector")
                        
                        # Try more generic selector
                        next_button = WebDriverWait(driver, TIMEOUT).until(
                            EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Next')]"))
                        )
                        logger.info(" Found Next button by text")
                
                # Highlight the Next button in screenshots
                driver.execute_script("arguments[0].style.border='5px solid blue'", next_button)
                time.sleep(1)
                take_screenshot(driver, "next_button_highlighted")
                
                # Click the Next button
                safe_click(driver, next_button, "Next button")
                logger.info(" Clicked Next button")
                
                # Wait for the next page to load
                wait_for_page_load(driver)
                take_screenshot(driver, "after_next_button_click")
                
                logger.info(" ✓ Successfully completed patient information form and proceeded to next step")
            except Exception as e:
                logger.error(f" Failed to click Next button: {str(e)}")
                take_screenshot(driver, "next_button_failed")
                
                # Try with JavaScript as a fallback
                try:
                    logger.info(" Trying JavaScript to click Next button...")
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
                    logger.info(" Clicked Next button using JavaScript")
                    time.sleep(3)
                    take_screenshot(driver, "after_js_next_button_click")
                except Exception as e:
                    logger.error(f" All attempts to click Next button failed: {str(e)}")
                    return False
            
            # Switch back to default content
            driver.switch_to.default_content()
            logger.info(" Switched back to default content after filling form")
            
            logger.info(" Successfully filled Patient Information form")
            return True
            
        except Exception as e:
            logger.error(f" Error in iframe 2: {str(e)}")
            driver.switch_to.default_content()
    else:
        logger.error(f" Not enough iframes found. Found only {len(frames)} iframes.")
    
    return False

def click_continue_with_submission(driver):
    """Click the 'Continue with Submission' button after the first page"""
    logger.info("\n Starting to click Continue with Submission button...")
    take_screenshot(driver, "before_continue_with_submission")

    # Make sure we're in the default content first
    try:
        driver.switch_to.default_content()
        logger.info(" Switched to default content")
    except Exception as e:
        logger.warning(f" Error switching to default content: {str(e)}")

    # Wait for the form to be fully loaded
    time.sleep(3)
    
    # Switch to iframe 2 as per previous pattern
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    logger.info(f" Found {len(frames)} iframes on the page")
    
    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])  # Switch to iframe 2 (index 1)
            logger.info(" Switched to iframe 2")
            take_screenshot(driver, "iframe_2_content_continue_with_submission")
            
            # Try to find the Continue with Submission button
            try:
                continue_button = WebDriverWait(driver, TIMEOUT).until(
                    EC.element_to_be_clickable(LOCATORS["continue_with_submission_button"])
                )
                logger.info(" Found Continue with Submission button")
                
                # Highlight the button in screenshots
                driver.execute_script("arguments[0].style.border='5px solid blue'", continue_button)
                time.sleep(1)
                take_screenshot(driver, "continue_with_submission_button_highlighted")
                
                # Click the button
                safe_click(driver, continue_button, "Continue with Submission button")
                logger.info(" Clicked Continue with Submission button")
                
                # Wait for the next page to load
                wait_for_page_load(driver)
                take_screenshot(driver, "after_continue_with_submission_click")
                
                logger.info(" ✓ Successfully clicked Continue with Submission button")
                
                # Switch back to default content
                driver.switch_to.default_content()
                return True
            except Exception as e:
                logger.error(f" Error finding or clicking Continue with Submission button: {str(e)}")
                
                # Try with JavaScript as a fallback
                try:
                    logger.info(" Trying JavaScript to find and click Continue with Submission button...")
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
                    logger.info(" Clicked Continue with Submission button using JavaScript")
                    time.sleep(3)
                    take_screenshot(driver, "after_js_continue_with_submission_click")
                    
                    # Switch back to default content
                    driver.switch_to.default_content()
                    return True
                except Exception as e:
                    logger.error(f" All attempts to click Continue with Submission button failed: {str(e)}")
                    
                    # Switch back to default content before returning
                    driver.switch_to.default_content()
                    return False
        except Exception as e:
            logger.error(f" Error in iframe 2 while looking for Continue with Submission button: {str(e)}")
            
            # Switch back to default content before returning
            try:
                driver.switch_to.default_content()
            except:
                pass
            
            return False
    else:
        logger.error(f" Not enough iframes found. Found only {len(frames)} iframes.")
        return False

def fill_provider_details(driver):
    """Fill out the provider details page with provider information"""
    logger.info("\n Starting to fill provider details...")
    take_screenshot(driver, "before_provider_details")

    # Make sure we're in the default content first
    try:
        driver.switch_to.default_content()
        logger.info(" Switched to default content")
    except Exception as e:
        logger.warning(f" Error switching to default content: {str(e)}")

    # Wait for the form to be fully loaded
    time.sleep(3)
    
    # Switch to iframe 2 as per previous pattern
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    logger.info(f" Found {len(frames)} iframes on the page")
    
    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])  # Switch to iframe 2 (index 1)
            logger.info(" Switched to iframe 2")
            take_screenshot(driver, "iframe_2_content_provider_details")
            
            # ===== PROVIDER SELECTION =====
            try:
                logger.info(" Looking for Provider dropdown...")
                
                # Try to find the Provider dropdown
                provider_dropdown_elements = driver.find_elements(By.CSS_SELECTOR, "span.select2-chosen")
                logger.info(f" Found {len(provider_dropdown_elements)} select2-chosen elements")
                
                # Find the Provider dropdown - it should be the one with "Select Provider" text
                provider_dropdown = None
                for i, element in enumerate(provider_dropdown_elements):
                    try:
                        text = element.text
                        logger.info(f" Element {i} text: {text}")
                        if "Select Provider" in text or "Provider" in text:
                            provider_dropdown = element
                            logger.info(f" Found Provider dropdown with text: {text}")
                            break
                    except:
                        logger.info(f" Couldn't get text for element {i}")
                
                # If we couldn't find it by text, try using JavaScript
                if not provider_dropdown:
                    logger.info(" Trying JavaScript to find Provider dropdown")
                    provider_dropdown = driver.execute_script("""
                        // Find all span elements with select2-chosen class
                        var spans = document.querySelectorAll('span.select2-chosen');
                        
                        // Look for the span that's near a label with "Provider"
                        for (let span of spans) {
                            let nearbyText = span.parentElement.parentElement.textContent || '';
                            if (nearbyText.includes('Provider')) {
                                return span;
                            }
                        }
                        
                        return null;
                    """)
                
                if provider_dropdown:
                    logger.info(" Found Provider dropdown")
                    
                    # Click the Provider dropdown to open it
                    safe_click(driver, provider_dropdown, "Provider dropdown")
                    logger.info(" Clicked Provider dropdown")
                    time.sleep(2)  # Wait longer for dropdown to fully open
                    take_screenshot(driver, "after_provider_dropdown_click")
                    
                    # Instead of typing, directly select one of the available options (KOLLIPARA or MOMOH)
                    try:
                        # First try to find KOLLIPARA option
                        logger.info(" Looking for KOLLIPARA provider option")
                        kollipara_option = None
                        
                        # Try different methods to find the KOLLIPARA option
                        try:
                            kollipara_option = WebDriverWait(driver, 5).until(
                                EC.element_to_be_clickable((By.XPATH, "//div[contains(text(), 'KOLLIPARA')]"))
                            )
                            logger.info(" Found KOLLIPARA option by text")
                        except:
                            logger.info(" Could not find KOLLIPARA option by text, trying other methods")
                        
                        # If not found, try using JavaScript to find the option
                        if not kollipara_option:
                            logger.info(" Using JavaScript to find KOLLIPARA option")
                            kollipara_option = driver.execute_script("""
                                // Find all dropdown options
                                var options = document.querySelectorAll('.select2-results div');
                                
                                // Look for the option containing KOLLIPARA
                                for (let option of options) {
                                    if (option.textContent.includes('KOLLIPARA')) {
                                        return option;
                                    }
                                }
                                
                                return null;
                            """)
                        
                        # If KOLLIPARA option is found, click it
                        if kollipara_option:
                            logger.info(" Found KOLLIPARA option, clicking it")
                            safe_click(driver, kollipara_option, "KOLLIPARA option")
                            logger.info(" Selected KOLLIPARA provider")
                            time.sleep(2)  # Wait for selection to register
                            take_screenshot(driver, "after_provider_selection")
                        else:
                            # If KOLLIPARA not found, try to find MOMOH option
                            logger.info(" KOLLIPARA option not found, looking for MOMOH option")
                            momoh_option = None
                            
                            try:
                                momoh_option = WebDriverWait(driver, 5).until(
                                    EC.element_to_be_clickable((By.XPATH, "//div[contains(text(), 'MOMOH')]"))
                                )
                                logger.info(" Found MOMOH option by text")
                            except:
                                logger.info(" Could not find MOMOH option by text, trying other methods")
                            
                            # If not found, try using JavaScript to find the option
                            if not momoh_option:
                                logger.info(" Using JavaScript to find MOMOH option")
                                momoh_option = driver.execute_script("""
                                    // Find all dropdown options
                                    var options = document.querySelectorAll('.select2-results div');
                                    
                                    // Look for the option containing MOMOH
                                    for (let option of options) {
                                        if (option.textContent.includes('MOMOH')) {
                                            return option;
                                        }
                                    }
                                    
                                    return null;
                                """)
                            
                            # If MOMOH option is found, click it
                            if momoh_option:
                                logger.info(" Found MOMOH option, clicking it")
                                safe_click(driver, momoh_option, "MOMOH option")
                                logger.info(" Selected MOMOH provider")
                                time.sleep(2)  # Wait for selection to register
                                take_screenshot(driver, "after_provider_selection")
                            else:
                                # If neither option is found, try selecting the first option in the dropdown
                                logger.info(" Neither KOLLIPARA nor MOMOH found, trying to select first available option")
                                first_option = driver.execute_script("""
                                    // Find all dropdown options
                                    var options = document.querySelectorAll('.select2-results div');
                                    
                                    // Return the first option if available
                                    return options.length > 0 ? options[0] : null;
                                """)
                                
                                if first_option:
                                    logger.info(" Found first available option, clicking it")
                                    safe_click(driver, first_option, "First available option")
                                    logger.info(" Selected first available provider")
                                    time.sleep(2)  # Wait for selection to register
                                    take_screenshot(driver, "after_provider_selection")
                                else:
                                    # Last resort: try using keyboard navigation
                                    logger.info(" No options found, trying keyboard navigation")
                                    ActionChains(driver).send_keys(Keys.ARROW_DOWN).perform()
                                    time.sleep(1)
                                    ActionChains(driver).send_keys(Keys.ENTER).perform()
                                    time.sleep(2)
                                    logger.info(" Used keyboard navigation to select provider")
                                    take_screenshot(driver, "after_provider_selection_keyboard")
                    except Exception as e:
                        logger.error(f" Error selecting provider option: {str(e)}")
                        take_screenshot(driver, "provider_option_selection_error")
                        return False
                else:
                    logger.error(" Could not find Provider dropdown")
                    return False
            except Exception as e:
                logger.error(f" Error with provider dropdown: {str(e)}")
                take_screenshot(driver, "provider_dropdown_error")
                return False
            
            # ===== FIRST NAME FIELD =====
            try:
                logger.info(" Looking for First Name field...")
                
                # Try to find the First Name input field
                first_name_field = None
                
                # Try different approaches to find the field
                try:
                    first_name_field = driver.find_element(By.XPATH, "//input[contains(@id, 'firstName')]")
                    logger.info(" Found First Name field by ID")
                except:
                    logger.info(" Could not find First Name field by ID, trying other methods")
                
                # If still not found, use JavaScript to find by nearby text
                if not first_name_field:
                    logger.info(" Using JavaScript to find First Name field")
                    first_name_field = driver.execute_script("""
                        // Find all input fields
                        var inputs = document.querySelectorAll('input[type="text"]');
                        
                        // Look for the input field that's near a label with "First Name"
                        for (let input of inputs) {
                            let nearbyText = input.parentElement.textContent || '';
                            if (nearbyText.includes('First Name')) {
                                return input;
                            }
                            
                            // Check attributes
                            if (input.id.includes('firstName') || 
                                input.name.includes('firstName')) {
                                return input;
                            }
                        }
                        
                        return null;
                    """)
                
                if first_name_field:
                    logger.info(" Found First Name field")
                    
                    # Highlight the field to confirm in screenshots
                    driver.execute_script("arguments[0].style.border='5px solid green'", first_name_field)
                    time.sleep(1)
                    
                    # Clear field first
                    first_name_field.clear()
                    time.sleep(0.5)
                    
                    # Click to focus
                    ActionChains(driver).move_to_element(first_name_field).click().perform()
                    time.sleep(0.5)
                    
                    # Send keys with delay
                    for char in "ANURADHA":
                        first_name_field.send_keys(char)
                        time.sleep(0.1)
                    
                    # Press Tab to trigger any validation
                    first_name_field.send_keys(Keys.TAB)
                    
                    logger.info(" Filled First Name: ANURADHA")
                    take_screenshot(driver, "first_name_filled")
                else:
                    logger.error(" Could not find First Name field")
            except Exception as e:
                logger.error(f" Error filling First Name: {str(e)}")
                take_screenshot(driver, "first_name_error")
            
            # ===== LAST NAME FIELD =====
            try:
                logger.info(" Looking for Last Name field...")
                
                # Try to find the Last Name input field
                last_name_field = None
                
                # Try different approaches to find the field
                try:
                    last_name_field = driver.find_element(By.XPATH, "//input[contains(@id, 'lastName')]")
                    logger.info(" Found Last Name field by ID")
                except:
                    logger.info(" Could not find Last Name field by ID, trying other methods")
                
                # If still not found, use JavaScript to find by nearby text
                if not last_name_field:
                    logger.info(" Using JavaScript to find Last Name field")
                    last_name_field = driver.execute_script("""
                        // Find all input fields
                        var inputs = document.querySelectorAll('input[type="text"]');
                        
                        // Look for the input field that's near a label with "Last Name"
                        for (let input of inputs) {
                            let nearbyText = input.parentElement.textContent || '';
                            if (nearbyText.includes('Last Name')) {
                                return input;
                            }
                            
                            // Check attributes
                            if (input.id.includes('lastName') || 
                                input.name.includes('lastName')) {
                                return input;
                            }
                        }
                        
                        return null;
                    """)
                
                if last_name_field:
                    logger.info(" Found Last Name field")
                    
                    # Highlight the field to confirm in screenshots
                    driver.execute_script("arguments[0].style.border='5px solid green'", last_name_field)
                    time.sleep(1)
                    
                    # Clear field first
                    last_name_field.clear()
                    time.sleep(0.5)
                    
                    # Click to focus
                    ActionChains(driver).move_to_element(last_name_field).click().perform()
                    time.sleep(0.5)
                    
                    # Send keys with delay
                    for char in "KOLLIPARA":
                        last_name_field.send_keys(char)
                        time.sleep(0.1)
                    
                    # Press Tab to trigger any validation
                    last_name_field.send_keys(Keys.TAB)
                    
                    logger.info(" Filled Last Name: KOLLIPARA")
                    take_screenshot(driver, "last_name_filled")
                else:
                    logger.error(" Could not find Last Name field")
            except Exception as e:
                logger.error(f" Error filling Last Name: {str(e)}")
                take_screenshot(driver, "last_name_error")
            
            # ===== NPI FIELD =====
            try:
                logger.info(" Looking for NPI field...")
                
                # Try to find the NPI input field
                npi_field = None
                
                # Try different approaches to find the field
                try:
                    npi_field = driver.find_element(By.XPATH, "//input[contains(@id, 'npi')]")
                    logger.info(" Found NPI field by ID")
                except:
                    logger.info(" Could not find NPI field by ID, trying other methods")
                
                # If still not found, use JavaScript to find by nearby text
                if not npi_field:
                    logger.info(" Using JavaScript to find NPI field")
                    npi_field = driver.execute_script("""
                        // Find all input fields
                        var inputs = document.querySelectorAll('input[type="text"]');
                        
                        // Look for the input field that's near a label with "NPI"
                        for (let input of inputs) {
                            let nearbyText = input.parentElement.textContent || '';
                            if (nearbyText.includes('NPI')) {
                                return input;
                            }
                            
                            // Check attributes
                            if (input.id.includes('npi') || 
                                input.name.includes('npi')) {
                                return input;
                            }
                        }
                        
                        return null;
                    """)
                
                if npi_field:
                    logger.info(" Found NPI field")
                    
                    # Highlight the field to confirm in screenshots
                    driver.execute_script("arguments[0].style.border='5px solid green'", npi_field)
                    time.sleep(1)
                    
                    # Clear field first
                    npi_field.clear()
                    time.sleep(0.5)
                    
                    # Click to focus
                    ActionChains(driver).move_to_element(npi_field).click().perform()
                    time.sleep(0.5)
                    
                    # Send keys with delay
                    for char in PROVIDER_NPI:
                        npi_field.send_keys(char)
                        time.sleep(0.1)
                    
                    # Press Tab to trigger any validation
                    npi_field.send_keys(Keys.TAB)
                    
                    logger.info(f" Filled NPI: {PROVIDER_NPI}")
                    take_screenshot(driver, "npi_filled")
                else:
                    logger.error(" Could not find NPI field")
            except Exception as e:
                logger.error(f" Error filling NPI: {str(e)}")
                take_screenshot(driver, "npi_error")
            
            # ===== TAX ID FIELD =====
            try:
                logger.info(" Looking for Tax ID field...")
                
                # Try to find the Tax ID input field
                tax_id_field = None
                
                # Try different approaches to find the field
                try:
                    tax_id_field = driver.find_element(By.XPATH, "//input[contains(@id, 'taxId')]")
                    logger.info(" Found Tax ID field by ID")
                except:
                    logger.info(" Could not find Tax ID field by ID, trying other methods")
                
                # If still not found, use JavaScript to find by nearby text
                if not tax_id_field:
                    logger.info(" Using JavaScript to find Tax ID field")
                    tax_id_field = driver.execute_script("""
                        // Find all input fields
                        var inputs = document.querySelectorAll('input[type="text"]');
                        
                        // Look for the input field that's near a label with "Tax ID"
                        for (let input of inputs) {
                            let nearbyText = input.parentElement.textContent || '';
                            if (nearbyText.includes('Tax ID')) {
                                return input;
                            }
                            
                            // Check attributes
                            if (input.id.includes('taxId') || 
                                input.name.includes('taxId')) {
                                return input;
                            }
                        }
                        
                        return null;
                    """)
                
                if tax_id_field:
                    logger.info(" Found Tax ID field")
                    
                    # Highlight the field to confirm in screenshots
                    driver.execute_script("arguments[0].style.border='5px solid green'", tax_id_field)
                    time.sleep(1)
                    
                    # Clear field first
                    tax_id_field.clear()
                    time.sleep(0.5)
                    
                    # Click to focus
                    ActionChains(driver).move_to_element(tax_id_field).click().perform()
                    time.sleep(0.5)
                    
                    # Send keys with delay
                    for char in PROVIDER_TAX_ID:
                        tax_id_field.send_keys(char)
                        time.sleep(0.1)
                    
                    # Press Tab to trigger any validation
                    tax_id_field.send_keys(Keys.TAB)
                    
                    logger.info(f" Filled Tax ID: {PROVIDER_TAX_ID}")
                    take_screenshot(driver, "tax_id_filled")
                else:
                    logger.error(" Could not find Tax ID field")
            except Exception as e:
                logger.error(f" Error filling Tax ID: {str(e)}")
                take_screenshot(driver, "tax_id_error")
            
            # ===== CONTACT NAME FIELD =====
            try:
                logger.info(" Looking for Contact Name field...")
                
                # Try to find the Contact Name input field
                contact_name_field = None
                
                # Try different approaches to find the field
                try:
                    contact_name_field = driver.find_element(By.XPATH, "//input[contains(@id, 'contactName')]")
                    logger.info(" Found Contact Name field by ID")
                except:
                    logger.info(" Could not find Contact Name field by ID, trying other methods")
                
                # If still not found, use JavaScript to find by nearby text
                if not contact_name_field:
                    logger.info(" Using JavaScript to find Contact Name field")
                    contact_name_field = driver.execute_script("""
                        // Find all input fields
                        var inputs = document.querySelectorAll('input[type="text"]');
                        
                        // Look for the input field that's near a label with "Contact Name"
                        for (let input of inputs) {
                            let nearbyText = input.parentElement.textContent || '';
                            if (nearbyText.includes('Contact Name')) {
                                return input;
                            }
                            
                            // Check attributes
                            if (input.id.includes('contactName') || 
                                input.name.includes('contactName')) {
                                return input;
                            }
                        }
                        
                        return null;
                    """)
                
                if contact_name_field:
                    logger.info(" Found Contact Name field")
                    
                    # Highlight the field to confirm in screenshots
                    driver.execute_script("arguments[0].style.border='5px solid green'", contact_name_field)
                    time.sleep(1)
                    
                    # Clear field first
                    contact_name_field.clear()
                    time.sleep(0.5)
                    
                    # Click to focus
                    ActionChains(driver).move_to_element(contact_name_field).click().perform()
                    time.sleep(0.5)
                    
                    # Send keys with delay
                    for char in CONTACT_NAME:
                        contact_name_field.send_keys(char)
                        time.sleep(0.1)
                    
                    # Press Tab to trigger any validation
                    contact_name_field.send_keys(Keys.TAB)
                    
                    logger.info(f" Filled Contact Name: {CONTACT_NAME}")
                    take_screenshot(driver, "contact_name_filled")
                else:
                    logger.error(" Could not find Contact Name field")
            except Exception as e:
                logger.error(f" Error filling Contact Name: {str(e)}")
                take_screenshot(driver, "contact_name_error")
            
            # ===== CONTACT PHONE FIELD =====
            try:
                logger.info(" Looking for Contact Phone field...")
                
                # Try to find the Contact Phone input field
                contact_phone_field = None
                
                # Try different approaches to find the field
                try:
                    contact_phone_field = driver.find_element(By.XPATH, "//input[contains(@id, 'contactPhone')]")
                    logger.info(" Found Contact Phone field by ID")
                except:
                    logger.info(" Could not find Contact Phone field by ID, trying other methods")
                
                # If still not found, use JavaScript to find by nearby text
                if not contact_phone_field:
                    logger.info(" Using JavaScript to find Contact Phone field")
                    contact_phone_field = driver.execute_script("""
                        // Find all input fields
                        var inputs = document.querySelectorAll('input[type="text"]');
                        
                        // Look for the input field that's near a label with "Contact Phone"
                        for (let input of inputs) {
                            let nearbyText = input.parentElement.textContent || '';
                            if (nearbyText.includes('Contact Phone')) {
                                return input;
                            }
                            
                            // Check attributes
                            if (input.id.includes('contactPhone') || 
                                input.name.includes('contactPhone')) {
                                return input;
                            }
                        }
                        
                        return null;
                    """)
                
                if contact_phone_field:
                    logger.info(" Found Contact Phone field")
                    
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
                    
                    logger.info(f" Filled Contact Phone: {CONTACT_PHONE}")
                    take_screenshot(driver, "contact_phone_filled")
                else:
                    logger.error(" Could not find Contact Phone field")
            except Exception as e:
                logger.error(f" Error filling Contact Phone: {str(e)}")
                take_screenshot(driver, "contact_phone_error")
            
            # ===== CONTACT SECURE FAX FIELD =====
            try:
                logger.info(" Looking for Contact Secure Fax field...")
                
                # Try to find the Contact Secure Fax input field
                contact_fax_field = None
                
                # Try different approaches to find the field
                try:
                    contact_fax_field = driver.find_element(By.XPATH, "//input[contains(@id, 'contactFax')]")
                    logger.info(" Found Contact Secure Fax field by ID")
                except:
                    logger.info(" Could not find Contact Secure Fax field by ID, trying other methods")
                
                # If still not found, use JavaScript to find by nearby text
                if not contact_fax_field:
                    logger.info(" Using JavaScript to find Contact Secure Fax field")
                    contact_fax_field = driver.execute_script("""
                        // Find all input fields
                        var inputs = document.querySelectorAll('input[type="text"]');
                        
                        // Look for the input field that's near a label with "Contact Secure Fax"
                        for (let input of inputs) {
                            let nearbyText = input.parentElement.textContent || '';
                            if (nearbyText.includes('Contact Secure Fax') || nearbyText.includes('Secure Fax')) {
                                return input;
                            }
                            
                            // Check attributes
                            if (input.id.includes('contactFax') || 
                                input.name.includes('contactFax')) {
                                return input;
                            }
                        }
                        
                        return null;
                    """)
                
                if contact_fax_field:
                    logger.info(" Found Contact Secure Fax field")
                    
                    # Highlight the field to confirm in screenshots
                    driver.execute_script("arguments[0].style.border='5px solid green'", contact_fax_field)
                    time.sleep(1)
                    
                    # Clear field first
                    contact_fax_field.clear()
                    time.sleep(0.5)
                    
                    # Click to focus
                    ActionChains(driver).move_to_element(contact_fax_field).click().perform()
                    time.sleep(0.5)
                    
                    # Send keys with delay
                    for char in CONTACT_FAX:
                        contact_fax_field.send_keys(char)
                        time.sleep(0.1)
                    
                    # Press Tab to trigger any validation
                    contact_fax_field.send_keys(Keys.TAB)
                    
                    logger.info(f" Filled Contact Secure Fax: {CONTACT_FAX}")
                    take_screenshot(driver, "contact_fax_filled")
                else:
                    logger.error(" Could not find Contact Secure Fax field")
            except Exception as e:
                logger.error(f" Error filling Contact Secure Fax: {str(e)}")
                take_screenshot(driver, "contact_fax_error")
            
            # Take a final screenshot after filling all fields
            take_screenshot(driver, "after_filling_all_provider_details")
            
            # ===== CLICK NEXT BUTTON =====
            try:
                logger.info(" Looking for Next button after filling provider details...")
                
                # Try to find the Next button
                next_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Next')]"))
                )
                logger.info(" Found Next button after provider details")
                
                # Highlight the button in screenshots
                driver.execute_script("arguments[0].style.border='5px solid blue'", next_button)
                time.sleep(1)
                take_screenshot(driver, "next_button_after_provider_details_highlighted")
                
                # Click the button
                safe_click(driver, next_button, "Next button after provider details")
                logger.info(" Clicked Next button after provider details")
                
                # Wait for the next page to load
                wait_for_page_load(driver)
                take_screenshot(driver, "after_next_button_after_provider_details_click")
                
                logger.info(" ✓ Successfully filled provider details and proceeded to next page")
                
                # Switch back to default content
                driver.switch_to.default_content()
                return True
            except Exception as e:
                logger.error(f" Error finding or clicking Next button after provider details: {str(e)}")
                
                # Try with JavaScript as a fallback
                try:
                    logger.info(" Trying JavaScript to find and click Next button...")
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
                    logger.info(" Clicked Next button using JavaScript")
                    time.sleep(3)
                    take_screenshot(driver, "after_js_next_button_click")
                    
                    # Switch back to default content
                    driver.switch_to.default_content()
                    return True
                except Exception as e:
                    logger.error(f" All attempts to click Next button failed: {str(e)}")
                    
                    # Switch back to default content before returning
                    driver.switch_to.default_content()
                    return False
        except Exception as e:
            logger.error(f" Error in iframe 2 while filling provider details: {str(e)}")
            
            # Switch back to default content before returning
            try:
                driver.switch_to.default_content()
            except:
                pass
            
            return False
    else:
        logger.error(f" Not enough iframes found. Found only {len(frames)} iframes.")
        return False

def fill_service_details(driver):
    """Fill out the service details page with Service Type, Place of Service, dates, etc."""
    logger.info("\n🔄 Starting to fill service details...")
    take_screenshot(driver, "before_service_details")

    # Make sure we're in the default content first
    try:
        driver.switch_to.default_content()
        logger.info("✓ Switched to default content")
    except Exception as e:
        logger.warning(f"⚠️ Error switching to default content: {str(e)}")

    # Wait for the form to be fully loaded
    time.sleep(3)

    # Switch to iframe 2 as per previous pattern
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    logger.info(f"📋 Found {len(frames)} iframes on the page")

    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])  # Switch to iframe 2 (index 1)
            logger.info("✓ Switched to iframe 2")
            take_screenshot(driver, "iframe_2_content_service_details")
            
            # ===== SERVICE TYPE FIELD =====
            try:
                logger.info("🔄 Handling Service Type field...")
                if handle_select2_dropdown(driver, "Service Type", SERVICE_TYPE):
                    logger.info("✓ Successfully filled Service Type")
                else:
                    logger.error("❌ Failed to fill Service Type")
            except Exception as e:
                logger.error(f"❌ Error with Service Type field: {str(e)}")
                take_screenshot(driver, "service_type_error")
            
            # ===== PLACE OF SERVICE FIELD =====
            try:
                logger.info("🔄 Handling Place of Service field...")
                if handle_select2_dropdown(driver, "Place of Service", PLACE_OF_SERVICE):
                    logger.info("✓ Successfully filled Place of Service")
                else:
                    logger.error("❌ Failed to fill Place of Service")
            except Exception as e:
                logger.error(f"❌ Error with Place of Service field: {str(e)}")
                take_screenshot(driver, "place_of_service_error")
            
            # ===== FROM DATE FIELD =====
            try:
                logger.info("🔄 Looking for From Date field...")
                
                # Try to find the From Date input field
                from_date_field = None
                
                # Try different approaches to find the field
                try:
                    from_date_field = driver.find_element(By.XPATH, "//input[contains(@id, 'fromDate')]")
                    logger.info("✓ Found From Date field by ID")
                except:
                    logger.info("⚠️ Could not find From Date field by ID, trying other methods")
                
                # If still not found, use JavaScript to find by nearby text
                if not from_date_field:
                    logger.info("🔄 Using JavaScript to find From Date field")
                    from_date_field = driver.execute_script("""
                        // Find all input fields
                        var inputs = document.querySelectorAll('input[type="text"]');
                        
                        // Look for the input field that's near "From Date"
                        for (let input of inputs) {
                            let nearbyText = input.parentElement.textContent || '';
                            if (nearbyText.includes('From Date')) {
                                return input;
                            }
                            
                            // Check attributes
                            if (input.id && input.id.includes('fromDate')) {
                                return input;
                            }
                        }
                        
                        return null;
                    """)
                
                if from_date_field:
                    logger.info("✓ Found From Date field")
                    
                    # Highlight the field to confirm in screenshots
                    driver.execute_script("arguments[0].style.border='5px solid green'", from_date_field)
                    time.sleep(1)
                    
                    # Clear field first
                    from_date_field.clear()
                    time.sleep(0.5)
                    
                    # Click to focus
                    ActionChains(driver).move_to_element(from_date_field).click().perform()
                    time.sleep(0.5)
                    
                    # Send keys with delay
                    for char in SERVICE_FROM_DATE:
                        from_date_field.send_keys(char)
                        time.sleep(0.1)
                    
                    # Press Tab to trigger any validation
                    from_date_field.send_keys(Keys.TAB)
                    
                    logger.info(f"✓ Filled From Date: {SERVICE_FROM_DATE}")
                    take_screenshot(driver, "from_date_filled")
                else:
                    logger.error("❌ Could not find From Date field")
            except Exception as e:
                logger.error(f"❌ Error with From Date field: {str(e)}")
                take_screenshot(driver, "from_date_error")
            
            # ===== TO DATE FIELD =====
            try:
                logger.info("🔄 Looking for To Date field...")
                
                # Try to find the To Date input field
                to_date_field = None
                
                # Try different approaches to find the field
                try:
                    to_date_field = driver.find_element(By.XPATH, "//input[contains(@id, 'toDate')]")
                    logger.info("✓ Found To Date field by ID")
                except:
                    logger.info("⚠️ Could not find To Date field by ID, trying other methods")
                
                # If still not found, use JavaScript to find by nearby text
                if not to_date_field:
                    logger.info("🔄 Using JavaScript to find To Date field")
                    to_date_field = driver.execute_script("""
                        // Find all input fields
                        var inputs = document.querySelectorAll('input[type="text"]');
                        
                        // Look for the input field that's near "To Date"
                        for (let input of inputs) {
                            let nearbyText = input.parentElement.textContent || '';
                            if (nearbyText.includes('To Date')) {
                                return input;
                            }
                            
                            // Check attributes
                            if (input.id && input.id.includes('toDate')) {
                                return input;
                            }
                        }
                        
                        return null;
                    """)
                
                if to_date_field:
                    logger.info("✓ Found To Date field")
                    
                    # Highlight the field to confirm in screenshots
                    driver.execute_script("arguments[0].style.border='5px solid green'", to_date_field)
                    time.sleep(1)
                    
                    # Clear field first
                    to_date_field.clear()
                    time.sleep(0.5)
                    
                    # Click to focus
                    ActionChains(driver).move_to_element(to_date_field).click().perform()
                    time.sleep(0.5)
                    
                    # Send keys with delay
                    for char in SERVICE_TO_DATE:
                        to_date_field.send_keys(char)
                        time.sleep(0.1)
                    
                    # Press Tab to trigger any validation
                    to_date_field.send_keys(Keys.TAB)
                    
                    logger.info(f"✓ Filled To Date: {SERVICE_TO_DATE}")
                    take_screenshot(driver, "to_date_filled")
                else:
                    logger.error("❌ Could not find To Date field")
            except Exception as e:
                logger.error(f"❌ Error with To Date field: {str(e)}")
                take_screenshot(driver, "to_date_error")
            
            # ===== QUANTITY FIELD (ID: "quantity") =====
            try:
                logger.info("🔄 Looking for Quantity field (ID: quantity)...")
                
                # Wait until the quantity field is ready
                quantity_input = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.ID, "quantity"))
                )
                logger.info("✓ Found Quantity field by ID")
                
                # Highlight the field to confirm in screenshots
                driver.execute_script("arguments[0].style.border='5px solid green'", quantity_input)
                time.sleep(1)
                take_screenshot(driver, "quantity_field_found")
                
                # Clear any existing value
                quantity_input.clear()
                time.sleep(1)
                
                # Enter the quantity
                quantity_input.send_keys("1")
                logger.info("✓ Filled Quantity field: 1")
                
                # Press Tab to trigger validation
                quantity_input.send_keys(Keys.TAB)
                time.sleep(1)
                
                # Verify the value was set
                actual_value = quantity_input.get_attribute('value')
                logger.info(f"📊 Actual Quantity value after filling: '{actual_value}'")
                
                take_screenshot(driver, "quantity_filled")
            except Exception as e:
                logger.error(f"❌ Error with Quantity field: {str(e)}")
                take_screenshot(driver, "quantity_error")
            
            # ===== DIAGNOSIS CODE FIELD =====
            try:
                logger.info("🔄 Handling Diagnosis Code field...")
                if handle_select2_dropdown(driver, "Diagnosis Code", DIAGNOSIS_CODE):
                    logger.info("✓ Successfully filled Diagnosis Code")
                else:
                    logger.error("❌ Failed to fill Diagnosis Code")
            except Exception as e:
                logger.error(f"❌ Error with Diagnosis Code field: {str(e)}")
                take_screenshot(driver, "diagnosis_code_error")
            
            # ===== PROCEDURE CODE FIELD =====
            try:
                logger.info("🔄 Handling Procedure Code field...")
                if handle_select2_dropdown(driver, "Procedure Code", PROCEDURE_CODE):
                    logger.info("✓ Successfully filled Procedure Code")
                else:
                    logger.error("❌ Failed to fill Procedure Code")
            except Exception as e:
                logger.error(f"❌ Error with Procedure Code field: {str(e)}")
                take_screenshot(driver, "procedure_code_error")
            
            # ===== PROCEDURE QUANTITY FIELD (ID: "procedures.0.quantity") =====
            try:
                logger.info("🔄 Looking for Procedure Quantity field (ID: procedures.0.quantity)...")
                
                # Wait until the procedure quantity field is ready
                try:
                    procedure_quantity_input = WebDriverWait(driver, 10).until(
                        EC.element_to_be_clickable((By.ID, "procedures.0.quantity"))
                    )
                    logger.info("✓ Found Procedure Quantity field by exact ID")
                    
                    # Highlight the field to confirm in screenshots
                    driver.execute_script("arguments[0].style.border='5px solid green'", procedure_quantity_input)
                    time.sleep(1)
                    take_screenshot(driver, "procedure_quantity_field_found")
                    
                    # Clear any existing value
                    procedure_quantity_input.clear()
                    time.sleep(1)
                    
                    # Enter the quantity
                    procedure_quantity_input.send_keys("1")
                    logger.info("✓ Filled Procedure Quantity field: 1")
                    
                    # Press Tab to trigger validation
                    procedure_quantity_input.send_keys(Keys.TAB)
                    time.sleep(1)
                    
                    # Verify the value was set
                    actual_value = procedure_quantity_input.get_attribute('value')
                    logger.info(f"📊 Actual Procedure Quantity value after filling: '{actual_value}'")
                    
                    take_screenshot(driver, "procedure_quantity_filled")
                except Exception as e:
                    logger.error(f"❌ Error with direct ID approach: {str(e)}")
                    
                    # Fallback to CSS selector approach (from Aetna script)
                    try:
                        logger.info("🔄 Trying CSS selector approach from Aetna script")
                        procedure_quantity_input = WebDriverWait(driver, 10).until(
                            EC.element_to_be_clickable((By.CSS_SELECTOR, "input[name='procedures.0.quantity']"))
                        )
                        logger.info("✓ Found Procedure Quantity field by CSS selector")
                        
                        # Clear and enter the quantity
                        procedure_quantity_input.clear()
                        time.sleep(1)
                        procedure_quantity_input.send_keys("1")
                        logger.info("✓ Filled Procedure Quantity using CSS selector approach: 1")
                        
                        # Press Tab to trigger validation
                        procedure_quantity_input.send_keys(Keys.TAB)
                        time.sleep(1)
                        
                        take_screenshot(driver, "procedure_quantity_filled_css_selector")
                    except Exception as e:
                        logger.error(f"❌ CSS selector approach failed: {str(e)}")
                        
                        # Last resort: Try using JavaScript to find and fill the field
                        try:
                            logger.info("🔄 Using JavaScript to find and fill Procedure Quantity field")
                            success = driver.execute_script("""
                                // Try to find the field by ID
                                var quantityField = document.getElementById('procedures.0.quantity');
                                
                                // If not found by ID, try by name
                                if (!quantityField) {
                                    quantityField = document.querySelector('input[name="procedures.0.quantity"]');
                                }
                                
                                // If still not found, try by attribute pattern
                                if (!quantityField) {
                                    var inputs = document.querySelectorAll('input');
                                    for (var i = 0; i < inputs.length; i++) {
                                        if (inputs[i].id && inputs[i].id.includes('procedures') && 
                                            inputs[i].id.includes('quantity')) {
                                            quantityField = inputs[i];
                                            break;
                                        }
                                    }
                                }
                                
                                // If found, clear and set the value
                                if (quantityField) {
                                    quantityField.value = '';
                                    quantityField.value = '1';
                                    
                                    // Trigger events to ensure validation runs
                                    var event = new Event('input', { bubbles: true });
                                    quantityField.dispatchEvent(event);
                                    
                                    var changeEvent = new Event('change', { bubbles: true });
                                    quantityField.dispatchEvent(changeEvent);
                                    
                                    return true;
                                }
                                
                                return false;
                            """)
                            
                            if success:
                                logger.info("✓ Filled Procedure Quantity using JavaScript")
                            else:
                                logger.error("❌ JavaScript approach failed to find field")
                            
                            time.sleep(1)
                            take_screenshot(driver, "procedure_quantity_filled_javascript")
                        except Exception as e:
                            logger.error(f"❌ JavaScript approach failed: {str(e)}")
            except Exception as e:
                logger.error(f"❌ Error with Procedure Quantity field: {str(e)}")
                take_screenshot(driver, "procedure_quantity_error")
            
            # ===== PROCEDURE QUANTITY TYPE FIELD =====
            try:
                logger.info("🔄 Handling Procedure Quantity Type field...")
                if handle_select2_dropdown(driver, "Quantity Type", PROCEDURE_QUANTITY_TYPE):
                    logger.info("✓ Successfully filled Procedure Quantity Type")
                else:
                    logger.error("❌ Failed to fill Procedure Quantity Type")
            except Exception as e:
                logger.error(f"❌ Error with Procedure Quantity Type field: {str(e)}")
                take_screenshot(driver, "procedure_quantity_type_error")
            
            # Take a final screenshot after filling all fields
            take_screenshot(driver, "after_filling_all_service_details")
            
            # ===== CLICK NEXT BUTTON =====
            try:
                logger.info("🔄 Looking for Next button after filling service details...")
                
                # Try to find the Next button
                next_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Next')]"))
                )
                logger.info("✓ Found Next button after service details")
                
                # Highlight the button in screenshots
                driver.execute_script("arguments[0].style.border='5px solid blue'", next_button)
                time.sleep(1)
                take_screenshot(driver, "next_button_after_service_details_highlighted")
                
                # Click the button
                safe_click(driver, next_button, "Next button after service details")
                logger.info("✓ Clicked Next button after service details")
                
                # Wait for the next page to load
                wait_for_page_load(driver)
                take_screenshot(driver, "after_next_button_after_service_details_click")
                
                logger.info("✅ Successfully filled service details and proceeded to next page")
                
                # Switch back to default content
                driver.switch_to.default_content()
                return True
            except Exception as e:
                logger.error(f"❌ Error finding or clicking Next button after service details: {str(e)}")
                
                # Try with JavaScript as a fallback
                try:
                    logger.info("🔄 Trying JavaScript to find and click Next button...")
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
                    logger.info("✓ Clicked Next button using JavaScript")
                    time.sleep(3)
                    take_screenshot(driver, "after_js_next_button_click")
                    
                    # Switch back to default content
                    driver.switch_to.default_content()
                    return True
                except Exception as e:
                    logger.error(f"❌ All attempts to click Next button failed: {str(e)}")
                    
                    # Switch back to default content before returning
                    driver.switch_to.default_content()
                    return False
        except Exception as e:
            logger.error(f"❌ Error in iframe 2 while filling service details: {str(e)}")
            
            # Switch back to default content before returning
            try:
                driver.switch_to.default_content()
            except:
                pass
            
            return False
    else:
        logger.error(f"❌ Not enough iframes found. Found only {len(frames)} iframes.")
        return False

def fill_provider_info(driver):
    """
    Fill out the Provider Info form with NPI, Specialty, City, State, and ZIP Code
    Then click "Retrieve Provider Info" and select the provider
    """
    logger.info("\n Starting to fill Provider Info form...")
    take_screenshot(driver, "before_provider_info_form")
    
    # Make sure we're in the default content first
    try:
        driver.switch_to.default_content()
        logger.info(" Switched to default content")
    except Exception as e:
        logger.warning(f" Error switching to default content: {str(e)}")

    # Wait for the form to be fully loaded
    time.sleep(3)
    
    # Switch to iframe 2 as per previous pattern
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    logger.info(f" Found {len(frames)} iframes on the page")
    
    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])  # Switch to iframe 2 (index 1)
            logger.info(" Switched to iframe 2")
            take_screenshot(driver, "iframe_2_content_provider_info")
            
            # ===== NPI FIELD =====
            try:
                logger.info(" Looking for NPI field...")
                npi_field = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.XPATH, "//input[contains(@id, 'npi')]"))
                )
                
                # Clear and fill NPI field
                npi_field.clear()
                for char in PROVIDER_NPI:
                    npi_field.send_keys(char)
                    time.sleep(0.1)
                
                logger.info(f" Filled NPI: {PROVIDER_NPI}")
                take_screenshot(driver, "npi_filled")
            except Exception as e:
                logger.error(f" Error filling NPI: {str(e)}")
                take_screenshot(driver, "npi_error")
                return False
            
            # ===== SPECIALTY/TAXONOMY FIELD =====
            try:
                logger.info(" Handling Specialty/Taxonomy field...")
                if handle_select2_dropdown(driver, "Specialty / Taxonomy", PROVIDER_SPECIALTY):
                    logger.info(" Successfully filled Specialty/Taxonomy")
                else:
                    logger.error(" Failed to fill Specialty/Taxonomy")
                    return False
            except Exception as e:
                logger.error(f" Error with Specialty/Taxonomy field: {str(e)}")
                take_screenshot(driver, "specialty_error")
                return False
            
            # ===== CITY FIELD =====
            try:
                logger.info(" Looking for City field...")
                city_field = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.XPATH, "//input[contains(@id, 'city') or contains(@placeholder, 'City')]"))
                )
                
                # Clear and fill City field
                city_field.clear()
                for char in PROVIDER_CITY:
                    city_field.send_keys(char)
                    time.sleep(0.1)
                
                logger.info(f" Filled City: {PROVIDER_CITY}")
                take_screenshot(driver, "city_filled")
            except Exception as e:
                logger.error(f" Error filling City: {str(e)}")
                take_screenshot(driver, "city_error")
                return False
            
            # ===== STATE FIELD =====
            try:
                logger.info(" Handling State field...")
                if handle_select2_dropdown(driver, "State", PROVIDER_STATE):
                    logger.info(" Successfully filled State")
                else:
                    logger.error(" Failed to fill State")
                    return False
            except Exception as e:
                logger.error(f" Error with State field: {str(e)}")
                take_screenshot(driver, "state_error")
                return False
            
            # ===== ZIP CODE FIELD =====
            try:
                logger.info(" Looking for ZIP Code field...")
                zip_field = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.XPATH, "//input[contains(@id, 'zip') or contains(@placeholder, 'ZIP')]"))
                )
                
                # Clear and fill ZIP Code field
                zip_field.clear()
                for char in PROVIDER_ZIP:
                    zip_field.send_keys(char)
                    time.sleep(0.1)
                
                logger.info(f" Filled ZIP Code: {PROVIDER_ZIP}")
                take_screenshot(driver, "zip_filled")
            except Exception as e:
                logger.error(f" Error filling ZIP Code: {str(e)}")
                take_screenshot(driver, "zip_error")
                return False
            
            # ===== CLICK RETRIEVE PROVIDER INFO BUTTON - USING EXACT XPATH =====
            try:
                logger.info("Waiting for 'Retrieve Provider Info' button...")
                retrieve_button = WebDriverWait(driver, 15).until(
                    EC.element_to_be_clickable((By.XPATH, '/html/body/div[1]/app/main/div/div[2]/div[2]/div/div/form/div[3]/div/div/div/fieldset/div[2]/div[3]/div[1]/input'))
                )
                retrieve_button.click()
                logger.info("Clicked 'Retrieve Provider Info'")

                WebDriverWait(driver, 15).until(
                    EC.presence_of_element_located((By.XPATH, '/html/body/div[1]/app/main/div/div[2]/div[2]/div/div/form/div[3]/div/div/div/fieldset/div[2]/div[4]/div/div/fieldset/div/table'))
                )
                logger.info("Provider search results loaded")
                take_screenshot(driver, "provider_search_results")
            except Exception as e:
                logger.error(f"Error during 'Retrieve Provider Info': {e}")
                driver.save_screenshot("screenshots/retrieve_provider_error.png")
                return False
            
            # ===== CLICK SELECT BUTTON - USING EXACT XPATH =====
            try:
                logger.info("Waiting for first 'Select' button (Initial Provider)...")
                select_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, '/html/body/div[1]/app/main/div/div[2]/div[2]/div/div/form/div[3]/div/div/div/fieldset/div[2]/div[4]/div/div/fieldset/div/table/tbody/tr/td[4]/input'))
                )
                select_button.click()
                logger.info("Clicked first 'Select' button for initial provider")
                time.sleep(2)
                take_screenshot(driver, "after_first_provider_selected")
            except Exception as e:
                logger.error(f"Error clicking first Select button: {e}")
                driver.save_screenshot("screenshots/select_provider_error.png")
                return False 

            logger.info(" Successfully completed provider info section")
            
            # Switch back to default content
            driver.switch_to.default_content()
            return True
            
        except Exception as e:
            logger.error(f" Error in iframe 2 while filling provider info: {str(e)}")
            
            # Switch back to default content before returning
            try:
                driver.switch_to.default_content()
            except:
                pass
            
            return False
    else:
        logger.error(f" Not enough iframes found. Found only {len(frames)} iframes.")
        return False

def rendering_facility_info_precision_specialty(driver):
    """
    Precision targeting for specialty dropdown using EXACT user-provided elements
    Avoids targeting the wrong dropdown (NPI search dropdown)
    """
    logger.info("\n🎯 Starting Rendering Facility Info (PRECISION SPECIALTY TARGETING)...")
    take_screenshot(driver, "before_rendering_facility_precision_specialty")
    
    try:
        driver.switch_to.default_content()
        logger.info("✓ Switched to default content")
    except Exception as e:
        logger.warning(f"⚠️ Error switching to default content: {str(e)}")

    time.sleep(3)
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    logger.info(f"📋 Found {len(frames)} iframes on the page")
    
    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])
            logger.info("✓ Switched to iframe 2")
            take_screenshot(driver, "iframe_2_precision_specialty")
            
            # ===== STEP 1: TARGET RENDERING FACILITY SECTION (PROVEN TO WORK) =====
            logger.info("🎯 STEP 1: Targeting rendering facility section (PROVEN TO WORK)...")
            rendering_facility_section = None
            try:
                rendering_facility_section = driver.find_element(By.XPATH, "//fieldset[.//input[contains(@id, 'renderingProviders.facility')]]")
                logger.info("✅ Found rendering facility section by input IDs")
                driver.execute_script("arguments[0].style.border='5px solid red'", rendering_facility_section)
                take_screenshot(driver, "facility_section_targeted_precision_specialty")
            except:
                logger.error("❌ Could not find rendering facility section")
                return False
            
            # ===== STEP 2: NPI FIELD (PROVEN TO WORK) =====
            logger.info("🎯 STEP 2: Filling NPI field (PROVEN TO WORK)...")
            try:
                npi_field = driver.find_element(By.ID, "search.renderingProviders.facility.0.npi")
                logger.info("✅ Found NPI by exact ID")
                
                driver.execute_script("arguments[0].style.border='5px solid green'", npi_field)
                npi_field.clear()
                time.sleep(0.5)
                
                for char in PROVIDER_NPI1:
                    npi_field.send_keys(char)
                    time.sleep(0.1)
                
                logger.info(f"✅ Filled NPI: {PROVIDER_NPI1}")
                take_screenshot(driver, "npi_filled_precision_specialty")
            except Exception as e:
                logger.error(f"❌ Error filling NPI: {str(e)}")
                return False
            
            # ===== STEP 3: SPECIALTY DROPDOWN - EXACT USER ELEMENTS =====
            logger.info("🎯 STEP 3: Handling Specialty dropdown with EXACT USER ELEMENTS...")
            
            specialty_success = False
            
            # STRATEGY 3A: Use EXACT IDs provided by user
            try:
                logger.info("🔄 Strategy 3A: Using EXACT IDs from user (select2-chosen-462)...")
                
                # First, verify the element exists and is within the facility section
                specialty_dropdown = None
                
                try:
                    # Try the exact ID from user
                    specialty_dropdown = driver.find_element(By.ID, "select2-chosen-462")
                    
                    # Verify it's within the facility section to avoid wrong dropdown
                    try:
                        rendering_facility_section.find_element(By.XPATH, f".//*[@id='select2-chosen-462']")
                        logger.info("✅ Found specialty dropdown by exact ID AND verified it's in facility section")
                    except:
                        logger.warning("⚠️ Found select2-chosen-462 but it's NOT in facility section - looking for alternative")
                        specialty_dropdown = None
                        
                except:
                    logger.info("❌ Could not find select2-chosen-462")
                
                # If exact ID not found or not in facility section, find by pattern within facility section
                if not specialty_dropdown:
                    try:
                        # Look for specialty dropdown specifically within facility section
                        specialty_candidates = rendering_facility_section.find_elements(By.XPATH, ".//span[contains(@id, 'select2-chosen-') and contains(@class, 'select2-chosen')]")
                        
                        logger.info(f"Found {len(specialty_candidates)} select2-chosen elements in facility section")
                        
                        # Look for the one that's NOT the NPI search dropdown
                        for candidate in specialty_candidates:
                            candidate_id = candidate.get_attribute('id')
                            logger.info(f"Checking candidate: {candidate_id}")
                            
                            # Check if this is near the specialty label
                            try:
                                # Look for "Specialty" or "Taxonomy" text near this element
                                parent_div = candidate.find_element(By.XPATH, "./ancestor::div[contains(@class, 'form-group') or contains(@class, 'field')]")
                                parent_text = parent_div.text.lower()
                                
                                if 'specialty' in parent_text or 'taxonomy' in parent_text:
                                    specialty_dropdown = candidate
                                    logger.info(f"✅ Found specialty dropdown by context: {candidate_id}")
                                    break
                            except:
                                continue
                        
                        # If still not found, use the first one that's not obviously NPI-related
                        if not specialty_dropdown and specialty_candidates:
                            for candidate in specialty_candidates:
                                candidate_id = candidate.get_attribute('id')
                                # Skip if it seems to be NPI-related
                                if 'npi' not in candidate_id.lower():
                                    specialty_dropdown = candidate
                                    logger.info(f"✅ Found specialty dropdown by elimination: {candidate_id}")
                                    break
                                    
                    except Exception as e:
                        logger.info(f"Error finding specialty by pattern: {str(e)}")
                
                if specialty_dropdown:
                    specialty_id = specialty_dropdown.get_attribute('id')
                    logger.info(f"🎯 Targeting specialty dropdown: {specialty_id}")
                    
                    # Highlight and click
                    driver.execute_script("arguments[0].style.border='5px solid blue'", specialty_dropdown)
                    take_screenshot(driver, "specialty_dropdown_found_precision")
                    
                    # Click to open dropdown
                    safe_click(driver, specialty_dropdown, f"Specialty dropdown ({specialty_id})")
                    time.sleep(3)
                    take_screenshot(driver, "specialty_dropdown_opened_precision")
                    
                    # Now find the search input
                    search_input = None
                    
                    # STRATEGY 3A1: Try exact search input ID from user
                    try:
                        search_input = driver.find_element(By.ID, "s2id_autogen463_search")
                        logger.info("✅ Found search input by exact user ID: s2id_autogen463_search")
                    except:
                        # STRATEGY 3A2: Try pattern matching for similar IDs
                        try:
                            search_inputs = driver.find_elements(By.XPATH, "//input[contains(@id, 's2id_autogen') and contains(@id, '_search') and contains(@class, 'select2-input')]")
                            for inp in search_inputs:
                                if inp.is_displayed():
                                    search_input = inp
                                    logger.info(f"✅ Found search input by pattern: {inp.get_attribute('id')}")
                                    break
                        except:
                            # STRATEGY 3A3: Generic visible select2-input
                            try:
                                search_inputs = driver.find_elements(By.CSS_SELECTOR, "input.select2-input")
                                for inp in search_inputs:
                                    if inp.is_displayed() and inp.is_enabled():
                                        search_input = inp
                                        logger.info(f"✅ Found search input by visibility: {inp.get_attribute('id')}")
                                        break
                            except:
                                logger.error("❌ Could not find any search input")
                    
                    if search_input:
                        search_input_id = search_input.get_attribute('id')
                        logger.info(f"🎯 Using search input: {search_input_id}")
                        
                        # Type the specialty
                        driver.execute_script("arguments[0].style.border='5px solid orange'", search_input)
                        search_input.click()
                        search_input.clear()
                        time.sleep(0.5)
                        
                        logger.info(f"🔄 Typing '{PROVIDER_SPECIALTY1}' in specialty search...")
                        for char in PROVIDER_SPECIALTY1:
                            search_input.send_keys(char)
                            time.sleep(0.2)
                        
                        time.sleep(2)
                        take_screenshot(driver, "specialty_typed_precision")
                        
                        # Press Enter to select
                        search_input.send_keys(Keys.ENTER)
                        time.sleep(2)
                        
                        logger.info("✅ Successfully filled Specialty using exact elements")
                        specialty_success = True
                        take_screenshot(driver, "specialty_filled_precision")
                    else:
                        logger.error("❌ Could not find search input after opening dropdown")
                else:
                    logger.error("❌ Could not find specialty dropdown")
                    
            except Exception as e:
                logger.info(f"Strategy 3A failed: {str(e)}")
            
            # STRATEGY 3B: JavaScript approach with exact elements
            if not specialty_success:
                try:
                    logger.info("🔄 Strategy 3B: JavaScript approach with exact user elements...")
                    
                    success = driver.execute_script(f"""
                        console.log('Starting JavaScript specialty targeting...');
                        
                        // First, find the facility section
                        var facilitySection = document.querySelector('fieldset input[id*="renderingProviders.facility"]').closest('fieldset');
                        
                        if (!facilitySection) {{
                            console.log('Could not find facility section');
                            return false;
                        }}
                        
                        // Try exact ID from user first
                        var specialtyDropdown = document.getElementById('select2-chosen-462');
                        
                        // Verify it's in the facility section
                        if (specialtyDropdown && !facilitySection.contains(specialtyDropdown)) {{
                            console.log('select2-chosen-462 found but not in facility section');
                            specialtyDropdown = null;
                        }}
                        
                        // If not found, look within facility section
                        if (!specialtyDropdown) {{
                            var candidates = facilitySection.querySelectorAll('span[id*="select2-chosen-"]');
                            console.log('Found ' + candidates.length + ' select2-chosen candidates in facility section');
                            
                            for (let candidate of candidates) {{
                                // Look for specialty context
                                var parentDiv = candidate.closest('div');
                                var parentText = parentDiv ? parentDiv.textContent.toLowerCase() : '';
                                
                                if (parentText.includes('specialty') || parentText.includes('taxonomy')) {{
                                    specialtyDropdown = candidate;
                                    console.log('Found specialty dropdown by context: ' + candidate.id);
                                    break;
                                }}
                            }}
                            
                            // Fallback: use first non-NPI dropdown
                            if (!specialtyDropdown && candidates.length > 0) {{
                                for (let candidate of candidates) {{
                                    if (!candidate.id.toLowerCase().includes('npi')) {{
                                        specialtyDropdown = candidate;
                                        console.log('Found specialty dropdown by elimination: ' + candidate.id);
                                        break;
                                    }}
                                }}
                            }}
                        }}
                        
                        if (specialtyDropdown) {{
                            console.log('Clicking specialty dropdown: ' + specialtyDropdown.id);
                            specialtyDropdown.click();
                            
                            setTimeout(function() {{
                                // Try exact search input ID from user
                                var searchInput = document.getElementById('s2id_autogen463_search');
                                
                                if (!searchInput) {{
                                    // Fallback: find visible select2-input
                                    var inputs = document.querySelectorAll('input.select2-input');
                                    for (let input of inputs) {{
                                        if (input.offsetParent !== null) {{ // visible
                                            searchInput = input;
                                            console.log('Found search input by visibility: ' + input.id);
                                            break;
                                        }}
                                    }}
                                }} else {{
                                    console.log('Found search input by exact ID: s2id_autogen463_search');
                                }}
                                
                                if (searchInput) {{
                                    searchInput.focus();
                                    searchInput.value = '{PROVIDER_SPECIALTY1}';
                                    searchInput.dispatchEvent(new Event('input', {{bubbles: true}}));
                                    
                                    setTimeout(function() {{
                                        searchInput.dispatchEvent(new KeyboardEvent('keydown', {{key: 'Enter', bubbles: true}}));
                                        console.log('Typed and selected specialty');
                                    }}, 1000);
                                    
                                    return true;
                                }} else {{
                                    console.log('Could not find search input');
                                    return false;
                                }}
                            }}, 1000);
                            
                            return true;
                        }} else {{
                            console.log('Could not find specialty dropdown');
                            return false;
                        }}
                    """)
                    
                    if success:
                        time.sleep(5)  # Wait for JavaScript to complete
                        logger.info("✅ JavaScript specialty approach completed")
                        specialty_success = True
                        take_screenshot(driver, "specialty_filled_javascript_precision")
                    else:
                        logger.error("❌ JavaScript specialty approach failed")
                        
                except Exception as e:
                    logger.info(f"Strategy 3B failed: {str(e)}")
            
            if not specialty_success:
                logger.error("❌ All specialty strategies failed")
                return False
            
            # ===== STEP 4: CITY FIELD (PROVEN TO WORK) =====
            logger.info("🎯 STEP 4: Filling City field (PROVEN TO WORK)...")
            try:
                city_field = driver.find_element(By.ID, "search.renderingProviders.facility.0.city")
                logger.info("✅ Found City by exact ID")
                
                driver.execute_script("arguments[0].style.border='5px solid green'", city_field)
                city_field.clear()
                time.sleep(0.5)
                
                for char in PROVIDER_CITY1:
                    city_field.send_keys(char)
                    time.sleep(0.1)
                
                logger.info(f"✅ Filled City: {PROVIDER_CITY1}")
                take_screenshot(driver, "city_filled_precision_specialty")
            except Exception as e:
                logger.error(f"❌ Error filling City: {str(e)}")
                return False
            
            # ===== STEP 5: STATE DROPDOWN (PROVEN TO WORK) =====
            logger.info("🎯 STEP 5: Handling State dropdown (PROVEN TO WORK)...")
            try:
                state_container = driver.find_element(By.ID, "s2id_search.renderingProviders.facility.0.stateCode")
                state_dropdown = state_container.find_element(By.CSS_SELECTOR, "a.select2-choice")
                logger.info("✅ Found state dropdown by container ID")
                
                driver.execute_script("arguments[0].style.border='5px solid purple'", state_dropdown)
                take_screenshot(driver, "state_dropdown_found_precision_specialty")
                
                safe_click(driver, state_dropdown, "State dropdown")
                time.sleep(3)
                take_screenshot(driver, "state_dropdown_opened_precision_specialty")
                
                # Find state search input
                search_inputs = driver.find_elements(By.XPATH, "//input[contains(@id, 's2id_autogen') and contains(@id, '_search')]")
                search_input = None
                for inp in search_inputs:
                    if inp.is_displayed():
                        search_input = inp
                        logger.info("✅ Found state search input by pattern")
                        break
                
                if search_input:
                    search_input.click()
                    search_input.clear()
                    time.sleep(0.5)
                    
                    logger.info(f"🔄 Typing '{PROVIDER_STATE1}' in state search...")
                    for char in PROVIDER_STATE1:
                        search_input.send_keys(char)
                        time.sleep(0.2)
                    
                    time.sleep(2)
                    take_screenshot(driver, "state_typed_precision_specialty")
                    
                    search_input.send_keys(Keys.ENTER)
                    time.sleep(2)
                    
                    logger.info("✅ Successfully filled State")
                    take_screenshot(driver, "state_filled_precision_specialty")
                else:
                    logger.error("❌ Could not find state search input")
                    return False
                    
            except Exception as e:
                logger.error(f"❌ Error with state dropdown: {str(e)}")
                return False
            
            # ===== STEP 6: ZIP CODE FIELD (PROVEN TO WORK) =====
            logger.info("🎯 STEP 6: Filling ZIP Code field (PROVEN TO WORK)...")
            try:
                zip_field = driver.find_element(By.ID, "search.renderingProviders.facility.0.zipCode")
                logger.info("✅ Found ZIP by exact ID")
                
                driver.execute_script("arguments[0].style.border='5px solid green'", zip_field)
                zip_field.clear()
                time.sleep(0.5)
                
                for char in PROVIDER_ZIP1:
                    zip_field.send_keys(char)
                    time.sleep(0.1)
                
                logger.info(f"✅ Filled ZIP Code: {PROVIDER_ZIP1}")
                take_screenshot(driver, "zip_filled_precision_specialty")
            except Exception as e:
                logger.error(f"❌ Error filling ZIP: {str(e)}")
                return False
            
            # ===== STEP 7: RETRIEVE PROVIDER INFO BUTTON (PROVEN TO WORK) =====
            logger.info("🎯 STEP 7: Clicking Retrieve Provider Info button (PROVEN TO WORK)...")
            try:
                retrieve_button = driver.find_element(By.XPATH, '//*[@id="renderingProvidersForm"]/div[4]/div/div/div/fieldset/div[2]/div[3]/div[1]/input')
                logger.info("✅ Found Retrieve button by exact XPath")
                
                driver.execute_script("arguments[0].style.border='5px solid gold'", retrieve_button)
                take_screenshot(driver, "retrieve_button_found_precision_specialty")
                
                safe_click(driver, retrieve_button, "Retrieve Provider Info button")
                logger.info("✅ Clicked Retrieve Provider Info")
                
                # Wait for results
                try:
                    WebDriverWait(driver, 20).until(
                        EC.presence_of_element_located((By.XPATH, "//table[.//th[contains(text(), 'Provider Info')] or .//th[contains(text(), 'Taxonomy')] or .//th[contains(text(), 'Address')] or .//td[contains(text(), 'Select')]]"))
                    )
                    logger.info("✅ Provider search results loaded")
                    take_screenshot(driver, "provider_results_precision_specialty")
                except Exception as e:
                    logger.warning(f"⚠️ Timeout waiting for results table: {str(e)}")
                    take_screenshot(driver, "provider_results_timeout_precision_specialty")
                
            except Exception as e:
                logger.error(f"❌ Error clicking Retrieve Provider Info: {str(e)}")
                return False
            
            # ===== STEP 8: SELECT PROVIDER BUTTON =====
            logger.info("🎯 STEP 8: Clicking Select button...")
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
                        logger.info(f"✅ Found Select button with selector: {selector}")
                        break
                    except:
                        continue
                
                if select_button:
                    driver.execute_script("arguments[0].style.border='5px solid lime'", select_button)
                    take_screenshot(driver, "select_button_found_precision_specialty")
                    
                    safe_click(driver, select_button, "Select button")
                    logger.info("✅ Selected provider")
                    time.sleep(2)
                    take_screenshot(driver, "provider_selected_precision_specialty")
                else:
                    logger.error("❌ Could not find Select button")
                    return False
                
            except Exception as e:
                logger.error(f"❌ Error clicking Select button: {str(e)}")
                return False
            
            # Switch back to default content
            driver.switch_to.default_content()
            logger.info("✅ Successfully completed Rendering Facility section using PRECISION SPECIALTY targeting")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error in iframe 2: {str(e)}")
            try:
                driver.switch_to.default_content()
            except:
                pass
            return False
    else:
        logger.error(f"❌ Not enough iframes found. Found only {len(frames)} iframes.")
        return False

def click_next_button_after_rendering_facility(driver):
    """
    Click the NEXT button after successfully completing the rendering facility info section
    Uses the proven strategies from test3012.py fillproviderinfo section
    """
    logger.info("\n🎯 Step 17: Clicking NEXT button after rendering facility info...")
    take_screenshot(driver, "before_next_button_after_rendering_facility")
    
    try:
        driver.switch_to.default_content()
        logger.info("✓ Switched to default content")
    except Exception as e:
        logger.warning(f"⚠️ Error switching to default content: {str(e)}")

    time.sleep(3)
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    logger.info(f"📋 Found {len(frames)} iframes on the page")
    
    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])
            logger.info("✓ Switched to iframe 2")
            take_screenshot(driver, "iframe_2_next_button")
            
            # ===== STRATEGY 1: Try exact ID from screenshots (authWizardNextButton) =====
            try:
                logger.info("🔄 Strategy 1: Looking for Next button by exact ID (authWizardNextButton)...")
                next_button = WebDriverWait(driver, 15).until(
                    EC.element_to_be_clickable((By.ID, "authWizardNextButton"))
                )
                logger.info("✅ Found Next button by exact ID: authWizardNextButton")
                
                # Highlight the button
                driver.execute_script("arguments[0].style.border='5px solid blue'", next_button)
                take_screenshot(driver, "next_button_found_by_id")
                
                # Click the button using safe_click
                if safe_click(driver, next_button, "Next button (authWizardNextButton)"):
                    logger.info("✅ Successfully clicked Next button")
                    
                    # Wait for next page to load
                    wait_for_page_load(driver)
                    take_screenshot(driver, "after_next_button_click")
                    
                    driver.switch_to.default_content()
                    return True
                else:
                    logger.error("❌ Failed to click Next button")
                    
            except Exception as e:
                logger.info(f"Strategy 1 failed: {str(e)}")
                
                # ===== STRATEGY 2: Try by button text (from test3012.py pattern) =====
                try:
                    logger.info("🔄 Strategy 2: Looking for Next button by text...")
                    next_button = WebDriverWait(driver, 10).until(
                        EC.element_to_be_clickable((By.XPATH, "//button[contains(@class, 'btn') and contains(text(), 'Next')]"))
                    )
                    logger.info("✅ Found Next button by text")
                    
                    driver.execute_script("arguments[0].style.border='5px solid green'", next_button)
                    take_screenshot(driver, "next_button_found_by_text")
                    
                    if safe_click(driver, next_button, "Next button (by text)"):
                        logger.info("✅ Successfully clicked Next button")
                        wait_for_page_load(driver)
                        take_screenshot(driver, "after_next_button_click_text")
                        driver.switch_to.default_content()
                        return True
                        
                except Exception as e:
                    logger.info(f"Strategy 2 failed: {str(e)}")
                    
                    # ===== STRATEGY 3: JavaScript approach (from test3012.py) =====
                    try:
                        logger.info("🔄 Strategy 3: Using JavaScript to find and click Next button...")
                        success = driver.execute_script("""
                            // Try to find by ID first (from screenshot)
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
                        
                        if success:
                            logger.info("✅ Successfully clicked Next button using JavaScript")
                            time.sleep(3)
                            wait_for_page_load(driver)
                            take_screenshot(driver, "after_next_button_click_javascript")
                            driver.switch_to.default_content()
                            return True
                        else:
                            logger.error("❌ JavaScript approach failed to find Next button")
                            
                    except Exception as e:
                        logger.error(f"Strategy 3 failed: {str(e)}")
            
            # If all strategies failed
            logger.error("❌ All strategies to click Next button failed")
            driver.switch_to.default_content()
            return False
            
        except Exception as e:
            logger.error(f"❌ Error in iframe 2: {str(e)}")
            try:
                driver.switch_to.default_content()
            except:
                pass
            return False
    else:
        logger.error(f"❌ Not enough iframes found. Found only {len(frames)} iframes.")
        return False

def click_continue_to_auth_submission_button(driver):
    """
    Click the 'Continue to Auth Submission' button on the second page
    Uses the exact button structure from screenshots
    """
    logger.info("\n🎯 Step 18: Clicking 'Continue to Auth Submission' button...")
    take_screenshot(driver, "before_continue_to_auth_submission")
    
    try:
        driver.switch_to.default_content()
        logger.info("✓ Switched to default content")
    except Exception as e:
        logger.warning(f"⚠️ Error switching to default content: {str(e)}")

    time.sleep(3)
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    logger.info(f"📋 Found {len(frames)} iframes on the page")
    
    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])
            logger.info("✓ Switched to iframe 2")
            take_screenshot(driver, "iframe_2_continue_to_auth_submission")
            
            # ===== STRATEGY 1: Try exact ID from screenshots (nextStepsButton) =====
            try:
                logger.info("🔄 Strategy 1: Looking for Continue to Auth Submission button by exact ID...")
                continue_button = WebDriverWait(driver, 15).until(
                    EC.element_to_be_clickable((By.ID, "nextStepsButton"))
                )
                logger.info("✅ Found Continue to Auth Submission button by exact ID: nextStepsButton")
                
                # Highlight the button
                driver.execute_script("arguments[0].style.border='5px solid blue'", continue_button)
                take_screenshot(driver, "continue_to_auth_submission_found_by_id")
                
                # Click the button
                if safe_click(driver, continue_button, "Continue to Auth Submission button (nextStepsButton)"):
                    logger.info("✅ Successfully clicked Continue to Auth Submission button")
                    
                    # Wait for next page to load
                    wait_for_page_load(driver)
                    take_screenshot(driver, "after_continue_to_auth_submission_click")
                    
                    driver.switch_to.default_content()
                    return True
                else:
                    logger.error("❌ Failed to click Continue to Auth Submission button")
                    
            except Exception as e:
                logger.info(f"Strategy 1 failed: {str(e)}")
                
                # ===== STRATEGY 2: Try by button text =====
                try:
                    logger.info("🔄 Strategy 2: Looking for Continue to Auth Submission button by text...")
                    continue_button = WebDriverWait(driver, 10).until(
                        EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Continue to Auth Submission')]"))
                    )
                    logger.info("✅ Found Continue to Auth Submission button by text")
                    
                    driver.execute_script("arguments[0].style.border='5px solid green'", continue_button)
                    take_screenshot(driver, "continue_to_auth_submission_found_by_text")
                    
                    if safe_click(driver, continue_button, "Continue to Auth Submission button (by text)"):
                        logger.info("✅ Successfully clicked Continue to Auth Submission button")
                        wait_for_page_load(driver)
                        take_screenshot(driver, "after_continue_to_auth_submission_click_text")
                        driver.switch_to.default_content()
                        return True
                        
                except Exception as e:
                    logger.info(f"Strategy 2 failed: {str(e)}")
                    
                    # ===== STRATEGY 3: JavaScript approach =====
                    try:
                        logger.info("🔄 Strategy 3: Using JavaScript to find and click Continue to Auth Submission button...")
                        success = driver.execute_script("""
                            // Try to find by ID first (from screenshot)
                            var continueButton = document.getElementById('nextStepsButton');
                            
                            // If not found by ID, try other methods
                            if (!continueButton) {
                                // Try to find by text content
                                var buttons = document.querySelectorAll('button');
                                for (var i = 0; i < buttons.length; i++) {
                                    if (buttons[i].textContent.includes('Continue to Auth Submission')) {
                                        continueButton = buttons[i];
                                        break;
                                    }
                                }
                            }
                            
                            // Alternative: look for buttons with "Continue" text
                            if (!continueButton) {
                                var buttons = document.querySelectorAll('button');
                                for (var i = 0; i < buttons.length; i++) {
                                    if (buttons[i].textContent.includes('Continue')) {
                                        continueButton = buttons[i];
                                        break;
                                    }
                                }
                            }
                            
                            // If found, click it
                            if (continueButton) {
                                continueButton.click();
                                return true;
                            }
                            
                            return false;
                        """)
                        
                        if success:
                            logger.info("✅ Successfully clicked Continue to Auth Submission button using JavaScript")
                            time.sleep(3)
                            wait_for_page_load(driver)
                            take_screenshot(driver, "after_continue_to_auth_submission_click_javascript")
                            driver.switch_to.default_content()
                            return True
                        else:
                            logger.error("❌ JavaScript approach failed to find Continue to Auth Submission button")
                            
                    except Exception as e:
                        logger.error(f"Strategy 3 failed: {str(e)}")
            
            # If all strategies failed
            logger.error("❌ All strategies to click Continue to Auth Submission button failed")
            driver.switch_to.default_content()
            return False
            
        except Exception as e:
            logger.error(f"❌ Error in iframe 2: {str(e)}")
            try:
                driver.switch_to.default_content()
            except:
                pass
            return False
    else:
        logger.error(f"❌ Not enough iframes found. Found only {len(frames)} iframes.")
        return False

def click_submit_button_final(driver):
    """
    Click the final 'Submit' button to complete the authorization submission
    Uses the exact button structure from screenshots
    """
    logger.info("\n🎯 Step 19: Clicking final 'Submit' button...")
    take_screenshot(driver, "before_final_submit_button")
    
    try:
        driver.switch_to.default_content()
        logger.info("✓ Switched to default content")
    except Exception as e:
        logger.warning(f"⚠️ Error switching to default content: {str(e)}")

    time.sleep(3)
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    logger.info(f"📋 Found {len(frames)} iframes on the page")
    
    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])
            logger.info("✓ Switched to iframe 2")
            take_screenshot(driver, "iframe_2_final_submit")
            
            # ===== STRATEGY 1: Try exact ID from screenshots (authWizardNextButton) =====
            try:
                logger.info("🔄 Strategy 1: Looking for Submit button by exact ID...")
                submit_button = WebDriverWait(driver, 15).until(
                    EC.element_to_be_clickable((By.ID, "authWizardNextButton"))
                )
                logger.info("✅ Found Submit button by exact ID: authWizardNextButton")
                
                # Verify this is actually the Submit button by checking text
                button_text = submit_button.get_attribute('value') or submit_button.text
                logger.info(f"📝 Button text: '{button_text}'")
                
                # Highlight the button
                driver.execute_script("arguments[0].style.border='5px solid blue'", submit_button)
                take_screenshot(driver, "submit_button_found_by_id")
                
                # Click the button
                if safe_click(driver, submit_button, f"Submit button ({button_text})"):
                    logger.info("✅ Successfully clicked Submit button")
                    
                    # Wait for submission to process
                    time.sleep(5)
                    take_screenshot(driver, "after_submit_button_click")
                    
                    driver.switch_to.default_content()
                    return True
                else:
                    logger.error("❌ Failed to click Submit button")
                    
            except Exception as e:
                logger.info(f"Strategy 1 failed: {str(e)}")
                
                # ===== STRATEGY 2: Try by button text =====
                try:
                    logger.info("🔄 Strategy 2: Looking for Submit button by text...")
                    
                    # Try multiple Submit button selectors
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
                            logger.info(f"✅ Found Submit button with selector: {selector}")
                            break
                        except:
                            continue
                    
                    if submit_button:
                        driver.execute_script("arguments[0].style.border='5px solid green'", submit_button)
                        take_screenshot(driver, "submit_button_found_by_text")
                        
                        if safe_click(driver, submit_button, "Submit button (by text)"):
                            logger.info("✅ Successfully clicked Submit button")
                            time.sleep(5)
                            take_screenshot(driver, "after_submit_button_click_text")
                            driver.switch_to.default_content()
                            return True
                    else:
                        logger.info("No Submit button found by text selectors")
                        
                except Exception as e:
                    logger.info(f"Strategy 2 failed: {str(e)}")
                    
                    # ===== STRATEGY 3: JavaScript approach =====
                    try:
                        logger.info("🔄 Strategy 3: Using JavaScript to find and click Submit button...")
                        success = driver.execute_script("""
                            // Try to find by ID first (from screenshot)
                            var submitButton = document.getElementById('authWizardNextButton');
                            
                            // Verify it's actually a Submit button
                            if (submitButton) {
                                var buttonText = submitButton.value || submitButton.textContent || '';
                                console.log('Found button with text: ' + buttonText);
                                
                                // If it doesn't say Submit, look for actual Submit button
                                if (!buttonText.toLowerCase().includes('submit')) {
                                    submitButton = null;
                                }
                            }
                            
                            // If not found by ID or not Submit, try other methods
                            if (!submitButton) {
                                // Try to find by text content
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
                            
                            // If found, click it
                            if (submitButton) {
                                submitButton.click();
                                console.log('Clicked Submit button');
                                return true;
                            }
                            
                            console.log('No Submit button found');
                            return false;
                        """)
                        
                        if success:
                            logger.info("✅ Successfully clicked Submit button using JavaScript")
                            time.sleep(5)
                            take_screenshot(driver, "after_submit_button_click_javascript")
                            driver.switch_to.default_content()
                            return True
                        else:
                            logger.error("❌ JavaScript approach failed to find Submit button")
                            
                    except Exception as e:
                        logger.error(f"Strategy 3 failed: {str(e)}")
            
            # If all strategies failed
            logger.error("❌ All strategies to click Submit button failed")
            driver.switch_to.default_content()
            return False
            
        except Exception as e:
            logger.error(f"❌ Error in iframe 2: {str(e)}")
            try:
                driver.switch_to.default_content()
            except:
                pass
            return False
    else:
        logger.error(f"❌ Not enough iframes found. Found only {len(frames)} iframes.")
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
    """Main function to run the Humana prior authorization bot"""
    logger.info("Starting Availity Authorization Workflow Script for Humana")
    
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
        
        # Step 10: Fill out the Authorization form with HUMANA
        logger.info("\nStep 10: Filling out Authorization form with HUMANA")
        if not fill_authorization_form(driver):
            logger.error("Failed to fill Authorization form with HUMANA")
            return
            
        logger.info("Authorization form filled successfully with HUMANA")
        
        # Step 11: Fill out the Patient Information form
        logger.info("\nStep 11: Filling out Patient Information form")
        if not fill_patient_info_form(driver):
            logger.error("Failed to fill Patient Information form")
            return
            
        logger.info("Patient Information form filled successfully")
        
        # Step 12: Click Continue with Submission button
        logger.info("\nStep 12: Clicking Continue with Submission button")
        if not click_continue_with_submission(driver):
            logger.error("Failed to click Continue with Submission button")
            return
            
        logger.info("Continue with Submission button clicked successfully")
        
        # Step 13: Fill provider details
        logger.info("\nStep 13: Filling provider details")
        if not fill_provider_details(driver):
            logger.error("Failed to fill provider details")
            return
            
        logger.info("Provider details filled successfully")
        
        # Step 14: Fill service details
        logger.info("\nStep 14: Filling service details")
        if not fill_service_details(driver):
            logger.error("Failed to fill service details")
            return
            
        logger.info("Service details filled successfully")
        
        # Step 15: Fill provider info form
        logger.info("\nStep 15: Filling provider info form")
        if not fill_provider_info(driver):
            logger.error("Failed to fill provider info form")
            return
            
        logger.info("Provider info form filled successfully")
        
        # Step 16: Fill rendering facility info using FIXED function
        logger.info("\nStep 16: Filling rendering facility info using FIXED function")
        if not rendering_facility_info_precision_specialty(driver):
            logger.error("Failed to fill rendering facility info")
            return
            
        logger.info("Rendering facility info filled successfully")
        logger.info("✅ Complete Humana authorization workflow completed successfully")


        # Step 17
        logger.info("\nStep 15: Filling provider info form")
        if not click_next_button_after_rendering_facility(driver):
            logger.error("Failed to fill provider info form")
            return
            
        logger.info("Provider info form filled successfully")
        

        # Step 18
        logger.info("\nStep 15: Filling provider info form")
        if not click_continue_to_auth_submission_button(driver):
            logger.error("Failed to fill provider info form")
            return
            
        logger.info("Provider info form filled successfully")
        

        # Step 19
        logger.info("\nStep 15: Filling provider info form")
        if not click_submit_button_final(driver):
            logger.error("Failed to fill provider info form")
            return
            
        logger.info("Provider info form filled successfully")


        # Step 20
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

