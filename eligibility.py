import time
import os
import logging
import csv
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

# ===============================
# HARDCODED CREDENTIALS
# ===============================
EMAIL = "GabrielleP2025"  
PASSWORD = "Password12345#"  

# ===============================
# CSV DATA FILE
# ===============================
CSV_FILE_PATH = "inputrealdata.csv"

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
REFRESH_URL = "https://apps.availity.com/public/apps/home/#!/loadApp?appUrl=https:%2F%2Fessentials.availity.com%2Fstatic%2Fweb%2Fpres%2Fweb%2Feligibility%2F%3FcacheBust%3D1747329891"

# Element locators - centralized for easy maintenance
LOCATORS = {
    "login_link": (By.CSS_SELECTOR, "a[href='https://apps.availity.com/web/onboarding/availity-fr-ui/']"),
    "username_input": (By.ID, "userId"),
    "password_input": (By.ID, "password"),
    "sign_in_button": (By.XPATH, "//button[contains(text(), 'Sign In')]"),
    "sms_option": (By.XPATH, "//label[contains(., 'Authenticate me using my Authenticator app')]"),
    "continue_button": (By.XPATH, "//button[contains(text(), 'Continue')]"),
    "patient_registration": (By.XPATH, "//a[contains(text(), 'Patient Registration')]"),
    "eligibility_inquiry": (By.XPATH, "//div[contains(@class, 'media-body') and contains(., 'Eligibility and Benefits Inquiry')]"),
    "cookie_button": (By.XPATH, "//button[contains(text(), 'Accept All Cookies')]"),
    "new_request_button": (By.XPATH, "//button[contains(@class, 'MuiButtonBase-root') and contains(text(), 'New Request')]"),
    # Updated patient information locators with more specificity
    "patient_id_input": (By.XPATH, "//input[@id='91cb33f-5078-454b-83b6-542a365f6078' or contains(@aria-labelledby, 'Patient ID') or contains(@aria-label, 'Patient ID')]"),
    "dob_input": (By.XPATH, "//input[contains(@placeholder, 'mm/dd/yyyy') or contains(@aria-label, 'Date of Birth')]"),
    "single_patient_radio": (By.XPATH, "//input[@type='radio' and (@id='singlePatient' or contains(following-sibling::label/text(), 'Single'))]"),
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
    
    # Wait for no active AJAX requests (jQuery)
    try:
        WebDriverWait(driver, timeout - (time.time() - start_time)).until(
            lambda d: d.execute_script("return (typeof jQuery === 'undefined' || jQuery.active === 0)")
        )
        logger.info("No active jQuery requests")
    except Exception as e:
        logger.warning(f"Timed out waiting for jQuery: {str(e)}")
    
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

def click_new_request_button(driver):
    """Click the New Request button to clear the form for a new entry"""
    logger.info(" Clicking New Request button to clear form")
    try:
        # Switch to default content first
        driver.switch_to.default_content()
        
        # Take screenshot before clicking New Request
        take_screenshot(driver, "before_new_request")
        
        # Look for the New Request button
        new_request_button = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable(LOCATORS["new_request_button"])
        )
        
        # Click the New Request button
        safe_click(driver, new_request_button, "New Request button")
        logger.info(" Clicked New Request button")
        
        # Wait for the form to reload
        wait_for_page_load(driver, TIMEOUT)
        time.sleep(3)  # Additional wait to ensure form is fully loaded
        
        # Take screenshot after clicking New Request
        take_screenshot(driver, "after_new_request")
        
        # Verify the form is cleared by checking for empty Patient ID field
        try:
            # Switch to iframe 2 to check for Patient ID field
            frames = driver.find_elements(By.TAG_NAME, "iframe")
            if len(frames) >= 2:
                driver.switch_to.frame(frames[1])
                
                # Try to find Patient ID field
                patient_id_field = WebDriverWait(driver, 5).until(
                    EC.presence_of_element_located((By.XPATH, "//input[contains(@aria-labelledby, 'Patient ID')]"))
                )
                
                # Check if field is empty
                if patient_id_field.get_attribute("value") == "":
                    logger.info(" Form successfully cleared")
                else:
                    logger.warning(f" Patient ID field not empty: {patient_id_field.get_attribute('value')}")
                
                # Switch back to default content
                driver.switch_to.default_content()
            else:
                logger.warning(" Could not verify form cleared - not enough iframes")
        except Exception as e:
            logger.warning(f" Could not verify form cleared: {str(e)}")
            driver.switch_to.default_content()
        
        return True
    except Exception as e:
        logger.error(f" Failed to click New Request button: {str(e)}")
        take_screenshot(driver, "new_request_failed")
        
        # Try fallback method - direct refresh
        try:
            logger.info(" Trying fallback - direct page refresh")
            driver.refresh()
            wait_for_page_load(driver, LONG_TIMEOUT)
            logger.info(" Direct refresh completed")
            return True
        except Exception as e:
            logger.error(f" Direct refresh failed: {str(e)}")
            return False

def load_patient_data():
    """Load patient data from CSV file"""
    logger.info(f" Loading patient data from {CSV_FILE_PATH}")
    try:
        
        if CSV_FILE_PATH.startswith("http"):
            import requests
            response = requests.get(CSV_FILE_PATH)
            with open("patient_data_temp.csv", "wb") as f:
                f.write(response.content)
            df = pd.read_csv("patient_data_temp.csv")
        else:
            df = pd.read_csv(CSV_FILE_PATH)
        
        # Print column names to help diagnose issues
        logger.info(f" CSV columns: {list(df.columns)}")
        
        logger.info(f" Successfully loaded {len(df)} patient records")
        return df
    except Exception as e:
        logger.error(f" Failed to load patient data: {str(e)}")
        return None

