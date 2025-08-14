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
AETNA_URL = "https://www.aetna.com/health-care-professionals/precertification/precertification-lists.html"
TIMEOUT = 15
KEEP_BROWSER_OPEN = True  # Flag to keep browser open until user closes it

# File paths
CSV_FILE_PATH = "aetnacptcsv.csv"

# ===============================
# SETUP LOGGING
# ===============================
os.makedirs("logs", exist_ok=True)
os.makedirs("screenshots", exist_ok=True)

log_filename = f"logs/aetna_rpa_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_filename),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("aetna_rpa")

# ===============================
# HELPER FUNCTIONS
# ===============================
def take_screenshot(driver, name):
    """Take a screenshot with a timestamp"""
    timestamp = time.strftime("%Y%m%d-%H%M%S")
    filename = f"screenshots/{name}_{timestamp}.png"
    try:
        driver.save_screenshot(filename)
        logger.info(f"📸 Screenshot: {filename}")
    except Exception as e:
        logger.error(f"Screenshot failed: {str(e)}")
    return filename

def wait_for_page_load(driver, timeout=TIMEOUT):
    """Wait for page to load completely"""
    start_time = time.time()
    
    try:
        WebDriverWait(driver, timeout).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )
        logger.info("✅ Document ready state complete")
    except Exception as e:
        logger.warning(f"⚠️ Timed out waiting for readyState: {str(e)}")
    
    time.sleep(3)
    logger.info(f"⏱️ Total page load wait: {time.time() - start_time:.2f} seconds")

def click_number_of_codes_dropdown(driver):
    """Click the 'Number of codes to search?' dropdown and select 5"""
    logger.info("🔽 Clicking 'Number of codes to search?' dropdown...")
    
    try:
        # Wait for page to be fully loaded
        time.sleep(5)
        take_screenshot(driver, "before_dropdown_click")
        
        # Simple JavaScript approach to find and click dropdown
        js_dropdown_click = """
        // Look for elements containing "5" that might be clickable
        var elements = document.querySelectorAll('*');
        for (var i = 0; i < elements.length; i++) {
            var el = elements[i];
            if (el.textContent && el.textContent.trim() === '5' && 
                (el.tagName === 'DIV' || el.tagName === 'BUTTON' || el.tagName === 'SELECT')) {
                if (el.offsetWidth > 0 && el.offsetHeight > 0) {
                    el.style.border = '3px solid red';
                    el.click();
                    return true;
                }
            }
        }
        return false;
        """
        
        js_result = driver.execute_script(js_dropdown_click)
        if js_result:
            logger.info("✅ Successfully clicked dropdown")
            time.sleep(2)
        
        # Select option 5
        js_select_option = """
        var selects = document.querySelectorAll('select');
        for (var i = 0; i < selects.length; i++) {
            var select = selects[i];
            for (var j = 0; j < select.options.length; j++) {
                if (select.options[j].value === '5' || select.options[j].text === '5') {
                    select.selectedIndex = j;
                    select.dispatchEvent(new Event('change'));
                    return true;
                }
            }
        }
        return false;
        """
        
        js_option_result = driver.execute_script(js_select_option)
        if js_option_result:
            logger.info("✅ Successfully selected option '5'")
        
        time.sleep(2)
        take_screenshot(driver, "dropdown_option_selected")
        return True
        
    except Exception as e:
        logger.error(f"❌ Error clicking dropdown: {str(e)}")
        return False

