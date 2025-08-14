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

# ===============================
# CONFIGURATION
# ===============================
ANTHEM_URL = "https://providers.anthem.com/indiana-provider/claims/prior-authorization-requirements/precertification-lookup"
TIMEOUT = 10

# File paths
CSV_FILE_PATH = "anthemcptcodes.csv"

# ===============================
# SETUP LOGGING
# ===============================
os.makedirs("logs", exist_ok=True)
os.makedirs("screenshots", exist_ok=True)

log_filename = f"logs/anthem_csv_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_filename),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("anthem_csv")

# ===============================
# HELPER FUNCTIONS
# ===============================
def take_screenshot(driver, name):
    """Take a screenshot with a timestamp"""
    timestamp = time.strftime("%Y%m%d-%H%M%S")
    filename = f"screenshots/{name}_{timestamp}.png"
    try:
        driver.save_screenshot(filename)
        logger.info(f" Screenshot: {filename}")
    except Exception as e:
        logger.error(f"Screenshot failed: {str(e)}")
    return filename

def highlight_element(driver, element, color="red"):
    """Add colored border to element for visual confirmation"""
    try:
        driver.execute_script(f"arguments[0].style.border='5px solid {color}'; arguments[0].style.backgroundColor='yellow';", element)
        time.sleep(1)
        logger.info(f" Highlighted element with {color} border")
    except Exception as e:
        logger.warning(f"Failed to highlight: {str(e)}")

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

def scroll_to_form(driver):
    """Scroll down to locate the form section"""
    logger.info(" Scrolling to form section...")
    
    try:
        # Look for the Market text and scroll to it
        market_element = driver.find_element(By.XPATH, "//*[contains(text(), 'Market')]")
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", market_element)
        time.sleep(2)
        take_screenshot(driver, "scrolled_to_form")
        logger.info("Scrolled to form section")
        return True
    except Exception as e:
        logger.error(f"Failed to scroll to form: {str(e)}")
        return False

def select_line_of_business(driver):
    """Select Medicare from Line of Business dropdown"""
    logger.info(" Selecting Medicare from Line of Business...")
    
    try:
        # Strategy 1: Direct targeting using the exact structure from dev tools
        lob_strategies = [
            # Based on your dev tools screenshot
            (By.CSS_SELECTOR, "div[data-uxd-dropdown-cmp='lobSelect']"),
            (By.ID, "lobSelect"),
            (By.XPATH, "//div[@aria-label='Select the Line of Business']"),
            (By.XPATH, "//div[contains(@class, 'ant-lg-select') and contains(@class, 'form-item')]//div[contains(@class, 'uxd-btn-ddl')]"),
            (By.XPATH, "//fieldset[@class='pfSelect']//div[contains(@class, 'uxd-dropdown-cmp')]"),
            (By.XPATH, "//*[contains(text(), 'Select Line of Business')]"),
            (By.XPATH, "//div[contains(text(), 'Line of Business')]/following::div[contains(@class, 'dropdown')][1]"),
        ]
        
        lob_dropdown = None
        for i, (by, selector) in enumerate(lob_strategies):
            try:
                logger.info(f"  Strategy {i+1}: {selector}")
                lob_dropdown = WebDriverWait(driver, 3).until(
                    EC.element_to_be_clickable((by, selector))
                )
                logger.info(f" Found LOB dropdown with strategy {i+1}")
                break
            except:
                continue
        
        if not lob_dropdown:
            logger.error(" Could not find Line of Business dropdown")
            return False
        
        # Highlight and click
        highlight_element(driver, lob_dropdown, "green")
        take_screenshot(driver, "lob_dropdown_found")
        
        lob_dropdown.click()
        time.sleep(2)
        take_screenshot(driver, "lob_dropdown_opened")
        logger.info(" Clicked Line of Business dropdown")
        
        # Find and click Medicare option
        medicare_strategies = [
            (By.XPATH, "//div[text()='Medicare']"),
            (By.XPATH, "//li[text()='Medicare']"),
            (By.XPATH, "//*[contains(text(), 'Medicare')]"),
            (By.CSS_SELECTOR, "[data-value='Medicare']"),
        ]
        
        medicare_option = None
        for i, (by, selector) in enumerate(medicare_strategies):
            try:
                logger.info(f"  Medicare strategy {i+1}: {selector}")
                medicare_option = WebDriverWait(driver, 3).until(
                    EC.element_to_be_clickable((by, selector))
                )
                logger.info(f" Found Medicare option with strategy {i+1}")
                break
            except:
                continue
        
        if not medicare_option:
            logger.error(" Could not find Medicare option")
            return False
        
        highlight_element(driver, medicare_option, "blue")
        take_screenshot(driver, "medicare_option_found")
        
        medicare_option.click()
        time.sleep(2)
        take_screenshot(driver, "medicare_selected")
        logger.info(" Selected Medicare")
        
        return True
        
    except Exception as e:
        logger.error(f" Error selecting Line of Business: {str(e)}")
        take_screenshot(driver, "lob_selection_error")
        return False

