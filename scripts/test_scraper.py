
from scrapers.drinktrade_scraper import DrinkTradeScraper
import json


def test_scrape():
    """Test scraper without database"""
    scraper = DrinkTradeScraper()

    # Test scraping bean list
    print("Fetching bean URLs...")
    urls = scraper.scrape_bean_list()
    print(f"Found {len(urls)} beans")
    
    if urls:
        # Test scraping first bean
        print(f"\nTesting detail scrape on: {urls[0]}")
        bean_data = scraper.scrape_bean_detail(urls[0])
        
        if bean_data:
            print("\nScraped bean data:")
            print(json.dumps(bean_data, indent=2))
        else:
            print("Failed to scrape bean details")


if __name__ == '__main__':
    test_scrape()