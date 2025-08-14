import time
import os
import logging
import csv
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
EMAIL = "GabrielleP2025"  
PASSWORD = "Password12345#"  

# ===============================
# HARDCODED PATIENT INFO
# ===============================
PROVIDER_NAME = "KOLLIPARA, ANURADHA"  # Example provider name

# ===============================
# HARDCODED FORM FIELD VALUES
# ===============================
PLACE_OF_SERVICE = "11 - Office"
PROCEDURE_QUANTITY = "1"
PROCEDURE_QUANTITY_TYPE = "Days"

# ===============================
# CSV FILE PATH
# ===============================
CSV_FILE_PATH = os.path.join(os.path.expanduser("~"), "Desktop", "automation", "pauth_aetna.csv")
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

def handle_select2_field(driver, field_label, value_to_select):
    """
    Handle Select2 dropdown fields by properly targeting the search input that appears
    after clicking the dropdown
    """
    logger.info(f" Handling Select2 field for {field_label}...")
    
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
                logger.info(f" Couldn't get parent text for element {i}")
        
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
        logger.error(f" Error handling Select2 field for {field_label}: {str(e)}")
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
    """Fill out the Authorization Request form with Aetna as payer and Outpatient Authorization as request type"""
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
                        
                        # Type "AETNA" with delay between characters
                        logger.info(" Typing 'AETNA' in Payer search field")
                        for char in "AETNA":
                            search_input.send_keys(char)
                            time.sleep(0.2)  # Slower typing to ensure stability
                        
                        time.sleep(1)  # Wait for search results
                        take_screenshot(driver, "after_typing_aetna")
                        
                        # Press Enter to select the first matching option
                        search_input.send_keys(Keys.ENTER)
                        logger.info(" Pressed Enter to select AETNA")
                        time.sleep(2)  # Wait for selection to register
                        take_screenshot(driver, "after_aetna_selection")
                    else:
                        logger.error(" Could not find Payer search input")
                        return False
                except Exception as e:
                    logger.error(f" Error selecting AETNA via search: {str(e)}")
                    take_screenshot(driver, "aetna_selection_error")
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

def fill_patient_info_form(driver, member_id, dob, provider_name=PROVIDER_NAME):
    """Fill out the Patient Information form with Member ID, DOB, and Provider"""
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
                    for char in member_id:
                        member_id_field.send_keys(char)
                        time.sleep(0.1)
                    
                    logger.info(f" Filled Member ID: {member_id}")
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
                    for char in dob:
                        dob_field.send_keys(char)
                        time.sleep(0.1)
                    
                    # Press Tab to trigger any validation
                    dob_field.send_keys(Keys.TAB)
                    
                    logger.info(f" Filled Patient DOB: {dob}")
                    take_screenshot(driver, "dob_filled")
                else:
                    logger.error(" Could not find Patient DOB field")
                    return False
            except Exception as e:
                logger.error(f" Error filling Patient DOB: {str(e)}")
                take_screenshot(driver, "dob_error")
                return False
            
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
                    
                    # FINAL STEP: Click the Next button after provider selection
                    # Stay in iframe 2 to find the Next button
                    try:
                        # We're already in iframe 2, so look for the Next button here
                        logger.info(" FINAL STEP: Looking for Next button in iframe 2...")
                        
                        # First try to find the button with id="authWizardNextButton"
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
                        take_screenshot(driver, "next_button_highlighted_in_iframe2")
                        
                        # Click the Next button
                        safe_click(driver, next_button, "Next button in iframe 2 (FINAL STEP)")
                        logger.info(" Clicked Next button in iframe 2 as FINAL STEP")
                        
                        # Switch back to default content after clicking
                        driver.switch_to.default_content()
                        
                        # Wait for the next page to load
                        wait_for_page_load(driver)
                        take_screenshot(driver, "after_final_next_button_click")
                        
                        logger.info(" ✓ Successfully completed patient information form and proceeded to next step")
                        return True
                    except Exception as e:
                        logger.error(f" Failed to click Next button in iframe 2: {str(e)}")
                        take_screenshot(driver, "final_next_button_failed_in_iframe2")
                        
                        # Try with JavaScript within iframe 2
                        try:
                            logger.info(" Trying JavaScript to find and click Next button in iframe 2...")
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
                            logger.info(" Clicked Next button in iframe 2 using JavaScript")
                            time.sleep(3)
                            
                            # Switch back to default content after clicking
                            driver.switch_to.default_content()
                            take_screenshot(driver, "after_js_next_button_click_in_iframe2")
                            return True
                        except Exception as e:
                            logger.error(f" All attempts to click Next button in iframe 2 failed: {str(e)}")
                            
                            # Switch back to default content before returning
                            try:
                                driver.switch_to.default_content()
                            except:
                                pass
                            
                            return False
                else:
                    logger.error(" Could not find Provider dropdown")
                    return False
            except Exception as e:
                logger.error(f" Error selecting Provider: {str(e)}")
                take_screenshot(driver, "provider_selection_error")
                return False
            
            # Switch back to default content after completing the form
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

