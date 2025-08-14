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

# ===============================
# SETUP LOGGING
# ===============================
os.makedirs("logs", exist_ok=True)
os.makedirs("screenshots", exist_ok=True)

log_filename = f"logs/evicore_rpa_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_filename),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("evicore_rpa_bot")

# ===============================
# CONFIGURATION
# ===============================
TIMEOUT = 20
LONG_TIMEOUT = 60

# ===============================
# HARDCODED CREDENTIALS FOR EVICORE
# ===============================
USERNAME = "michelleprabhu"
PASSWORD = "Michelle2026#"
TARGET_NPI = "1871523787"
TARGET_INSURER = "CIGNA"
TARGET_ADDRESS = "7972 W JEFFERSON BLVD"
TARGET_CONTACT_PHONE = "9373695969"
TARGET_FAX_NUMBER = "2604592779"

# ===============================
# CSV DATA HANDLING
# ===============================
def load_csv_data(csv_file_path):
    """Load data from CSV file"""
    try:
        with open(csv_file_path, 'r') as file:
            reader = csv.DictReader(file)
            rows = list(reader)
            logger.info(f"Successfully loaded {len(rows)} rows from CSV file")
            return rows
    except Exception as e:
        logger.error(f"Failed to load CSV file: {str(e)}")
        return []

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
    """Enhanced page load waiting with multiple checks"""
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
    """Safely click an element using multiple methods with retry logic"""
    logger.info(f"Attempting to click {description}...")
    
    # First scroll to the element and wait for it to be clickable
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

def login_to_evicore(driver):
    """Login to EviCore portal - first click nav Login button, then fill form in iframe"""
    logger.info("Starting EviCore login process...")
    
    try:
        # Wait for page to be fully loaded
        time.sleep(3)
        take_screenshot(driver, "before_login_attempt")
        
        # ===== STEP 1: CLICK LOGIN BUTTON IN TOP NAVIGATION =====
        logger.info("Step 1: Looking for Login button in top navigation...")
        
        # Multiple selectors for the top navigation Login button
        nav_login_selectors = [
            "button:contains('Login')",  # jQuery-style (won't work in CSS)
            "a[href*='login']",
            "button[aria-label*='Login']",
            "a:contains('Login')",  # jQuery-style (won't work in CSS)
            ".menu-link:contains('Login')",  # jQuery-style (won't work in CSS)
        ]
        
        # Use JavaScript to find the navigation Login button
        nav_login_button = driver.execute_script("""
            // Look for Login button in navigation area
            var navElements = document.querySelectorAll('nav a, nav button, header a, header button, .navigation a, .navigation button, .menu a, .menu button');
            for (let element of navElements) {
                var text = (element.textContent || element.innerText || '').trim().toLowerCase();
                if (text === 'login' || text.includes('login')) {
                    return element;
                }
            }
            
            // Look for any element with Login text in top area
            var allElements = document.querySelectorAll('a, button');
            for (let element of allElements) {
                var text = (element.textContent || element.innerText || '').trim().toLowerCase();
                var rect = element.getBoundingClientRect();
                // Check if element is in top portion of page and contains 'login'
                if (text === 'login' && rect.top < 200) {
                    return element;
                }
            }
            
            return null;
        """)
        
        if not nav_login_button:
            logger.error("Could not find Login button in top navigation")
            return False
        
        # Highlight the navigation Login button
        driver.execute_script("""
            arguments[0].style.border='5px solid magenta';
            arguments[0].style.backgroundColor='yellow';
            arguments[0].style.boxShadow='0 0 15px magenta';
            arguments[0].style.transform='scale(1.2)';
        """, nav_login_button)
        take_screenshot(driver, "nav_login_button_found")
        
        # Click the navigation Login button
        logger.info("Clicking Login button in top navigation...")
        try:
            # Method 1: JavaScript click
            driver.execute_script("arguments[0].click();", nav_login_button)
            logger.info("Clicked navigation Login button with JavaScript")
        except:
            try:
                # Method 2: ActionChains click
                ActionChains(driver).move_to_element(nav_login_button).click().perform()
                logger.info("Clicked navigation Login button with ActionChains")
            except:
                try:
                    # Method 3: Direct click
                    nav_login_button.click()
                    logger.info("Clicked navigation Login button directly")
                except Exception as e:
                    logger.error(f"Failed to click navigation Login button: {str(e)}")
                    return False
        
        # Wait for login modal to appear
        time.sleep(3)
        take_screenshot(driver, "after_nav_login_click")
        
        # ===== STEP 2: PROCEED WITH IFRAME LOGIN =====
        logger.info("Step 2: Proceeding with iframe login process...")
        
        # Get all iframes (should now include the login modal iframe)
        frames = driver.find_elements(By.TAG_NAME, "iframe")
        logger.info(f"Found {len(frames)} iframes after clicking nav Login")
        
        # Focus on iframe 1 since that's where it worked before
        target_iframe = 1
        logger.info(f"Targeting iframe {target_iframe} for login form...")
        
        try:
            # Switch to iframe 1
            driver.switch_to.default_content()  # Reset first
            driver.switch_to.frame(frames[target_iframe])
            logger.info(f"Switched to iframe {target_iframe}")
            time.sleep(2)  # Wait for iframe content to load
            
            # ===== FIND USER ID FIELD =====
            logger.info("Looking for User ID field in iframe...")
            user_id_field = None
            
            # Try multiple selectors for username field
            username_selectors = [
                "input[type='text']:first-of-type",
                "input[name*='user']",
                "input[name*='User']",
                "input[id*='user']",
                "input[id*='User']",
                "input[type='text']"
            ]
            
            for selector in username_selectors:
                try:
                    user_id_field = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                    )
                    logger.info(f"Found User ID field with selector: {selector}")
                    break
                except:
                    continue
            
            if not user_id_field:
                logger.error("Could not find User ID field in iframe")
                return False
            
            # Highlight User ID field
            driver.execute_script("""
                arguments[0].style.border='5px solid lime';
                arguments[0].style.backgroundColor='lightgreen';
                arguments[0].style.boxShadow='0 0 10px lime';
            """, user_id_field)
            take_screenshot(driver, "user_id_field_found_iframe")
            
            # ===== FIND PASSWORD FIELD =====
            logger.info("Looking for Password field in iframe...")
            password_field = None
            
            try:
                password_field = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "input[type='password']"))
                )
                logger.info("Found Password field")
            except:
                logger.error("Could not find Password field in iframe")
                return False
            
            # Highlight Password field
            driver.execute_script("""
                arguments[0].style.border='5px solid cyan';
                arguments[0].style.backgroundColor='lightblue';
                arguments[0].style.boxShadow='0 0 10px cyan';
            """, password_field)
            take_screenshot(driver, "password_field_found_iframe")
            
            # ===== FILL USER ID FIELD =====
            logger.info("Filling User ID field...")
            try:
                # JavaScript click and focus
                driver.execute_script("arguments[0].click(); arguments[0].focus();", user_id_field)
                time.sleep(1)
                
                # Clear and fill
                driver.execute_script("arguments[0].value = '';", user_id_field)
                user_id_field.clear()
                
                # Type username character by character
                logger.info(f"Typing username: {USERNAME}")
                for char in USERNAME:
                    try:
                        user_id_field.send_keys(char)
                    except:
                        driver.execute_script(f"arguments[0].value += '{char}';", user_id_field)
                    time.sleep(0.1)
                
                # Trigger events
                driver.execute_script("""
                    arguments[0].dispatchEvent(new Event('input', {bubbles: true}));
                    arguments[0].dispatchEvent(new Event('change', {bubbles: true}));
                """, user_id_field)
                
                entered_value = user_id_field.get_attribute('value')
                logger.info(f"User ID field value: {entered_value}")
                
            except Exception as e:
                logger.error(f"Error filling User ID field: {str(e)}")
                return False
            
            take_screenshot(driver, "user_id_filled_iframe")
            
            # ===== FILL PASSWORD FIELD =====
            logger.info("Filling Password field...")
            try:
                # JavaScript click and focus
                driver.execute_script("arguments[0].click(); arguments[0].focus();", password_field)
                time.sleep(1)
                
                # Clear and fill
                driver.execute_script("arguments[0].value = '';", password_field)
                password_field.clear()
                
                # Type password character by character
                logger.info("Typing password")
                for char in PASSWORD:
                    try:
                        password_field.send_keys(char)
                    except:
                        driver.execute_script(f"arguments[0].value += '{char}';", password_field)
                    time.sleep(0.1)
                
                # Trigger events
                driver.execute_script("""
                    arguments[0].dispatchEvent(new Event('input', {bubbles: true}));
                    arguments[0].dispatchEvent(new Event('change', {bubbles: true}));
                """, password_field)
                
            except Exception as e:
                logger.error(f"Error filling Password field: {str(e)}")
                return False
            
            take_screenshot(driver, "password_filled_iframe")
            
            # ===== HANDLE HIPAA DISCLOSURE CHECKBOX =====
            logger.info("Looking for HIPAA Disclosure checkbox...")
            try:
                checkboxes = driver.find_elements(By.CSS_SELECTOR, "input[type='checkbox']")
                if checkboxes:
                    for checkbox in checkboxes:
                        if not checkbox.is_selected():
                            # Highlight checkbox
                            driver.execute_script("""
                                arguments[0].style.border='3px solid orange';
                                arguments[0].style.transform='scale(2)';
                            """, checkbox)
                            
                            # Click using JavaScript
                            driver.execute_script("arguments[0].click();", checkbox)
                            logger.info("Checked HIPAA checkbox")
                            time.sleep(1)
                            break
                else:
                    logger.info("No HIPAA checkbox found")
            except Exception as e:
                logger.warning(f"Error handling HIPAA checkbox: {str(e)}")
            
            # ===== FIND AND CLICK LOGIN BUTTON IN IFRAME =====
            logger.info("Looking for Login button in iframe...")
            
            login_button = driver.execute_script("""
                var buttons = document.querySelectorAll('button, input[type="submit"], input[type="button"]');
                for (let button of buttons) {
                    var text = (button.textContent || button.value || '').toLowerCase();
                    if (text.includes('login') || text.includes('submit')) {
                        return button;
                    }
                }
                return null;
            """)
            
            if not login_button:
                logger.error("Could not find Login button in iframe")
                return False
            
            # Highlight Login button
            driver.execute_script("""
                arguments[0].style.border='5px solid red';
                arguments[0].style.backgroundColor='pink';
                arguments[0].style.boxShadow='0 0 15px red';
                arguments[0].style.transform='scale(1.1)';
            """, login_button)
            take_screenshot(driver, "login_button_found_iframe")
            
            # Click Login button
            logger.info("Clicking Login button in iframe...")
            try:
                driver.execute_script("arguments[0].click();", login_button)
                logger.info("Clicked Login button with JavaScript")
            except:
                try:
                    ActionChains(driver).move_to_element(login_button).click().perform()
                    logger.info("Clicked Login button with ActionChains")
                except:
                    login_button.click()
                    logger.info("Clicked Login button directly")
            
            # Wait for login to process
            time.sleep(5)
            wait_for_page_load(driver)
            
            # Switch back to main content
            driver.switch_to.default_content()
            take_screenshot(driver, "after_iframe_login_click")
            
            logger.info("Login process completed successfully!")
            return True
            
        except Exception as e:
            logger.error(f"Error in iframe login process: {str(e)}")
            return False
            
    except Exception as e:
        logger.error(f"Login process failed: {str(e)}")
        logger.error(traceback.format_exc())
        take_screenshot(driver, "login_error")
        return False
    finally:
        # Always switch back to main content
        try:
            driver.switch_to.default_content()
        except:
            pass

def handle_2fa(driver):
    """Handle 2FA process - automated continuation after manual Submit button click"""
    logger.info("Starting 2FA process...")
    
    try:
        # Wait for MFA page to load
        time.sleep(5)
        take_screenshot(driver, "mfa_page_loaded")
        
        # ===== DETECT 2FA PAGE =====
        logger.info(" MANUAL 2FA REQUIRED")
        logger.info("="*70)
        logger.info(" 1. Manually click the 'Send PIN' button in the browser")
        logger.info(" 2. Wait for the PIN to be sent to your phone")
        logger.info(" 3. Check your phone for the PIN")
        logger.info(" 4. Enter the PIN in the browser")
        logger.info(" 5. Click Submit in the browser")
        logger.info(" 6. The automation will continue automatically after Submit is clicked")
        logger.info("="*70)
        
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
                    logger.info(f" URL changed from {initial_url} to {current_url}")
                    return True
                
                # Check if title has changed
                if current_title != initial_title:
                    logger.info(f" Page title changed from '{initial_title}' to '{current_title}'")
                    return True
                
                # Check if page source length has changed significantly (>15%)
                source_diff_percent = abs(current_source_length - initial_source_length) / initial_source_length * 100
                if source_diff_percent > 15:
                    logger.info(f" Page source changed by {source_diff_percent:.2f}%")
                    return True
                
                # Check if 2FA elements are no longer present
                mfa_indicators = [
                    "//input[@placeholder='PIN']",
                    "//button[contains(text(), 'Send PIN')]",
                    "//button[contains(text(), 'Submit')]",
                    "//div[contains(text(), 'Two Factor')]",
                    "//div[contains(text(), 'Complete Two Factor')]"
                ]
                
                mfa_elements_present = False
                for selector in mfa_indicators:
                    try:
                        elements = driver.find_elements(By.XPATH, selector)
                        if elements and elements[0].is_displayed():
                            mfa_elements_present = True
                            break
                    except:
                        pass
                
                if not mfa_elements_present:
                    logger.info(" 2FA elements no longer present on page")
                    return True
                
                return False
            except Exception as e:
                logger.debug(f"Error checking page changes: {str(e)}")
                return False
        
        # Wait for page to change after user manually completes 2FA
        max_wait_time = 300  # 5 minutes
        poll_interval = 3  # Check every 3 seconds
        start_time = time.time()
        
        logger.info("🔍 Monitoring page for changes after 2FA completion...")
        
        while time.time() - start_time < max_wait_time:
            if page_has_changed():
                logger.info(" Detected page change after 2FA completion!")
                break
            
            
            elapsed = time.time() - start_time
            if int(elapsed) % 30 == 0 and elapsed > 0:
                remaining = max_wait_time - elapsed
                logger.info(f"⏳ Still waiting for 2FA completion... {remaining:.0f} seconds remaining")
            
            time.sleep(poll_interval)
        else:
            logger.warning(" Timeout waiting for 2FA completion, continuing anyway...")
        
        # Take screenshot after 2FA completion
        take_screenshot(driver, "after_complete_manual_2fa")
        
        
        time.sleep(3)
        wait_for_page_load(driver)
        
        
        try:
            logger.info("Looking for any final Continue/Next buttons...")
            
            # Look for various continue button patterns
            continue_selectors = [
                "//button[contains(text(), 'Continue')]",
                "//button[contains(text(), 'Next')]", 
                "//button[contains(text(), 'Proceed')]",
                "//input[@type='submit']",
                "//button[@type='submit']"
            ]
            
            for selector in continue_selectors:
                try:
                    continue_buttons = driver.find_elements(By.XPATH, selector)
                    for btn in continue_buttons:
                        if btn.is_displayed() and btn.is_enabled():
                            logger.info(f"Found Continue button: {btn.text}")
                            if safe_click(driver, btn, f"Continue button ({btn.text})"):
                                logger.info("Successfully clicked Continue button")
                                time.sleep(3)
                                wait_for_page_load(driver)
                                take_screenshot(driver, "after_continue_click")
                                break
                    else:
                        continue  # Continue to next selector
                    break  # Break out of selector loop if button was found and clicked
                except:
                    continue
                    
        except Exception as e:
            logger.info(f"No Continue button found or needed: {str(e)}")
        
        # Final verification
        current_url = driver.current_url
        logger.info(f"Current URL after 2FA: {current_url}")
        
        if "mfa" not in current_url.lower() and "login" not in current_url.lower():
            logger.info("Successfully moved past 2FA page!")
        else:
            logger.info("Still on MFA/login page - may need additional steps")
        
        logger.info(" 2FA process completed!")
        return True
            
    except Exception as e:
        logger.error(f"2FA process failed: {str(e)}")
        logger.error(traceback.format_exc())
        take_screenshot(driver, "2fa_error")
        return False