def direct_javascript_cpt_input(driver, cpt_code):
    """ROBUST APPROACH: Use direct JavaScript to interact with the CPT input field"""
    logger.info(f"ROBUST APPROACH: Using direct JavaScript to input CPT code {cpt_code}")
    
    try:
        # Take screenshot of initial state
        take_screenshot(driver, f"before_js_approach_{cpt_code}")
        
        # STEP 1: Try to identify the exact ID from the screenshots - "codeDescription"
        logger.info(" Step 1: Trying to find input with ID 'codeDescription'")
        
        # Execute JavaScript to check if element exists and log its properties
        element_check = driver.execute_script("""
            var el = document.getElementById('codeDescription');
            if (el) {
                return {
                    exists: true,
                    id: el.id,
                    type: el.type,
                    visible: el.offsetWidth > 0 && el.offsetHeight > 0,
                    disabled: el.disabled,
                    readonly: el.readOnly
                };
            } else {
                return { exists: false };
            }
        """)
        
        logger.info(f"Element check result: {element_check}")
        
        # STEP 2: Try multiple JavaScript approaches to interact with the field
        logger.info(" Step 2: Trying multiple JavaScript approaches")
        
        js_approaches = [
            # Approach 1: Direct ID targeting and click + focus
            """
            var el = document.getElementById('codeDescription');
            if (el) {
                el.click();
                el.focus();
                return true;
            }
            
            // Try by name
            el = document.querySelector('input[name="codeDescription"]');
            if (el) {
                el.click();
                el.focus();
                return true;
            }
            
            // Try by placeholder
            el = document.querySelector('input[placeholder*="drug name"], input[placeholder*="CPT"]');
            if (el) {
                el.click();
                el.focus();
                return true;
            }
            
            return false;
            """,
            
            # Approach 2: Find any input in the Drug name section
            """
            var labels = Array.from(document.querySelectorAll('label'));
            var drugLabel = labels.find(l => l.textContent.includes('Drug name') || l.textContent.includes('CPT') || l.textContent.includes('Code'));
            
            if (drugLabel) {
                var input = drugLabel.nextElementSibling;
                if (input && input.tagName === 'INPUT') {
                    input.click();
                    input.focus();
                    return true;
                }
                
                // Try to find input within the same container
                var container = drugLabel.parentElement;
                input = container.querySelector('input');
                if (input) {
                    input.click();
                    input.focus();
                    return true;
                }
            }
            
            return false;
            """,
            
            # Approach 3: Find any visible input field in the form
            """
            var inputs = Array.from(document.querySelectorAll('input[type="text"]'));
            var visibleInputs = inputs.filter(i => i.offsetWidth > 0 && i.offsetHeight > 0 && !i.disabled);
            
            if (visibleInputs.length > 0) {
                // Try to find one related to CPT or drug
                var cptInput = visibleInputs.find(i => 
                    i.id.toLowerCase().includes('code') || 
                    i.name.toLowerCase().includes('code') || 
                    i.placeholder.toLowerCase().includes('code') ||
                    i.id.toLowerCase().includes('drug') || 
                    i.name.toLowerCase().includes('drug') || 
                    i.placeholder.toLowerCase().includes('drug')
                );
                
                if (cptInput) {
                    cptInput.click();
                    cptInput.focus();
                    return true;
                }
                
                // Just use the third input (likely the CPT one after Market and LOB)
                if (visibleInputs.length >= 3) {
                    visibleInputs[2].click();
                    visibleInputs[2].focus();
                    return true;
                }
                
                // Just try the first one
                visibleInputs[0].click();
                visibleInputs[0].focus();
                return true;
            }
            
            return false;
            """
        ]
        
        clicked = False
        for i, js_code in enumerate(js_approaches):
            try:
                logger.info(f"  JS Approach {i+1}: Executing...")
                result = driver.execute_script(js_code)
                logger.info(f"  JS Approach {i+1} result: {result}")
                
                if result:
                    clicked = True
                    logger.info(f"Successfully clicked/focused input with JS Approach {i+1}")
                    take_screenshot(driver, f"js_approach_{i+1}_success_{cpt_code}")
                    time.sleep(2)
                    break
            except Exception as e:
                logger.warning(f"  JS Approach {i+1} failed: {str(e)}")
        
        if not clicked:
            logger.warning(" All JavaScript click approaches failed")
        
        # STEP 3: Try to input the CPT code using JavaScript
        logger.info(f" Step 3: Trying to input CPT code '{cpt_code}' using JavaScript")
        
        js_input_approaches = [
            # Approach 1: Direct ID targeting
            f"""
            var el = document.getElementById('codeDescription');
            if (el) {{
                el.value = '{cpt_code}';
                el.dispatchEvent(new Event('input', {{ bubbles: true }}));
                el.dispatchEvent(new Event('change', {{ bubbles: true }}));
                return true;
            }}
            return false;
            """,
            
            # Approach 2: Find focused element
            f"""
            var activeEl = document.activeElement;
            if (activeEl && activeEl.tagName === 'INPUT') {{
                activeEl.value = '{cpt_code}';
                activeEl.dispatchEvent(new Event('input', {{ bubbles: true }}));
                activeEl.dispatchEvent(new Event('change', {{ bubbles: true }}));
                return true;
            }}
            return false;
            """,
            
            # Approach 3: Try all visible inputs
            f"""
            var inputs = Array.from(document.querySelectorAll('input[type="text"]'));
            var visibleInputs = inputs.filter(i => i.offsetWidth > 0 && i.offsetHeight > 0 && !i.disabled);
            
            if (visibleInputs.length > 0) {{
                // Try to find one related to CPT or drug
                var cptInput = visibleInputs.find(i => 
                    i.id.toLowerCase().includes('code') || 
                    i.name.toLowerCase().includes('code') || 
                    (i.placeholder && i.placeholder.toLowerCase().includes('code')) ||
                    i.id.toLowerCase().includes('drug') || 
                    i.name.toLowerCase().includes('drug') || 
                    (i.placeholder && i.placeholder.toLowerCase().includes('drug'))
                );
                
                if (cptInput) {{
                    cptInput.value = '{cpt_code}';
                    cptInput.dispatchEvent(new Event('input', {{ bubbles: true }}));
                    cptInput.dispatchEvent(new Event('change', {{ bubbles: true }}));
                    return true;
                }}
                
                // Just use the third input (likely the CPT one after Market and LOB)
                if (visibleInputs.length >= 3) {{
                    visibleInputs[2].value = '{cpt_code}';
                    visibleInputs[2].dispatchEvent(new Event('input', {{ bubbles: true }}));
                    visibleInputs[2].dispatchEvent(new Event('change', {{ bubbles: true }}));
                    return true;
                }}
            }}
            
            return false;
            """
        ]
        
        input_success = False
        for i, js_code in enumerate(js_input_approaches):
            try:
                logger.info(f"  JS Input Approach {i+1}: Executing...")
                result = driver.execute_script(js_code)
                logger.info(f"  JS Input Approach {i+1} result: {result}")
                
                if result:
                    input_success = True
                    logger.info(f" Successfully input CPT code with JS Input Approach {i+1}")
                    take_screenshot(driver, f"js_input_{i+1}_success_{cpt_code}")
                    time.sleep(2)
                    break
            except Exception as e:
                logger.warning(f"  JS Input Approach {i+1} failed: {str(e)}")
        
        if not input_success:
            logger.warning(" All JavaScript input approaches failed")
        
        # STEP 4: Try to find and click any dropdown items that appear
        logger.info(" Step 4: Looking for dropdown items containing CPT code")
        time.sleep(3)  # Wait for dropdown to appear
        take_screenshot(driver, f"after_cpt_input_{cpt_code}")
        
        js_dropdown_click = f"""
        // Try to find dropdown items containing our CPT code
        var items = Array.from(document.querySelectorAll('*'));
        var cptItems = items.filter(item => 
            item.textContent && 
            item.textContent.includes('{cpt_code}') && 
            (item.tagName === 'LI' || item.tagName === 'DIV' || item.tagName === 'OPTION') &&
            item.offsetWidth > 0 && 
            item.offsetHeight > 0
        );
        
        if (cptItems.length > 0) {{
            // Highlight the first matching item
            cptItems[0].style.border = '5px solid purple';
            cptItems[0].style.backgroundColor = 'lavender';
            
            // Click it
            cptItems[0].click();
            return true;
        }}
        
        return false;
        """
        
        try:
            dropdown_clicked = driver.execute_script(js_dropdown_click)
            if dropdown_clicked:
                logger.info("Successfully clicked dropdown item with JavaScript")
                take_screenshot(driver, f"dropdown_clicked_js_{cpt_code}")
                time.sleep(2)
            else:
                logger.warning(" No dropdown items found or clicked")
        except Exception as e:
            logger.warning(f" Dropdown click failed: {str(e)}")
        
        # STEP 5: Try traditional Selenium approach as fallback
        if not input_success:
            logger.info(" Step 5: Falling back to traditional Selenium approach")
            
            try:
                # Try to find the input field by ID
                cpt_input = driver.find_element(By.ID, "codeDescription")
                highlight_element(driver, cpt_input, "green")
                take_screenshot(driver, f"cpt_input_found_selenium_{cpt_code}")
                
                # Try to input the CPT code
                cpt_input.clear()
                cpt_input.send_keys(cpt_code)
                time.sleep(2)
                take_screenshot(driver, f"cpt_input_selenium_{cpt_code}")
                
                logger.info(" Successfully input CPT code with Selenium")
                input_success = True
            except Exception as e:
                logger.warning(f" Selenium fallback failed: {str(e)}")
        
        # STEP 6: Try to press Enter to trigger search if needed
        logger.info("⌨ Step 6: Pressing Enter key to trigger search/selection")
        try:
            active_element = driver.execute_script("return document.activeElement;")
            if active_element:
                ActionChains(driver).send_keys(Keys.ENTER).perform()
                time.sleep(2)
                take_screenshot(driver, f"after_enter_key_{cpt_code}")
                logger.info("Pressed Enter key")
        except Exception as e:
            logger.warning(f" Enter key press failed: {str(e)}")
        
        return input_success
        
    except Exception as e:
        logger.error(f" Error in direct JavaScript approach: {str(e)}")
        logger.error(traceback.format_exc())
        take_screenshot(driver, f"js_approach_error_{cpt_code}")
        return False

