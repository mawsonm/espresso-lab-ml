# test_selenium_simple.py

import sys
print("Script started...", flush=True)
sys.stdout.flush()

print("Importing selenium...", flush=True)
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import time

print("Imports successful!", flush=True)

print("Testing Selenium with automatic driver management...", flush=True)

# Setup Chrome options
chrome_options = Options()
chrome_options.add_argument('--headless=new')
chrome_options.add_argument('--no-sandbox')
chrome_options.add_argument('--disable-dev-shm-usage')
chrome_options.add_argument('--verbose')  # Add verbose logging

print("Chrome options configured", flush=True)
print("Initializing Chrome WebDriver...", flush=True)

try:
    # This should work with Selenium 4.6+ - no manual driver needed!
    driver = webdriver.Chrome(options=chrome_options)
    print("✓ Chrome WebDriver initialized successfully!", flush=True)
    
    print("Loading Google...", flush=True)
    driver.get("https://www.google.com")
    time.sleep(2)
    
    print(f"✓ Page title: {driver.title}", flush=True)
    
    driver.quit()
    print("✓ Test completed successfully!", flush=True)
    
except Exception as e:
    print(f"✗ Error: {e}", flush=True)
    import traceback
    traceback.print_exc()
    sys.exit(1)