def fill_cpt_codes_proven_method(driver, cpt_codes):
    """Fill CPT codes using the PROVEN method that worked before"""
    logger.info(f"⌨️ Filling CPT codes using proven method: {cpt_codes[:5]}")
    
    try:
        # Take screenshot before filling
        take_screenshot(driver, "before_filling_codes_proven")
        
        # Use the EXACT JavaScript approach that worked before for filling codes
        js_fill_codes_proven = """
        // This is the PROVEN method that successfully filled codes before
        function fillCodesProvenMethod(codes) {
            var results = [];
            
            // First, find all elements with "Code X" text
            var codeElements = [];
            var allElements = document.querySelectorAll('*');
            
            for (var i = 0; i < allElements.length; i++) {
                var el = allElements[i];
                if (el.textContent && /Code [1-5]/.test(el.textContent)) {
                    var codeMatch = el.textContent.match(/Code ([1-5])/);
                    if (codeMatch) {
                        var codeNum = parseInt(codeMatch[1]);
                        codeElements.push({
                            element: el,
                            codeNumber: codeNum
                        });
                    }
                }
            }
            
            // Sort by code number
            codeElements.sort(function(a, b) {
                return a.codeNumber - b.codeNumber;
            });
            
            // For each code element, find and fill the associated input
            for (var j = 0; j < codeElements.length; j++) {
                var codeEl = codeElements[j];
                var codeNum = codeEl.codeNumber;
                
                if (codeNum <= codes.length) {
                    var codeValue = codes[codeNum - 1];
                    var filled = false;
                    
                    // Try to find input in the same container or nearby
                    var currentEl = codeEl.element;
                    var searchDepth = 0;
                    var maxDepth = 3;
                    
                    while (!filled && searchDepth < maxDepth) {
                        // Try to find input in current element
                        var input = currentEl.querySelector('input[type="text"]');
                        
                        if (input) {
                            // Fill the input
                            input.value = codeValue;
                            input.dispatchEvent(new Event('input', { bubbles: true }));
                            input.dispatchEvent(new Event('change', { bubbles: true }));
                            
                            // Highlight the input
                            input.style.border = '3px solid green';
                            input.style.backgroundColor = 'lightyellow';
                            
                            results.push({
                                codeNumber: codeNum,
                                filled: true,
                                method: 'container-search',
                                depth: searchDepth
                            });
                            
                            filled = true;
                        } else {
                            // Move up to parent
                            currentEl = currentEl.parentElement;
                            searchDepth++;
                        }
                    }
                    
                    // If still not filled, try by position
                    if (!filled) {
                        var inputs = document.querySelectorAll('input[type="text"]');
                        if (inputs.length >= codeNum) {
                            var posInput = inputs[codeNum - 1];
                            posInput.value = codeValue;
                            posInput.dispatchEvent(new Event('input', { bubbles: true }));
                            posInput.dispatchEvent(new Event('change', { bubbles: true }));
                            
                            // Highlight the input
                            posInput.style.border = '3px solid blue';
                            posInput.style.backgroundColor = 'lightyellow';
                            
                            results.push({
                                codeNumber: codeNum,
                                filled: true,
                                method: 'position-based'
                            });
                            
                            filled = true;
                        }
                    }
                    
                    if (!filled) {
                        results.push({
                            codeNumber: codeNum,
                            filled: false
                        });
                    }
                }
            }
            
            return results;
        }
        
        return fillCodesProvenMethod(arguments[0]);
        """
        
        fill_results = driver.execute_script(js_fill_codes_proven, cpt_codes[:5])
        logger.info(f"Proven method fill results: {fill_results}")
        
        # Take screenshot after filling
        take_screenshot(driver, "after_filling_codes_proven")
        
        # Count how many were successfully filled
        filled_count = sum(1 for result in fill_results if result.get('filled', False))
        logger.info(f"✅ Successfully filled {filled_count}/5 code inputs using proven method")
        
        return filled_count > 0
        
    except Exception as e:
        logger.error(f"❌ Error filling CPT codes with proven method: {str(e)}")
        logger.error(traceback.format_exc())
        take_screenshot(driver, "fill_codes_proven_error")
        return False