def click_search_button(driver):
    """Click the Search button"""
    logger.info(" Clicking Search button...")
    
    try:
        # First try JavaScript approach
        js_search_click = """
        // Try to find the search button
        var buttons = Array.from(document.querySelectorAll('button'));
        var searchButton = buttons.find(b => 
            (b.textContent && b.textContent.toLowerCase().includes('search')) || 
            (b.value && b.value.toLowerCase().includes('search'))
        );
        
        if (searchButton) {
            searchButton.style.border = '5px solid red';
            searchButton.click();
            return true;
        }
        
        // Try to find by type="submit"
        var submitButton = document.querySelector('button[type="submit"]');
        if (submitButton) {
            submitButton.style.border = '5px solid red';
            submitButton.click();
            return true;
        }
        
        return false;
        """
        
        search_clicked = driver.execute_script(js_search_click)
        if search_clicked:
            logger.info("Successfully clicked Search button with JavaScript")
            take_screenshot(driver, "search_clicked_js")
            time.sleep(5)
            take_screenshot(driver, "search_results")
            return True
        
        # Fall back to traditional Selenium approach
        search_strategies = [
            (By.XPATH, "//button[contains(text(), 'Search')]"),
            (By.CSS_SELECTOR, "button.primary_btn"),
            (By.CSS_SELECTOR, "button[data-analytics*='search']"),
            (By.XPATH, "//button[@type='submit']"),
            (By.XPATH, "//*[contains(text(), 'Search') and (self::button or self::input)]"),
        ]
        
        search_button = None
        for i, (by, selector) in enumerate(search_strategies):
            try:
                logger.info(f"  Search strategy {i+1}: {selector}")
                search_button = WebDriverWait(driver, 3).until(
                    EC.element_to_be_clickable((by, selector))
                )
                logger.info(f"Found Search button with strategy {i+1}")
                break
            except:
                continue
        
        if not search_button:
            logger.error("Could not find Search button")
            return False
        
        highlight_element(driver, search_button, "red")
        take_screenshot(driver, "search_button_found")
        
        search_button.click()
        time.sleep(5)
        take_screenshot(driver, "search_clicked")
        logger.info("Clicked Search button")
        
        # Wait for results
        time.sleep(5)
        take_screenshot(driver, "search_results")
        logger.info(" Search completed")
        
        return True
        
    except Exception as e:
        logger.error(f" Error clicking Search button: {str(e)}")
        take_screenshot(driver, "search_click_error")
        return False