def autofill_provider(driver, provider_name):
    """Optimized provider field detection and autofill - keeping only what works"""
    logger.info(f" Attempting to autofill Provider with '{provider_name}'...")
    take_screenshot(driver, "before_provider_autofill")
    
    # Wait for form to be fully interactive
    time.sleep(3)
    
    # Check iframes - this worked in the logs
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    logger.info(f" Found {len(frames)} iframes, checking each...")
    
    for i, frame in enumerate(frames):
        try:
            driver.switch_to.frame(frame)
            logger.info(f" Switched to iframe {i+1}")
            
            # Look for provider input in this frame
            try:
                # Try to find the provider input field that worked before
                input_field = WebDriverWait(driver, 5).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "input#provider"))
                )
                logger.info(f"Trying to find provider field with: input#provider")
                
                # First clear any existing values
                try:
                    input_field.clear()
                    time.sleep(0.5)
                except:
                    pass
                
                # Try clicking to focus
                ActionChains(driver).move_to_element(input_field).click().perform()
                time.sleep(0.5)
                
                # Send keys with delay between characters
                for char in provider_name:
                    input_field.send_keys(char)
                    time.sleep(0.1)
                
                time.sleep(1)  # Wait for dropdown
                
                # Select from dropdown
                ActionChains(driver).send_keys(Keys.ARROW_DOWN).perform()
                time.sleep(0.5)
                ActionChains(driver).send_keys(Keys.ENTER).perform()
                time.sleep(1)
                logger.info(" Provider selected from dropdown")
                
                logger.info(f"Successfully filled provider field with '{provider_name}'")
                take_screenshot(driver, "provider_filled")
                return True
            except:
                logger.info(f" No provider input in iframe {i+1}")
                driver.switch_to.default_content()
        except:
            logger.warning(f"Couldn't switch to iframe {i+1}")
            driver.switch_to.default_content()
    
    # If didn't find the provider field
    logger.error("Provider input not found in any iframe")
    take_screenshot(driver, "provider_input_failed")
    return False