def fill_specific_form_fields(driver, diagnosis_code, procedure_code, from_date):
    """Fill out the specific form fields requested by the user"""
    logger.info("\n Starting to fill specific form fields...")
    take_screenshot(driver, "before_specific_fields_fill")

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
            take_screenshot(driver, "iframe_2_content_specific_fields")
            
            # Handle Place of Service dropdown using typing approach
            if not handle_select2_field(driver, "Place of Service", PLACE_OF_SERVICE):
                logger.error(" Failed to select Place of Service")
            
            # Handle Diagnosis Code dropdown using typing approach
            if not handle_select2_field(driver, "Diagnosis Code", diagnosis_code):
                logger.error(" Failed to select Diagnosis Code")
            
            # Handle Procedure Code dropdown using typing approach
            if not handle_select2_field(driver, "Procedure Code", procedure_code):
                logger.error(" Failed to select Procedure Code")
            
            # ===== FROM DATE FIELD =====
            try:
                logger.info(" Looking for From Date field...")
                
                # Try to find the From Date input field
                from_date_field = None
                
                # Try different approaches to find the field
                try:
                    from_date_field = driver.find_element(By.CSS_SELECTOR, "input[id*='procedures'][id*='fromDate']")
                    logger.info(" Found From Date field by ID pattern")
                except Exception as e:
                    logger.info(f" Could not find From Date field by ID pattern: {str(e)}")
                
                # If not found, try using JavaScript to find by nearby text
                if not from_date_field:
                    logger.info(" Using JavaScript to find From Date field")
                    from_date_field = driver.execute_script("""
                        // Find all input fields
                        var inputs = document.querySelectorAll('input[type="text"]');
                        
                        // Look for the input field that's near "From Date"
                        for (let input of inputs) {
                            let nearbyText = input.parentElement.parentElement.textContent || '';
                            if (nearbyText.includes('From Date')) {
                                return input;
                            }
                            
                            // Check attributes
                            if (input.id && input.id.includes('fromDate')) {
                                return input;
                            }
                            
                            // Check placeholder
                            if (input.placeholder && input.placeholder.includes('mm/dd/yyyy')) {
                                let label = input.closest('div').querySelector('label');
                                if (label && label.textContent.includes('From')) {
                                    return input;
                                }
                            }
                        }
                        
                        return null;
                    """)
                
                if from_date_field:
                    logger.info(" Found From Date field")
                    
                    # Highlight the field to confirm in screenshots
                    driver.execute_script("arguments[0].style.border='5px solid green'", from_date_field)
                    time.sleep(1)
                    
                    # Click to focus
                    ActionChains(driver).move_to_element(from_date_field).click().perform()
                    time.sleep(1)
                    
                    # Clear any existing value
                    from_date_field.clear()
                    time.sleep(0.5)
                    
                    # Type the from_date with delay
                    for char in from_date:
                        from_date_field.send_keys(char)
                        time.sleep(0.1)
                    
                    # Press Tab to move to next field and trigger validation
                    from_date_field.send_keys(Keys.TAB)
                    
                    logger.info(f" Entered From Date: {from_date}")
                    take_screenshot(driver, "from_date_entered")
                else:
                    logger.error(" Could not find From Date field")
            except Exception as e:
                logger.error(f" Error entering From Date: {str(e)}")
                take_screenshot(driver, "from_date_error")
            
            # ===== PROCEDURE SERVICE QUANTITY FIELD =====
            try:
                logger.info(" Looking for Procedure Service Quantity field...")
                
                # Try to find the Procedure Service Quantity input field
                procedure_quantity_field = None
                
                # Try different approaches to find the field
                try:
                    procedure_quantity_field = driver.find_element(By.CSS_SELECTOR, "input[id*='procedures'][id*='serviceQuantity']")
                    logger.info(" Found Procedure Service Quantity field by ID pattern")
                except Exception as e:
                    logger.info(f" Could not find Procedure Service Quantity field by ID pattern: {str(e)}")
                
                # If not found, try using JavaScript to find by nearby text
                if not procedure_quantity_field:
                    logger.info(" Using JavaScript to find Procedure Service Quantity field")
                    procedure_quantity_field = driver.execute_script("""
                        // Find all input fields
                        var inputs = document.querySelectorAll('input[type="text"], input[type="number"]');
                        
                        // Look for the input field that's near "Service Quantity"
                        for (let input of inputs) {
                            let nearbyText = input.parentElement.parentElement.textContent || '';
                            if (nearbyText.includes('Service Quantity')) {
                                return input;
                            }
                            
                            // Check attributes
                            if (input.id && input.id.includes('serviceQuantity')) {
                                return input;
                            }
                        }
                        
                        return null;
                    """)
                
                if procedure_quantity_field:
                    logger.info(" Found Procedure Service Quantity field")
                    
                    # Highlight the field to confirm in screenshots
                    driver.execute_script("arguments[0].style.border='5px solid green'", procedure_quantity_field)
                    time.sleep(1)
                    
                    # Click to focus
                    ActionChains(driver).move_to_element(procedure_quantity_field).click().perform()
                    time.sleep(1)
                    
                    # Clear any existing value
                    procedure_quantity_field.clear()
                    time.sleep(0.5)
                    
                    # Type "1" with delay
                    for char in PROCEDURE_QUANTITY:
                        procedure_quantity_field.send_keys(char)
                        time.sleep(0.1)
                    
                    # Press Tab to move to next field
                    procedure_quantity_field.send_keys(Keys.TAB)
                    
                    logger.info(f" Entered Procedure Service Quantity: {PROCEDURE_QUANTITY}")
                    take_screenshot(driver, "procedure_quantity_entered")
                else:
                    logger.error(" Could not find Procedure Service Quantity field")
            except Exception as e:
                logger.error(f" Error entering Procedure Service Quantity: {str(e)}")
                take_screenshot(driver, "procedure_quantity_error")
            
            # Handle Procedure Service Quantity Type dropdown using typing approach
            if not handle_select2_field(driver, "Procedure Service Quantity Type", PROCEDURE_QUANTITY_TYPE):
                logger.error(" Failed to select Procedure Service Quantity Type")
            
            # Take a final screenshot after filling all fields
            take_screenshot(driver, "after_filling_all_specific_fields")
            
            # ===== CLICK NEXT BUTTON =====
            try:
                logger.info(" Looking for Next button after filling specific fields...")
                
                # Try to find the Next button by ID first (from the screenshot)
                next_button = None
                try:
                    next_button = WebDriverWait(driver, TIMEOUT).until(
                        EC.element_to_be_clickable((By.ID, "authWizardNextButton"))
                    )
                    logger.info(" Found Next button by ID: authWizardNextButton")
                except Exception as e:
                    logger.info(f" Could not find Next button by ID: {str(e)}")
                    
                    # Try to find by class and text
                    try:
                        next_button = WebDriverWait(driver, TIMEOUT).until(
                            EC.element_to_be_clickable((By.XPATH, "//button[contains(@class, 'btn') and contains(text(), 'Next')]"))
                        )
                        logger.info(" Found Next button by class and text")
                    except Exception as e:
                        logger.info(f" Could not find Next button by class and text: {str(e)}")
                        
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
                safe_click(driver, next_button, "Next button after filling specific fields")
                logger.info(" Clicked Next button after filling specific fields")
                
                # Wait for the next page to load
                wait_for_page_load(driver)
                take_screenshot(driver, "after_next_button_click")
                
                logger.info(" Successfully proceeded to next page after filling specific fields")
            except Exception as e:
                logger.error(f" Failed to click Next button: {str(e)}")
                take_screenshot(driver, "next_button_click_failed")
                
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
            logger.info(" Switched back to default content after filling specific fields")
            
            logger.info(" Successfully filled all specific form fields")
            return True
            
        except Exception as e:
            logger.error(f" Error in iframe 2 while filling specific fields: {str(e)}")
            logger.error(traceback.format_exc())
            driver.switch_to.default_content()
            return False
    else:
        logger.error(f" Not enough iframes found. Found only {len(frames)} iframes.")
        return False