def click_search_button_targeted_cta(driver):
    """Click search button by targeting CTA wrapper and using XPath fallback"""
    logger.info("🔍 Enhanced search button clicking with CTA wrapper + XPath...")
    
    try:
        # Wait a moment for any dynamic content
        time.sleep(3)
        take_screenshot(driver, "before_enhanced_search_click")
        
        # Enhanced search with XPath fallback
        js_enhanced_search = """
        // Enhanced search button targeting with multiple methods
        function enhancedSearchButtonClick() {
            var results = {
                ctaWrapperFound: false,
                searchButtonFound: false,
                clicked: false,
                method: '',
                attempts: []
            };
            
            // Step 1: Find and highlight the CTA wrapper
            var ctaWrapper = null;
            var ctaSelectors = [
                'div.cta_linkswrapper',
                '.cta_linkswrapper', 
                '[class*="cta_linkswrapper"]',
                '[class*="cta"]',
                '[class*="linkswrapper"]'
            ];
            
            for (var i = 0; i < ctaSelectors.length; i++) {
                ctaWrapper = document.querySelector(ctaSelectors[i]);
                if (ctaWrapper) {
                    results.ctaWrapperFound = true;
                    results.method = 'cta-wrapper-' + ctaSelectors[i];
                    
                    // Highlight the CTA wrapper in bright orange
                    ctaWrapper.style.border = '5px solid orange';
                    ctaWrapper.style.backgroundColor = 'rgba(255, 165, 0, 0.2)';
                    ctaWrapper.style.boxShadow = '0 0 20px orange';
                    
                    results.attempts.push('Found CTA wrapper with: ' + ctaSelectors[i]);
                    break;
                }
            }
            
            // Step 2: Find the search button using multiple methods
            var searchButton = null;
            
            // Method 1: Look inside CTA wrapper if found
            if (ctaWrapper) {
                results.attempts.push('Searching inside CTA wrapper...');
                
                // Look for any button or link inside CTA wrapper
                var ctaButtons = ctaWrapper.querySelectorAll('button, a, input[type="submit"], input[type="button"], [role="button"]');
                results.attempts.push('Found ' + ctaButtons.length + ' clickable elements in CTA wrapper');
                
                for (var j = 0; j < ctaButtons.length; j++) {
                    var btn = ctaButtons[j];
                    results.attempts.push('Checking element: ' + btn.tagName + ' with text: "' + (btn.textContent || btn.value || 'no text') + '"');
                    
                    // Check if it's a search button
                    if ((btn.textContent && btn.textContent.toLowerCase().includes('search')) ||
                        (btn.value && btn.value.toLowerCase().includes('search')) ||
                        btn.getAttribute('aria-label') && btn.getAttribute('aria-label').toLowerCase().includes('search')) {
                        searchButton = btn;
                        results.method += '-search-text-in-cta';
                        results.attempts.push('Found search button by text/value/aria-label');
                        break;
                    }
                }
                
                // If no search button found by text, try the first clickable element
                if (!searchButton && ctaButtons.length > 0) {
                    searchButton = ctaButtons[0];
                    results.method += '-first-clickable-in-cta';
                    results.attempts.push('Using first clickable element in CTA wrapper');
                }
            }
            
            // Method 2: Use the provided XPath as fallback
            if (!searchButton) {
                results.attempts.push('Trying XPath method...');
                try {
                    var xpath = '//*[@id="content__main"]/div[2]/div/div/div/div/div[1]/div/div/div/div[2]/div[2]/form/div/div/div/div/div[7]/fieldset/div/div/div/form/div/div/div[2]/div/div/div/a';
                    var xpathResult = document.evaluate(xpath, document, null, XPathResult.FIRST_ORDERED_NODE_TYPE, null);
                    if (xpathResult.singleNodeValue) {
                        searchButton = xpathResult.singleNodeValue;
                        results.method += '-xpath-fallback';
                        results.attempts.push('Found search button using provided XPath');
                    }
                } catch (e) {
                    results.attempts.push('XPath method failed: ' + e.message);
                }
            }
            
            // Method 3: Global search for any element with "Search" text
            if (!searchButton) {
                results.attempts.push('Trying global search...');
                var allElements = document.querySelectorAll('*');
                for (var k = 0; k < allElements.length; k++) {
                    var el = allElements[k];
                    if (el.textContent && 
                        el.textContent.toLowerCase().trim() === 'search' &&
                        el.offsetWidth > 0 && 
                        el.offsetHeight > 0) {
                        searchButton = el;
                        results.method += '-global-search-text';
                        results.attempts.push('Found search button by global text search');
                        break;
                    }
                }
            }
            
            // Step 3: Click the search button if found
            if (searchButton) {
                results.searchButtonFound = true;
                
                // Highlight the search button in bright red
                searchButton.style.border = '5px solid red';
                searchButton.style.backgroundColor = 'yellow';
                searchButton.style.boxShadow = '0 0 20px red';
                searchButton.style.zIndex = '9999';
                
                results.attempts.push('Highlighted search button');
                
                // Scroll to the button
                searchButton.scrollIntoView({ behavior: 'smooth', block: 'center' });
                
                results.attempts.push('Scrolled to search button');
                
                // Try multiple click methods
                try {
                    // Method 1: Regular click
                    searchButton.click();
                    results.clicked = true;
                    results.attempts.push('Successfully clicked with regular click');
                } catch (e1) {
                    results.attempts.push('Regular click failed: ' + e1.message);
                    
                    try {
                        // Method 2: Dispatch click event
                        var clickEvent = new MouseEvent('click', {
                            view: window,
                            bubbles: true,
                            cancelable: true
                        });
                        searchButton.dispatchEvent(clickEvent);
                        results.clicked = true;
                        results.attempts.push('Successfully clicked with dispatch event');
                    } catch (e2) {
                        results.attempts.push('Dispatch click failed: ' + e2.message);
                        
                        try {
                            // Method 3: Force click with JavaScript
                            if (searchButton.href) {
                                window.location.href = searchButton.href;
                                results.clicked = true;
                                results.attempts.push('Successfully navigated using href');
                            } else {
                                // Trigger any onclick handlers
                                if (searchButton.onclick) {
                                    searchButton.onclick();
                                    results.clicked = true;
                                    results.attempts.push('Successfully triggered onclick handler');
                                }
                            }
                        } catch (e3) {
                            results.attempts.push('Force click failed: ' + e3.message);
                        }
                    }
                }
            } else {
                results.attempts.push('No search button found with any method');
            }
            
            return results;
        }
        
        return enhancedSearchButtonClick();
        """
        
        search_results = driver.execute_script(js_enhanced_search)
        logger.info(f"Enhanced search results: {search_results}")
        
        # Log all attempts for debugging
        for attempt in search_results.get('attempts', []):
            logger.info(f"   🔍 {attempt}")
        
        if search_results.get('clicked'):
            logger.info(f"✅ Successfully clicked Search button!")
            logger.info(f"   Method used: {search_results.get('method', 'unknown')}")
            logger.info(f"   CTA Wrapper Found: {search_results.get('ctaWrapperFound', False)}")
            logger.info(f"   Search Button Found: {search_results.get('searchButtonFound', False)}")
            
            # Wait for the click to process
            time.sleep(3)
            take_screenshot(driver, "search_button_clicked_enhanced")
            
            # Wait for search results
            time.sleep(8)
            take_screenshot(driver, "search_results_enhanced")
            
            return True
        else:
            logger.error("❌ Could not click Search button with enhanced method")
            logger.error(f"   CTA Wrapper Found: {search_results.get('ctaWrapperFound', False)}")
            logger.error(f"   Search Button Found: {search_results.get('searchButtonFound', False)}")
            logger.error(f"   Method attempted: {search_results.get('method', 'none')}")
            
            # Try Selenium-based XPath as final fallback
            logger.info("🔧 Trying Selenium XPath as final fallback...")
            try:
                xpath = '//*[@id="content__main"]/div[2]/div/div/div/div/div[1]/div/div/div/div[2]/div[2]/form/div/div/div/div/div[7]/fieldset/div/div/div/form/div/div/div[2]/div/div/div/a'
                search_element = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, xpath))
                )
                
                # Highlight with Selenium
                driver.execute_script("arguments[0].style.border='5px solid red'; arguments[0].style.backgroundColor='yellow';", search_element)
                
                # Scroll to element
                driver.execute_script("arguments[0].scrollIntoView(true);", search_element)
                time.sleep(2)
                
                # Click with Selenium
                search_element.click()
                logger.info("✅ Successfully clicked Search button with Selenium XPath!")
                
                time.sleep(8)
                take_screenshot(driver, "search_results_selenium_xpath")
                return True
                
            except Exception as selenium_error:
                logger.error(f"❌ Selenium XPath fallback also failed: {str(selenium_error)}")
                return False
        
    except Exception as e:
        logger.error(f"❌ Error in enhanced search button clicking: {str(e)}")
        logger.error(traceback.format_exc())
        take_screenshot(driver, "enhanced_search_click_error")
        return False