def autofill_payer(driver, payer_name):
    """Fill the payer field in iframe 2 with slow typing - using the same approach as provider"""
    logger.info(f" Attempting to autofill Payer with '{payer_name}'...")
    take_screenshot(driver, "before_payer_autofill")
    
    # Make sure we're in the default content first
    driver.switch_to.default_content()
    
    # Wait for form to be fully interactive
    time.sleep(3)
    
    # Check iframes - focus on iframe 2 which works for provider
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    logger.info(f" Found {len(frames)} iframes, focusing on iframe 2...")
    
    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])  # Switch directly to iframe 2 (index 1)
            logger.info(" Switched to iframe 2")
            
            # Look for payer input in this frame
            try:
                # Try to find the payer input field 
                input_field = WebDriverWait(driver, 5).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "input#payer"))
                )
                logger.info(f"Found payer field with: input#payer")
                
                # First clear any existing values
                try:
                    input_field.clear()
                    time.sleep(0.5)
                except:
                    pass
                
                # Try clicking to focus
                ActionChains(driver).move_to_element(input_field).click().perform()
                time.sleep(0.5)
                
                # Send keys with delay between characters
                for char in payer_name:
                    input_field.send_keys(char)
                    time.sleep(0.1)
                
                time.sleep(1)  # Wait for dropdown
                
                #  Directly click on the first option with exact text "HUMANA"
                try:
                    # Look specifically for the option with exact text "HUMANA" 
                    first_option = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, "//div[text()='HUMANA' and not(contains(text(), 'LONG'))]"))
                    )
                    logger.info(" Found the exact HUMANA option")
                    
                    # Click the first option directly
                    safe_click(driver, first_option, "HUMANA option")
                    logger.info(" Clicked on the exact HUMANA option")
                    
                    time.sleep(1)
                except Exception as e:
                    logger.warning(f" Could not find exact HUMANA option: {str(e)}")
                    
                    # Fallback: Try to click the first item in the dropdown
                    try:
                        logger.info(" Trying to click the first dropdown item")
                        first_item = driver.find_element(By.XPATH, "(//div[contains(@class, 'dropdown-item') or contains(@class, 'option') or @role='option'])[1]")
                        safe_click(driver, first_item, "First dropdown item")
                        logger.info(" Clicked first dropdown item")
                    except Exception as e:
                        logger.warning(f" Could not click first dropdown item: {str(e)}")
                        
                        #  Use keyboard navigation but press DOWN only once
                        logger.info(" Using keyboard navigation as last resort")
                        ActionChains(driver).send_keys(Keys.DOWN).perform()
                        time.sleep(0.5)
                        ActionChains(driver).send_keys(Keys.ENTER).perform()
                        logger.info(" Used keyboard to select first option")
                
                logger.info(f"Successfully filled payer field with '{payer_name}'")
                take_screenshot(driver, "payer_filled")
                
                # Switch back to default content
                driver.switch_to.default_content()
                return True
            except Exception as e:
                logger.warning(f" Error with input#payer: {str(e)}")
                
                # Try alternative selectors if the first one fails
                try:
                    logger.info(" Trying alternative selectors for payer field")
                    
                    # Try various selectors that might work
                    payer_selectors = [
                        "input[name='payer']",
                        "input[id*='payer']",
                        "input[aria-label*='Payer']",
                        "input[placeholder*='Payer']",
                        "input.payer-input",
                        "input[role='combobox']"
                    ]
                    
                    for selector in payer_selectors:
                        try:
                            input_field = driver.find_element(By.CSS_SELECTOR, selector)
                            logger.info(f" Found payer field with selector: {selector}")
                            
                            # Clear field
                            input_field.clear()
                            time.sleep(0.5)
                            
                            # Click to focus
                            ActionChains(driver).move_to_element(input_field).click().perform()
                            time.sleep(0.5)
                            
                            # Send keys with delay
                            for char in payer_name:
                                input_field.send_keys(char)
                                time.sleep(0.1)
                            
                            time.sleep(1)  # Wait for dropdown
                            
                            # Try to click on the exact HUMANA option
                            try:
                                first_option = WebDriverWait(driver, 5).until(
                                    EC.element_to_be_clickable((By.XPATH, "//div[text()='HUMANA' and not(contains(text(), 'LONG'))]"))
                                )
                                safe_click(driver, first_option, "HUMANA option (alternative)")
                                logger.info(" Clicked on the exact HUMANA option (alternative)")
                            except:
                                # Try to click the first item in the dropdown
                                try:
                                    first_item = driver.find_element(By.XPATH, "(//div[contains(@class, 'dropdown-item') or contains(@class, 'option') or @role='option'])[1]")
                                    safe_click(driver, first_item, "First dropdown item (alternative)")
                                except:
                                    # Use keyboard navigation but press DOWN only once
                                    ActionChains(driver).send_keys(Keys.DOWN).perform()
                                    time.sleep(0.5)
                                    ActionChains(driver).send_keys(Keys.ENTER).perform()
                            
                            logger.info(f" Successfully filled payer field with '{payer_name}' (alternative)")
                            take_screenshot(driver, "payer_filled_alternative")
                            
                            # Switch back to default content
                            driver.switch_to.default_content()
                            return True
                        except:
                            continue
                    
                    # If none of the selectors worked
                    logger.warning(" None of the alternative selectors worked")
                except Exception as e:
                    logger.warning(f" Alternative selectors approach failed: {str(e)}")
                
                # try to find any input that looks like a dropdown/combobox
                try:
                    logger.info(" Trying to find any combobox input as last resort")
                    
                    # Find all inputs that might be comboboxes
                    inputs = driver.find_elements(By.CSS_SELECTOR, "input[role='combobox'], input.form-control")
                    
                    if inputs:
                        # Try each input that doesn't seem to be for provider
                        for input_field in inputs:
                            try:
                                # Check if this might be the provider field (skip if it is)
                                field_id = input_field.get_attribute("id") or ""
                                field_name = input_field.get_attribute("name") or ""
                                field_label = input_field.get_attribute("aria-label") or ""
                                
                                if "provider" in field_id.lower() or "provider" in field_name.lower() or "provider" in field_label.lower():
                                    logger.info(f" Skipping field that appears to be for provider: {field_id or field_name or field_label}")
                                    continue
                                
                                # Try this field
                                logger.info(f" Trying potential payer field: {field_id or field_name or field_label}")
                                
                                # Clear field
                                input_field.clear()
                                time.sleep(0.5)
                                
                                # Click to focus
                                ActionChains(driver).move_to_element(input_field).click().perform()
                                time.sleep(0.5)
                                
                                # Send keys with delay
                                for char in payer_name:
                                    input_field.send_keys(char)
                                    time.sleep(0.1)
                                
                                time.sleep(1)  # Wait for dropdown
                                
                                # Try to click on the exact HUMANA option
                                try:
                                    first_option = WebDriverWait(driver, 5).until(
                                        EC.element_to_be_clickable((By.XPATH, "//div[text()='HUMANA' and not(contains(text(), 'LONG'))]"))
                                    )
                                    safe_click(driver, first_option, "HUMANA option (last resort)")
                                    logger.info(" Clicked on the exact HUMANA option (last resort)")
                                except:
                                    # Try to click the first item in the dropdown
                                    try:
                                        first_item = driver.find_element(By.XPATH, "(//div[contains(@class, 'dropdown-item') or contains(@class, 'option') or @role='option'])[1]")
                                        safe_click(driver, first_item, "First dropdown item (last resort)")
                                    except:
                                        # Use keyboard navigation 
                                        ActionChains(driver).send_keys(Keys.DOWN).perform()
                                        time.sleep(0.5)
                                        ActionChains(driver).send_keys(Keys.ENTER).perform()
                                
                                logger.info(f" Successfully filled potential payer field with '{payer_name}'")
                                take_screenshot(driver, "payer_filled_last_resort")
                                
                                # Switch back to default content
                                driver.switch_to.default_content()
                                return True
                            except:
                                continue
                    
                    logger.warning(" Could not find any suitable combobox inputs")
                except Exception as e:
                    logger.warning(f" Last resort approach failed: {str(e)}")
                
                driver.switch_to.default_content()
        except Exception as e:
            logger.error(f" Error in iframe 2: {str(e)}")
            driver.switch_to.default_content()
    else:
        logger.error(f" Not enough iframes found. Found only {len(frames)} iframes.")
    
    
    logger.error(" Payer input not found in iframe 2")
    take_screenshot(driver, "payer_input_failed")
    return False

