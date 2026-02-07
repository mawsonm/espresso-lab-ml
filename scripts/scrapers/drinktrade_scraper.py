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
from selenium.common.exceptions import TimeoutException, NoSuchElementException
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

            load_more_clicks = 0
            max_clicks = 50  # Safety limit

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
            time.sleep(2)
            
            while load_more_clicks < max_clicks:
                try:
                    
                    button_found = False
                    
                    try:
                        # Wait for button to be present - try multiple selectors
                        button = WebDriverWait(self.driver, 3).until(
                            EC.presence_of_element_located((By.CSS_SELECTOR, "button.btn-border[data-sg-label='Load More']"))
                        )
                        
                        if button and button.is_displayed():
                            logger.info(f"Found 'Load More' button with selector: button.btn-border")
                            
                            # Scroll button into view
                            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", button)
                            time.sleep(1)
                            
                            # Click the button
                            try:
                                button.click()
                            except Exception:
                                # If regular click fails, try JavaScript click
                                self.driver.execute_script("arguments[0].click();", button)
                            
                            load_more_clicks += 1
                            logger.info(f"Clicked 'Load More' button ({load_more_clicks} times)")
                            
                            # Wait for new products to load
                            time.sleep(3)
                            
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
                            time.sleep(2)
                            
                            button_found = True
                            break
                            
                    except (TimeoutException, NoSuchElementException):
                        logger.error(f"No 'Load More' button found with selector: {selector}")
                
                    # If no button found with any selector, we're done
                    if not button_found:
                        logger.info("No 'Load More' button found - all products loaded")
                        break
                
                except Exception as e:
                    logger.info(f"Finished loading products (clicked {load_more_clicks} times): {e}")
                    break
            
            if load_more_clicks >= max_clicks:
                logger.warning(f"Reached maximum clicks ({max_clicks}) - may not have loaded all products")
            
            
            logger.info("Scrolling to load all items...")
            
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
            expandable_sections = soup.select(".font-sans.text-body-16.text-charcoal-600")
            print(f"Found {len(expandable_sections)} expandable sections for flavor profile")
            # Extract and clean all flavor profile items
            expandable_info = [
                self.clean_text(item.text) for item in expandable_sections
            ]
            print(f"Expandable info: {expandable_info}")

            # Extract and print each value
            imageUrl = soup.select_one("img.image__elem.product-image-section__main-img")["src"]
            print(f"imageUrl: {imageUrl}")
            
            roaster = self.clean_text(soup.select_one("a.text-eyebrow-md").text)
            print(f"roaster: {roaster}")
            
            name = self.clean_text(soup.select_one("h1.text-display-48").text)
            print(f"name: {name}")
            
            roastLevel = expandable_info[0] if len(expandable_info) > 0 else ""
            print(f"roastLevel: {roastLevel}")
            
            flavorNotes = expandable_info[1].split(", ") if len(expandable_info) > 1 else []
            print(f"flavorNotes: {flavorNotes}")
            
            origin = expandable_info[2].split(", ") if len(expandable_info) > 2 else ""
            print(f"origin: {origin}")
            
            processingMethod = expandable_info[3] if len(expandable_info) > 3 else ""
            print(f"processingMethod: {processingMethod}")
            
            scrapedAt = self.get_current_timestamp()
            print(f"scrapedAt: {scrapedAt}")
            
            createdAt = self.get_current_timestamp()
            print(f"createdAt: {createdAt}")
            
            updatedAt = self.get_current_timestamp()
            print(f"updatedAt: {updatedAt}")
            
            price = self.parse_price(self.clean_text(soup.select_one("p.text-body-20").text))
            print(f"price: {price}")

            bean_details = {
                "imageUrl": imageUrl,
                "roaster": roaster,
                "name": name,
                "roastLevel": roastLevel,
                "flavorNotes": flavorNotes,
                "origin": origin,
                "processingMethod": processingMethod,
                "price": price,
                "scrapedAt": scrapedAt,
                "createdAt": createdAt,
                "updatedAt": updatedAt,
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
    
    def scrape_all(self) -> List[Dict]:
        """Scrape all espresso products and their details"""
        logger.info("Starting full scrape of all espresso products...")
        
        # Get all product URLs
        urls = self.scrape_bean_list()
        logger.info(f"Found {len(urls)} products to scrape")
        
        # Scrape details for each product
        all_products = []
        for i, url in enumerate(urls, 1):
            logger.info(f"Scraping product {i}/{len(urls)}: {url}")
            product_data = self.scrape_bean_detail(url)
            
            if product_data:
                all_products.append(product_data)
                logger.info(f"✓ Successfully scraped product {i}")
            else:
                logger.warning(f"✗ Failed to scrape product {i}: {url}")
        
        logger.info(f"Completed scraping. Got {len(all_products)}/{len(urls)} products")
        return all_products
    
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