def navigate_dashboard(driver, target_program):
    """Navigate through the EviCore dashboard after login and 2FA"""
    logger.info("Navigating EviCore dashboard...")
    
    try:
        # Wait for dashboard to load
        time.sleep(5)
        take_screenshot(driver, "dashboard_loaded")
        
        # Get current page info
        current_url = driver.current_url
        page_title = driver.title
        logger.info(f"Dashboard URL: {current_url}")
        logger.info(f"Dashboard Title: {page_title}")
        
        # ===== STEP 1: CLICK CLINICAL CERTIFICATION TAB =====
        logger.info(" Step 1: Looking for Clinical Certification tab...")
        
        clinical_cert_selectors = [
            "//a[contains(text(), 'Clinical Certification')]",
            "//td[contains(@id, 'ClinicalCert')]//a",
            "#ct100_ucMainMenu_tbClinicalCert",
            "a[href*='ClinicalCert']",
            "//a[@id='ct100_ucMainMenu_tbClinicalCert']"
        ]
        
        clinical_cert_tab = None
        
        for selector in clinical_cert_selectors:
            try:
                if selector.startswith("//") or selector.startswith("("):
                    elements = driver.find_elements(By.XPATH, selector)
                else:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                
                for elem in elements:
                    if elem.is_displayed():
                        clinical_cert_tab = elem
                        logger.info(f" Found Clinical Certification tab with selector: {selector}")
                        break
                
                if clinical_cert_tab:
                    break
                    
            except Exception as e:
                logger.debug(f"Selector {selector} failed: {str(e)}")
                continue
        
        if not clinical_cert_tab:
            logger.error(" Could not find Clinical Certification tab")
            take_screenshot(driver, "clinical_cert_tab_not_found")
            return False
        
        # Highlight the Clinical Certification tab
        driver.execute_script("arguments[0].style.border='3px solid blue'", clinical_cert_tab)
        take_screenshot(driver, "clinical_cert_tab_found")
        
        # Click Clinical Certification tab
        logger.info(" Clicking Clinical Certification tab...")
        if safe_click(driver, clinical_cert_tab, "Clinical Certification tab"):
            logger.info("Successfully clicked Clinical Certification tab")
            time.sleep(3)
            wait_for_page_load(driver)
            take_screenshot(driver, "after_clinical_cert_click")
        else:
            logger.error(" Failed to click Clinical Certification tab")
            return False
        
        # ===== STEP 2: SELECT TARGET PROGRAM =====
        logger.info(f" Step 2: Looking for program: {target_program}")
        
        # Wait for the program list to load
        time.sleep(3)
        
        # Look for radio buttons with the target program
        program_selectors = [
            f"//input[@type='radio' and following-sibling::text()[contains(., '{target_program}')]]",
            f"//input[@type='radio']/following-sibling::*[contains(text(), '{target_program}')]/../input[@type='radio']",
            f"//label[contains(text(), '{target_program}')]/input[@type='radio']",
            f"//label[contains(text(), '{target_program}')]/../input[@type='radio']",
            "//input[@type='radio' and @value='6']",  
        ]
        
        program_radio = None
        
        for selector in program_selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                for elem in elements:
                    if elem.is_displayed():
                        program_radio = elem
                        logger.info(f"Found program radio button with selector: {selector}")
                        break
                
                if program_radio:
                    break
                    
            except Exception as e:
                logger.debug(f"Program selector {selector} failed: {str(e)}")
                continue
        
        # Alternative approach: Find all radio buttons and check their labels
        if not program_radio:
            logger.info("🔍 Using alternative approach to find program radio button...")
            try:
                radio_buttons = driver.find_elements(By.XPATH, "//input[@type='radio']")
                logger.info(f"Found {len(radio_buttons)} radio buttons")
                
                for i, radio in enumerate(radio_buttons):
                    try:
                        # Get the text associated with this radio button
                        parent = radio.find_element(By.XPATH, "./..")
                        text_content = parent.text.strip()
                        
                        logger.info(f"Radio button {i+1}: '{text_content}'")
                        
                        if target_program in text_content:
                            program_radio = radio
                            logger.info(f" Found target program radio button: {text_content}")
                            break
                            
                    except Exception as e:
                        logger.debug(f"Error checking radio button {i+1}: {str(e)}")
                        continue
                        
            except Exception as e:
                logger.warning(f"Alternative radio button search failed: {str(e)}")
        
        if not program_radio:
            logger.error(f" Could not find radio button for program: {target_program}")
            take_screenshot(driver, "program_radio_not_found")
            
            # List all available programs for debugging
            try:
                all_text = driver.find_element(By.TAG_NAME, "body").text
                logger.info("Available programs on page:")
                lines = all_text.split('\n')
                for line in lines:
                    if any(keyword in line.lower() for keyword in ['program', 'therapy', 'management']):
                        logger.info(f"  - {line.strip()}")
            except:
                pass
                
            return False
        
        # Highlight the program radio button
        driver.execute_script("arguments[0].style.border='3px solid green'", program_radio)
        take_screenshot(driver, "program_radio_found")
        
        # Click the program radio button
        logger.info(f" Selecting program: {target_program}")
        if safe_click(driver, program_radio, f"Program radio button ({target_program})"):
            logger.info(f" Successfully selected program: {target_program}")
            time.sleep(2)
            take_screenshot(driver, "program_selected")
        else:
            logger.error(f" Failed to select program: {target_program}")
            return False
        
        # ===== STEP 3: CLICK CONTINUE BUTTON =====
        logger.info(" Step 3: Looking for Continue button...")
        
        continue_selectors = [
            "//button[contains(text(), 'CONTINUE')]",
            "//input[@type='submit' and contains(@value, 'CONTINUE')]",
            "//button[contains(@value, 'CONTINUE')]",
            "//input[@type='button' and contains(@value, 'CONTINUE')]",
            "#ct100_BodyContent_ContentPlaceHolder1_UcSelectProgram_btnContinue",
            "input[value*='CONTINUE']",
            "button[value*='CONTINUE']"
        ]
        
        continue_button = None
        
        for selector in continue_selectors:
            try:
                if selector.startswith("//") or selector.startswith("("):
                    elements = driver.find_elements(By.XPATH, selector)
                else:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        continue_button = elem
                        logger.info(f" Found Continue button with selector: {selector}")
                        break
                
                if continue_button:
                    break
                    
            except Exception as e:
                logger.debug(f"Continue selector {selector} failed: {str(e)}")
                continue
        
        # Alternative approach: Look for any button/input with "continue" text
        if not continue_button:
            logger.info("🔍 Using alternative approach to find Continue button...")
            try:
                all_buttons = driver.find_elements(By.XPATH, "//button | //input[@type='submit'] | //input[@type='button']")
                
                for button in all_buttons:
                    if button.is_displayed() and button.is_enabled():
                        button_text = (button.text or button.get_attribute('value') or '').upper()
                        if 'CONTINUE' in button_text:
                            continue_button = button
                            logger.info(f" Found Continue button with text: {button_text}")
                            break
                            
            except Exception as e:
                logger.warning(f"Alternative Continue button search failed: {str(e)}")
        
        if not continue_button:
            logger.error(" Could not find Continue button")
            take_screenshot(driver, "continue_button_not_found")
            return False
        
        # Highlight the Continue button
        driver.execute_script("arguments[0].style.border='3px solid red'", continue_button)
        take_screenshot(driver, "continue_button_found")
        
        # Click Continue button
        logger.info(" Clicking Continue button...")
        if safe_click(driver, continue_button, "Continue button"):
            logger.info(" Successfully clicked Continue button")
            time.sleep(3)
            wait_for_page_load(driver)
            take_screenshot(driver, "after_continue_click")
        else:
            logger.error(" Failed to click Continue button")
            return False
        
        # ===== FINAL VERIFICATION =====
        current_url = driver.current_url
        page_title = driver.title
        logger.info(f" Navigation completed!")
        logger.info(f"Current URL: {current_url}")
        logger.info(f"Current Title: {page_title}")
        
        logger.info(" Dashboard navigation completed successfully!")
        return True
        
    except Exception as e:
        logger.error(f" Dashboard navigation failed: {str(e)}")
        logger.error(traceback.format_exc())
        take_screenshot(driver, "dashboard_nav_error")
        return False

def search_and_select_provider(driver):
    """
    Handles the final step of provider search by locating and clicking the final CONTINUE button.
    Returns True if successful, False otherwise.
    """
    logger.info("Starting provider search and selection...")
    
    try:
        # Wait for page to load
        time.sleep(5)
        take_screenshot(driver, "provider_page_loaded")
        
        # ===== CLICK FINAL CONTINUE BUTTON =====
        logger.info(" Looking for final Continue button...")
        
        # Enhanced selectors based on the screenshot showing the exact button
        continue_button_selectors = [
            # Primary selector - exact ID from screenshot
            "#ct100_BodyContent_ContentPlaceHolder1_UcFooter1_btnContinue",
            
            # Secondary selectors for the specific Continue button
            "//input[@type='submit' and @value='Continue' and contains(@id, 'UcFooter1_btnContinue')]",
            "//input[@type='submit' and @value='Continue']",
            "//input[@id='ct100_BodyContent_ContentPlaceHolder1_UcFooter1_btnContinue']",
            
            # General Continue button selectors
            "//button[contains(text(), 'CONTINUE')]",
            "//input[@type='submit' and contains(@value, 'CONTINUE')]",
            "//button[contains(@value, 'CONTINUE')]",
            "//input[@type='button' and contains(@value, 'CONTINUE')]",
            
            # CSS selectors
            "input[value='Continue']",
            "input[value*='CONTINUE']",
            "button[value*='CONTINUE']"
        ]
        
        continue_button = None
        
        for selector in continue_button_selectors:
            try:
                if selector.startswith("//") or selector.startswith("("):
                    elements = driver.find_elements(By.XPATH, selector)
                else:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        continue_button = elem
                        logger.info(f" Found Continue button with selector: {selector}")
                        break
                
                if continue_button:
                    break
                    
            except Exception as e:
                logger.debug(f"Continue button selector {selector} failed: {str(e)}")
                continue
        
        # Alternative approach: Find any button with "Continue" text
        if not continue_button:
            logger.info(" Using alternative approach to find Continue button...")
            try:
                all_buttons = driver.find_elements(By.XPATH, "//button | //input[@type='submit'] | //input[@type='button']")
                
                for button in all_buttons:
                    if button.is_displayed() and button.is_enabled():
                        button_text = (button.text or button.get_attribute('value') or '').strip()
                        if button_text.upper() in ['CONTINUE', 'Continue']:
                            continue_button = button
                            logger.info(f" Found Continue button with text: '{button_text}'")
                            break
                            
            except Exception as e:
                logger.warning(f"Alternative Continue button search failed: {str(e)}")
        
        if not continue_button:
            logger.error(" Could not find final Continue button")
            take_screenshot(driver, "final_continue_button_not_found")
            return False
        
        # Highlight the Continue button with PURPLE border
        driver.execute_script("arguments[0].style.border='3px solid purple'", continue_button)
        driver.execute_script("arguments[0].style.backgroundColor='#E6E6FA'", continue_button)  # Light purple background
        take_screenshot(driver, "final_continue_button_found")
        
        # Click Continue button
        logger.info(" Clicking final Continue button...")
        if safe_click(driver, continue_button, "Final Continue button"):
            logger.info("Successfully clicked final Continue button")
            time.sleep(3)
            wait_for_page_load(driver)
            take_screenshot(driver, "after_final_continue_click")
            return True
        else:
            logger.error("Failed to click final Continue button")
            return False
        
    except Exception as e:
        logger.error(f" Provider search and selection failed: {str(e)}")
        logger.error(traceback.format_exc())
        take_screenshot(driver, "provider_search_error")
        return False