def fill_patient_data(driver, patient_id, dob):
    """Fill in patient ID and date of birth in the Patient Information section"""
    logger.info(f" Attempting to fill patient data: ID={patient_id}, DOB={dob}")
    take_screenshot(driver, "before_patient_data_fill")
    
    # Make sure we're in the default content first
    driver.switch_to.default_content()
    
    
    try:
        search_fields = driver.find_elements(By.XPATH, "//input[@type='search' or contains(@class, 'search') or @placeholder='Search']")
        for field in search_fields:
            logger.info(f" Identified search field to AVOID: {field.get_attribute('id') or 'no-id'}")
            # Mark this field visually in screenshots to confirm we're avoiding it
            driver.execute_script("arguments[0].style.border='3px solid red'", field)
            time.sleep(0.5)
            driver.execute_script("arguments[0].style.border=''", field)
    except Exception as e:
        logger.warning(f"Could not identify search fields to avoid: {str(e)}")
    
    # Try to select Single Patient radio button if it exists
    try:
        logger.info(" Looking for Single Patient radio button")
        single_patient_options = [
            (By.XPATH, "//input[@type='radio' and (@id='singlePatient' or contains(following-sibling::label/text(), 'Single'))]"),
            (By.XPATH, "//label[contains(text(), 'Single Patient')]"),
            (By.XPATH, "//div[contains(text(), 'Single Patient')]")
        ]
        
        for locator in single_patient_options:
            try:
                single_patient_element = WebDriverWait(driver, 5).until(
                    EC.presence_of_element_located(locator)
                )
                if safe_click(driver, single_patient_element, "Single Patient option"):
                    logger.info(" Selected Single Patient option")
                    time.sleep(1)
                    break
            except:
                continue
    except Exception as e:
        logger.warning(f" Could not find Single Patient option: {str(e)}")
    
    # Directly switch to iframe 2 as per logs
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])  # Switch to iframe 2 (index 1)
            logger.info(" Switched to iframe 2")
            take_screenshot(driver, "patient_iframe_2")
            
            # --- Enhanced Logic to Find ONLY the Patient ID field ---
            patient_id_field = None
            
            # Step 1: Try direct XPath with ID from screenshot
            try:
                logger.info(" Trying to find Patient ID field by ID attribute")
                patient_id_field = driver.find_element(By.CSS_SELECTOR, "input#1275f9a7-d3d4-4ab3-ab49-ddf85091c90d")
                logger.info(" Found Patient ID field by ID attribute")
            except:
                logger.warning(" Could not find Patient ID field by ID attribute")
            
            # Step 2: Try by class and attributes from screenshot
            if not patient_id_field:
                try:
                    logger.info(" Trying to find Patient ID field by class and attributes")
                    patient_id_field = driver.find_element(By.CSS_SELECTOR, "input.is-touched.av-invalid.is-invalid.form-control")
                    logger.info(" Found Patient ID field by class and attributes")
                except:
                    logger.warning(" Could not find Patient ID field by class and attributes")
            
            # Step 3: Try JavaScript to find the field by its visual position
            if not patient_id_field:
                try:
                    logger.info(" Using JavaScript to find the Patient ID field by position")
                    patient_id_field = driver.execute_script("""
                        // Find all input fields
                        var inputs = document.querySelectorAll('input[type="text"]');
                        
                        // Look for the input field that's near a label with "Patient ID"
                        for (let input of inputs) {
                            // Check if this input has an error message about "Please enter a valid Patient ID"
                            let parentDiv = input.closest('div');
                            if (parentDiv) {
                                let errorMsg = parentDiv.querySelector('.invalid-feedback');
                                if (errorMsg && errorMsg.textContent.includes('Patient ID')) {
                                    return input;
                                }
                            }
                            
                            // Check if this input is near a label with "Patient ID"
                            let nearbyText = input.parentElement.textContent || '';
                            if (nearbyText.includes('Patient ID')) {
                                return input;
                            }
                        }
                        
                        // If still not found, look for the input with red border or error styling
                        for (let input of inputs) {
                            let computedStyle = window.getComputedStyle(input);
                            if (computedStyle.borderColor.includes('255') || // Red in RGB
                                input.classList.contains('is-invalid') || 
                                input.classList.contains('av-invalid')) {
                                return input;
                            }
                        }
                        
                        return null;
                    """)
                    
                    if patient_id_field:
                        logger.info(" Found Patient ID field using JavaScript position detection")
                    else:
                        logger.warning(" JavaScript couldn't find the Patient ID field")
                except Exception as e:
                    logger.error(f" JavaScript approach failed: {str(e)}")
            
            # Step 4: try to find by XPath using the exact structure from screenshot
            if not patient_id_field:
                try:
                    logger.info(" Trying last resort XPath for Patient ID field")
                    patient_id_field = driver.find_element(By.XPATH, 
                        "//label[contains(@for, '1275f9a7-d3d4-4ab3-ab49-ddf85091c90d')]/following::input[1]")
                    logger.info(" Found Patient ID field with last resort XPath")
                except:
                    logger.error(" Could not find the Patient ID field with XPath")
            
            # If we found the Patient ID field, fill it
            if patient_id_field:
                try:
                    # Highlight the field to confirm in screenshots
                    driver.execute_script("arguments[0].style.border='5px solid green'", patient_id_field)
                    time.sleep(1)
                    
                    # Clear field first
                    patient_id_field.clear()
                    time.sleep(0.5)
                    
                    # Click to focus
                    ActionChains(driver).move_to_element(patient_id_field).click().perform()
                    time.sleep(0.5)
                    
                    # Send keys with delay
                    for char in patient_id:
                        patient_id_field.send_keys(char)
                        time.sleep(0.1)
                    
                    logger.info(f" Filled Patient ID: {patient_id}")
                    take_screenshot(driver, "patient_id_filled")
                except Exception as e:
                    logger.error(f"Error filling Patient ID field: {str(e)}")
            else:
                logger.error(" Could not find the Patient ID field with any strategy")
            
            # Look for the Date of Birth field
            try:
                
                dob_field = WebDriverWait(driver, 5).until(
                    EC.presence_of_element_located((By.XPATH, "//input[contains(@placeholder, 'mm/dd/yyyy') or contains(@aria-label, 'Date of Birth') or contains(@id, 'dateOfBirth')]"))
                )
                logger.info(" Found Date of Birth field")
                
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
                
                logger.info(f" Filled DOB: {dob}")
            except Exception as e:
                logger.error(f" Failed to fill DOB: {str(e)}")
            
            take_screenshot(driver, "patient_data_filled")
            logger.info(" Successfully filled patient data")
            return True
        except Exception as e:
            logger.error(f" Error in iframe 2: {str(e)}")
            driver.switch_to.default_content()
    else:
        logger.error(f" Not enough iframes found. Found only {len(frames)} iframes.")
    
    return False