def analyze_anthem_auth_status(driver, cpt_code):
    """FIXED: Analyze the Anthem page to determine if prior authorization is required with proper categorization"""
    logger.info(f" Analyzing Anthem prior authorization status for CPT code {cpt_code}...")
    
    try:
        # Take a screenshot of the results page
        take_screenshot(driver, f"anthem_results_page_{cpt_code}")
        
        # Wait for results to load
        time.sleep(3)
        
        # Get page text for analysis
        page_text = driver.page_source.upper()
        logger.info(f"Analyzing page content for CPT {cpt_code}")
        
        # STEP 1: Check for "NOT COVERED" first (highest priority)
        not_covered_patterns = [
            "THIS CODE IS NOT COVERED UNDER THIS INSURANCE",
            "NOT COVERED UNDER THIS INSURANCE", 
            "CODE IS NOT COVERED",
            "NOT COVERED"
        ]
        
        for pattern in not_covered_patterns:
            if pattern in page_text:
                logger.info(f" Found 'NOT COVERED' pattern: {pattern}")
                return "This code is not covered under this insurance"
        
        # STEP 2: Check for "NOT REQUIRED" patterns (second priority)
        not_required_patterns = [
            "NO - PRECERTIFICATION IS NOT REQUIRED",
            "PRECERTIFICATION IS NOT REQUIRED", 
            "NOT REQUIRED",
            "NO PRIOR AUTHORIZATION REQUIRED",
            "PRIOR AUTHORIZATION IS NOT REQUIRED"
        ]
        
        for pattern in not_required_patterns:
            if pattern in page_text:
                logger.info(f" Found 'NOT REQUIRED' pattern: {pattern}")
                return "Precertification is not required"
        
        # STEP 3: Check for "REQUIRED" patterns (but exclude if "NOT" is also present)
        required_patterns = [
            "PRIOR AUTHORIZATION REQUIRED",
            "PRECERTIFICATION REQUIRED",
            "AUTHORIZATION REQUIRED"
        ]
        
        for pattern in required_patterns:
            if pattern in page_text and "NOT REQUIRED" not in page_text:
                logger.info(f" Found 'REQUIRED' pattern: {pattern}")
                return "Precertification is required"
        
        # STEP 4: Check HTML elements for more specific detection
        try:
            # Check h3 elements
            h3_elements = driver.find_elements(By.TAG_NAME, "h3")
            for h3 in h3_elements:
                h3_text = h3.text.upper()
                
                # Check for not covered first
                if "NOT COVERED" in h3_text:
                    logger.info(f" Found 'NOT COVERED' in h3: {h3.text}")
                    return "This code is not covered under this insurance"
                
                # Check for not required
                elif "NOT REQUIRED" in h3_text or "NO - PRECERTIFICATION" in h3_text:
                    logger.info(f" Found 'NOT REQUIRED' in h3: {h3.text}")
                    return "Precertification is not required"
                
                # Check for required (but not "not required")
                elif "REQUIRED" in h3_text and "NOT" not in h3_text:
                    logger.info(f" Found 'REQUIRED' in h3: {h3.text}")
                    return "Precertification is required"
                    
        except Exception as e:
            logger.warning(f"Error checking h3 elements: {str(e)}")
        
        # STEP 5: Check div elements with result classes
        try:
            result_divs = driver.find_elements(By.XPATH, "//div[contains(@class, 'result') or contains(@class, 'status') or contains(@class, 'content')]")
            
            for div in result_divs:
                div_text = div.text.upper()
                
                # Check for not covered first
                if "NOT COVERED" in div_text:
                    logger.info(f" Found 'NOT COVERED' in div: {div.text}")
                    return "This code is not covered under this insurance"
                
                # Check for not required
                elif "NOT REQUIRED" in div_text or "NO - PRECERTIFICATION" in div_text:
                    logger.info(f"Found 'NOT REQUIRED' in div: {div.text}")
                    return "Precertification is not required"
                
                # Check for required (but not "not required")
                elif "REQUIRED" in div_text and "NOT" not in div_text:
                    logger.info(f" Found 'REQUIRED' in div: {div.text}")
                    return "Precertification is required"
                    
        except Exception as e:
            logger.warning(f"Error checking div elements: {str(e)}")
        
        # If we get here, we couldn't determine the status
        logger.warning(f" Could not determine authorization status for CPT code {cpt_code}")
        logger.info(f"Page text sample: {page_text[:500]}...")
        return "Unknown"
        
    except Exception as e:
        logger.error(f" Error analyzing authorization status: {str(e)}")
        logger.error(traceback.format_exc())
        return "Error"