def select_insurer_and_address(driver):
    """Select health plan insurer and address"""
    logger.info("Starting insurer and address selection...")
    
    try:
        # Wait for insurer selection page to load
        time.sleep(5)
        take_screenshot(driver, "insurer_selection_page_loaded")
        
        # Get current page info
        current_url = driver.current_url
        page_title = driver.title
        logger.info(f"Insurer Selection URL: {current_url}")
        logger.info(f"Insurer Selection Title: {page_title}")
        
        # ===== STEP 1: CLICK HEALTH PLAN DROPDOWN =====
        logger.info(" Step 1: Looking for Health Plan dropdown...")
        
        health_plan_selectors = [
            "//select[contains(@name, 'HealthPlan') or contains(@id, 'HealthPlan')]",
            "#ct100_BodyContent_ContentPlaceHolder1_ucSelectHealthplan_ddlHealthPlan",
            "//select[preceding-sibling::*[contains(text(), 'Please select the insurer')]]",
            "//select[contains(@class, 'DropdownHealthplan')]",
            "select[name*='HealthPlan']",
            "select[id*='HealthPlan']",
            "//select[option[contains(text(), 'Please Select a Health Plan')]]"
        ]
        
        health_plan_dropdown = None
        
        for selector in health_plan_selectors:
            try:
                if selector.startswith("//") or selector.startswith("("):
                    elements = driver.find_elements(By.XPATH, selector)
                else:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        health_plan_dropdown = elem
                        logger.info(f"Found Health Plan dropdown with selector: {selector}")
                        break
                
                if health_plan_dropdown:
                    break
                    
            except Exception as e:
                logger.debug(f"Health Plan dropdown selector {selector} failed: {str(e)}")
                continue
        
        if not health_plan_dropdown:
            logger.error(" Could not find Health Plan dropdown")
            take_screenshot(driver, "health_plan_dropdown_not_found")
            return False
        
        # Highlight the Health Plan dropdown
        driver.execute_script("arguments[0].style.border='3px solid blue'", health_plan_dropdown)
        driver.execute_script("arguments[0].style.backgroundColor='#E6F3FF'", health_plan_dropdown)  # Light blue background
        take_screenshot(driver, "health_plan_dropdown_found")
        
        # Click Health Plan dropdown to open it
        logger.info(" Clicking Health Plan dropdown...")
        if safe_click(driver, health_plan_dropdown, "Health Plan dropdown"):
            logger.info(" Successfully clicked Health Plan dropdown")
            time.sleep(2)
        else:
            logger.error(" Failed to click Health Plan dropdown")
            return False
        
        # ===== STEP 2: SELECT CIGNA FROM DROPDOWN =====
        logger.info(f" Step 2: Looking for {TARGET_INSURER} option...")
        
        # Wait for dropdown options to load
        time.sleep(2)
        
        cigna_option_selectors = [
            f"//option[contains(text(), '{TARGET_INSURER}')]",
            f"//option[@value='{TARGET_INSURER}']",
            f"//select//option[text()='{TARGET_INSURER}']",
            f"//option[normalize-space(text())='{TARGET_INSURER}']"
        ]
        
        cigna_option = None
        
        for selector in cigna_option_selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                for elem in elements:
                    if elem.is_displayed():
                        cigna_option = elem
                        logger.info(f" Found {TARGET_INSURER} option with selector: {selector}")
                        break
                
                if cigna_option:
                    break
                    
            except Exception as e:
                logger.debug(f"{TARGET_INSURER} option selector {selector} failed: {str(e)}")
                continue
        
        # Alternative approach: Use Select class from Selenium
        if not cigna_option:
            logger.info("🔍 Using Select class to find CIGNA option...")
            try:
                from selenium.webdriver.support.ui import Select
                select_element = Select(health_plan_dropdown)
                
                # Try to select by visible text
                select_element.select_by_visible_text(TARGET_INSURER)
                logger.info(f" Selected {TARGET_INSURER} using Select class")
                time.sleep(2)
                take_screenshot(driver, "cigna_selected")
                
            except Exception as e:
                logger.warning(f"Select class approach failed: {str(e)}")
                
                # Manual option finding
                try:
                    options = health_plan_dropdown.find_elements(By.TAG_NAME, "option")
                    for option in options:
                        if TARGET_INSURER in option.text:
                            cigna_option = option
                            logger.info(f" Found {TARGET_INSURER} option manually")
                            break
                except Exception as e2:
                    logger.error(f"Manual option search failed: {str(e2)}")
        
        if cigna_option:
            # Highlight the CIGNA option
            driver.execute_script("arguments[0].style.border='3px solid green'", cigna_option)
            driver.execute_script("arguments[0].style.backgroundColor='#E6FFE6'", cigna_option)  # Light green background
            take_screenshot(driver, "cigna_option_found")
            
            # Click CIGNA option
            logger.info(f"🖱️ Selecting {TARGET_INSURER} option...")
            if safe_click(driver, cigna_option, f"{TARGET_INSURER} option"):
                logger.info(f" Successfully selected {TARGET_INSURER}")
                time.sleep(3)
                take_screenshot(driver, "cigna_selected")
            else:
                logger.error(f" Failed to select {TARGET_INSURER}")
                return False
        
        # ===== STEP 3: CLICK ADDRESS DROPDOWN =====
        logger.info(" Step 3: Looking for Address dropdown...")
        
        # Wait for address dropdown to appear
        time.sleep(3)
        
        address_dropdown_selectors = [
            "//select[contains(@name, 'Address') or contains(@id, 'Address')]",
            "#ct100_BodyContent_ContentPlaceHolder1_ucSelectHealthplan_ddlAddress",
            "//select[preceding-sibling::*[contains(text(), 'Please Select an Address')]]",
            "//select[option[contains(text(), 'Please Select an Address')]]",
            "select[name*='Address']",
            "select[id*='Address']",
            "//select[contains(@class, 'address') or contains(@class, 'Address')]"
        ]
        
        address_dropdown = None
        
        for selector in address_dropdown_selectors:
            try:
                if selector.startswith("//") or selector.startswith("("):
                    elements = driver.find_elements(By.XPATH, selector)
                else:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        address_dropdown = elem
                        logger.info(f" Found Address dropdown with selector: {selector}")
                        break
                
                if address_dropdown:
                    break
                    
            except Exception as e:
                logger.debug(f"Address dropdown selector {selector} failed: {str(e)}")
                continue
        
        if not address_dropdown:
            logger.error(" Could not find Address dropdown")
            take_screenshot(driver, "address_dropdown_not_found")
            return False
        
        # Highlight the Address dropdown
        driver.execute_script("arguments[0].style.border='3px solid orange'", address_dropdown)
        driver.execute_script("arguments[0].style.backgroundColor='#FFF3E6'", address_dropdown)  # Light orange background
        take_screenshot(driver, "address_dropdown_found")
        
        # Click Address dropdown to open it
        logger.info(" Clicking Address dropdown...")
        if safe_click(driver, address_dropdown, "Address dropdown"):
            logger.info(" Successfully clicked Address dropdown")
            time.sleep(2)
        else:
            logger.error(" Failed to click Address dropdown")
            return False
        
        # ===== STEP 4: SELECT TARGET ADDRESS =====
        logger.info(f" Step 4: Looking for {TARGET_ADDRESS} option...")
        
        # Wait for dropdown options to load
        time.sleep(2)
        
        address_option_selectors = [
            f"//option[contains(text(), '{TARGET_ADDRESS}')]",
            f"//option[contains(text(), '7972 W JEFFERSON')]",
            f"//option[contains(text(), 'JEFFERSON BLVD')]",
            f"//option[@value='{TARGET_ADDRESS}']"
        ]
        
        address_option = None
        
        for selector in address_option_selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                for elem in elements:
                    if elem.is_displayed():
                        address_option = elem
                        logger.info(f" Found {TARGET_ADDRESS} option with selector: {selector}")
                        break
                
                if address_option:
                    break
                    
            except Exception as e:
                logger.debug(f"{TARGET_ADDRESS} option selector {selector} failed: {str(e)}")
                continue
        
        # Alternative approach: Use Select class for address
        if not address_option:
            logger.info("🔍 Using Select class to find address option...")
            try:
                from selenium.webdriver.support.ui import Select
                select_element = Select(address_dropdown)
                
                # Try to select by partial visible text
                for option in select_element.options:
                    if "7972 W JEFFERSON" in option.text or TARGET_ADDRESS in option.text:
                        select_element.select_by_visible_text(option.text)
                        logger.info(f" Selected address: {option.text}")
                        time.sleep(2)
                        take_screenshot(driver, "address_selected")
                        break
                        
            except Exception as e:
                logger.warning(f"Select class approach for address failed: {str(e)}")
                
                # Manual option finding for address
                try:
                    options = address_dropdown.find_elements(By.TAG_NAME, "option")
                    for option in options:
                        if "7972 W JEFFERSON" in option.text or TARGET_ADDRESS in option.text:
                            address_option = option
                            logger.info(f" Found address option manually: {option.text}")
                            break
                except Exception as e2:
                    logger.error(f"Manual address option search failed: {str(e2)}")
        
        if address_option:
            # Highlight the address option
            driver.execute_script("arguments[0].style.border='3px solid red'", address_option)
            driver.execute_script("arguments[0].style.backgroundColor='#FFE6E6'", address_option)  # Light red background
            take_screenshot(driver, "address_option_found")
            
            # Click address option
            logger.info(f" Selecting address option...")
            if safe_click(driver, address_option, "Address option"):
                logger.info(f"Successfully selected address")
                time.sleep(3)
                take_screenshot(driver, "address_selected")
            else:
                logger.error(f" Failed to select address")
                return False
        
        # ===== STEP 5: CLICK CONTINUE BUTTON =====
        logger.info(" Step 5: Looking for Continue button...")
        
        continue_button_selectors = [
            "#ct100_BodyContent_ContentPlaceHolder1_UcFooter1_btnContinue",
            "//input[@type='submit' and @value='Continue']",
            "//button[contains(text(), 'CONTINUE')]",
            "//input[@type='submit' and contains(@value, 'CONTINUE')]",
            "//button[contains(@value, 'CONTINUE')]",
            "input[value='Continue']",
            "input[value*='CONTINUE']",
            "button[value*='CONTINUE']"
        ]
        
        continue_button = None
        
        for selector in continue_button_selectors:
            try:
                if selector.startswith("//") or selector.startswith("("):
                    elements = driver.find_elements(By.XPATH, selector)
                else:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        continue_button = elem
                        logger.info(f"Found Continue button with selector: {selector}")
                        break
                
                if continue_button:
                    break
                    
            except Exception as e:
                logger.debug(f"Continue button selector {selector} failed: {str(e)}")
                continue
        
        if not continue_button:
            logger.error("Could not find Continue button")
            take_screenshot(driver, "continue_button_not_found")
            return False
        
        # Highlight the Continue button with PURPLE border
        driver.execute_script("arguments[0].style.border='3px solid purple'", continue_button)
        driver.execute_script("arguments[0].style.backgroundColor='#E6E6FA'", continue_button)  # Light purple background
        take_screenshot(driver, "continue_button_found")
        
        # Click Continue button
        logger.info("Clicking Continue button...")
        if safe_click(driver, continue_button, "Continue button"):
            logger.info("Successfully clicked Continue button")
            time.sleep(3)
            wait_for_page_load(driver)
            take_screenshot(driver, "after_continue_click")
        else:
            logger.error(" Failed to click Continue button")
            return False
        
        # ===== FINAL VERIFICATION =====
        current_url = driver.current_url
        page_title = driver.title
        logger.info(f" Insurer and address selection completed!")
        logger.info(f"Current URL: {current_url}")
        logger.info(f"Current Title: {page_title}")
        
        logger.info(" Insurer and address selection completed successfully!")
        return True
        
    except Exception as e:
        logger.error(f" Insurer and address selection failed: {str(e)}")
        logger.error(traceback.format_exc())
        take_screenshot(driver, "insurer_selection_error")
        return False

def fill_contact_information(driver):
    """
    Fill contact information fields (Who to Contact and Fax) and click confirm button.
    Uses the same highlighting and coloring approach as other functions.
    """
    logger.info("Starting contact information form filling...")
    
    try:
        # Wait for page to load
        time.sleep(5)
        take_screenshot(driver, "contact_info_page_loaded")
        
        # Get current page info
        current_url = driver.current_url
        page_title = driver.title
        logger.info(f"Contact Info URL: {current_url}")
        logger.info(f"Contact Info Title: {page_title}")
        
        # ===== STEP 1: FIND AND FILL "WHO TO CONTACT" FIELD =====
        logger.info(" Step 1: Looking for 'Who to Contact' field...")
        
        who_to_contact_selectors = [
            "//input[preceding-sibling::*[contains(text(), 'Who to Contact')] or following-sibling::*[contains(text(), 'Who to Contact')]]",
            "//input[contains(@name, 'contact') or contains(@id, 'contact')]",
            "//input[@type='text'][contains(@placeholder, 'contact')]",
            "//label[contains(text(), 'Who to Contact')]/following-sibling::input",
            "//label[contains(text(), 'Who to Contact')]/../input",
            "input[name*='contact']",
            "input[id*='contact']",
            "//input[@type='text'][position()=1]",  # Fallback to first text input
        ]
        
        who_to_contact_field = None
        
        for selector in who_to_contact_selectors:
            try:
                if selector.startswith("//") or selector.startswith("("):
                    elements = driver.find_elements(By.XPATH, selector)
                else:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        who_to_contact_field = elem
                        logger.info(f"Found 'Who to Contact' field with selector: {selector}")
                        break
                
                if who_to_contact_field:
                    break
                    
            except Exception as e:
                logger.debug(f"Who to Contact field selector {selector} failed: {str(e)}")
                continue
        
        if not who_to_contact_field:
            logger.error(" Could not find 'Who to Contact' field")
            take_screenshot(driver, "who_to_contact_field_not_found")
            return False
        
        # Highlight the Who to Contact field with GREEN border (same as previous functions)
        driver.execute_script("arguments[0].style.border='3px solid green'", who_to_contact_field)
        driver.execute_script("arguments[0].style.backgroundColor='#E6FFE6'", who_to_contact_field)  # Light green background
        take_screenshot(driver, "who_to_contact_field_found")
        
        # Fill the Who to Contact field
        logger.info(f" Filling 'Who to Contact' field with: {TARGET_CONTACT_PHONE}")
        
        # Scroll to element and click to focus
        driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", who_to_contact_field)
        time.sleep(1)
        
        # Click to focus using ActionChains (same method as login function)
        ActionChains(driver).move_to_element(who_to_contact_field).click().perform()
        logger.info("Clicked 'Who to Contact' field with ActionChains")
        time.sleep(1)
        
        # Clear field first
        who_to_contact_field.clear()
        time.sleep(0.5)
        
        # Type phone number character by character (same method as login function)
        for char in TARGET_CONTACT_PHONE:
            who_to_contact_field.send_keys(char)
            time.sleep(0.1)
        
        # Verify the value was entered
        entered_value = who_to_contact_field.get_attribute('value')
        logger.info(f"Who to Contact field value: {entered_value}")
        
        if entered_value != TARGET_CONTACT_PHONE:
            logger.warning(f"Expected: {TARGET_CONTACT_PHONE}, Got: {entered_value}")
        
        take_screenshot(driver, "who_to_contact_filled")
        
        # ===== STEP 2: FIND AND FILL FAX FIELD =====
        logger.info(" Step 2: Looking for 'Fax' field...")
        
        fax_field_selectors = [
            "//input[preceding-sibling::*[contains(text(), 'Fax')] or following-sibling::*[contains(text(), 'Fax')]]",
            "//input[contains(@name, 'fax') or contains(@id, 'fax')]",
            "//input[@type='text'][contains(@placeholder, 'fax')]",
            "//label[contains(text(), 'Fax')]/following-sibling::input",
            "//label[contains(text(), 'Fax')]/../input",
            "input[name*='fax']",
            "input[id*='fax']",
            "//input[@type='text'][position()=2]",  # Fallback to second text input
        ]
        
        fax_field = None
        
        for selector in fax_field_selectors:
            try:
                if selector.startswith("//") or selector.startswith("("):
                    elements = driver.find_elements(By.XPATH, selector)
                else:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        # Skip if this is the same element as who_to_contact_field
                        if elem != who_to_contact_field:
                            fax_field = elem
                            logger.info(f" Found 'Fax' field with selector: {selector}")
                            break
                
                if fax_field:
                    break
                    
            except Exception as e:
                logger.debug(f"Fax field selector {selector} failed: {str(e)}")
                continue
        
        if not fax_field:
            logger.error(" Could not find 'Fax' field")
            take_screenshot(driver, "fax_field_not_found")
            return False
        
        # Highlight the Fax field with BLUE border (same as previous functions)
        driver.execute_script("arguments[0].style.border='3px solid blue'", fax_field)
        driver.execute_script("arguments[0].style.backgroundColor='#E6F3FF'", fax_field)  # Light blue background
        take_screenshot(driver, "fax_field_found")
        
        # Fill the Fax field
        logger.info(f"📠 Filling 'Fax' field with: {TARGET_FAX_NUMBER}")
        
        # Scroll to element and click to focus
        driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", fax_field)
        time.sleep(1)
        
        # Click to focus using ActionChains (same method as login function)
        ActionChains(driver).move_to_element(fax_field).click().perform()
        logger.info("Clicked 'Fax' field with ActionChains")
        time.sleep(1)
        
        # Clear field first
        fax_field.clear()
        time.sleep(0.5)
        
        # Type fax number character by character (same method as login function)
        for char in TARGET_FAX_NUMBER:
            fax_field.send_keys(char)
            time.sleep(0.1)
        
        # Verify the value was entered
        entered_fax_value = fax_field.get_attribute('value')
        logger.info(f"Fax field value: {entered_fax_value}")
        
        if entered_fax_value != TARGET_FAX_NUMBER:
            logger.warning(f"Expected: {TARGET_FAX_NUMBER}, Got: {entered_fax_value}")
        
        take_screenshot(driver, "fax_field_filled")
        
        # ===== STEP 3: FIND AND HIGHLIGHT "CONFIRM FAX AND CONTINUE" BUTTON =====
        logger.info(" Step 3: Looking for 'Confirm Fax and Continue' button...")
        
        confirm_button_selectors = [
            "//button[contains(text(), 'Confirm Fax and Continue')]",
            "//input[@type='submit' and contains(@value, 'Confirm Fax and Continue')]",
            "//button[contains(@value, 'Confirm Fax and Continue')]",
            "//input[@type='button' and contains(@value, 'Confirm Fax and Continue')]",
            "//button[contains(text(), 'confirm') and contains(text(), 'fax')]",
            "//input[contains(@value, 'confirm') and contains(@value, 'fax')]",
            "button[value*='confirm'][value*='fax']",
            "input[value*='confirm'][value*='fax']",
            "//button[contains(text(), 'Continue')]",  # Fallback to any Continue button
            "//input[@type='submit' and contains(@value, 'Continue')]"
        ]
        
        confirm_button = None
        
        for selector in confirm_button_selectors:
            try:
                if selector.startswith("//") or selector.startswith("("):
                    elements = driver.find_elements(By.XPATH, selector)
                else:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        confirm_button = elem
                        logger.info(f" Found 'Confirm Fax and Continue' button with selector: {selector}")
                        break
                
                if confirm_button:
                    break
                    
            except Exception as e:
                logger.debug(f"Confirm button selector {selector} failed: {str(e)}")
                continue
        
        # Alternative approach: Find any button with "confirm" or "continue" text
        if not confirm_button:
            logger.info("🔍 Using alternative approach to find Confirm button...")
            try:
                all_buttons = driver.find_elements(By.XPATH, "//button | //input[@type='submit'] | //input[@type='button']")
                
                for button in all_buttons:
                    if button.is_displayed() and button.is_enabled():
                        button_text = (button.text or button.get_attribute('value') or '').lower()
                        if ('confirm' in button_text and 'fax' in button_text) or 'confirm fax and continue' in button_text:
                            confirm_button = button
                            logger.info(f" Found Confirm button with text: {button.text or button.get_attribute('value')}")
                            break
                        elif 'continue' in button_text:  # Fallback to any continue button
                            confirm_button = button
                            logger.info(f" Found Continue button as fallback: {button.text or button.get_attribute('value')}")
                            break
                            
            except Exception as e:
                logger.warning(f"Alternative Confirm button search failed: {str(e)}")
        
        if not confirm_button:
            logger.error(" Could not find 'Confirm Fax and Continue' button")
            take_screenshot(driver, "confirm_button_not_found")
            return False
        
        # Highlight the Confirm button with RED border (same as previous functions)
        driver.execute_script("arguments[0].style.border='3px solid red'", confirm_button)
        driver.execute_script("arguments[0].style.backgroundColor='#FFE6E6'", confirm_button)  # Light red background
        take_screenshot(driver, "confirm_button_found_highlighted")
        
        # Click the Confirm button
        logger.info("Clicking 'Confirm Fax and Continue' button...")
        if safe_click(driver, confirm_button, "Confirm Fax and Continue button"):
            logger.info("Successfully clicked 'Confirm Fax and Continue' button")
            time.sleep(3)
            wait_for_page_load(driver)
            take_screenshot(driver, "after_confirm_click")
        else:
            logger.error(" Failed to click 'Confirm Fax and Continue' button")
            return False
        
        # ===== FINAL VERIFICATION =====
        current_url = driver.current_url
        page_title = driver.title
        logger.info(f" Contact information form completed!")
        logger.info(f"Current URL: {current_url}")
        logger.info(f"Current Title: {page_title}")
        
        logger.info(" Contact information filling completed successfully!")
        return True
        
    except Exception as e:
        logger.error(f" Contact information filling failed: {str(e)}")
        logger.error(traceback.format_exc())
        take_screenshot(driver, "contact_info_error")
        return False

