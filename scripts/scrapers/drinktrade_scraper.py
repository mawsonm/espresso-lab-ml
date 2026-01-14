# scripts/scrapers/drink_trade_scraper.py

import time
import logging
from typing import List, Dict, Optional
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import re

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DrinkTradeScraper:
    """Standalone scraper for drinktrade.com"""
    
    def __init__(self):
        self.base_url = "https://www.drinktrade.com"
        self.driver = None
        self._init_driver()
    
    def _init_driver(self):
        """Initialize Selenium WebDriver"""
        chrome_options = Options()
        chrome_options.add_argument('--headless=new')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        try:
            # Let Selenium manage ChromeDriver automatically
            self.driver = webdriver.Chrome(options=chrome_options)
            logger.info("Chrome WebDriver initialized successfully")
        except Exception as e:
            logger.error(f"Error initializing WebDriver: {e}")
            raise
    
    def scrape_bean_list(self) -> List[str]:
        """Get all espresso product URLs"""
        urls = []
        url = f"{self.base_url}/collections/all?type=Espresso"
        
        logger.info(f"Loading: {url}")
        
        try:
            self.driver.get(url)
            logger.info("Page loaded, waiting for content...")
            
            # Wait longer and try multiple selectors
            time.sleep(5)  # Give page time to load
            
            # Save HTML immediately to see what's there
            soup = BeautifulSoup(self.driver.page_source, 'lxml')
            with open('debug_trade_list_immediate.html', 'w', encoding='utf-8') as f:
                f.write(soup.prettify())
            logger.info("Saved immediate HTML to debug_trade_list_immediate.html")

            WebDriverWait(self.driver, 5).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, ".product__container"))
            )
            
            logger.info("Scrolling to load all items...")
            
            # Scroll to load all products (lazy loading)
            last_height = self.driver.execute_script("return document.body.scrollHeight")
            scroll_attempts = 0
            max_scrolls = 5
            
            while scroll_attempts < max_scrolls:
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(2)
                new_height = self.driver.execute_script("return document.body.scrollHeight")
                if new_height == last_height:
                    break
                last_height = new_height
                scroll_attempts += 1
            
            logger.info(f"Finished scrolling ({scroll_attempts} scrolls), parsing HTML...")
            
            # Get page source and parse
            soup = BeautifulSoup(self.driver.page_source, 'lxml')
            
            # Save final HTML
            with open('debug_trade_list.html', 'w', encoding='utf-8') as f:
                f.write(soup.prettify())
            logger.info("Saved product list HTML to debug_trade_list.html")

            links = soup.select("a.product__container")
            if links:
                for link in links:
                    href = link.get('href')
                    if href and '/products/' in href:
                        # Build full URL
                        if href.startswith('http'):
                            full_url = href
                        elif href.startswith('/'):
                            full_url = f"{self.base_url}{href}"
                        else:
                            full_url = f"{self.base_url}/{href}"
                        
                        # Remove query parameters
                        full_url = full_url.split('?')[0]
                        
                        if full_url not in urls:
                            urls.append(full_url)
            
            logger.info(f"Extracted {len(urls)} unique product URLs")
            
        except Exception as e:
            logger.error(f"Error scraping product list: {e}", exc_info=True)
        
        return urls

    def scrape_bean_detail(self, url: str) -> Optional[Dict]:
        """Scrape individual coffee product details"""
        logger.info(f"Scraping: {url}")
        try:
            self.driver.get(url)
            
            # Wait for product info to load
            WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, ".product-title, h1, .product-name"))
            )
            
            time.sleep(3)  # Let JavaScript finish rendering
            
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(self.driver.page_source, 'lxml')

            # Scrape the desired details from the soup
            origin_section = soup.select("span.product__originText")
            flavor_profile_section = soup.select("p.product__accordionType")

            # Extract and clean all flavor profile items
            flavor_notes = [
                self.clean_text(item.text) for item in flavor_profile_section
            ]

            bean_details = {
                "imageUrl": soup.select_one("img.product__imageMain")["src"],
                "roaster": self.clean_text(soup.select_one("a.product__vendor").text),
                "name": self.clean_text(soup.select_one("h1.product__title").text),
                "roastLevel": flavor_notes[0] if len(flavor_notes) > 0 else "",
                "flavorNotes": flavor_notes[1:] if len(flavor_notes) > 1 else [],
                "origin": self.clean_text(origin_section[0].text),
                "processingMethod": self.clean_text(origin_section[1].text),
                "scrapedAt": self.get_current_timestamp(),
                "createdAt": self.get_current_timestamp(),
                "updatedAt": self.get_current_timestamp(),
                "price": self.parse_price(self.clean_text(soup.select_one("pdp-price").text)),
            }

            return bean_details
        except Exception as e:
            logger.error(f"Error scraping bean details from {url}: {e}")
            return None
    
    def clean_text(self, text: Optional[str]) -> Optional[str]:
        """Clean and normalize text"""
        if not text:
            return None
        return ' '.join(text.strip().split())
    
    def parse_price(self, price_str: Optional[str]) -> Optional[float]:
        """Extract price from string like '$18.50' or '18.50'"""
        if not price_str:
            return None
        
        # Remove currency symbols and clean
        price_str = price_str.replace('$', '').replace(',', '').strip()
        
        # Extract first number that looks like a price
        match = re.search(r'(\d+\.?\d*)', price_str)
        if match:
            try:
                return float(match.group(1))
            except ValueError:
                logger.warning(f"Could not parse price: {price_str}")
                return None
        
        return None
    
    def get_current_timestamp(self) -> str:
        """Get current timestamp as ISO string"""
        return datetime.utcnow().isoformat()
    
    def close(self):
        """Close browser"""
        if self.driver:
            self.driver.quit()
            logger.info("WebDriver closed")


# Test
if __name__ == '__main__':
    print("Starting DrinkTrade scraper test...")
    scraper = None
    
    try:
        print("Initializing scraper...")
        scraper = DrinkTradeScraper()
        
        print("\n=== Testing Bean List Scraping ===")
        urls = scraper.scrape_bean_list()
        print(f"✓ Found {len(urls)} espresso products")
        
        if urls:
            print(f"\nFirst 5 URLs:")
            for i, url in enumerate(urls[:5], 1):
                print(f"{i}. {url}")
            
            print(f"\n=== Testing Product Detail Scraping ===")
            for url in urls:
                print(f"Testing first product: {url}")
                data = scraper.scrape_bean_detail(url)
                
                if data:
                    import json
                    print("\n✓ Successfully scraped product:")
                    print(json.dumps(data, indent=2))
                else:
                    print("✗ Failed to scrape product details")
                    print("Check debug_trade_detail.html for details")
        else:
            print("✗ No products found")
            print("Check debug_trade_list.html and debug_trade_list_immediate.html")
            print("Open these files in your browser to see what the page looks like")
            
    except Exception as e:
        print(f"\n✗ Error occurred: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        if scraper:
            print("\nClosing browser...")
            scraper.close()
        print("Test complete!")