def read_and_update_csv(csv_path):
    """Read CPT codes from CSV and return data structure for updating"""
    logger.info(f" Reading CPT codes from {csv_path}...")
    
    try:
        if not os.path.exists(csv_path):
            logger.error(f"CSV file not found: {csv_path}")
            # Create a sample CSV file with the correct format
            with open(csv_path, 'w', newline='') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(['CPT Code', 'PreAuth Required/ Not Required'])
                writer.writerow(['99214', ''])
                writer.writerow(['50561', ''])
                writer.writerow(['S9502', ''])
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
    logger.info(f" Updating CSV row {row_index} with result: {result}")
    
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
        
        logger.info(f" Successfully updated CSV with result for row {row_index}")
        return True
        
    except Exception as e:
        logger.error(f" Error updating CSV: {str(e)}")
        logger.error(traceback.format_exc())
        return False

def process_single_cpt_code(driver, cpt_code, row_index, csv_path, rows):
    """Process a single CPT code with complete flow restart"""
    logger.info(f"Processing CPT code: {cpt_code} (Row {row_index})")
    
    try:
        # Step 1: Navigate to Anthem URL (fresh start for each code)
        logger.info(f" Step 1: Navigating to Anthem page for CPT {cpt_code}")
        driver.get(ANTHEM_URL)
        wait_for_page_load(driver, 60)
        take_screenshot(driver, f"anthem_page_loaded_{cpt_code}")
        
        # Step 2: Scroll to form
        logger.info(" Step 2: Scroll to form")
        if not scroll_to_form(driver):
            logger.error(f"Failed to scroll to form for CPT code {cpt_code}")
            update_csv_with_result(csv_path, rows, row_index, "Error: Scroll failed")
            return False
        
        # Step 3: Select Line of Business
        logger.info(" Step 3: Select Line of Business")
        if not select_line_of_business(driver):
            logger.error(f" Failed to select Line of Business for CPT code {cpt_code}")
            update_csv_with_result(csv_path, rows, row_index, "Error: LOB selection failed")
            return False
        
        # Step 4: Input CPT code using robust JavaScript approach
        logger.info(" Step 4: Input CPT code using robust approach")
        if not direct_javascript_cpt_input(driver, cpt_code):
            logger.error(f" Failed to input CPT code {cpt_code}")
            update_csv_with_result(csv_path, rows, row_index, "Error: CPT input failed")
            return False
        
        # Step 5: Click search button
        logger.info(" Step 5: Click Search button")
        if not click_search_button(driver):
            logger.error(f" Failed to click Search button for CPT code {cpt_code}")
            update_csv_with_result(csv_path, rows, row_index, "Error: Search failed")
            return False
        
        # Step 6: Analyze authorization status with FIXED logic
        logger.info("Step 6: Analyze authorization status")
        auth_status = analyze_anthem_auth_status(driver, cpt_code)
        logger.info(f"Authorization status for CPT code {cpt_code}: {auth_status}")
        
        # Step 7: Update CSV with result
        update_csv_with_result(csv_path, rows, row_index, auth_status)
        
        logger.info(f" Successfully processed CPT code {cpt_code}")
        return True
        
    except Exception as e:
        logger.error(f" Error processing CPT code {cpt_code}: {str(e)}")
        logger.error(traceback.format_exc())
        take_screenshot(driver, f"error_processing_{cpt_code}")
        update_csv_with_result(csv_path, rows, row_index, "Error: Exception occurred")
        return False