def fill_benefit_service_type(driver, service_type):
    """Fill in the Benefit/Service Type field in iframe 2 and select from dropdown"""
    # Extract the service type name and code if in format "Name - Code"
    service_parts = service_type.split(" - ")
    service_name = service_parts[0]  # e.g., "Dental Care"
    service_code = service_parts[1] if len(service_parts) > 1 else ""  # e.g., "35"
    
    logger.info(f" Attempting to fill Benefit/Service Type with '{service_name}' (code: {service_code})")
    take_screenshot(driver, "before_benefit_service_type")
    
    # Make sure we're in the default content first
    driver.switch_to.default_content()

    
    try:
        search_box = driver.find_element(By.XPATH, "//input[@placeholder='Chemotherapy' or contains(@class, 'search-input')]")
        if search_box:
            logger.warning(" Found search box at top - will avoid this element")
            # Mark this visually in screenshots
            driver.execute_script("arguments[0].style.border='3px solid red'", search_box)
            time.sleep(0.5)
    except:
        pass
    
    # Switch to iframe 2 
    frames = driver.find_elements(By.TAG_NAME, "iframe")
    if len(frames) >= 2:
        try:
            driver.switch_to.frame(frames[1])  # Switch to iframe 2 (index 1)
            logger.info(" Switched to iframe 2")
            take_screenshot(driver, "benefit_service_iframe_2")
            
            
            # Look for the field with the label "Benefit / Service Type"
            try:
                logger.info(" Looking for Benefit/Service Type field by specific selectors")
                
                # First look for the label with "serviceType" id
                service_type_label = driver.find_element(By.XPATH, "//label[@id='servicetype-label' or @for='serviceType']")
                logger.info(" Found the Service Type label")
                
                # 
                service_type_container = driver.find_element(By.XPATH, 
                    "//label[@id='servicetype-label' or @for='serviceType']/following::div[contains(@class, 'av-select')]")
                logger.info(" Found the Service Type container")
                
                # Find the input field inside this container
                
                service_type_field = driver.find_element(By.XPATH, 
                    "//label[contains(@for, 'serviceType') or contains(text(), 'Benefit') or contains(text(), 'Service Type')]/following::div[contains(@class, 'av-select')]//input")
                logger.info(" Found the Service Type input field")
                
                # Highlight the field to confirm in screenshots
                driver.execute_script("arguments[0].style.border='5px solid green'", service_type_field)
                time.sleep(1)
                
                # Clear field first
                service_type_field.clear()
                time.sleep(0.5)
                
                # Click to focus
                ActionChains(driver).move_to_element(service_type_field).click().perform()
                time.sleep(0.5)
                
                # Send keys with delay - SLOW TYPING 
                for char in service_name:
                    service_type_field.send_keys(char)
                    time.sleep(0.3)  # Slower typing (300ms between characters)
                
                logger.info(f" Slowly typed '{service_name}' in Benefit/Service Type field")
                take_screenshot(driver, "benefit_type_entered")
                
                # Wait for dropdown to appear
                time.sleep(2)
                
                # Try to select the option from dropdown
                try:
                    # Look for the specific option in the dropdown
                    option = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, 
                            f"//div[contains(text(), '{service_type}')]"))
                    )
                    
                    # Click the option
                    safe_click(driver, option, f"Option '{service_type}'")
                    logger.info(f" Selected '{service_type}' from dropdown")
                    time.sleep(1)
                except Exception as e:
                    logger.error(f" Failed to select from dropdown: {str(e)}")
                    
                    # Fallback: try using keyboard navigation
                    logger.info(" Trying keyboard navigation to select option")
                    ActionChains(driver).send_keys(Keys.ARROW_DOWN).perform()
                    time.sleep(0.5)
                    ActionChains(driver).send_keys(Keys.ENTER).perform()
                    time.sleep(1)
                    logger.info(" Used keyboard to select option")
                
                # Look for and click the Submit button
                try:
                    # Based on the screenshot, target the blue Submit button
                    submit_button = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, 
                            "//button[@type='submit' and contains(@class, 'MuiButton-containedPrimary') and contains(text(), 'Submit')]"))
                    )
                    
                    # Highlight the button
                    driver.execute_script("arguments[0].style.border='5px solid blue'", submit_button)
                    time.sleep(1)
                    
                    # Click the Submit button
                    safe_click(driver, submit_button, "Submit button")
                    logger.info(" Clicked Submit button")
                    time.sleep(2)
                    take_screenshot(driver, "after_submit_click")
                    
                    #  Switch back to default content before clicking New Request
                    driver.switch_to.default_content()
                    logger.info(" Switched back to default content after Submit")
                    
                    # Wait for submission to finish - look for multiple possible indicators
                    submission_confirmed = False
                    possible_indicators = [
                        "//div[contains(text(), 'Transaction ID')]",
                        "//div[contains(text(), 'Eligibility & Benefits')]",
                        "//div[contains(@class, 'alert') or contains(@class, 'message')]",
                        "//div[contains(text(), 'Provider Information')]",
                        "//div[contains(text(), 'Invalid/Missing')]"
                    ]

                    for indicator in possible_indicators:
                        try:
                            WebDriverWait(driver, 10).until(
                                EC.presence_of_element_located((By.XPATH, indicator))
                            )
                            logger.info(f" Submission confirmation detected via: {indicator}")
                            submission_confirmed = True
                            break
                        except:
                            continue

                    if not submission_confirmed:
                        logger.warning(" Could not detect any submission confirmation indicators, continuing anyway")
                    
                    # Wait a moment for any post-submit processing
                    time.sleep(3)
                    
                    #  Click New Request button to clear the form for the next entry
                    logger.info(" Clicking New Request button to clear form for next entry")
                    if click_new_request_button(driver):
                        logger.info(" Successfully cleared form for next entry")
                    else:
                        logger.error(" Failed to clear form for next entry")
                        return False
                    
                    return True
                except Exception as e:
                    logger.error(f" Failed to click Submit button: {str(e)}")
                    take_screenshot(driver, "submit_button_not_found")
            except Exception as e:
                logger.error(f" Error finding or filling Benefit/Service Type field: {str(e)}")
                
                # Fallback method using more generic selectors
                logger.info(" Trying fallback method to find Service Type field")
                try:
                    # Look for the Service Information section first
                    service_info_section = driver.find_element(By.XPATH, 
                        "//div[contains(text(), 'Service Information')]")
                    logger.info(" Found Service Information section")
                    
                    # Find the select element in the Service Information section
                    service_type_select = driver.find_element(By.XPATH, 
                        "//div[contains(text(), 'Service Information')]/following::div[contains(@class, 'av-select')]//input")
                    
                    # Highlight the field
                    driver.execute_script("arguments[0].style.border='5px solid green'", service_type_select)
                    time.sleep(1)
                    
                    # Clear and click
                    service_type_select.clear()
                    ActionChains(driver).move_to_element(service_type_select).click().perform()
                    time.sleep(0.5)
                    
                    # Slow typing
                    for char in service_name:
                        service_type_select.send_keys(char)
                        time.sleep(0.3)
                    
                    logger.info(f" Typed '{service_name}' in Service Type field (fallback method)")
                    time.sleep(2)
                    
                    # Try to select from dropdown
                    ActionChains(driver).send_keys(Keys.ARROW_DOWN).perform()
                    time.sleep(0.5)
                    ActionChains(driver).send_keys(Keys.ENTER).perform()
                    time.sleep(1)
                    
                    # Find and click Submit button
                    submit_button = driver.find_element(By.XPATH, 
                        "//button[@type='submit' and contains(text(), 'Submit')]")
                    safe_click(driver, submit_button, "Submit button (fallback)")
                    logger.info(" Clicked Submit button (fallback)")
                    time.sleep(2)
                    
                    #  Switch back to default content before clicking New Request
                    driver.switch_to.default_content()
                    logger.info(" Switched back to default content after Submit (fallback)")
                    
                    # Wait for submission to finish
                    time.sleep(3)
                    
                    #  Click New Request button to clear the form for the next entry
                    logger.info(" Clicking New Request button to clear form for next entry (fallback)")
                    if click_new_request_button(driver):
                        logger.info(" Successfully cleared form for next entry (fallback)")
                    else:
                        logger.error(" Failed to clear form for next entry (fallback)")
                        return False
                    
                    return True
                except Exception as e:
                    logger.error(f" Fallback method also failed: {str(e)}")
        except Exception as e:
            logger.error(f" Error in iframe 2: {str(e)}")
            driver.switch_to.default_content()
    else:
        logger.error(f" Not enough iframes found. Found only {len(frames)} iframes.")
    
    #  try to click New Request anyway
    try:
        driver.switch_to.default_content()
        click_new_request_button(driver)
    except:
        pass
    
    return False