def handle_radiation_treatment_popup(driver, target_treatment_date):
    """
    Handle the complete radiation treatment popup workflow:
    1. Select 'No' radio button and click Submit
    2. Fill in treatment date and click Submit again (if they appear)
    
    """
    logger.info("Starting complete radiation treatment iframe popup handling...")
    
    try:
        # Wait for popup iframe to appear
        time.sleep(3)
        take_screenshot(driver, "before_iframe_switch")
        
        # ===== STEP 1: FIND AND SWITCH TO IFRAME =====
        logger.info(" Step 1: Looking for popup iframe...")
        
        iframe_selectors = [
            "//iframe[@name='_iframe-HPDOReviewWndw']",
            "//iframe[contains(@name, 'HPDOReviewWndw')]",
            "//iframe[contains(@name, 'Review')]",
            "//iframe[contains(@src, 'blank.html')]",
            "iframe[name='_iframe-HPDOReviewWndw']",
            "iframe[name*='HPDOReviewWndw']",
            "iframe[name*='Review']",
            "//iframe[contains(@class, 'modal') or contains(@class, 'popup')]"
        ]
        
        popup_iframe = None
        
        for selector in iframe_selectors:
            try:
                if selector.startswith("//") or selector.startswith("("):
                    elements = driver.find_elements(By.XPATH, selector)
                else:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                
                for elem in elements:
                    if elem.is_displayed():
                        popup_iframe = elem
                        logger.info(f" Found popup iframe with selector: {selector}")
                        break
                
                if popup_iframe:
                    break
                    
            except Exception as e:
                logger.debug(f"Iframe selector {selector} failed: {str(e)}")
                continue
        
        # Alternative approach: Find any visible iframe
        if not popup_iframe:
            logger.info(" Using alternative approach to find iframe...")
            try:
                all_iframes = driver.find_elements(By.TAG_NAME, "iframe")
                logger.info(f"Found {len(all_iframes)} total iframes")
                
                for i, iframe in enumerate(all_iframes):
                    if iframe.is_displayed():
                        iframe_name = iframe.get_attribute('name') or ''
                        iframe_src = iframe.get_attribute('src') or ''
                        logger.info(f"Iframe {i+1}: name='{iframe_name}', src='{iframe_src}'")
                        
                        if 'HPDOReviewWndw' in iframe_name or 'blank.html' in iframe_src or not popup_iframe:
                            popup_iframe = iframe
                            logger.info(f" Selected iframe {i+1} as popup iframe")
                            if 'HPDOReviewWndw' in iframe_name:
                                break
                            
            except Exception as e:
                logger.warning(f"Alternative iframe search failed: {str(e)}")
        
        if not popup_iframe:
            logger.error(" Could not find popup iframe")
            take_screenshot(driver, "iframe_not_found")
            return False
        
        # Highlight the iframe
        driver.execute_script("arguments[0].style.border='3px solid orange'", popup_iframe)
        take_screenshot(driver, "iframe_found_highlighted")
        
        # Switch to iframe
        logger.info(" Switching to popup iframe...")
        driver.switch_to.frame(popup_iframe)
        logger.info(" Successfully switched to iframe")
        
        # Wait for iframe content to load
        time.sleep(2)
        take_screenshot(driver, "inside_iframe")
        
        # ===== STEP 2: FIND AND SELECT "NO" RADIO BUTTON INSIDE IFRAME =====
        logger.info(" Step 2: Looking for 'No' radio button inside iframe...")
        
        no_radio_selectors = [
            "//input[@type='radio' and @value='No']",
            "//input[@type='radio'][following-sibling::text()[contains(., 'No')] or preceding-sibling::text()[contains(., 'No')]]",
            "//label[contains(text(), 'No')]/input[@type='radio']",
            "//label[contains(text(), 'No')]/../input[@type='radio']",
            "//input[@type='radio' and contains(@id, 'No')]",
            "//input[@type='radio' and contains(@name, 'No')]",
            "//input[@type='radio'][position()=2]",  # Usually No is second option
        ]
        
        no_radio_button = None
        
        for selector in no_radio_selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        parent = elem.find_element(By.XPATH, "./..")
                        parent_text = parent.text.lower()
                        value = elem.get_attribute('value') or ''
                        
                        if 'no' in parent_text or value.lower() == 'no':
                            no_radio_button = elem
                            logger.info(f" Found 'No' radio button with selector: {selector}")
                            break
                
                if no_radio_button:
                    break
                    
            except Exception as e:
                logger.debug(f"No radio button selector {selector} failed: {str(e)}")
                continue
        
        # Alternative approach: Find all radio buttons in iframe
        if not no_radio_button:
            logger.info(" Using alternative approach to find 'No' radio button in iframe...")
            try:
                radio_buttons = driver.find_elements(By.XPATH, "//input[@type='radio']")
                logger.info(f"Found {len(radio_buttons)} radio buttons in iframe")
                
                for i, radio in enumerate(radio_buttons):
                    try:
                        parent = radio.find_element(By.XPATH, "./..")
                        text_content = parent.text.strip().lower()
                        value = radio.get_attribute('value') or ''
                        
                        logger.info(f"Radio button {i+1}: text='{text_content}', value='{value}'")
                        
                        if 'no' in text_content or value.lower() == 'no':
                            no_radio_button = radio
                            logger.info(f" Found 'No' radio button: {text_content}")
                            break
                            
                    except Exception as e:
                        logger.debug(f"Error checking radio button {i+1}: {str(e)}")
                        continue
                        
            except Exception as e:
                logger.warning(f"Alternative radio button search in iframe failed: {str(e)}")
        
        if no_radio_button:
            # Highlight the No radio button with BLUE border
            driver.execute_script("arguments[0].style.border='3px solid blue'", no_radio_button)
            driver.execute_script("arguments[0].style.backgroundColor='#E6F3FF'", no_radio_button)
            
            try:
                parent_element = no_radio_button.find_element(By.XPATH, "./..")
                driver.execute_script("arguments[0].style.border='2px solid lightblue'", parent_element)
                driver.execute_script("arguments[0].style.backgroundColor='#F0F8FF'", parent_element)
            except:
                pass
                
            take_screenshot(driver, "no_radio_button_found_iframe")
            
            # Click the No radio button
            logger.info(" Selecting 'No' radio button in iframe...")
            driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", no_radio_button)
            time.sleep(1)
            
            if safe_click(driver, no_radio_button, "'No' radio button in iframe"):
                logger.info(" Successfully selected 'No' radio button in iframe")
                time.sleep(2)
                take_screenshot(driver, "no_radio_selected_iframe")
            else:
                logger.error(" Failed to select 'No' radio button in iframe")
                driver.switch_to.default_content()
                return False
        
        # ===== STEP 3: FIND AND CLICK FIRST SUBMIT BUTTON IN IFRAME =====
        logger.info(" Step 3: Looking for first Submit button in iframe...")
        
        submit_button_selectors = [
            "//button[contains(text(), 'Submit')]",
            "//input[@type='submit' and contains(@value, 'Submit')]",
            "//button[@type='submit']",
            "//input[@type='submit']",
            "//button[contains(@value, 'Submit')]",
            "//input[@type='button' and contains(@value, 'Submit')]",
            "button[value*='Submit']",
            "input[value*='Submit']"
        ]
        
        submit_button = None
        
        for selector in submit_button_selectors:
            try:
                if selector.startswith("//") or selector.startswith("("):
                    elements = driver.find_elements(By.XPATH, selector)
                else:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        submit_button = elem
                        logger.info(f" Found first Submit button with selector: {selector}")
                        break
                
                if submit_button:
                    break
                    
            except Exception as e:
                logger.debug(f"Submit button selector {selector} failed: {str(e)}")
                continue
        
        if not submit_button:
            logger.info("🔍 Using alternative approach to find first Submit button in iframe...")
            try:
                all_buttons = driver.find_elements(By.XPATH, "//button | //input[@type='submit'] | //input[@type='button']")
                
                for button in all_buttons:
                    if button.is_displayed() and button.is_enabled():
                        button_text = (button.text or button.get_attribute('value') or '').lower()
                        if 'submit' in button_text:
                            submit_button = button
                            logger.info(f" Found first Submit button with text: {button.text or button.get_attribute('value')}")
                            break
                            
            except Exception as e:
                logger.warning(f"Alternative Submit button search in iframe failed: {str(e)}")
        
        if not submit_button:
            logger.error(" Could not find first Submit button in iframe")
            take_screenshot(driver, "first_submit_button_not_found_iframe")
            driver.switch_to.default_content()
            return False
        
        # Highlight the first Submit button with GREEN border
        driver.execute_script("arguments[0].style.border='3px solid green'", submit_button)
        driver.execute_script("arguments[0].style.backgroundColor='#E6FFE6'", submit_button)
        take_screenshot(driver, "first_submit_button_found_highlighted_iframe")
        
        # Click the first Submit button
        logger.info(" Clicking first Submit button in iframe...")
        driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", submit_button)
        time.sleep(1)
        
        if safe_click(driver, submit_button, "First Submit button in iframe"):
            logger.info(" Successfully clicked first Submit button in iframe")
            time.sleep(3)
            take_screenshot(driver, "after_first_submit_click_iframe")
        else:
            logger.error(" Failed to click first Submit button in iframe")
            driver.switch_to.default_content()
            return False
        
        # ===== STEP 4: FIND AND FILL DATE INPUT FIELD =====
        logger.info(" Step 4: Looking for date input field in iframe...")
        
        # Wait for date input to appear
        time.sleep(3)
        
        date_input_selectors = [
            "//input[@type='text' and contains(@placeholder, 'mm/dd/yyyy')]",
            "//input[contains(@placeholder, 'mm/dd/yyyy')]",
            "//input[@type='text' and contains(@class, 'date')]",
            "//input[contains(@name, 'date') or contains(@id, 'date')]",
            "//input[@type='text'][contains(@aria-label, 'date')]",
            "//input[@type='text' and @autocomplete='off']",
            "//input[@type='text'][position()=1]",  # Fallback to first text input
        ]
        
        date_input_field = None
        
        for selector in date_input_selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        # Check if this looks like a date field
                        placeholder = elem.get_attribute('placeholder') or ''
                        name = elem.get_attribute('name') or ''
                        id_attr = elem.get_attribute('id') or ''
                        
                        if ('mm/dd/yyyy' in placeholder.lower() or 
                            'date' in name.lower() or 
                            'date' in id_attr.lower() or
                            not date_input_field):  # Take first available if no specific match
                            date_input_field = elem
                            logger.info(f" Found date input field with selector: {selector}")
                            break
                
                if date_input_field:
                    break
                    
            except Exception as e:
                logger.debug(f"Date input selector {selector} failed: {str(e)}")
                continue
        
        # Alternative approach: Find any text input in iframe
        if not date_input_field:
            logger.info("🔍 Using alternative approach to find date input field in iframe...")
            try:
                text_inputs = driver.find_elements(By.XPATH, "//input[@type='text']")
                logger.info(f"Found {len(text_inputs)} text inputs in iframe")
                
                for i, input_elem in enumerate(text_inputs):
                    if input_elem.is_displayed() and input_elem.is_enabled():
                        placeholder = input_elem.get_attribute('placeholder') or ''
                        logger.info(f"Text input {i+1}: placeholder='{placeholder}'")
                        
                        if 'mm/dd/yyyy' in placeholder or not date_input_field:
                            date_input_field = input_elem
                            logger.info(f" Selected text input {i+1} as date field")
                            if 'mm/dd/yyyy' in placeholder:
                                break
                            
            except Exception as e:
                logger.warning(f"Alternative date input search in iframe failed: {str(e)}")
        
        # ===== MODIFIED LOGIC: HANDLE CASE WHERE DATE FIELD IS NOT FOUND =====
        if not date_input_field:
            logger.warning(" Date input field not found in iframe - this may be expected in some cases")
            take_screenshot(driver, "date_input_not_found_iframe")
            logger.info(" Continuing workflow without date input - switching back to main content")
            driver.switch_to.default_content()
            logger.info(" Successfully switched back to main content")
            time.sleep(3)
            wait_for_page_load(driver)
            take_screenshot(driver, "after_skipping_date_input")
            logger.info(" Radiation treatment iframe popup handling completed with date field bypass")
            return True
        
        # If we found the date field, continue with normal flow
        # Highlight the date input field with PURPLE border
        driver.execute_script("arguments[0].style.border='3px solid purple'", date_input_field)
        driver.execute_script("arguments[0].style.backgroundColor='#E6E6FA'", date_input_field)
        take_screenshot(driver, "date_input_found_highlighted_iframe")
        
        # Fill the date input field with the treatment date from CSV
        logger.info(f" Filling date input field with: {target_treatment_date}")
        
        # Scroll to element and click to focus
        driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", date_input_field)
        time.sleep(1)
        
        # Click to focus using ActionChains
        ActionChains(driver).move_to_element(date_input_field).click().perform()
        logger.info("Clicked date input field with ActionChains")
        time.sleep(1)
        
        # Clear field first
        date_input_field.clear()
        time.sleep(0.5)
        
        # Type date character by character
        for char in target_treatment_date:
            date_input_field.send_keys(char)
            time.sleep(0.1)
        
        # Verify the value was entered
        entered_date_value = date_input_field.get_attribute('value')
        logger.info(f"Date input field value: {entered_date_value}")
        
        if entered_date_value != target_treatment_date:
            logger.warning(f"Expected: {target_treatment_date}, Got: {entered_date_value}")
        
        take_screenshot(driver, "date_input_filled_iframe")
        
        # ===== STEP 5: FIND AND CLICK SECOND SUBMIT BUTTON =====
        logger.info(" Step 5: Looking for second Submit button in iframe...")
        
        # Wait a moment for any UI updates
        time.sleep(2)
        
        second_submit_button = None
        
        for selector in submit_button_selectors:
            try:
                if selector.startswith("//") or selector.startswith("("):
                    elements = driver.find_elements(By.XPATH, selector)
                else:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        second_submit_button = elem
                        logger.info(f" Found second Submit button with selector: {selector}")
                        break
                
                if second_submit_button:
                    break
                    
            except Exception as e:
                logger.debug(f"Second submit button selector {selector} failed: {str(e)}")
                continue
        
        if not second_submit_button:
            logger.info("🔍 Using alternative approach to find second Submit button in iframe...")
            try:
                all_buttons = driver.find_elements(By.XPATH, "//button | //input[@type='submit'] | //input[@type='button']")
                
                for button in all_buttons:
                    if button.is_displayed() and button.is_enabled():
                        button_text = (button.text or button.get_attribute('value') or '').lower()
                        if 'submit' in button_text:
                            second_submit_button = button
                            logger.info(f" Found second Submit button with text: {button.text or button.get_attribute('value')}")
                            break
                            
            except Exception as e:
                logger.warning(f"Alternative second Submit button search in iframe failed: {str(e)}")
        
        # ===== MODIFIED LOGIC: HANDLE CASE WHERE SECOND SUBMIT BUTTON IS NOT FOUND =====
        if not second_submit_button:
            logger.warning(" Second Submit button not found in iframe - this may be expected in some cases")
            take_screenshot(driver, "second_submit_button_not_found_iframe")
            logger.info(" Continuing workflow without second submit - switching back to main content")
            driver.switch_to.default_content()
            logger.info(" Successfully switched back to main content")
            time.sleep(3)
            wait_for_page_load(driver)
            take_screenshot(driver, "after_skipping_second_submit")
            logger.info(" Radiation treatment iframe popup handling completed with second submit bypass")
            return True
        
        # If we found the second submit button, continue with normal flow
        # Highlight the second Submit button with RED border
        driver.execute_script("arguments[0].style.border='3px solid red'", second_submit_button)
        driver.execute_script("arguments[0].style.backgroundColor='#FFE6E6'", second_submit_button)
        take_screenshot(driver, "second_submit_button_found_highlighted_iframe")
        
        # Click the second Submit button
        logger.info(" Clicking second Submit button in iframe...")
        driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", second_submit_button)
        time.sleep(1)
        
        if safe_click(driver, second_submit_button, "Second Submit button in iframe"):
            logger.info(" Successfully clicked second Submit button in iframe")
            time.sleep(3)
            take_screenshot(driver, "after_second_submit_click_iframe")
        else:
            logger.error(" Failed to click second Submit button in iframe")
            driver.switch_to.default_content()
            return False
        
        # ===== STEP 6: SWITCH BACK TO MAIN CONTENT =====
        logger.info(" Switching back to main content...")
        driver.switch_to.default_content()
        logger.info(" Successfully switched back to main content")
        
        # Wait for page to process the submission
        time.sleep(3)
        wait_for_page_load(driver)
        take_screenshot(driver, "after_complete_iframe_popup_handled")
        
        # ===== FINAL VERIFICATION =====
        current_url = driver.current_url
        page_title = driver.title
        logger.info(f" Complete iframe popup handling finished!")
        logger.info(f"Current URL: {current_url}")
        logger.info(f"Current Title: {page_title}")
        
        # Check if iframe popup is gone
        try:
            remaining_iframes = driver.find_elements(By.XPATH, "//iframe[@name='_iframe-HPDOReviewWndw']")
            if not remaining_iframes:
                logger.info(" Popup iframe appears to have been dismissed successfully")
            else:
                logger.info(" Popup iframe may still be present")
        except:
            logger.info(" Complete iframe popup handling verification completed")
        
        logger.info(" Complete radiation treatment iframe popup handled successfully!")
        return True
        
    except Exception as e:
        logger.error(f" Complete iframe popup handling failed: {str(e)}")
        logger.error(traceback.format_exc())
        take_screenshot(driver, "complete_iframe_popup_handling_error")
        
        # Make sure to switch back to main content even if there's an error
        try:
            driver.switch_to.default_content()
            logger.info(" Switched back to main content after error")
        except:
            pass
            
        return False