def anthem_prior_auth_automation():
    """Main automation function for Anthem prior authorization search"""
    logger.info(" Starting Anthem Prior Authorization CSV automation...")
    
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
        logger.info(" Chrome driver initialized successfully")
    except Exception as e:
        try:
            # Fallback to system PATH chromedriver
            driver = webdriver.Chrome(options=options)
            logger.info(" Chrome driver initialized from system PATH")
        except Exception as e2:
            logger.error(f" Failed to initialize Chrome driver: {str(e2)}")
            logger.error("Make sure chromedriver is installed and in PATH or current directory")
            return False
    
    try:
        # Read CPT codes from CSV
        rows, cpt_codes = read_and_update_csv(CSV_FILE_PATH)
        
        if not cpt_codes:
            logger.error(" No CPT codes found in CSV file")
            return False
        
        # Process each CPT code with complete flow restart
        success_count = 0
        for row_index, cpt_code in cpt_codes:
            logger.info(f"\n{'='*60}")
            logger.info(f" Processing CPT Code {cpt_code} (Row {row_index})")
            logger.info(f"{'='*60}")
            
            if process_single_cpt_code(driver, cpt_code, row_index, CSV_FILE_PATH, rows):
                success_count += 1
            
            # Small delay between codes
            time.sleep(3)
        
        logger.info(f"\n{'='*60}")
        logger.info(f" Processing Complete!")
        logger.info(f" Successfully processed: {success_count}/{len(cpt_codes)} CPT codes")
        logger.info(f" Results saved to: {CSV_FILE_PATH}")
        logger.info(f"{'='*60}")
        
        return True
        
    except Exception as e:
        logger.error(f" Unexpected error in automation: {str(e)}")
        logger.error(traceback.format_exc())
        take_screenshot(driver, "unexpected_error")
        return False
    finally:
        # Close the browser
        driver.quit()
        logger.info(" Browser closed")

def main():
    """Main function to run the Anthem automation"""
    logger.info(" Starting Anthem Prior Authorization CSV RPA Script")
    
    success = anthem_prior_auth_automation()
    
    if success:
        logger.info(" Script completed successfully!")
        logger.info(f" Check {CSV_FILE_PATH} for results")
    else:
        logger.error(" Script failed!")
    
    logger.info(" Script execution completed.")

if __name__ == "__main__":
    main()