def process_patient_record(driver, provider_name, patient_id, dob, service_type, payer_name):
    """Process a single patient record"""
    logger.info(f"\n===== Processing patient: {patient_id} =====")
    
    # Step 1: Fill in the payer field 
    logger.info("\n Step 1: Filling in payer information")
    if not autofill_payer(driver, payer_name):
        logger.error(f" Failed to fill payer information for {patient_id}")
        return False
    
    # Step 2: Fill in the provider field 
    logger.info("\n Step 2: Filling in provider information")
    if not autofill_provider(driver, provider_name):
        logger.error(f" Failed to fill provider information for {patient_id}")
        return False
    
    # Step 3: Fill in patient data 
    logger.info("\n Step 3: Filling in patient data")
    if not fill_patient_data(driver, patient_id, dob):
        logger.error(f" Failed to fill patient data for {patient_id}")
        return False
    
    # Step 4: Fill in Benefit/Service Type and submit 
    logger.info("\n Step 4: Filling in Benefit/Service Type and submitting")
    if not fill_benefit_service_type(driver, service_type):
        logger.error(f" Failed to fill Benefit/Service Type or submit for {patient_id}")
        return False
    
    logger.info(f" Successfully processed patient: {patient_id}")
    return True

# ===============================
# MAIN EXECUTION
# ===============================
def main():
    logger.info(" Starting Availity Provider Autofill Script")
    
    # Load patient data from CSV
    patient_data = load_patient_data()
    if patient_data is None or len(patient_data) == 0:
        logger.error(" No patient data found. Exiting.")
        return
    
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
        logger.info(" Chrome driver initialized successfully")
    except Exception as e:
        logger.error(f" Failed to initialize Chrome driver: {str(e)}")
        logger.error(" Make sure chromedriver is in the correct location and matches your Chrome version")
        return
    
    try:
        # Step 1: Navigate to Availity
        logger.info("\n Step 1: Navigating to Availity")
        navigate_to_url(driver, "https://www.availity.com/", "Availity homepage")
        
        # Handle cookie popup if present
        try:
            cookie_btn = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable(LOCATORS["cookie_button"])
            )
            cookie_btn.click()
            logger.info(" Accepted cookies")
        except:
            logger.info(" No cookie popup or already accepted")
        
        # Step 2: Click on Login link
        logger.info("\n Step 2: Clicking on Essentials Login")
        driver.execute_script("window.scrollTo(0, 0);")
        login_link = wait_for_and_find_element(driver, LOCATORS["login_link"], "login link")
        if not login_link:
            logger.error(" Could not find login link")
            return
        
        if not safe_click(driver, login_link, "Essentials Login link"):
            logger.error(" Failed to click login link")
            return
        
        # Wait for login page to load
        wait_for_page_load(driver)
        
        # Step 3: Login with credentials
        logger.info("\n Step 3: Entering login credentials")
        username_field = wait_for_and_find_element(driver, LOCATORS["username_input"], "username field")
        password_field = wait_for_and_find_element(driver, LOCATORS["password_input"], "password field")
        sign_in_button = wait_for_and_find_element(driver, LOCATORS["sign_in_button"], "sign in button")
        
        if not all([username_field, password_field, sign_in_button]):
            logger.error(" Login form elements not found")
            return
        
        try:
            username_field.clear()
            username_field.send_keys(EMAIL)
            password_field.clear()
            password_field.send_keys(PASSWORD)
            
            if not safe_click(driver, sign_in_button, "Sign In button"):
                logger.error(" Failed to click Sign In button")
                return
                
            logger.info(" Login form submitted")
        except Exception as e:
            logger.error(f" Login failed: {str(e)}")
            take_screenshot(driver, "login_failed")
            return
        
        # Step 4: Handle 2FA selection
        logger.info("\n Step 4: Setting up 2FA")
        try:
            sms_option = WebDriverWait(driver, TIMEOUT).until(
                EC.presence_of_element_located(LOCATORS["sms_option"])
            )
            
            if not safe_click(driver, sms_option, "SMS option"):
                logger.warning(" Failed to click SMS option, trying to continue anyway")
            
            continue_button = WebDriverWait(driver, TIMEOUT).until(
                EC.element_to_be_clickable(LOCATORS["continue_button"])
            )
            
            if not safe_click(driver, continue_button, "Continue button"):
                logger.error(" Failed to click Continue button")
                return
                
            logger.info(" Submitted 2FA method")
        except Exception as e:
            logger.warning(f" 2FA method selection failed: {str(e)}")
            logger.warning("Continuing anyway - 2FA screens may vary")
        
        # Step 5: Manual 2FA entry - Automated detection
        logger.info("\n Step 5: Waiting for manual 2FA entry")
        logger.info(" MANUAL 2FA REQUIRED")
        logger.info("="*70)
        logger.info(" 1. Check your phone for the verification code")
        logger.info(" 2. Enter the code in the browser")
        logger.info("  3. Click Continue in the browser")
        logger.info(" 4. The automation will continue automatically after Continue is clicked")
        logger.info("="*70)

        # Store initial page state to detect changes
        initial_url = driver.current_url
        initial_source_length = len(driver.page_source)
        initial_title = driver.title

        logger.info(f" Initial URL: {initial_url}")
        logger.info(f" Initial Title: {initial_title}")

        # Function to check if page has changed significantly
        def page_has_changed():
            try:
                current_url = driver.current_url
                current_source_length = len(driver.page_source)
                current_title = driver.title
                
                # Check if URL has changed
                if current_url != initial_url:
                    logger.info(f"  URL changed from {initial_url} to {current_url}")
                    return True
                
                # Check if title has changed
                if current_title != initial_title:
                    logger.info(f"  Page title changed from '{initial_title}' to '{current_title}'")
                    return True
                
                # Check if page source length has changed significantly (>15%)
                source_diff_percent = abs(current_source_length - initial_source_length) / initial_source_length * 100
                if source_diff_percent > 15:
                    logger.info(f"  Page source changed by {source_diff_percent:.2f}%")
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
                    logger.info("  2FA elements no longer present on page")
                    return True
                
                return False
            except Exception as e:
                logger.debug(f" Error checking page changes: {str(e)}")
                return False

        # Wait for page to change after user manually completes 2FA
        max_wait_time = 300  # 5 minutes
        poll_interval = 3  # Check every 3 seconds
        start_time = time.time()

        logger.info("  Monitoring page for changes after 2FA completion...")

        while time.time() - start_time < max_wait_time:
            if page_has_changed():
                logger.info("  Detected page change after 2FA completion!")
                break
            
            # Show progress every 30 seconds
            elapsed = time.time() - start_time
            if int(elapsed) % 30 == 0 and elapsed > 0:
                remaining = max_wait_time - elapsed
                logger.info(f" ⏳ Still waiting for 2FA completion... {remaining:.0f} seconds remaining")
            
            time.sleep(poll_interval)
        else:
            logger.warning("  Timeout waiting for 2FA completion, continuing anyway...")

        # Take screenshot after 2FA completion
        take_screenshot(driver, "after_2fa_completion")

        # Wait a bit more for page to stabilize
        time.sleep(3)
        wait_for_page_load(driver)

        # Check for final Continue button
        try:
            final_continue = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "//button[text()='Continue']"))
            )
            safe_click(driver, final_continue, "final Continue button")
            logger.info(" Clicked final Continue")
        except Exception as e:
            logger.info(f" No final Continue button found or needed: {str(e)}")

        logger.info("  2FA process completed!")
        
        
        # Step 6: Wait for dashboard to load
        logger.info("\n Step 6: Waiting for dashboard to load")
        wait_for_page_load(driver, LONG_TIMEOUT)
        logger.info(f" Current URL: {driver.current_url}")
        take_screenshot(driver, "dashboard")
        
        # Step 7: Navigate to Patient Registration
        logger.info("\n Step 7: Navigating to Patient Registration")
        patient_reg_element = wait_for_and_find_element(
            driver, LOCATORS["patient_registration"], "Patient Registration", TIMEOUT
        )
        
        if not patient_reg_element:
            logger.error(" Could not find Patient Registration link")
            return
        
        # Hover and click
        ActionChains(driver).move_to_element(patient_reg_element).perform()
        logger.info(" Hovered over Patient Registration")
        time.sleep(2)
        
        if safe_click(driver, patient_reg_element, "Patient Registration"):
            logger.info(" Clicked on Patient Registration")
            time.sleep(3)
            wait_for_page_load(driver)
            take_screenshot(driver, "after_patient_reg_click")
            
            # Step 8: Click on Eligibility and Benefits Inquiry
            logger.info("\n Step 8: Looking for Eligibility and Benefits Inquiry")
            eligibility_element = wait_for_and_find_element(
                driver, LOCATORS["eligibility_inquiry"], "Eligibility and Benefits Inquiry", TIMEOUT
            )
            
            if not eligibility_element:
                logger.error(" Could not find Eligibility and Benefits Inquiry")
                return
            
            if safe_click(driver, eligibility_element, "Eligibility and Benefits Inquiry"):
                logger.info(" Clicked on Eligibility and Benefits Inquiry")
                time.sleep(3)
                wait_for_page_load(driver, LONG_TIMEOUT)
                take_screenshot(driver, "eligibility_form")
                
                # Step 9: Process each patient record
                logger.info("\n Step 9: Processing patient records")

                for index, row in patient_data.iterrows():
                    provider_name = row["Provider Name"]
                    patient_id = str(row["Patient ID"])
                    dob = row["Date of Birth"]
                    
                    # Try different possible column names for service type
                    service_type_column = None
                    for possible_name in ["Benefits/Service Type", "Benefit/Service Type", "Service Type", "Benefit Type"]:
                        if possible_name in row:
                            service_type_column = possible_name
                            break
                    
                    if service_type_column:
                        service_type = row[service_type_column]
                    else:
                        # Default value if column not found
                        logger.warning(f" Service type column not found. Using default value.")
                        service_type = "Health Benefit Plan Coverage - 30"
                    
                    payer_name = row["Payer"]  # This matches your CSV column header
                    
                    logger.info(f"\n Processing record {index+1}/{len(patient_data)}")
                    logger.info(f" Payer: {payer_name}, Provider: {provider_name}, Patient ID: {patient_id}, DOB: {dob}, Service: {service_type}")
                    
                    # Process this patient record with payer information
                    success = process_patient_record(driver, provider_name, patient_id, dob, service_type, payer_name)
                    
                    if not success:
                        logger.error(f" Failed to process record {index+1}, but continuing with next record")
                        # Try to click New Request
                        if not click_new_request_button(driver):
                            logger.error(" Failed to click New Request after error, stopping processing")
                            break
                
                logger.info("\n Completed processing all patient records")
            else:
                logger.error(" Failed to click on Eligibility and Benefits Inquiry")
        else:
            logger.error("Failed to click on Patient Registration")
    except Exception as e:
        logger.error(f" Unexpected error: {str(e)}")
        logger.error(traceback.format_exc())
        take_screenshot(driver, "unexpected_error")
    
    logger.info("\n Script execution completed. Browser will remain open for inspection.")
    input("Press Enter to close the browser and exit...")
    driver.quit()

if __name__ == "__main__":
    main()