def select_providers(driver):
    """Select providers using the most efficient approach based on terminal logs"""
    logger.info("\n Starting to select providers...")
    take_screenshot(driver, "before_provider_selection")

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
            take_screenshot(driver, "iframe_2_content_providers")
            
            # Based on the terminal logs, the handle_select2_field approach works best
            # Skip the inefficient approaches and go straight to this method
            logger.info(" Using handle_select2_field approach for provider selection")
            
            # Try for the first provider
            if handle_select2_field(driver, "Select a Provider", "KOLLIPARA"):
                logger.info(" Successfully selected first provider using handle_select2_field")
            else:
                logger.error(" Failed to select first provider")
                return False
            
            # Take a screenshot of the final state before clicking Next
            take_screenshot(driver, "before_clicking_next_after_providers")
            
            # Now click the Next button
            try:
                logger.info(" Looking for Next button...")
                
                # Try to find the Next button by ID first
                next_button = WebDriverWait(driver, TIMEOUT).until(
                    EC.element_to_be_clickable((By.ID, "authWizardNextButton"))
                )
                logger.info(" Found Next button by ID: authWizardNextButton")
                
                # Highlight the Next button in screenshots
                driver.execute_script("arguments[0].style.border='5px solid blue'", next_button)
                time.sleep(1)
                take_screenshot(driver, "next_button_highlighted")
                
                # Click the Next button using JavaScript for reliability
                driver.execute_script("arguments[0].click();", next_button)
                logger.info(" Clicked Next button after selecting providers")
                
                # Wait for the next page to load
                wait_for_page_load(driver)
                take_screenshot(driver, "after_next_button_click")
                
                logger.info(" ✓ Successfully proceeded to after next button click")
               
                logger.info(" ✓ Successfully proceeded to next page after selecting providers")
            except Exception as e:
                logger.error(f" Error clicking Next button: {str(e)}")
                return False
            
            # Switch back to default content
            driver.switch_to.default_content()
            logger.info(" Switched back to default content after selecting providers")
            
            logger.info(" Successfully selected providers and proceeded to next page")
            return True
            
        except Exception as e:
            logger.error(f" Error in iframe 2 while selecting providers: {str(e)}")
            logger.error(traceback.format_exc())
            driver.switch_to.default_content()
            return False
    else:
        logger.error(f" Not enough iframes found. Found only {len(frames)} iframes.")
        return False

