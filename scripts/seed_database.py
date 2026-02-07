# scripts/seed_database.py

import asyncio
from prisma import Prisma
from dotenv import load_dotenv
import logging
from scrapers.drinktrade_scraper import DrinkTradeScraper
load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def seed_beans():
    """Scrape beans and insert into database"""
    
    # Initialize Prisma
    db = Prisma()
    await db.connect()
    
    try:
        # Scrape Drink Trade
        logger.info("Starting Drink Trade scrape...")
        scraper = DrinkTradeScraper()
        beans = scraper.scrape_all()
        
        logger.info(f"Scraped {len(beans)} beans, inserting into database...")
        
        # Insert beans into database
        inserted_count = 0
        for bean_data in beans:
            try:
                # Remove fields with @default or @updatedAt - let Prisma handle them
                create_data = {k: v for k, v in bean_data.items() if k not in ['scrapedAt', 'createdAt', 'updatedAt']}
                
                # Check if bean already exists (by name and roaster)
                existing = await db.bean.find_first(
                    where={
                        'name': bean_data['name'],
                        'roaster': bean_data['roaster']
                    }
                )
                
                if existing:
                    logger.info(f"Bean already exists: {bean_data['name']}")
                    # Optionally update existing bean
                    await db.bean.update(
                        where={'id': existing.id},
                        data=create_data
                    )
                else:
                    # Create new bean
                    await db.bean.create(data=create_data)
                    inserted_count += 1
                    logger.info(f"Inserted: {bean_data['name']}")
                
            except Exception as e:
                logger.error(f"Error inserting bean {bean_data.get('name')}: {e}")
        
        logger.info(f"Successfully inserted {inserted_count} new beans")
        
        # Print summary
        total_beans = await db.bean.count()
        logger.info(f"Total beans in database: {total_beans}")
        
    finally:
        await db.disconnect()


if __name__ == '__main__':
    asyncio.run(seed_beans())