def read_cpt_codes_from_csv(csv_path):
    """Read CPT codes from CSV file"""
    logger.info(f"📖 Reading CPT codes from {csv_path}...")
    
    try:
        if not os.path.exists(csv_path):
            logger.warning(f"⚠️ CSV file not found: {csv_path}")
            # Create a sample CSV file
            sample_codes = ['G0277', '99183', '58321', 'L5781', 'L5782']
            with open(csv_path, 'w', newline='') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(['CPT Code', 'Prior Auth Required/ Not Required'])
                for code in sample_codes:
                    writer.writerow([code, ''])
            logger.info(f"✅ Created sample CSV file: {csv_path}")
        
        # Read CPT codes from the CSV
        cpt_codes = []
        with open(csv_path, 'r') as csvfile:
            reader = csv.reader(csvfile)
            next(reader)  # Skip header row
            for row in reader:
                if row and row[0].strip():
                    cpt_codes.append(row[0].strip())
        
        logger.info(f"📋 Read {len(cpt_codes)} CPT codes: {cpt_codes}")
        return cpt_codes
        
    except Exception as e:
        logger.error(f"❌ Error reading CSV file: {str(e)}")
        logger.error(traceback.format_exc())
        return []

def main_aetna_automation():
    """Main automation function - hybrid approach using proven methods"""
    logger.info("🚀 Starting Aetna Precertification RPA Script - Hybrid Proven Methods...")
    
    # Initialize Chrome webdriver
    options = Options()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-extensions")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
    
    driver = None
    try:
        # Try to create Chrome driver
        try:
            service = Service("./chromedriver")
            driver = webdriver.Chrome(service=service, options=options)
            logger.info("✅ Chrome driver initialized successfully")
        except Exception as e:
            try:
                driver = webdriver.Chrome(options=options)
                logger.info("✅ Chrome driver initialized from system PATH")
            except Exception as e2:
                logger.error(f"❌ Failed to initialize Chrome driver: {str(e2)}")
                logger.error("Make sure chromedriver is installed and in PATH")
                return False
        
        # Step 1: Navigate to Aetna URL
        logger.info(f"🌐 Step 1: Navigating to Aetna URL...")
        driver.get(AETNA_URL)
        wait_for_page_load(driver)
        take_screenshot(driver, "aetna_page_loaded")
        
        # Step 2: Read CPT codes from CSV
        logger.info("📖 Step 2: Reading CPT codes from CSV...")
        cpt_codes = read_cpt_codes_from_csv(CSV_FILE_PATH)
        if not cpt_codes:
            logger.error("❌ No CPT codes found in CSV")
            return False
        
        # Step 3: Click dropdown and select 5
        logger.info("🔽 Step 3: Selecting number of codes to search...")
        if not click_number_of_codes_dropdown(driver):
            logger.error("❌ Failed to select number of codes")
            return False
        
        # Step 4: Fill CPT codes using the PROVEN method
        logger.info("⌨️ Step 4: Filling CPT codes using proven method...")
        if not fill_cpt_codes_proven_method(driver, cpt_codes):
            logger.error("❌ Failed to fill CPT codes with proven method")
            return False
        
        # Step 5: Click search button using the TARGETED CTA method
        logger.info("🔍 Step 5: Clicking Search button using targeted CTA method...")
        if not click_search_button_targeted_cta(driver):
            logger.error("❌ Failed to click Search button with targeted CTA method")
            return False
        
        # Step 6: Wait for final results
        logger.info("⏳ Step 6: Waiting for final search results...")
        time.sleep(10)
        take_screenshot(driver, "final_results_hybrid")
        
        logger.info("🎉 Automation completed successfully with hybrid approach!")
        logger.info(f"📁 Check the screenshots folder for visual confirmation")
        logger.info(f"📄 Check the logs folder for detailed execution logs")
        
        # Keep the browser open if requested
        if KEEP_BROWSER_OPEN:
            logger.info("🔓 Keeping browser open as requested...")
            logger.info("⏳ Press Enter in the console to close the browser when you're done...")
            
            # Display a message in the browser
            driver.execute_script("""
            var messageDiv = document.createElement('div');
            messageDiv.style.position = 'fixed';
            messageDiv.style.top = '10px';
            messageDiv.style.left = '10px';
            messageDiv.style.padding = '10px';
            messageDiv.style.backgroundColor = 'rgba(0, 0, 0, 0.7)';
            messageDiv.style.color = 'white';
            messageDiv.style.borderRadius = '5px';
            messageDiv.style.zIndex = '9999';
            messageDiv.style.fontSize = '14px';
            messageDiv.style.fontFamily = 'Arial, sans-serif';
            messageDiv.innerHTML = '<strong>Browser will remain open</strong><br>Close the script in the console when done';
            document.body.appendChild(messageDiv);
            """)
            
            # Wait for user input in the console
            input("Press Enter to close the browser and end the script...")
            
            return True
        else:
            return True
        
    except Exception as e:
        logger.error(f"❌ Unexpected error in automation: {str(e)}")
        logger.error(traceback.format_exc())
        if driver:
            take_screenshot(driver, "unexpected_error")
        return False
    
    finally:
        # Close the browser only if not keeping it open
        if driver and not KEEP_BROWSER_OPEN:
            driver.quit()
            logger.info("🔒 Browser closed")

if __name__ == "__main__":
    logger.info("=" * 60)
    logger.info("🏥 AETNA PRECERTIFICATION RPA - KEEP BROWSER OPEN")
    logger.info("=" * 60)
    
    success = main_aetna_automation()
    
    if success:
        logger.info("✅ Script completed successfully!")
    else:
        logger.error("❌ Script failed!")
    
    logger.info("=" * 60)
    logger.info("📋 Script execution completed.")
    logger.info("=" * 60)