# New function to handle the Next Steps button
def click_next_steps_button(driver):
    """Click the Next Steps button on the page after the final Next button"""
    logger.info("\n Starting to click Next Steps button...")
    take_screenshot(driver, "before_next_steps_button")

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
            take_screenshot(driver, "iframe_2_content_next_steps")
            
            # Based on the terminal logs, the direct ID approach works best
            try:
                next_steps_button = WebDriverWait(driver, TIMEOUT).until(
                    EC.element_to_be_clickable((By.ID, "nextStepsButton"))
                )
                logger.info(" Found Next Steps button by ID")
                
                # Highlight the button in screenshots
                driver.execute_script("arguments[0].style.border='5px solid blue'", next_steps_button)
                time.sleep(1)
                take_screenshot(driver, "next_steps_button_highlighted")
                
                # Click the Next Steps button
                safe_click(driver, next_steps_button, "Next Steps button")
                logger.info(" Clicked Next Steps button")
                
                # Wait for the next page to load
                wait_for_page_load(driver)
                take_screenshot(driver, "after_next_steps_button_click")
                
                logger.info(" ✓ Successfully clicked Next Steps button and proceeded to next page")
                
                # Switch back to default content
                driver.switch_to.default_content()
                return True
            except Exception as e:
                logger.error(f" Error clicking Next Steps button: {str(e)}")
                driver.switch_to.default_content()
                return False
        except Exception as e:
            logger.error(f" Error in iframe 2 while clicking Next Steps button: {str(e)}")
            logger.error(traceback.format_exc())
            
            # Switch back to default content before returning
            try:
                driver.switch_to.default_content()
            except:
                pass
            
            return False
    else:
        logger.error(f" Not enough iframes found. Found only {len(frames)} iframes.")
        return False

