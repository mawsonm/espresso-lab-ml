# scripts/scrapers/base_scraper.py

from abc import ABC, abstractmethod
from typing import List, Dict, Optional
import requests
from bs4 import BeautifulSoup
import time
import logging

# Selenium imports
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BaseScraper(ABC):
    """Base class for all coffee bean scrapers"""
    
    def __init__(self, base_url: str, use_selenium: bool = False):
        self.base_url = base_url
        self.use_selenium = use_selenium
        self.driver = None
        
        if not use_selenium:
            self.session = requests.Session()
            self.session.headers.update({
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            })
        else:
            self._init_selenium()
    
    def _init_selenium(self):
        """Initialize Selenium WebDriver"""
        chrome_options = Options()
        chrome_options.add_argument('--headless')  # Run in background
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        logger.info("Selenium WebDriver initialized")
    
    def get_page(self, url: str, retry: int = 3, wait_for_selector: str = None) -> Optional[BeautifulSoup]:
        """Fetch and parse a page with retry logic"""
        
        if self.use_selenium:
            return self._get_page_selenium(url, wait_for_selector)
        else:
            return self._get_page_requests(url, retry)
    
    def _get_page_requests(self, url: str, retry: int = 3) -> Optional[BeautifulSoup]:
        """Fetch page using requests"""
        for attempt in range(retry):
            try:
                response = self.session.get(url, timeout=15)
                response.raise_for_status()
                return BeautifulSoup(response.content, 'lxml')
            except requests.RequestException as e:
                logger.warning(f"Attempt {attempt + 1} failed for {url}: {e}")
                time.sleep(2 ** attempt)
        
        logger.error(f"Failed to fetch {url} after {retry} attempts")
        return None
    
    def _get_page_selenium(self, url: str, wait_for_selector: str = None) -> Optional[BeautifulSoup]:
        """Fetch page using Selenium (for JavaScript-heavy sites)"""
        try:
            self.driver.get(url)
            
            # Wait for specific element to load
            if wait_for_selector:
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, wait_for_selector))
                )
            else:
                time.sleep(3)  # Generic wait for page load
            
            # Scroll to load lazy-loaded content
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(1)
            
            html = self.driver.page_source
            return BeautifulSoup(html, 'lxml')
            
        except Exception as e:
            logger.error(f"Selenium error for {url}: {e}")
            return None
    
    def close(self):
        """Clean up resources"""
        if self.driver:
            self.driver.quit()
            logger.info("Selenium WebDriver closed")
    
    @abstractmethod
    def scrape_bean_list(self) -> List[str]:
        """Return list of URLs to individual bean pages"""
        pass
    
    @abstractmethod
    def scrape_bean_detail(self, url: str) -> Optional[Dict]:
        """Scrape details for a single bean"""
        pass
    
    def scrape_all(self) -> List[Dict]:
        """Scrape all beans from this source"""
        logger.info(f"Starting scrape of {self.base_url}")
        
        try:
            bean_urls = self.scrape_bean_list()
            logger.info(f"Found {len(bean_urls)} beans to scrape")
            
            beans = []
            for i, url in enumerate(bean_urls, 1):
                logger.info(f"Scraping bean {i}/{len(bean_urls)}: {url}")
                bean_data = self.scrape_bean_detail(url)
                
                if bean_data:
                    beans.append(bean_data)
                
                time.sleep(1)
            
            logger.info(f"Successfully scraped {len(beans)} beans")
            return beans
            
        finally:
            self.close()
    
    def clean_text(self, text: Optional[str]) -> Optional[str]:
        """Clean and normalize text"""
        if not text:
            return None
        return ' '.join(text.strip().split())
    
    def parse_price(self, price_str: Optional[str]) -> Optional[float]:
        """Extract price from string like '$18.50' or '18.50'"""
        if not price_str:
            return None
        
        import re
        # Extract first price-like number
        match = re.search(r'\$?\s*(\d+\.?\d*)', price_str)
        if match:
            try:
                return float(match.group(1))
            except ValueError:
                pass
        
        logger.warning(f"Could not parse price: {price_str}")
        return None