def fill_patient_eligibility_form(driver, patient_data):
    """
    Fill patient eligibility lookup form with values from CSV data.
    Follows the same highlighting and coloring approach as other functions.
    
    Args:
        driver: Selenium WebDriver instance
        patient_data: Dictionary containing patient data from CSV
    """
    logger.info("Starting patient eligibility form filling...")
    
    # Get patient data from CSV
    PATIENT_ID = patient_data.get('PATIENT_ID')
    PATIENT_DOB = patient_data.get('PATIENT_DOB')
    PATIENT_LAST_NAME = patient_data.get('PATIENT_LAST_NAME')
    
    logger.info(f"Using patient data: ID={PATIENT_ID}, DOB={PATIENT_DOB}, Last Name={PATIENT_LAST_NAME}")
    
    try:
        # Wait for page to load
        time.sleep(5)
        take_screenshot(driver, "patient_eligibility_page_loaded")
        
        # Get current page info
        current_url = driver.current_url
        page_title = driver.title
        logger.info(f"Patient Eligibility URL: {current_url}")
        logger.info(f"Patient Eligibility Title: {page_title}")
        
        # ===== STEP 1: FIND AND FILL PATIENT ID FIELD =====
        logger.info(" Step 1: Looking for Patient ID field...")
        
        patient_id_selectors = [
            "//input[preceding-sibling::*[contains(text(), 'Patient ID')] or following-sibling::*[contains(text(), 'Patient ID')]]",
            "//input[contains(@name, 'PatientID') or contains(@id, 'PatientID')]",
            "//input[contains(@name, 'patient') and contains(@name, 'id')]",
            "//label[contains(text(), 'Patient ID')]/following-sibling::input",
            "//label[contains(text(), 'Patient ID')]/../input",
            "input[name*='PatientID']",
            "input[id*='PatientID']",
            "//input[@type='text'][position()=1]",  # Fallback to first text input
        ]
        
        patient_id_field = None
        
        for selector in patient_id_selectors:
            try:
                if selector.startswith("//") or selector.startswith("("):
                    elements = driver.find_elements(By.XPATH, selector)
                else:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        patient_id_field = elem
                        logger.info(f" Found Patient ID field with selector: {selector}")
                        break
                
                if patient_id_field:
                    break
                    
            except Exception as e:
                logger.debug(f"Patient ID field selector {selector} failed: {str(e)}")
                continue
        
        if not patient_id_field:
            logger.error(" Could not find Patient ID field")
            take_screenshot(driver, "patient_id_field_not_found")
            return False
        
        # Highlight the Patient ID field with GREEN border (same as previous functions)
        driver.execute_script("arguments[0].style.border='3px solid green'", patient_id_field)
        driver.execute_script("arguments[0].style.backgroundColor='#E6FFE6'", patient_id_field)  # Light green background
        take_screenshot(driver, "patient_id_field_found")
        
        # Fill the Patient ID field
        logger.info(f" Filling Patient ID field with: {PATIENT_ID}")
        
        # Scroll to element and click to focus
        driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", patient_id_field)
        time.sleep(1)
        
        # Click to focus using ActionChains (same method as login function)
        ActionChains(driver).move_to_element(patient_id_field).click().perform()
        logger.info("Clicked Patient ID field with ActionChains")
        time.sleep(1)
        
        # Clear field first
        patient_id_field.clear()
        time.sleep(0.5)
        
        # Type Patient ID character by character (same method as login function)
        for char in PATIENT_ID:
            patient_id_field.send_keys(char)
            time.sleep(0.1)
        
        # Verify the value was entered
        entered_value = patient_id_field.get_attribute('value')
        logger.info(f"Patient ID field value: {entered_value}")
        
        if entered_value != PATIENT_ID:
            logger.warning(f"Expected: {PATIENT_ID}, Got: {entered_value}")
        
        take_screenshot(driver, "patient_id_filled")
        
        # ===== STEP 2: FIND AND FILL DATE OF BIRTH FIELD =====
        logger.info(" Step 2: Looking for Date of Birth field...")
        
        dob_field_selectors = [
            "//input[preceding-sibling::*[contains(text(), 'Date Of Birth')] or following-sibling::*[contains(text(), 'Date Of Birth')]]",
            "//input[contains(@name, 'DateOfBirth') or contains(@id, 'DateOfBirth')]",
            "//input[contains(@name, 'DOB') or contains(@id, 'DOB')]",
            "//input[contains(@placeholder, 'MM/DD/YYYY')]",
            "//label[contains(text(), 'Date Of Birth')]/following-sibling::input",
            "//label[contains(text(), 'Date Of Birth')]/../input",
            "input[name*='DateOfBirth']",
            "input[id*='DateOfBirth']",
            "input[placeholder*='MM/DD/YYYY']",
            "//input[@type='text'][position()=2]",  # Fallback to second text input
        ]
        
        dob_field = None
        
        for selector in dob_field_selectors:
            try:
                if selector.startswith("//") or selector.startswith("("):
                    elements = driver.find_elements(By.XPATH, selector)
                else:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        # Skip if this is the same element as patient_id_field
                        if elem != patient_id_field:
                            dob_field = elem
                            logger.info(f" Found Date of Birth field with selector: {selector}")
                            break
                
                if dob_field:
                    break
                    
            except Exception as e:
                logger.debug(f"Date of Birth field selector {selector} failed: {str(e)}")
                continue
        
        if not dob_field:
            logger.error(" Could not find Date of Birth field")
            take_screenshot(driver, "dob_field_not_found")
            return False
        
        # Highlight the Date of Birth field with BLUE border (same as previous functions)
        driver.execute_script("arguments[0].style.border='3px solid blue'", dob_field)
        driver.execute_script("arguments[0].style.backgroundColor='#E6F3FF'", dob_field)  # Light blue background
        take_screenshot(driver, "dob_field_found")
        
        # Fill the Date of Birth field
        logger.info(f" Filling Date of Birth field with: {PATIENT_DOB}")
        
        # Scroll to element and click to focus
        driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", dob_field)
        time.sleep(1)
        
        # Click to focus using ActionChains (same method as login function)
        ActionChains(driver).move_to_element(dob_field).click().perform()
        logger.info("Clicked Date of Birth field with ActionChains")
        time.sleep(1)
        
        # Clear field first
        dob_field.clear()
        time.sleep(0.5)
        
        # Type DOB character by character (same method as login function)
        for char in PATIENT_DOB:
            dob_field.send_keys(char)
            time.sleep(0.1)
        
        # Verify the value was entered
        entered_dob_value = dob_field.get_attribute('value')
        logger.info(f"Date of Birth field value: {entered_dob_value}")
        
        if entered_dob_value != PATIENT_DOB:
            logger.warning(f"Expected: {PATIENT_DOB}, Got: {entered_dob_value}")
        
        take_screenshot(driver, "dob_field_filled")
        
        # ===== STEP 3: FIND AND FILL PATIENT LAST NAME FIELD =====
        logger.info(" Step 3: Looking for Patient Last Name field...")
        
        last_name_field_selectors = [
            "//input[preceding-sibling::*[contains(text(), 'Patient Last Name')] or following-sibling::*[contains(text(), 'Patient Last Name')]]",
            "//input[contains(@name, 'LastName') or contains(@id, 'LastName')]",
            "//input[contains(@name, 'PatientName') or contains(@id, 'PatientName')]",
            "//label[contains(text(), 'Patient Last Name')]/following-sibling::input",
            "//label[contains(text(), 'Patient Last Name')]/../input",
            "//label[contains(text(), 'Last Name')]/following-sibling::input",
            "//label[contains(text(), 'Last Name')]/../input",
            "input[name*='LastName']",
            "input[id*='LastName']",
            "input[name*='PatientName']",
            "//input[@type='text'][position()=3]",  # Fallback to third text input
        ]
        
        last_name_field = None
        
        for selector in last_name_field_selectors:
            try:
                if selector.startswith("//") or selector.startswith("("):
                    elements = driver.find_elements(By.XPATH, selector)
                else:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        # Skip if this is the same element as patient_id_field or dob_field
                        if elem != patient_id_field and elem != dob_field:
                            last_name_field = elem
                            logger.info(f" Found Patient Last Name field with selector: {selector}")
                            break
                
                if last_name_field:
                    break
                    
            except Exception as e:
                logger.debug(f"Patient Last Name field selector {selector} failed: {str(e)}")
                continue
        
        if not last_name_field:
            logger.error(" Could not find Patient Last Name field")
            take_screenshot(driver, "last_name_field_not_found")
            return False
        
        # Highlight the Patient Last Name field with ORANGE border
        driver.execute_script("arguments[0].style.border='3px solid orange'", last_name_field)
        driver.execute_script("arguments[0].style.backgroundColor='#FFF3E6'", last_name_field)  # Light orange background
        take_screenshot(driver, "last_name_field_found")
        
        # Fill the Patient Last Name field
        logger.info(f" Filling Patient Last Name field with: {PATIENT_LAST_NAME}")
        
        # Scroll to element and click to focus
        driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", last_name_field)
        time.sleep(1)
        
        # Click to focus using ActionChains (same method as login function)
        ActionChains(driver).move_to_element(last_name_field).click().perform()
        logger.info("Clicked Patient Last Name field with ActionChains")
        time.sleep(1)
        
        # Clear field first
        last_name_field.clear()
        time.sleep(0.5)
        
        # Type Last Name character by character (same method as login function)
        for char in PATIENT_LAST_NAME:
            last_name_field.send_keys(char)
            time.sleep(0.1)
        
        # Verify the value was entered
        entered_last_name_value = last_name_field.get_attribute('value')
        logger.info(f"Patient Last Name field value: {entered_last_name_value}")
        
        if entered_last_name_value != PATIENT_LAST_NAME:
            logger.warning(f"Expected: {PATIENT_LAST_NAME}, Got: {entered_last_name_value}")
        
        take_screenshot(driver, "last_name_field_filled")
        
        # ===== STEP 4: FIND AND CLICK ELIGIBILITY LOOKUP BUTTON =====
        logger.info(" Step 4: Looking for 'Eligibility Lookup' button...")
        
        eligibility_lookup_selectors = [
            "//button[contains(text(), 'ELIGIBILITY LOOKUP')]",
            "//input[@type='submit' and contains(@value, 'ELIGIBILITY LOOKUP')]",
            "//button[contains(@value, 'ELIGIBILITY LOOKUP')]",
            "//input[@type='button' and contains(@value, 'ELIGIBILITY LOOKUP')]",
            "//button[contains(text(), 'Eligibility Lookup')]",
            "//input[contains(@value, 'Eligibility Lookup')]",
            "button[value*='ELIGIBILITY'][value*='LOOKUP']",
            "input[value*='ELIGIBILITY'][value*='LOOKUP']",
            "//button[contains(text(), 'LOOKUP')]",  # Fallback to any LOOKUP button
            "//input[@type='submit' and contains(@value, 'LOOKUP')]"
        ]
        
        eligibility_button = None
        
        for selector in eligibility_lookup_selectors:
            try:
                if selector.startswith("//") or selector.startswith("("):
                    elements = driver.find_elements(By.XPATH, selector)
                else:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        eligibility_button = elem
                        logger.info(f" Found Eligibility Lookup button with selector: {selector}")
                        break
                
                if eligibility_button:
                    break
                    
            except Exception as e:
                logger.debug(f"Eligibility Lookup button selector {selector} failed: {str(e)}")
                continue
        
        # Alternative approach: Find any button with "eligibility" or "lookup" text
        if not eligibility_button:
            logger.info("🔍 Using alternative approach to find Eligibility Lookup button...")
            try:
                all_buttons = driver.find_elements(By.XPATH, "//button | //input[@type='submit'] | //input[@type='button']")
                
                for button in all_buttons:
                    if button.is_displayed() and button.is_enabled():
                        button_text = (button.text or button.get_attribute('value') or '').lower()
                        if ('eligibility' in button_text and 'lookup' in button_text) or 'eligibility lookup' in button_text:
                            eligibility_button = button
                            logger.info(f" Found Eligibility Lookup button with text: {button.text or button.get_attribute('value')}")
                            break
                        elif 'lookup' in button_text:  # Fallback to any lookup button
                            eligibility_button = button
                            logger.info(f" Found Lookup button as fallback: {button.text or button.get_attribute('value')}")
                            break
                            
            except Exception as e:
                logger.warning(f"Alternative Eligibility Lookup button search failed: {str(e)}")
        
        if not eligibility_button:
            logger.error(" Could not find Eligibility Lookup button")
            take_screenshot(driver, "eligibility_button_not_found")
            return False
        
        # Highlight the Eligibility Lookup button with RED border (same as previous functions)
        driver.execute_script("arguments[0].style.border='3px solid red'", eligibility_button)
        driver.execute_script("arguments[0].style.backgroundColor='#FFE6E6'", eligibility_button)  # Light red background
        take_screenshot(driver, "eligibility_button_found_highlighted")
        
        # Click the Eligibility Lookup button
        logger.info(" Clicking 'Eligibility Lookup' button...")
        if safe_click(driver, eligibility_button, "Eligibility Lookup button"):
            logger.info(" Successfully clicked 'Eligibility Lookup' button")
            time.sleep(5)  # Wait longer for search results
            wait_for_page_load(driver)
            take_screenshot(driver, "after_eligibility_lookup_click")
        else:
            logger.error(" Failed to click 'Eligibility Lookup' button")
            return False
        
        # ===== STEP 5: FIND AND CLICK SELECT BUTTON IN RESULTS TABLE =====
        logger.info(" Step 5: Looking for 'Select' button in search results table...")
        
        # Wait for search results to load
        time.sleep(3)
        
        select_button_selectors = [
            "//table//button[contains(text(), 'SELECT')]",
            "//table//input[@type='submit' and contains(@value, 'SELECT')]",
            "//table//button[contains(@value, 'SELECT')]",
            "//table//input[@type='button' and contains(@value, 'SELECT')]",
            "//td//button[contains(text(), 'SELECT')]",
            "//td//input[contains(@value, 'SELECT')]",
            "//tr//button[contains(text(), 'SELECT')]",
            "//tr//input[contains(@value, 'SELECT')]",
            "button[value*='SELECT']",
            "input[value*='SELECT']",
            "//button[contains(text(), 'Select')]",  # Case variation
            "//input[contains(@value, 'Select')]"
        ]
        
        select_button = None
        
        for selector in select_button_selectors:
            try:
                if selector.startswith("//") or selector.startswith("("):
                    elements = driver.find_elements(By.XPATH, selector)
                else:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        select_button = elem
                        logger.info(f" Found Select button with selector: {selector}")
                        break
                
                if select_button:
                    break
                    
            except Exception as e:
                logger.debug(f"Select button selector {selector} failed: {str(e)}")
                continue
        
        # Alternative approach: Find any button with "select" text in table context
        if not select_button:
            logger.info("🔍 Using alternative approach to find Select button in table...")
            try:
                # First try to find the table
                tables = driver.find_elements(By.TAG_NAME, "table")
                if tables:
                    for table in tables:
                        if table.is_displayed():
                            # Look for buttons within this table
                            table_buttons = table.find_elements(By.XPATH, ".//button | .//input[@type='submit'] | .//input[@type='button']")
                            for button in table_buttons:
                                if button.is_displayed() and button.is_enabled():
                                    button_text = (button.text or button.get_attribute('value') or '').lower()
                                    if 'select' in button_text:
                                        select_button = button
                                        logger.info(f" Found Select button in table with text: {button.text or button.get_attribute('value')}")
                                        break
                            if select_button:
                                break
                
                # If no table found, look for any select button
                if not select_button:
                    all_buttons = driver.find_elements(By.XPATH, "//button | //input[@type='submit'] | //input[@type='button']")
                    for button in all_buttons:
                        if button.is_displayed() and button.is_enabled():
                            button_text = (button.text or button.get_attribute('value') or '').lower()
                            if 'select' in button_text:
                                select_button = button
                                logger.info(f" Found Select button with text: {button.text or button.get_attribute('value')}")
                                break
                            
            except Exception as e:
                logger.warning(f"Alternative Select button search failed: {str(e)}")
        
        if not select_button:
            logger.error(" Could not find Select button in search results")
            take_screenshot(driver, "select_button_not_found")
            return False
        
        # Highlight the Select button with PURPLE border
        driver.execute_script("arguments[0].style.border='3px solid purple'", select_button)
        driver.execute_script("arguments[0].style.backgroundColor='#E6E6FA'", select_button)  # Light purple background
        take_screenshot(driver, "select_button_found_highlighted")
        
        # Click the Select button
        logger.info(" Clicking 'Select' button in search results...")
        if safe_click(driver, select_button, "Select button"):
            logger.info("Successfully clicked 'Select' button")
            time.sleep(3)
            wait_for_page_load(driver)
            take_screenshot(driver, "after_select_click")
        else:
            logger.error(" Failed to click 'Select' button")
            return False
        
        # ===== STEP 6: FIND AND CLICK CONTINUE BUTTON =====
        logger.info(" Step 6: Looking for 'Continue' button...")
        
        # Wait for page to load after selection
        time.sleep(3)
        
        continue_button_selectors = [
            "//button[contains(text(), 'CONTINUE')]",
            "//input[@type='submit' and contains(@value, 'CONTINUE')]",
            "//button[contains(@value, 'CONTINUE')]",
            "//input[@type='button' and contains(@value, 'CONTINUE')]",
            "//button[contains(text(), 'Continue')]",
            "//input[contains(@value, 'Continue')]",
            "#ct100_BodyContent_ContentPlaceHolder1_UcFooter1_btnContinue",
            "button[value*='CONTINUE']",
            "input[value*='CONTINUE']",
            "button[value*='Continue']",
            "input[value*='Continue']",
            "//button[contains(text(), 'NEXT')]",  # Fallback to NEXT button
            "//input[@type='submit' and contains(@value, 'NEXT')]"
        ]
        
        continue_button = None
        
        for selector in continue_button_selectors:
            try:
                if selector.startswith("//") or selector.startswith("("):
                    elements = driver.find_elements(By.XPATH, selector)
                else:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        continue_button = elem
                        logger.info(f" Found Continue button with selector: {selector}")
                        break
                
                if continue_button:
                    break
                    
            except Exception as e:
                logger.debug(f"Continue button selector {selector} failed: {str(e)}")
                continue
        
        # Alternative approach: Find any button with "continue" or "next" text
        if not continue_button:
            logger.info("🔍 Using alternative approach to find Continue button...")
            try:
                all_buttons = driver.find_elements(By.XPATH, "//button | //input[@type='submit'] | //input[@type='button']")
                
                for button in all_buttons:
                    if button.is_displayed() and button.is_enabled():
                        button_text = (button.text or button.get_attribute('value') or '').lower()
                        if 'continue' in button_text:
                            continue_button = button
                            logger.info(f" Found Continue button with text: {button.text or button.get_attribute('value')}")
                            break
                        elif 'next' in button_text:  # Fallback to any next button
                            continue_button = button
                            logger.info(f" Found Next button as fallback: {button.text or button.get_attribute('value')}")
                            break
                            
            except Exception as e:
                logger.warning(f"Alternative Continue button search failed: {str(e)}")
        
        if not continue_button:
            logger.error(" Could not find Continue button")
            take_screenshot(driver, "continue_button_not_found")
            return False
        
        # Highlight the Continue button with CYAN border (new color to distinguish from previous steps)
        driver.execute_script("arguments[0].style.border='3px solid cyan'", continue_button)
        driver.execute_script("arguments[0].style.backgroundColor='#E0FFFF'", continue_button)  # Light cyan background
        take_screenshot(driver, "continue_button_found_highlighted")
        
        # Click the Continue button
        logger.info(" Clicking 'Continue' button...")
        if safe_click(driver, continue_button, "Continue button"):
            logger.info("Successfully clicked 'Continue' button")
            time.sleep(3)
            wait_for_page_load(driver)
            take_screenshot(driver, "after_continue_click")
        else:
            logger.error(" Failed to click 'Continue' button")
            return False
        
        # ===== FINAL VERIFICATION =====
        current_url = driver.current_url
        page_title = driver.title
        logger.info(f" Patient eligibility lookup completed!")
        logger.info(f"Current URL: {current_url}")
        logger.info(f"Current Title: {page_title}")
        
        logger.info(" Patient eligibility form filling and lookup completed successfully!")
        return True
        
    except Exception as e:
        logger.error(f" Patient eligibility form filling failed: {str(e)}")
        logger.error(traceback.format_exc())
        take_screenshot(driver, "patient_eligibility_error")
        return False