# New function to handle the second Next button
def click_second_next_button(driver):
    """Click the Next button on the page after the Next Steps button"""
    logger.info("\n Starting to click second Next button...")
    take_screenshot(driver, "before_second_next_button")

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
            take_screenshot(driver, "iframe_2_content_second_next")
            
            # Based on the terminal logs, the direct ID approach works best
            try:
                next_button = WebDriverWait(driver, TIMEOUT).until(
                    EC.element_to_be_clickable((By.ID, "authWizardNextButton"))
                )
                logger.info(" Found second Next button by ID")
                
                # Highlight the button in screenshots
                driver.execute_script("arguments[0].style.border='5px solid blue'", next_button)
                time.sleep(1)
                take_screenshot(driver, "second_next_button_highlighted")
                
                # Click the Next button
                safe_click(driver, next_button, "Second Next button")
                logger.info(" Clicked second Next button")
                
                # Wait for the next page to load
                wait_for_page_load(driver)
                take_screenshot(driver, "after_second_next_button_click")
                
                logger.info(" ✓ Successfully clicked second Next button and proceeded to next page")
                
                # Switch back to default content
                driver.switch_to.default_content()
                return True
            except Exception as e:
                logger.error(f" Error clicking second Next button: {str(e)}")
                driver.switch_to.default_content()
                return False
        except Exception as e:
            logger.error(f" Error in iframe 2 while clicking second Next button: {str(e)}")
            logger.error(traceback.format_exc())
            
            # Switch back to default content before returning
            try:
                driver.switch_to.default_content()
            except:
                pass
            
            return False
    else:
        logger.error(f" Not enough iframes found. Found only {len(frames)} iframes.")
        return False

# New function to handle the final Submit button
def click_submit_button(driver):
    """Click the Submit button on the final page"""
    logger.info("\n Starting to click Submit button...")
    take_screenshot(driver, "before_submit_button")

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
            take_screenshot(driver, "iframe_2_content_submit")
            
            # Based on the terminal logs, the direct ID approach works best
            try:
                submit_button = WebDriverWait(driver, TIMEOUT).until(
                    EC.element_to_be_clickable((By.ID, "authWizardNextButton"))
                )
                logger.info(" Found Submit button by ID")
                
                # Highlight the button in screenshots
                driver.execute_script("arguments[0].style.border='5px solid blue'", submit_button)
                time.sleep(1)
                take_screenshot(driver, "submit_button_highlighted")
                
                # Click the Submit button
                safe_click(driver, submit_button, "Submit button")
                logger.info(" Clicked Submit button")
                
                # Wait for the next page to load
                wait_for_page_load(driver)
                take_screenshot(driver, "after_submit_button_click")
                
                logger.info(" ✓ Successfully clicked Submit button and completed the workflow")
                
                # Switch back to default content
                driver.switch_to.default_content()
                return True
            except Exception as e:
                logger.error(f" Error clicking Submit button: {str(e)}")
                driver.switch_to.default_content()
                return False
        except Exception as e:
            logger.error(f" Error in iframe 2 while clicking Submit button: {str(e)}")
            logger.error(traceback.format_exc())
            
            # Switch back to default content before returning
            try:
                driver.switch_to.default_content()
            except:
                pass
            
            return False
    else:
        logger.error(f" Not enough iframes found. Found only {len(frames)} iframes.")
        return False

