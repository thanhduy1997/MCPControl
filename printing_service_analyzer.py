#!/usr/bin/env python3
"""
Vietnamese Printing Service Price Analysis Tool
Analyzes pricing structure from inantao.com printing services

This script systematically collects and analyzes pricing data from the Vietnamese
printing service website to extract price calculation formulas.
"""

import asyncio
import json
import csv
import re
from datetime import datetime
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, asdict
from playwright.async_api import async_playwright, Page, Browser
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@dataclass
class PricingData:
    """Data structure for storing pricing information"""
    product_type: str
    size: str
    quantity: int
    price: float
    paper_type: Optional[str] = None
    lamination: Optional[str] = None
    processing: Optional[str] = None
    url: str = ""
    timestamp: str = ""

@dataclass
class ProductConfig:
    """Configuration for product testing parameters"""
    name: str
    sizes: List[str]
    paper_types: List[str]
    quantities: List[int]
    lamination_options: List[str]
    processing_options: List[str]

class PrintingServiceAnalyzer:
    """Main analyzer class for Vietnamese printing service pricing"""
    
    def __init__(self):
        self.base_url = "https://inantao.com"
        self.collected_data: List[PricingData] = []
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        
        # Define test configurations based on user requirements
        self.flyer_config = ProductConfig(
            name="flyer",
            sizes=["A4", "A5", "A3"],
            paper_types=["Fort paper", "Couche paper"],
            quantities=[50, 100, 200, 300, 500, 1000, 2000, 3000, 5000],
            lamination_options=["No lamination", "Glossy lamination both sides"],
            processing_options=["Cut finished products"]
        )
    
    async def initialize_browser(self):
        """Initialize Playwright browser"""
        playwright = await async_playwright().start()
        self.browser = await playwright.chromium.launch(headless=False)
        self.page = await self.browser.new_page()
        logger.info("Browser initialized")
    
    async def close_browser(self):
        """Close browser and cleanup"""
        if self.browser:
            await self.browser.close()
            logger.info("Browser closed")
    
    async def extract_pricing_table(self, url: str) -> List[PricingData]:
        """Extract pricing data from tables on a given page"""
        pricing_data = []
        
        try:
            await self.page.goto(url)
            await self.page.wait_for_load_state('networkidle')
            
            # Look for pricing tables
            tables = await self.page.query_selector_all('table')
            
            for table in tables:
                rows = await table.query_selector_all('tr')
                headers = []
                
                for i, row in enumerate(rows):
                    cells = await row.query_selector_all('td, th')
                    cell_texts = []
                    
                    for cell in cells:
                        text = await cell.inner_text()
                        cell_texts.append(text.strip())
                    
                    if i == 0:  # Header row
                        headers = cell_texts
                    else:  # Data rows
                        if len(cell_texts) >= 2:
                            # Parse quantity and prices
                            quantity_text = cell_texts[0]
                            quantity_match = re.search(r'(\d+)', quantity_text)
                            
                            if quantity_match:
                                quantity = int(quantity_match.group(1))
                                
                                # Extract prices from remaining columns
                                for j, price_text in enumerate(cell_texts[1:], 1):
                                    price_match = re.search(r'([\d,]+)', price_text.replace(',', ''))
                                    if price_match:
                                        price = float(price_match.group(1))
                                        size = headers[j] if j < len(headers) else f"Size_{j}"
                                        
                                        pricing_data.append(PricingData(
                                            product_type="label_sticker",
                                            size=size,
                                            quantity=quantity,
                                            price=price,
                                            url=url,
                                            timestamp=datetime.now().isoformat()
                                        ))
            
            logger.info(f"Extracted {len(pricing_data)} pricing entries from {url}")
            
        except Exception as e:
            logger.error(f"Error extracting pricing table from {url}: {e}")
        
        return pricing_data
    
    async def search_pricing_pages(self) -> List[str]:
        """Search for pages containing pricing information"""
        pricing_urls = []
        
        # Known pricing pages from our investigation
        known_urls = [
            f"{self.base_url}/san-pham/decal-giay/",  # Labels with pricing table
            f"{self.base_url}/bao-gia-in-to-roi-a5-gia-re-tai-tp-hcm/",  # Flyer pricing info
            f"{self.base_url}/san-pham/to-roi-to-gap/",  # Main flyer page
        ]
        
        pricing_urls.extend(known_urls)
        
        # Search for additional pricing pages
        search_terms = ["báo giá", "tính giá", "bảng giá", "price"]
        
        for term in search_terms:
            try:
                search_url = f"{self.base_url}/?s={term}"
                await self.page.goto(search_url)
                await self.page.wait_for_load_state('networkidle')
                
                # Extract links from search results
                links = await self.page.query_selector_all('a[href*="inantao.com"]')
                
                for link in links:
                    href = await link.get_attribute('href')
                    if href and href not in pricing_urls:
                        pricing_urls.append(href)
                        
            except Exception as e:
                logger.error(f"Error searching for term '{term}': {e}")
        
        logger.info(f"Found {len(pricing_urls)} potential pricing pages")
        return pricing_urls
    
    async def analyze_pricing_patterns(self) -> Dict:
        """Analyze collected pricing data to identify patterns and formulas"""
        if not self.collected_data:
            logger.warning("No pricing data available for analysis")
            return {}
        
        analysis = {
            "total_entries": len(self.collected_data),
            "product_types": {},
            "size_analysis": {},
            "quantity_tiers": {},
            "price_formulas": {}
        }
        
        # Group data by product type
        by_product = {}
        for data in self.collected_data:
            if data.product_type not in by_product:
                by_product[data.product_type] = []
            by_product[data.product_type].append(data)
        
        # Analyze each product type
        for product_type, entries in by_product.items():
            product_analysis = self._analyze_product_pricing(entries)
            analysis["product_types"][product_type] = product_analysis
        
        return analysis
    
    def _analyze_product_pricing(self, entries: List[PricingData]) -> Dict:
        """Analyze pricing for a specific product type"""
        analysis = {
            "entry_count": len(entries),
            "size_variations": set(),
            "quantity_range": {"min": float('inf'), "max": 0},
            "price_range": {"min": float('inf'), "max": 0},
            "price_per_unit_analysis": {}
        }
        
        # Collect basic statistics
        for entry in entries:
            analysis["size_variations"].add(entry.size)
            analysis["quantity_range"]["min"] = min(analysis["quantity_range"]["min"], entry.quantity)
            analysis["quantity_range"]["max"] = max(analysis["quantity_range"]["max"], entry.quantity)
            analysis["price_range"]["min"] = min(analysis["price_range"]["min"], entry.price)
            analysis["price_range"]["max"] = max(analysis["price_range"]["max"], entry.price)
        
        # Convert set to list for JSON serialization
        analysis["size_variations"] = list(analysis["size_variations"])
        
        # Calculate price per unit for different quantities
        price_per_unit = {}
        for entry in entries:
            key = f"{entry.size}_{entry.quantity}"
            price_per_unit[key] = entry.price / entry.quantity
        
        analysis["price_per_unit_analysis"] = price_per_unit
        
        return analysis
    
    async def run_analysis(self) -> Dict:
        """Run complete pricing analysis"""
        logger.info("Starting Vietnamese printing service price analysis")
        
        await self.initialize_browser()
        
        try:
            # Find pricing pages
            pricing_urls = await self.search_pricing_pages()
            
            # Extract pricing data from each page
            for url in pricing_urls:
                logger.info(f"Analyzing pricing data from: {url}")
                pricing_data = await extract_pricing_table(url)
                self.collected_data.extend(pricing_data)
                
                # Add delay to be respectful to the server
                await asyncio.sleep(2)
            
            # Analyze patterns
            analysis_results = await self.analyze_pricing_patterns()
            
            # Save collected data
            self._save_data()
            
            return analysis_results
            
        finally:
            await self.close_browser()
    
    def _save_data(self):
        """Save collected data to files"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save as JSON
        json_file = f"pricing_data_{timestamp}.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump([asdict(data) for data in self.collected_data], f, 
                     ensure_ascii=False, indent=2)
        
        # Save as CSV
        csv_file = f"pricing_data_{timestamp}.csv"
        with open(csv_file, 'w', newline='', encoding='utf-8') as f:
            if self.collected_data:
                writer = csv.DictWriter(f, fieldnames=asdict(self.collected_data[0]).keys())
                writer.writeheader()
                for data in self.collected_data:
                    writer.writerow(asdict(data))
        
        logger.info(f"Data saved to {json_file} and {csv_file}")

async def main():
    """Main execution function"""
    analyzer = PrintingServiceAnalyzer()
    results = await analyzer.run_analysis()
    
    print("\n=== ANALYSIS RESULTS ===")
    print(json.dumps(results, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    asyncio.run(main())