def select_procedure_and_diagnosis(driver, patient_data):
    """
    Select procedure and diagnosis from CSV data.
    
    Args:
        driver: Selenium WebDriver instance
        patient_data: Dictionary containing patient data from CSV
    """
    logger.info("Starting procedure and diagnosis selection...")
    
    # Get procedure and diagnosis from CSV
    PROCEDURE_SELECTION = patient_data.get('PROCEDURE_SELECTION')
    DIAGNOSIS_CODE = patient_data.get('DIAGNOSIS_CODE')
    
    logger.info(f"Using procedure={PROCEDURE_SELECTION}, diagnosis={DIAGNOSIS_CODE}")
    
    try:
        # Wait for page to load
        time.sleep(5)
        take_screenshot(driver, "procedure_diagnosis_page_loaded")
        
        # Get current page info
        current_url = driver.current_url
        page_title = driver.title
        logger.info(f"Procedure & Diagnosis URL: {current_url}")
        logger.info(f"Procedure & Diagnosis Title: {page_title}")
        
        # ===== STEP 1: FIND AND CLICK LEFT PROCEDURE DROPDOWN =====
        logger.info(" Step 1: Looking for left procedure dropdown...")
        
        procedure_dropdown_selectors = [
            "//select[preceding-sibling::*[contains(text(), 'Select a Procedure by CPT Code')] or following-sibling::*[contains(text(), 'Select a Procedure by CPT Code')]]",
            "//select[contains(@name, 'Procedure') or contains(@id, 'Procedure')]",
            "//select[contains(@name, 'CPT') or contains(@id, 'CPT')]",
            "//select[option[contains(text(), 'RCESOP')] or option[contains(text(), 'RCADRE')] or option[contains(text(), 'RCLIVE')]]",
            "//label[contains(text(), 'Select a Procedure')]/following-sibling::select",
            "//label[contains(text(), 'Select a Procedure')]/../select",
            "select[name*='Procedure']",
            "select[id*='Procedure']",
            "select[name*='CPT']",
            "//select[position()=1]",  # Fallback to first select element
        ]
        
        procedure_dropdown = None
        
        for selector in procedure_dropdown_selectors:
            try:
                if selector.startswith("//") or selector.startswith("("):
                    elements = driver.find_elements(By.XPATH, selector)
                else:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        procedure_dropdown = elem
                        logger.info(f" Found procedure dropdown with selector: {selector}")
                        break
                
                if procedure_dropdown:
                    break
                    
            except Exception as e:
                logger.debug(f"Procedure dropdown selector {selector} failed: {str(e)}")
                continue
        
        if not procedure_dropdown:
            logger.error(" Could not find procedure dropdown")
            take_screenshot(driver, "procedure_dropdown_not_found")
            return False
        
        # Highlight the procedure dropdown with GREEN border
        driver.execute_script("arguments[0].style.border='3px solid green'", procedure_dropdown)
        driver.execute_script("arguments[0].style.backgroundColor='#E6FFE6'", procedure_dropdown)  # Light green background
        take_screenshot(driver, "procedure_dropdown_found")
        
        # Click procedure dropdown to open it
        logger.info(" Clicking procedure dropdown...")
        if safe_click(driver, procedure_dropdown, "Procedure dropdown"):
            logger.info(" Successfully clicked procedure dropdown")
            time.sleep(2)
        else:
            logger.error(" Failed to click procedure dropdown")
            return False
        
        # ===== STEP 2: SELECT PROCEDURE FROM DROPDOWN =====
        logger.info(f" Step 2: Looking for {PROCEDURE_SELECTION} option...")
        
        # Wait for dropdown options to load
        time.sleep(2)
        
        procedure_option_selectors = [
            f"//option[contains(text(), '{PROCEDURE_SELECTION}')]",
            f"//option[@value='{PROCEDURE_SELECTION}']",
            f"//select//option[text()='{PROCEDURE_SELECTION}']",
            f"//option[normalize-space(text())='{PROCEDURE_SELECTION}']"
        ]
        
        procedure_option = None
        
        for selector in procedure_option_selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                for elem in elements:
                    if elem.is_displayed():
                        procedure_option = elem
                        logger.info(f" Found {PROCEDURE_SELECTION} option with selector: {selector}")
                        break
                
                if procedure_option:
                    break
                    
            except Exception as e:
                logger.debug(f"{PROCEDURE_SELECTION} option selector {selector} failed: {str(e)}")
                continue
        
        # Alternative approach: Use Select class from Selenium
        if not procedure_option:
            logger.info(f"🔍 Using Select class to find {PROCEDURE_SELECTION} option...")
            try:
                from selenium.webdriver.support.ui import Select
                select_element = Select(procedure_dropdown)
                
                # Try to select by visible text
                select_element.select_by_visible_text(PROCEDURE_SELECTION)
                logger.info(f" Selected {PROCEDURE_SELECTION} using Select class")
                time.sleep(2)
                take_screenshot(driver, "procedure_selected")
                
            except Exception as e:
                logger.warning(f"Select class approach failed: {str(e)}")
                
                # Manual option finding
                try:
                    options = procedure_dropdown.find_elements(By.TAG_NAME, "option")
                    for option in options:
                        if PROCEDURE_SELECTION in option.text:
                            procedure_option = option
                            logger.info(f"Found {PROCEDURE_SELECTION} option manually")
                            break
                except Exception as e2:
                    logger.error(f"Manual option search failed: {str(e2)}")
        
        if procedure_option:
            # Highlight the procedure option
            driver.execute_script("arguments[0].style.border='3px solid blue'", procedure_option)
            driver.execute_script("arguments[0].style.backgroundColor='#E6F3FF'", procedure_option)  # Light blue background
            take_screenshot(driver, "procedure_option_found")
            
            # Click procedure option
            logger.info(f" Selecting {PROCEDURE_SELECTION} option...")
            if safe_click(driver, procedure_option, f"{PROCEDURE_SELECTION} option"):
                logger.info(f" Successfully selected {PROCEDURE_SELECTION}")
                time.sleep(3)
                take_screenshot(driver, "procedure_selected")
            else:
                logger.error(f" Failed to select {PROCEDURE_SELECTION}")
                return False
        
        # ===== STEP 3: FIND AND HIGHLIGHT DIAGNOSIS INPUT FIELD =====
        logger.info(" Step 3: Looking for diagnosis input field...")
        
        # Wait for page to update after procedure selection
        time.sleep(3)
        
        diagnosis_input_selectors = [
            "//input[preceding-sibling::*[contains(text(), 'Select a Primary Diagnosis Code')] or following-sibling::*[contains(text(), 'Select a Primary Diagnosis Code')]]",
            "//input[contains(@name, 'Diagnosis') or contains(@id, 'Diagnosis')]",
            "//input[contains(@name, 'ICD') or contains(@id, 'ICD')]",
            "//input[contains(@placeholder, 'diagnosis') or contains(@placeholder, 'code')]",
            "//label[contains(text(), 'Primary Diagnosis')]/following-sibling::input",
            "//label[contains(text(), 'Primary Diagnosis')]/../input",
            "//div[contains(text(), 'Select a Primary Diagnosis Code')]//input",
            "input[name*='Diagnosis']",
            "input[id*='Diagnosis']",
            "input[name*='ICD']",
            "//input[@type='text'][position()=1]",  # Fallback to first text input in diagnosis section
        ]
        
        diagnosis_input = None
        
        for selector in diagnosis_input_selectors:
            try:
                if selector.startswith("//") or selector.startswith("("):
                    elements = driver.find_elements(By.XPATH, selector)
                else:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        # Check if this input is in the diagnosis section
                        parent_text = ""
                        try:
                            parent = elem.find_element(By.XPATH, "../..")
                            parent_text = parent.text.lower()
                        except:
                            pass
                        
                        if 'diagnosis' in parent_text or 'primary' in parent_text or not diagnosis_input:
                            diagnosis_input = elem
                            logger.info(f" Found diagnosis input field with selector: {selector}")
                            break
                
                if diagnosis_input:
                    break
                    
            except Exception as e:
                logger.debug(f"Diagnosis input selector {selector} failed: {str(e)}")
                continue
        
        if not diagnosis_input:
            logger.error(" Could not find diagnosis input field")
            take_screenshot(driver, "diagnosis_input_not_found")
            return False
        
        # Highlight the diagnosis input field with ORANGE border
        driver.execute_script("arguments[0].style.border='3px solid orange'", diagnosis_input)
        driver.execute_script("arguments[0].style.backgroundColor='#FFF3E6'", diagnosis_input)  # Light orange background
        take_screenshot(driver, "diagnosis_input_found")
        
        # ===== STEP 4: FILL DIAGNOSIS CODE =====
        logger.info(f" Step 4: Filling diagnosis input field with: {DIAGNOSIS_CODE}")
        
        # Scroll to element and click to focus
        driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", diagnosis_input)
        time.sleep(1)
        
        # Click to focus using ActionChains 
        ActionChains(driver).move_to_element(diagnosis_input).click().perform()
        logger.info("Clicked diagnosis input field with ActionChains")
        time.sleep(1)
        
        # Clear field first
        diagnosis_input.clear()
        time.sleep(0.5)
        
        # Type diagnosis code character by character 
        for char in DIAGNOSIS_CODE:
            diagnosis_input.send_keys(char)
            time.sleep(0.1)
        
        # Verify the value was entered
        entered_diagnosis_value = diagnosis_input.get_attribute('value')
        logger.info(f"Diagnosis input field value: {entered_diagnosis_value}")
        
        if entered_diagnosis_value != DIAGNOSIS_CODE:
            logger.warning(f"Expected: {DIAGNOSIS_CODE}, Got: {entered_diagnosis_value}")
        
        take_screenshot(driver, "diagnosis_code_filled")
        
        # ===== STEP 5: FIND AND CLICK LOOKUP BUTTON =====
        logger.info(" Step 5: Looking for 'Lookup' button...")
        
        lookup_button_selectors = [
            "//button[contains(text(), 'LOOKUP')]",
            "//input[@type='submit' and contains(@value, 'LOOKUP')]",
            "//button[contains(@value, 'LOOKUP')]",
            "//input[@type='button' and contains(@value, 'LOOKUP')]",
            "//button[contains(text(), 'Lookup')]",
            "//input[contains(@value, 'Lookup')]",
            "//div[contains(text(), 'Primary Diagnosis')]//button[contains(text(), 'LOOKUP')]",
            "//div[contains(text(), 'Primary Diagnosis')]//input[contains(@value, 'LOOKUP')]",
            "button[value*='LOOKUP']",
            "input[value*='LOOKUP']",
            "button[value*='Lookup']",
            "input[value*='Lookup']"
        ]
        
        lookup_button = None
        
        for selector in lookup_button_selectors:
            try:
                if selector.startswith("//") or selector.startswith("("):
                    elements = driver.find_elements(By.XPATH, selector)
                else:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        # Check if this button is near the diagnosis input
                        try:
                            # Get the position of both elements to ensure we're clicking the right lookup button
                            input_location = diagnosis_input.location
                            button_location = elem.location
                            
                            # If button is reasonably close to the input field 
                            if abs(input_location['y'] - button_location['y']) < 200:
                                lookup_button = elem
                                logger.info(f" Found Lookup button with selector: {selector}")
                                break
                        except:
                            # If we can't check position, just take the first match
                            lookup_button = elem
                            logger.info(f" Found Lookup button with selector: {selector} (position check failed)")
                            break
                
                if lookup_button:
                    break
                    
            except Exception as e:
                logger.debug(f"Lookup button selector {selector} failed: {str(e)}")
                continue
        
        # Alternative approach: Find any button with "lookup" text near the diagnosis input
        if not lookup_button:
            logger.info("🔍 Using alternative approach to find Lookup button...")
            try:
                all_buttons = driver.find_elements(By.XPATH, "//button | //input[@type='submit'] | //input[@type='button']")
                
                for button in all_buttons:
                    if button.is_displayed() and button.is_enabled():
                        button_text = (button.text or button.get_attribute('value') or '').lower()
                        if 'lookup' in button_text:
                            try:
                                # Get the position of both elements to ensure we're clicking the right lookup button
                                input_location = diagnosis_input.location
                                button_location = button.location
                                
                                # If button is reasonably close to the input field (within 200px vertically)
                                if abs(input_location['y'] - button_location['y']) < 200:
                                    lookup_button = button
                                    logger.info(f" Found Lookup button with text: {button.text or button.get_attribute('value')}")
                                    break
                            except:
                                # If we can't check position, just take the first match
                                lookup_button = button
                                logger.info(f" Found Lookup button with text: {button.text or button.get_attribute('value')} (position check failed)")
                                break
                            
            except Exception as e:
                logger.warning(f"Alternative Lookup button search failed: {str(e)}")
        
        if not lookup_button:
            logger.error(" Could not find Lookup button")
            take_screenshot(driver, "lookup_button_not_found")
            return False
        
        # Highlight the Lookup button with RED border
        driver.execute_script("arguments[0].style.border='3px solid red'", lookup_button)
        driver.execute_script("arguments[0].style.backgroundColor='#FFE6E6'", lookup_button)  # Light red background
        take_screenshot(driver, "lookup_button_found_highlighted")
        
        # Click the Lookup button
        logger.info(" Clicking 'Lookup' button...")
        if safe_click(driver, lookup_button, "Lookup button"):
            logger.info(" Successfully clicked 'Lookup' button")
            time.sleep(3)
            wait_for_page_load(driver)
            take_screenshot(driver, "after_lookup_click")
        else:
            logger.error(" Failed to click 'Lookup' button")
            return False
          
        # ===== STEP 6: FIND AND CLICK CONTINUE BUTTON =====
        logger.info(" Step 6: Looking for 'Continue' button...")
        
        # Wait for page to update after diagnosis selection
        time.sleep(3)
        
        continue_button_selectors = [
            "//button[contains(text(), 'CONTINUE')]",
            "//input[@type='submit' and contains(@value, 'CONTINUE')]",
            "//button[contains(@value, 'CONTINUE')]",
            "//input[@type='button' and contains(@value, 'CONTINUE')]",
            "//button[contains(text(), 'Continue')]",
            "//input[contains(@value, 'Continue')]",
            "#ct100_BodyContent_ContentPlaceHolder1_UcFooter1_btnContinue",
            "button[value*='CONTINUE']",
            "input[value*='CONTINUE']",
            "button[value*='Continue']",
            "input[value*='Continue']",
            "//button[contains(text(), 'NEXT')]",  # Fallback to NEXT button
            "//input[@type='submit' and contains(@value, 'NEXT')]"
        ]
        
        continue_button = None
        
        for selector in continue_button_selectors:
            try:
                if selector.startswith("//") or selector.startswith("("):
                    elements = driver.find_elements(By.XPATH, selector)
                else:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        continue_button = elem
                        logger.info(f"Found Continue button with selector: {selector}")
                        break
                
                if continue_button:
                    break
                    
            except Exception as e:
                logger.debug(f"Continue button selector {selector} failed: {str(e)}")
                continue
        
        # Alternative approach: Find any button with "continue" or "next" text
        if not continue_button:
            logger.info(" Using alternative approach to find Continue button...")
            try:
                all_buttons = driver.find_elements(By.XPATH, "//button | //input[@type='submit'] | //input[@type='button']")
                
                for button in all_buttons:
                    if button.is_displayed() and button.is_enabled():
                        button_text = (button.text or button.get_attribute('value') or '').lower()
                        if 'continue' in button_text:
                            continue_button = button
                            logger.info(f" Found Continue button with text: {button.text or button.get_attribute('value')}")
                            break
                        elif 'next' in button_text:  # Fallback to any next button
                            continue_button = button
                            logger.info(f" Found Next button as fallback: {button.text or button.get_attribute('value')}")
                            break
                            
            except Exception as e:
                logger.warning(f"Alternative Continue button search failed: {str(e)}")
        
        if not continue_button:
            logger.error(" Could not find Continue button")
            take_screenshot(driver, "continue_button_not_found")
            return False
        
        # Highlight the Continue button with CYAN border
        driver.execute_script("arguments[0].style.border='3px solid cyan'", continue_button)
        driver.execute_script("arguments[0].style.backgroundColor='#E0FFFF'", continue_button)  # Light cyan background
        
        take_screenshot(driver, "continue_button_found_highlighted")
        
        # Click the Continue button
        logger.info(" Clicking 'Continue' button...")
        if safe_click(driver, continue_button, "Continue button"):
            logger.info(" Successfully clicked 'Continue' button")
            time.sleep(3)
            wait_for_page_load(driver)
            take_screenshot(driver, "after_continue_click")
        else:
            logger.error(" Failed to click 'Continue' button")
            return False
        
        # ===== FINAL VERIFICATION =====
        current_url = driver.current_url
        page_title = driver.title
        logger.info(f" Procedure and diagnosis selection completed!")
        logger.info(f"Current URL: {current_url}")
        logger.info(f"Current Title: {page_title}")
        
        logger.info(" Procedure and diagnosis selection completed successfully!")
        return True
        
    except Exception as e:
        logger.error(f" Procedure and diagnosis selection failed: {str(e)}")
        logger.error(traceback.format_exc())
        take_screenshot(driver, "procedure_diagnosis_error")
        return False