# IMPROVED function to handle the final New Request button with better error handling
def click_final_new_request_button(driver):
    """Click the New Request button after submission is complete - IMPROVED VERSION"""
    logger.info("\n Starting to click final New Request button...")
    take_screenshot(driver, "before_final_new_request_button")

    # Wait for the page to fully load after submission
    wait_for_page_load(driver, LONG_TIMEOUT)
    
    # Wait for any submission result message to appear
    try:
        logger.info(" Waiting for submission result message...")
        
        # Generic locator for any result message
        result_message_locator = (By.XPATH, "//div[contains(@class, 'alert') or contains(@class, 'message')]")
        
        # Wait for any result message
        result_message = WebDriverWait(driver, VERY_LONG_TIMEOUT).until(
            EC.visibility_of_element_located(result_message_locator)
        )
        
        if result_message:
            message_text = result_message.text
            logger.info(f" Submission result message: {message_text}")
            take_screenshot(driver, "submission_result_message")
            
            # Additional wait after seeing the result message
            time.sleep(5)
    except Exception as e:
        logger.warning(f" Error waiting for submission result message: {str(e)}")
        logger.warning(" Continuing anyway...")
    
    # Make sure we're in the default content (not in an iframe)
    try:
        driver.switch_to.default_content()
        logger.info(" Switched to default content")
    except Exception as e:
        logger.warning(f" Error switching to default content: {str(e)}")
    
    # IMPROVED: Try multiple approaches to find and click the New Request button
    success = False
    
    # Approach 1: Try to find the New Request button in the main content
    try:
        logger.info(" Approach 1: Looking for New Request button in main content...")
        
        new_request_button = WebDriverWait(driver, TIMEOUT).until(
            EC.element_to_be_clickable(LOCATORS["new_request_button"])
        )
        
        # Highlight the button in screenshots
        driver.execute_script("arguments[0].style.border='5px solid blue'", new_request_button)
        time.sleep(1)
        take_screenshot(driver, "final_new_request_button_highlighted")
        
        # Click the New Request button
        if safe_click(driver, new_request_button, "New Request button"):
            logger.info(" Approach 1: Successfully clicked New Request button")
            success = True
        
    except Exception as e:
        logger.warning(f" Approach 1 failed: {str(e)}")
    
    # Approach 2: If approach 1 failed, try JavaScript to find the button
    if not success:
        try:
            logger.info(" Approach 2: Using JavaScript to find New Request button...")
            
            new_request_button = driver.execute_script("""
                // Look for buttons with "New Request" text
                var buttons = document.querySelectorAll('button');
                for (let button of buttons) {
                    if (button.textContent.includes('New Request') && button.offsetParent !== null) {
                        return button;
                    }
                }
                
                // Look for links with "New Request" text
                var links = document.querySelectorAll('a');
                for (let link of links) {
                    if (link.textContent.includes('New Request') && link.offsetParent !== null) {
                        return link;
                    }
                }
                
                return null;
            """)
            
            if new_request_button:
                logger.info(" Approach 2: Found New Request button with JavaScript")
                
                # Highlight the button
                driver.execute_script("arguments[0].style.border='5px solid blue'", new_request_button)
                time.sleep(1)
                take_screenshot(driver, "js_new_request_button_highlighted")
                
                # Click using JavaScript
                driver.execute_script("arguments[0].click();", new_request_button)
                logger.info(" Approach 2: Successfully clicked New Request button with JavaScript")
                success = True
            else:
                logger.warning(" Approach 2: Could not find New Request button with JavaScript")
                
        except Exception as e:
            logger.warning(f" Approach 2 failed: {str(e)}")
    
    # Approach 3: If both approaches failed, try page refresh
    if not success:
        try:
            logger.info(" Approach 3: Trying page refresh to reset form...")
            driver.refresh()
            wait_for_page_load(driver, LONG_TIMEOUT)
            logger.info(" Approach 3: Page refresh completed")
            take_screenshot(driver, "after_page_refresh")
            success = True
        except Exception as e:
            logger.error(f" Approach 3 failed: {str(e)}")
    
    # Final verification
    if success:
        # Wait for form to be ready for next iteration
        time.sleep(4)
        take_screenshot(driver, "ready_for_next_iteration")
        logger.info(" ✓ Successfully prepared for next CSV row")
        return True
    else:
        logger.error(" All approaches to click New Request button failed")
        take_screenshot(driver, "all_new_request_approaches_failed")
        return False

def read_csv_data(csv_file_path):
    """Read CSV data and return a list of dictionaries"""
    logger.info(f" Reading CSV data from {csv_file_path}")
    
    try:
        csv_data = []
        with open(csv_file_path, 'r', newline='', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                csv_data.append(row)
        
        logger.info(f" Successfully read {len(csv_data)} rows from CSV")
        return csv_data
    except Exception as e:
        logger.error(f" Error reading CSV file: {str(e)}")
        return None

# ===============================
# MAIN EXECUTION WITH IMPROVED CSV LOOP 
# ===============================
def main():
    logger.info("Starting Availity Authorization Workflow Script with CSV Integration")
    
    # Read CSV data first
    csv_data = read_csv_data(CSV_FILE_PATH)
    if not csv_data:
        logger.error("Failed to read CSV data. Exiting.")
        return
    
    logger.info(f"Found {len(csv_data)} rows to process")
    
    # Initialize Chrome webdriver
    options = Options()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-extensions")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    
    # Create driver with appropriate chromedriver path
    try:
        driver_path = os.path.join(os.path.expanduser("~"), "Desktop", "automation", "chromedriver")
        service = Service(driver_path)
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
                
                # Step 9: Process each row from CSV
                logger.info(f"\nStep 9: Processing {len(csv_data)} authorization requests from CSV")
                
                successful_rows = 0
                failed_rows = 0
                
                # CSV iteration loop
                for index, row in enumerate(csv_data):
                    try:
                        logger.info(f"\n{'='*60}")
                        logger.info(f"PROCESSING ROW {index + 1} OF {len(csv_data)}")
                        logger.info(f"{'='*60}")

                        member_id = row.get("Member ID", "").strip()
                        dob = row.get("Patient Date of Birth", "").strip()
                        diagnosis_code = row.get("Diagnosis Code", "").strip()
                        procedure_code = row.get("Procedure Code", "").strip()
                        from_date = row.get("From Date", "").strip()
                        from_date_str = format_date_for_form(from_date)

                        logger.info(f"Member ID: {member_id}")
                        logger.info(f"Patient DOB: {dob}")
                        logger.info(f"Diagnosis Code: {diagnosis_code}")
                        logger.info(f"Procedure Code: {procedure_code}")
                        logger.info(f"From Date: {from_date_str}")

                        # Conditional processing based on row index
                        
                        # For the first row: Do the full process including Authorization Request link
                        if index == 0:
                            logger.info(f"\n[Row {index + 1}] FIRST ROW - Full process including Authorization Request link")
                            
                            # Step 1: Click on Authorization Request link (only for first row)
                            logger.info(f"\n[Row {index + 1}] Step 1: Clicking Authorization Request")
                            if not click_authorization_request(driver):
                                logger.error(f"[Row {index + 1}] FAILED - Could not click Authorization Request")
                                failed_rows += 1
                                continue
                        else:
                            # For subsequent rows: Skip Authorization Request link, form is already loaded
                            logger.info(f"\n[Row {index + 1}] SUBSEQUENT ROW - Skipping Authorization Request link, form already loaded")

                        # Step 2: Fill out the Authorization form (for all rows)
                        logger.info(f"\n[Row {index + 1}] Step 2: Filling Authorization form")
                        if not fill_authorization_form(driver):
                            logger.error(f"[Row {index + 1}] FAILED - Could not fill Authorization form")
                            failed_rows += 1
                            continue

                        # Step 3: Fill out the Patient Information form (for all rows)
                        logger.info(f"\n[Row {index + 1}] Step 3: Filling Patient Information")
                        if not fill_patient_info_form(driver, member_id, dob):
                            logger.error(f"[Row {index + 1}] FAILED - Could not fill Patient Information")
                            failed_rows += 1
                            continue

                        # Step 4: Fill out the specific form fields (for all rows)
                        logger.info(f"\n[Row {index + 1}] Step 4: Filling specific form fields")
                        if not fill_specific_form_fields(driver, diagnosis_code, procedure_code, from_date_str):
                            logger.error(f"[Row {index + 1}] FAILED - Could not fill specific form fields")
                            failed_rows += 1
                            continue

                        # Step 5: Select providers (for all rows)
                        logger.info(f"\n[Row {index + 1}] Step 5: Selecting providers")
                        if not select_providers(driver):
                            logger.error(f"[Row {index + 1}] FAILED - Could not select providers")
                            failed_rows += 1
                            continue

                        # Step 6: Click Next Steps button (for all rows)
                        logger.info(f"\n[Row {index + 1}] Step 6: Clicking Next Steps")
                        if not click_next_steps_button(driver):
                            logger.error(f"[Row {index + 1}] FAILED - Could not click Next Steps")
                            failed_rows += 1
                            continue

                        # Step 7: Click second Next button (for all rows)
                        logger.info(f"\n[Row {index + 1}] Step 7: Clicking second Next")
                        if not click_second_next_button(driver):
                            logger.error(f"[Row {index + 1}] FAILED - Could not click second Next")
                            failed_rows += 1
                            continue

                        # Step 8: Click Submit button (for all rows)
                        logger.info(f"\n[Row {index + 1}] Step 8: Clicking Submit")
                        if not click_submit_button(driver):
                            logger.error(f"[Row {index + 1}] FAILED - Could not click Submit")
                            failed_rows += 1
                            continue

                        logger.info(f"\n[SUCCESS] Row {index + 1} SUBMITTED SUCCESSFULLY")
                        successful_rows += 1

                        # Step 9: Click New Request button (only if not the last row)
                        if index < len(csv_data) - 1:  # Not the last row
                            logger.info(f"\n[Row {index + 1}] Step 9: Preparing for next row")
                            time.sleep(4)  # Wait for submission to complete
                            
                            if not click_final_new_request_button(driver):
                                logger.error(f"[Row {index + 1}] WARNING - Could not click New Request, but row was submitted")
                                # Don't mark as failed since the submission was successful
                                logger.warning(f"[Row {index + 1}] Continuing to next row despite New Request button issue")
                            else:
                                logger.info(f"[Row {index + 1}] Successfully prepared for next row")
                            
                            # Wait for form to be ready for next iteration
                            time.sleep(4)
                        else:
                            logger.info(f"\n[Row {index + 1}] Last row - no need to click New Request")

                    except Exception as e:
                        logger.error(f"\n[ERROR] UNEXPECTED ERROR on row {index + 1}: {e}")
                        logger.error(traceback.format_exc())
                        take_screenshot(driver, f"row_{index + 1}_unexpected_error")
                        failed_rows += 1
                        continue
                
                # Final summary
                logger.info(f"\n{'='*80}")
                logger.info(f"FINAL SUMMARY")
                logger.info(f"{'='*80}")
                logger.info(f"Total rows processed: {len(csv_data)}")
                logger.info(f"Successful: {successful_rows}")
                logger.info(f"Failed: {failed_rows}")
                logger.info(f"Success rate: {(successful_rows/len(csv_data)*100):.1f}%")
                logger.info(f"{'='*80}")
                
            else:
                logger.error("Failed to click on Authorizations & Referrals")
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