def handle_site_selection(driver):
    """
    Handle the site selection page by selecting the first site and clicking Continue.
    """
    logger.info("Starting site selection process...")
    
    try:
        # Wait for page to load
        time.sleep(5)
        take_screenshot(driver, "site_selection_page_loaded")
        
        # Get current page info
        current_url = driver.current_url
        page_title = driver.title
        logger.info(f"Site Selection URL: {current_url}")
        logger.info(f"Site Selection Title: {page_title}")
        
        # ===== STEP 1: HANDLE IFRAME POPUP =====
        logger.info(" Step 1: Looking for iframe popup...")
        
        # Wait for iframe to be present
        iframe_selectors = [
            "//iframe[contains(@name, '_iframe-uid')]",
            "//iframe[contains(@class, 'modal') or contains(@id, 'modal')]",
            "//iframe[@width='100%' and @height='100%']",
            "//div[contains(@class, 'drag-contentarea')]//iframe",
            "//iframe"
        ]
        
        iframe = None
        
        for selector in iframe_selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                for elem in elements:
                    if elem.is_displayed():
                        iframe = elem
                        logger.info(f" Found iframe with selector: {selector}")
                        break
                
                if iframe:
                    break
                    
            except Exception as e:
                logger.debug(f"Iframe selector {selector} failed: {str(e)}")
                continue
        
        if not iframe:
            logger.error(" Could not find iframe")
            take_screenshot(driver, "iframe_not_found")
            return False
        
        # Highlight the iframe with BLUE border
        driver.execute_script("arguments[0].style.border='3px solid blue'", iframe)
        take_screenshot(driver, "iframe_found_highlighted")
        
        # Switch to iframe
        logger.info(" Switching to iframe...")
        driver.switch_to.frame(iframe)
        time.sleep(2)
        
        # ===== STEP 2: FIND AND CLICK "YES" BUTTON IN POPUP =====
        logger.info(" Step 2: Looking for 'Yes' button in popup...")
        
        # First, verify the question text is present
        question_text_selectors = [
            "//div[contains(text(), 'Will treatments be billed under the same TIN')]",
            "//div[contains(text(), 'same TIN as the ordering provider')]",
            "//*[contains(text(), 'Will treatments be billed under the same TIN')]"
        ]
        
        question_text = None
        
        for selector in question_text_selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                for elem in elements:
                    if elem.is_displayed():
                        question_text = elem
                        logger.info(f" Found question text with selector: {selector}")
                        break
                
                if question_text:
                    break
                    
            except Exception as e:
                logger.debug(f"Question text selector {selector} failed: {str(e)}")
                continue
        
        if question_text:
            # Highlight the question text with PURPLE border
            driver.execute_script("arguments[0].style.border='3px solid purple'", question_text)
            driver.execute_script("arguments[0].style.backgroundColor='#F0E6FF'", question_text)  # Light purple background
            take_screenshot(driver, "question_text_found_highlighted")
        
        # Find the Yes button
        yes_button_selectors = [
            "//input[@type='submit' and @value='Yes']",
            "//button[text()='Yes']",
            "//input[@id='btnYes']",
            "//input[contains(@name, 'btnYes')]",
            "//td[@align='center']//input[@type='submit' and @value='Yes']",
            "//input[@type='submit' and contains(@value, 'Yes')]"
        ]
        
        yes_button = None
        
        for selector in yes_button_selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        yes_button = elem
                        logger.info(f" Found Yes button with selector: {selector}")
                        break
                
                if yes_button:
                    break
                    
            except Exception as e:
                logger.debug(f"Yes button selector {selector} failed: {str(e)}")
                continue
        
        if not yes_button:
            logger.error(" Could not find Yes button in popup")
            take_screenshot(driver, "yes_button_not_found")
            driver.switch_to.default_content()  # Switch back to main content
            return False
        
        # Highlight the Yes button with GREEN border
        driver.execute_script("arguments[0].style.border='3px solid green'", yes_button)
        driver.execute_script("arguments[0].style.backgroundColor='#E6FFE6'", yes_button)  # Light green background
        take_screenshot(driver, "yes_button_found_highlighted")
        
        # Click the Yes button
        logger.info(" Clicking 'Yes' button...")
        if safe_click(driver, yes_button, "Yes button"):
            logger.info("Successfully clicked 'Yes' button")
            time.sleep(3)
        else:
            logger.error(" Failed to click 'Yes' button")
            driver.switch_to.default_content()  # Switch back to main content
            return False
        
        # Switch back to main content
        logger.info(" Switching back to main content...")
        driver.switch_to.default_content()
        time.sleep(2)
        
        # ===== STEP 3: FIND AND CLICK "LOOKUP SITE" BUTTON =====
        logger.info(" Step 3: Looking for 'LOOKUP SITE' button...")
        
        lookup_site_button_selectors = [
            "//input[@type='submit' and contains(@value, 'LOOKUP SITE')]",
            "//button[contains(text(), 'LOOKUP SITE')]",
            "//input[contains(@id, 'btnLookupSite')]",
            "//input[contains(@name, 'btnLookupSite')]",
            "//input[@type='submit' and contains(@value, 'Lookup Site')]",
            "//button[contains(text(), 'Lookup Site')]",
            "//input[contains(@id, 'LookupSite') or contains(@name, 'LookupSite')]"
        ]
        
        lookup_site_button = None
        
        for selector in lookup_site_button_selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        lookup_site_button = elem
                        logger.info(f" Found LOOKUP SITE button with selector: {selector}")
                        break
                
                if lookup_site_button:
                    break
                    
            except Exception as e:
                logger.debug(f"LOOKUP SITE button selector {selector} failed: {str(e)}")
                continue
        
        if not lookup_site_button:
            logger.error(" Could not find LOOKUP SITE button")
            take_screenshot(driver, "lookup_site_button_not_found")
            return False
        
        # Highlight the LOOKUP SITE button with RED border
        driver.execute_script("arguments[0].style.border='3px solid red'", lookup_site_button)
        driver.execute_script("arguments[0].style.backgroundColor='#FFE6E6'", lookup_site_button)  # Light red background
        take_screenshot(driver, "lookup_site_button_found_highlighted")
        
        # Click the LOOKUP SITE button
        logger.info(" Clicking 'LOOKUP SITE' button...")
        if safe_click(driver, lookup_site_button, "LOOKUP SITE button"):
            logger.info(" Successfully clicked 'LOOKUP SITE' button")
            time.sleep(5)  # Wait longer for table to load
            wait_for_page_load(driver)
        else:
            logger.error(" Failed to click 'LOOKUP SITE' button")
            return False
        
        # ===== STEP 4: FIND AND CLICK "SELECT" BUTTON IN RESULTS TABLE =====
        logger.info(" Step 4: Looking for 'SELECT' button in results table...")
        
        # Wait for table to load
        time.sleep(3)
        
        # First, verify the table is present
        table_selectors = [
            "//table[contains(@id, 'gvSites')]",
            "//table[contains(@class, 'bordersLightBlue')]",
            "//table[@border='1']",
            "//table[contains(@style, 'border-collapse:collapse')]",
            "//div[contains(@id, 'pnlSiteSearchResults')]//table"
        ]
        
        site_table = None
        
        for selector in table_selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                for elem in elements:
                    if elem.is_displayed():
                        site_table = elem
                        logger.info(f" Found site results table with selector: {selector}")
                        break
                
                if site_table:
                    break
                    
            except Exception as e:
                logger.debug(f"Site table selector {selector} failed: {str(e)}")
                continue
        
        if site_table:
            # Highlight the table with ORANGE border
            driver.execute_script("arguments[0].style.border='3px solid orange'", site_table)
            driver.execute_script("arguments[0].style.backgroundColor='#FFF3E6'", site_table)  # Light orange background
            take_screenshot(driver, "site_table_found_highlighted")
        
        # Find the SELECT button in the table
        select_button_selectors = [
            "//input[@type='submit' and @value='SELECT']",
            "//button[text()='SELECT']",
            "//input[contains(@id, 'btnSelectSite')]",
            "//input[contains(@name, 'btnSelectSite')]",
            "//input[@type='submit' and contains(@value, 'Select')]",
            "//td//input[@type='submit' and @value='SELECT']"
        ]
        
        select_button = None
        
        for selector in select_button_selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        select_button = elem
                        logger.info(f" Found SELECT button with selector: {selector}")
                        break
                
                if select_button:
                    break
                    
            except Exception as e:
                logger.debug(f"SELECT button selector {selector} failed: {str(e)}")
                continue
        
        if not select_button:
            logger.error(" Could not find SELECT button in results table")
            take_screenshot(driver, "select_button_not_found")
            return False
        
        # Highlight the SELECT button with CYAN border
        driver.execute_script("arguments[0].style.border='3px solid cyan'", select_button)
        driver.execute_script("arguments[0].style.backgroundColor='#E6FFFF'", select_button)  # Light cyan background
        take_screenshot(driver, "select_button_found_highlighted")
        
        # Click the SELECT button
        logger.info(" Clicking 'SELECT' button...")
        if safe_click(driver, select_button, "SELECT button"):
            logger.info(" Successfully clicked 'SELECT' button")
            time.sleep(3)
            wait_for_page_load(driver)
        else:
            logger.error("Failed to click 'SELECT' button")
            return False
        
        # ===== STEP 5: FIND AND CLICK "CONTINUE" BUTTON =====
        logger.info(" Step 5: Looking for 'CONTINUE' button...")
        
        continue_button_selectors = [
            "//input[@type='submit' and @value='CONTINUE']",
            "//button[text()='CONTINUE']",
            "//input[contains(@id, 'btnContinue')]",
            "//input[contains(@name, 'btnContinue')]",
            "//input[@type='submit' and contains(@value, 'Continue')]",
            "//button[contains(text(), 'Continue')]",
            "//input[@class='buttonMixedCase' and @value='CONTINUE']"
        ]
        
        continue_button = None
        
        for selector in continue_button_selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        continue_button = elem
                        logger.info(f" Found CONTINUE button with selector: {selector}")
                        break
                
                if continue_button:
                    break
                    
            except Exception as e:
                logger.debug(f"CONTINUE button selector {selector} failed: {str(e)}")
                continue
        
        if not continue_button:
            logger.error(" Could not find CONTINUE button")
            take_screenshot(driver, "continue_button_not_found")
            return False
        
        # Highlight the CONTINUE button with MAGENTA border
        driver.execute_script("arguments[0].style.border='3px solid magenta'", continue_button)
        driver.execute_script("arguments[0].style.backgroundColor='#FFE6FF'", continue_button)  # Light magenta background
        take_screenshot(driver, "continue_button_found_highlighted")
        
        # Click the CONTINUE button
        logger.info(" Clicking 'CONTINUE' button...")
        if safe_click(driver, continue_button, "CONTINUE button"):
            logger.info(" Successfully clicked 'CONTINUE' button")
            time.sleep(3)
            wait_for_page_load(driver)
            take_screenshot(driver, "after_continue_click")
        else:
            logger.error(" Failed to click 'CONTINUE' button")
            return False
        
        # ===== FINAL VERIFICATION =====
        current_url = driver.current_url
        page_title = driver.title
        logger.info(f" Site selection process completed!")
        logger.info(f"Current URL: {current_url}")
        logger.info(f"Current Title: {page_title}")
        
        logger.info(" Site selection completed successfully!")
        return True
        
    except Exception as e:
        logger.error(f" Site selection process failed: {str(e)}")
        logger.error(traceback.format_exc())
        take_screenshot(driver, "site_selection_error")
        
        # Try to switch back to default content if we're stuck in an iframe
        try:
            driver.switch_to.default_content()
        except:
            pass
            
        return False

def handle_continue_and_new_request(driver):
    """
    Handle the final continue button and click on "Start a new request" link.
    """
    logger.info("Starting continue and new request process...")
    
    # Fallback URL if the link doesn't work
    FALLBACK_URL = "https://carriers.carecorenational.com/PreAuthorization/screens/CreateCase.aspx"
    
    try:
        # Wait for page to load
        time.sleep(3)
        take_screenshot(driver, "continue_new_request_page_loaded")
        
        # Get current page info
        current_url = driver.current_url
        page_title = driver.title
        logger.info(f"Continue & New Request URL: {current_url}")
        logger.info(f"Continue & New Request Title: {page_title}")
        
        # ===== STEP 1: FIND AND CLICK CONTINUE BUTTON =====
        logger.info(" Step 1: Looking for 'CONTINUE' button...")
        
        continue_button_selectors = [
            "//input[@type='submit' and @value='CONTINUE']",
            "//button[text()='CONTINUE']",
            "//input[contains(@id, 'btnContinue')]",
            "//input[contains(@name, 'btnContinue')]",
            "//input[@type='submit' and contains(@value, 'Continue')]",
            "//button[contains(text(), 'Continue')]",
            "//input[@class='buttonMixedCase' and @value='CONTINUE']",
            "//input[@type='submit' and @class='buttonMixedCase']",
            "//div[@id='divfooterbuttons']//input[@type='submit' and @value='Continue']"
        ]
        
        continue_button = None
        
        for selector in continue_button_selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                for elem in elements:
                    if elem.is_displayed() and elem.is_enabled():
                        # Check if this is likely the continue button we want
                        button_text = elem.get_attribute('value') or elem.text or ''
                        if 'continue' in button_text.lower():
                            continue_button = elem
                            logger.info(f" Found CONTINUE button with selector: {selector}")
                            break
                
                if continue_button:
                    break
                    
            except Exception as e:
                logger.debug(f"CONTINUE button selector {selector} failed: {str(e)}")
                continue
        
        if not continue_button:
            logger.error(" Could not find CONTINUE button")
            take_screenshot(driver, "continue_button_not_found")
            return False
        
        # Highlight the CONTINUE button with GREEN border
        driver.execute_script("arguments[0].style.border='3px solid green'", continue_button)
        driver.execute_script("arguments[0].style.backgroundColor='#E6FFE6'", continue_button)  # Light green background
        take_screenshot(driver, "continue_button_found_highlighted")
        
        # Click the CONTINUE button
        logger.info(" Clicking 'CONTINUE' button...")
        if safe_click(driver, continue_button, "CONTINUE button"):
            logger.info(" Successfully clicked 'CONTINUE' button")
            time.sleep(5)  # Wait longer for page transition
            wait_for_page_load(driver)
            take_screenshot(driver, "after_continue_click")
        else:
            logger.error(" Failed to click 'CONTINUE' button")
            return False
        
        # ===== STEP 2: FIND DIV.NOTABLE AND "START A NEW REQUEST" LINK =====
        logger.info(" Step 2: Looking for div.notable and 'Start a new request' link...")
        
        # Wait for the success page to load
        time.sleep(3)
        
        # First, try to find the div.notable container
        notable_div_selectors = [
            "//div[@class='notable']",
            "//div[contains(@class, 'notable')]",
            "//*[@class='notable']"
        ]
        
        notable_div = None
        
        for selector in notable_div_selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                for elem in elements:
                    if elem.is_displayed():
                        notable_div = elem
                        logger.info(f" Found div.notable with selector: {selector}")
                        break
                
                if notable_div:
                    break
                    
            except Exception as e:
                logger.debug(f"div.notable selector {selector} failed: {str(e)}")
                continue
        
        if notable_div:
            # Highlight the notable div with BLUE border
            driver.execute_script("arguments[0].style.border='3px solid blue'", notable_div)
            driver.execute_script("arguments[0].style.backgroundColor='#E6F3FF'", notable_div)  # Light blue background
            take_screenshot(driver, "notable_div_found_highlighted")
        
        # Now find the "Start a new request" link
        start_new_request_selectors = [
            "//div[@class='notable']//a[contains(text(), 'Start a new request')]",
            "//div[contains(@class, 'notable')]//a[contains(text(), 'Start a new request')]",
            "//a[contains(text(), 'Start a new request')]",
            "//a[@href and contains(text(), 'Start a new request')]",
            "//li//a[contains(text(), 'Start a new request')]",
            "//ul//a[contains(text(), 'Start a new request')]",
            "//a[contains(@href, 'CreateCase') and contains(text(), 'Start')]",
            "//a[contains(text(), 'new request')]"
        ]
        
        start_new_request_link = None
        
        for selector in start_new_request_selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                for elem in elements:
                    if elem.is_displayed():
                        link_text = elem.text.strip().lower()
                        if 'start' in link_text and 'new' in link_text and 'request' in link_text:
                            start_new_request_link = elem
                            logger.info(f" Found 'Start a new request' link with selector: {selector}")
                            logger.info(f"Link text: {elem.text}")
                            break
                
                if start_new_request_link:
                    break
                    
            except Exception as e:
                logger.debug(f"Start new request link selector {selector} failed: {str(e)}")
                continue
        
        if not start_new_request_link:
            logger.warning(" Could not find 'Start a new request' link")
            take_screenshot(driver, "start_new_request_link_not_found")
            
            # Use fallback strategy - navigate directly to the URL
            logger.info(f" Using fallback strategy - navigating to: {FALLBACK_URL}")
            try:
                driver.get(FALLBACK_URL)
                time.sleep(3)
                wait_for_page_load(driver)
                take_screenshot(driver, "fallback_url_loaded")
                logger.info(" Successfully navigated using fallback URL")
                return True
            except Exception as e:
                logger.error(f" Fallback URL navigation failed: {str(e)}")
                return False
        
        # Highlight the "Start a new request" link with ORANGE border
        driver.execute_script("arguments[0].style.border='3px solid orange'", start_new_request_link)
        driver.execute_script("arguments[0].style.backgroundColor='#FFF3E6'", start_new_request_link)  # Light orange background
        take_screenshot(driver, "start_new_request_link_found_highlighted")
        
        # ===== STEP 3: CLICK "START A NEW REQUEST" LINK =====
        logger.info(" Clicking 'Start a new request' link...")
        
        # Get the href attribute for logging
        link_href = start_new_request_link.get_attribute('href')
        logger.info(f"Link href: {link_href}")
        
        if safe_click(driver, start_new_request_link, "Start a new request link"):
            logger.info(" Successfully clicked 'Start a new request' link")
            time.sleep(3)
            wait_for_page_load(driver)
            take_screenshot(driver, "after_start_new_request_click")
        else:
            logger.warning(" Failed to click 'Start a new request' link")
            
            # Try alternative click methods
            logger.info(" Trying alternative click methods...")
            
            try:
                # Try JavaScript click
                driver.execute_script("arguments[0].click();", start_new_request_link)
                logger.info(" Successfully clicked using JavaScript")
                time.sleep(3)
                wait_for_page_load(driver)
                take_screenshot(driver, "after_js_click")
            except Exception as e:
                logger.warning(f"JavaScript click failed: {str(e)}")
                
                # Try ActionChains click
                try:
                    ActionChains(driver).move_to_element(start_new_request_link).click().perform()
                    logger.info(" Successfully clicked using ActionChains")
                    time.sleep(3)
                    wait_for_page_load(driver)
                    take_screenshot(driver, "after_actionchains_click")
                except Exception as e2:
                    logger.warning(f"ActionChains click failed: {str(e2)}")
                    
                    # Final fallback - navigate to URL directly
                    logger.info(f" Final fallback - navigating to: {FALLBACK_URL}")
                    try:
                        driver.get(FALLBACK_URL)
                        time.sleep(3)
                        wait_for_page_load(driver)
                        take_screenshot(driver, "final_fallback_url_loaded")
                        logger.info(" Successfully navigated using final fallback URL")
                    except Exception as e3:
                        logger.error(f" Final fallback URL navigation failed: {str(e3)}")
                        return False
        
        # ===== FINAL VERIFICATION =====
        current_url = driver.current_url
        page_title = driver.title
        logger.info(f" Continue and new request process completed!")
        logger.info(f"Current URL: {current_url}")
        logger.info(f"Current Title: {page_title}")
        
        # Verify we're on the right page
        if "CreateCase" in current_url or "create" in page_title.lower():
            logger.info(" Successfully navigated to new request creation page!")
            return True
        else:
            logger.warning(f" May not be on the expected page. URL: {current_url}")
            return True  # Still return True as we made progress
        
    except Exception as e:
        logger.error(f" Continue and new request process failed: {str(e)}")
        logger.error(traceback.format_exc())
        take_screenshot(driver, "continue_new_request_error")
        return False

def process_single_csv_row(driver, row_data):
    """
    Process a single CSV row through the complete workflow.
    This function handles one complete request from start to finish.
    """
    logger.info("="*80)
    logger.info(f"PROCESSING CSV ROW: {row_data}")
    logger.info("="*80)
    
    try:
        # Extract data from CSV row
        target_program = row_data.get('TARGET_PROGRAM')
        target_treatment_date = row_data.get('TARGET_TREATMENT_DATE')
        
        logger.info(f"Using TARGET_PROGRAM: {target_program}")
        logger.info(f"Using TARGET_TREATMENT_DATE: {target_treatment_date}")
        
        # Step 1: Navigate dashboard (select program)
        if not navigate_dashboard(driver, target_program):
            logger.error(" Failed at navigate_dashboard step")
            return False
        
        # Step 2: Search and select provider
        if not search_and_select_provider(driver):
            logger.error(" Failed at search_and_select_provider step")
            return False
        
        # Step 3: Select insurer and address
        if not select_insurer_and_address(driver):
            logger.error(" Failed at select_insurer_and_address step")
            return False
        
        # Step 4: Fill contact information
        if not fill_contact_information(driver):
            logger.error(" Failed at fill_contact_information step")
            return False
        
        # Step 5: Handle radiation treatment popup
        if not handle_radiation_treatment_popup(driver, target_treatment_date):
            logger.error(" Failed at handle_radiation_treatment_popup step")
            return False
        
        # Step 6: Fill patient eligibility form
        if not fill_patient_eligibility_form(driver, row_data):
            logger.error(" Failed at fill_patient_eligibility_form step")
            return False
        
        # Step 7: Select procedure and diagnosis
        if not select_procedure_and_diagnosis(driver, row_data):
            logger.error(" Failed at select_procedure_and_diagnosis step")
            return False
        
        # Step 8: Handle site selection
        if not handle_site_selection(driver):
            logger.error(" Failed at handle_site_selection step")
            return False
        
        # Step 9: Handle continue and new request
        if not handle_continue_and_new_request(driver):
            logger.error(" Failed at handle_continue_and_new_request step")
            return False
        
        logger.info("="*80)
        logger.info(f" SUCCESSFULLY COMPLETED CSV ROW: {row_data}")
        logger.info("="*80)
        
        return True
        
    except Exception as e:
        logger.error(f" Failed to process CSV row: {str(e)}")
        logger.error(traceback.format_exc())
        take_screenshot(driver, "csv_row_processing_error")
        return False

def run_evicore_rpa_with_csv():
    """Main function to run the EviCore RPA bot with CSV data"""
    logger.info("="*80)
    logger.info("STARTING EVICORE RPA BOT WITH CSV DATA")
    logger.info("="*80)
    
    # Use hardcoded CSV file path 
    csv_file_path = "evicoredata.csv"  # Update this path as needed
    logger.info(f"Using CSV file: {csv_file_path}")
    
    # Load CSV data
    csv_data = load_csv_data(csv_file_path)
    if not csv_data:
        logger.error("Failed to load CSV data. Exiting.")
        return
    
    logger.info(f"Successfully loaded {len(csv_data)} rows from CSV")
    
    # Initialize Chrome webdriver
    options = Options()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-extensions")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    
    # Create driver with working path strategy
    try:
        possible_paths = ["./chromedriver", "chromedriver", "/usr/local/bin/chromedriver"]
        driver = None
        
        for path in possible_paths:
            try:
                service = Service(path)
                driver = webdriver.Chrome(service=service, options=options)
                logger.info(f"Chrome driver initialized successfully with path: {path}")
                break
            except Exception as e:
                logger.debug(f"Failed to initialize with path {path}: {str(e)}")
                continue
        
        if not driver:
            driver = webdriver.Chrome(options=options)
            logger.info("Chrome driver initialized successfully (system PATH)")
            
    except Exception as e:
        logger.error(f"Failed to initialize Chrome driver: {str(e)}")
        return
    
    try:
        # Step 1: Navigate to EviCore (use working URL)
        logger.info("\n" + "="*50)
        logger.info("Step 1: Navigating to EviCore Portal")
        logger.info("="*50)
        
        if not navigate_to_url(driver, "https://www.evicore.com/", "EviCore homepage"):
            logger.error("Failed to navigate to EviCore")
            return
        
        take_screenshot(driver, "evicore_homepage")
        
        # Step 2: Login to EviCore
        logger.info("\n" + "="*50)
        logger.info("Step 2: Logging into EviCore Portal")
        logger.info("="*50)
        
        if not login_to_evicore(driver):
            logger.error("Failed to login to EviCore")
            return
        
        logger.info("Login successful!")
        
        # Step 3: Handle 2FA
        logger.info("\n" + "="*50)
        logger.info("Step 3: Handling 2FA Authentication")
        logger.info("="*50)
        
        if not handle_2fa(driver):
            logger.error("Failed to handle 2FA")
            return
        
        logger.info("2FA completed successfully!")
        
        # Step 4: Process each CSV row
        logger.info("\n" + "="*50)
        logger.info("Step 4: Processing CSV Data")
        logger.info("="*50)
        
        successful_rows = 0
        failed_rows = 0
        
        for i, row in enumerate(csv_data):
            logger.info(f"\n Processing row {i+1} of {len(csv_data)}")
            logger.info(f"Row data: {row}")
            
            if process_single_csv_row(driver, row):
                successful_rows += 1
                logger.info(f" Successfully processed row {i+1}")
            else:
                failed_rows += 1
                logger.error(f" Failed to process row {i+1}")
                # Continue with next row instead of stopping
                continue
        
        # Final summary
        logger.info("\n" + "="*80)
        logger.info("EVICORE RPA BOT COMPLETED")
        logger.info("="*80)
        logger.info(f"Total rows processed: {len(csv_data)}")
        logger.info(f"Successful: {successful_rows}")
        logger.info(f"Failed: {failed_rows}")
        logger.info("="*80)
        
        # Final screenshot
        take_screenshot(driver, "final_state")
        
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        logger.error(traceback.format_exc())
        take_screenshot(driver, "unexpected_error")
    
    finally:
        logger.info("\nScript execution completed. Browser will remain open for inspection.")
        logger.info("Check the 'screenshots' folder for visual progress")
        logger.info("Check the 'logs' folder for detailed execution logs")
        
        input("\nPress Enter to close the browser and exit...")
        driver.quit()
        logger.info("Browser closed")

if __name__ == "__main__":
    run_evicore_rpa_with_csv()
