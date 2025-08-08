#!/usr/bin/env python3
"""
Extract pricing data from the Vietnamese printing service website
Focuses on the label/sticker pricing table found at inantao.com
"""

import asyncio
import json
import pandas as pd
from playwright.async_api import async_playwright
import re
from datetime import datetime

class PricingExtractor:
    def __init__(self):
        self.base_url = "https://inantao.com"
        self.pricing_data = []
    
    async def extract_label_pricing(self):
        """Extract the label pricing table data"""
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            
            try:
                # Navigate to the labels page with pricing table
                url = f"{self.base_url}/san-pham/decal-giay/"
                await page.goto(url)
                await page.wait_for_load_state('networkidle')
                
                # Extract the pricing table
                table = await page.query_selector('table')
                if table:
                    rows = await table.query_selector_all('tr')
                    
                    # Extract header row
                    header_row = rows[0]
                    headers = []
                    header_cells = await header_row.query_selector_all('th, td')
                    for cell in header_cells:
                        text = await cell.inner_text()
                        headers.append(text.strip())
                    
                    print(f"Headers: {headers}")
                    
                    # Extract data rows
                    for row in rows[1:]:
                        cells = await row.query_selector_all('td')
                        if len(cells) >= 2:
                            row_data = []
                            for cell in cells:
                                text = await cell.inner_text()
                                row_data.append(text.strip())
                            
                            # Parse quantity
                            quantity_text = row_data[0]
                            quantity_match = re.search(r'(\d+)', quantity_text)
                            
                            if quantity_match:
                                quantity = int(quantity_match.group(1))
                                
                                # Parse prices for each size
                                for i, price_text in enumerate(row_data[1:], 1):
                                    if i < len(headers):
                                        size = headers[i]
                                        # Clean price text and extract number
                                        clean_price = re.sub(r'[^\d]', '', price_text)
                                        if clean_price:
                                            price = int(clean_price)
                                            
                                            self.pricing_data.append({
                                                'product_type': 'label_sticker',
                                                'size': size,
                                                'quantity': quantity,
                                                'price_vnd': price,
                                                'price_per_unit': price / quantity,
                                                'url': url,
                                                'extracted_at': datetime.now().isoformat()
                                            })
                
                print(f"Extracted {len(self.pricing_data)} pricing entries")
                
            except Exception as e:
                print(f"Error extracting pricing data: {e}")
            
            finally:
                await browser.close()
    
    def analyze_pricing_patterns(self):
        """Analyze the extracted pricing data to find patterns"""
        if not self.pricing_data:
            return {}

        df = pd.DataFrame(self.pricing_data)

        analysis = {
            'total_entries': int(len(df)),
            'sizes': df['size'].unique().tolist(),
            'quantity_range': {
                'min': int(df['quantity'].min()),
                'max': int(df['quantity'].max())
            },
            'price_analysis_by_size': {},
            'quantity_tiers': {},
            'pricing_formulas': {}
        }
        
        # Analyze pricing by size
        for size in df['size'].unique():
            size_data = df[df['size'] == size].sort_values('quantity')
            
            analysis['price_analysis_by_size'][size] = {
                'base_price': int(size_data['price_vnd'].iloc[0]),
                'price_range': {
                    'min': int(size_data['price_vnd'].min()),
                    'max': int(size_data['price_vnd'].max())
                },
                'price_per_unit_range': {
                    'min': float(size_data['price_per_unit'].min()),
                    'max': float(size_data['price_per_unit'].max())
                },
                'quantity_price_pairs': list(zip(
                    [int(x) for x in size_data['quantity'].tolist()],
                    [int(x) for x in size_data['price_vnd'].tolist()]
                ))
            }
        
        # Identify quantity tiers
        quantities = sorted(df['quantity'].unique())
        for i, qty in enumerate(quantities):
            if i > 0:
                prev_qty = quantities[i-1]
                tier_data = df[df['quantity'] == qty]
                prev_tier_data = df[df['quantity'] == prev_qty]
                
                # Calculate average price increase
                avg_increase = tier_data['price_vnd'].mean() - prev_tier_data['price_vnd'].mean()
                qty_increase = qty - prev_qty
                
                analysis['quantity_tiers'][f'{prev_qty}-{qty}'] = {
                    'quantity_increase': int(qty_increase),
                    'avg_price_increase': float(avg_increase),
                    'price_per_additional_unit': float(avg_increase / qty_increase if qty_increase > 0 else 0)
                }
        
        return analysis
    
    def save_data(self):
        """Save extracted data and analysis"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save raw data
        with open(f'pricing_data_{timestamp}.json', 'w', encoding='utf-8') as f:
            json.dump(self.pricing_data, f, ensure_ascii=False, indent=2)
        
        # Save as CSV
        if self.pricing_data:
            df = pd.DataFrame(self.pricing_data)
            df.to_csv(f'pricing_data_{timestamp}.csv', index=False, encoding='utf-8')
        
        # Save analysis
        analysis = self.analyze_pricing_patterns()
        with open(f'pricing_analysis_{timestamp}.json', 'w', encoding='utf-8') as f:
            json.dump(analysis, f, ensure_ascii=False, indent=2)
        
        return analysis

async def main():
    extractor = PricingExtractor()
    await extractor.extract_label_pricing()
    analysis = extractor.save_data()
    
    print("\n=== PRICING ANALYSIS ===")
    print(json.dumps(analysis, indent=2, ensure_ascii=False))
    
    # Print summary
    print(f"\nExtracted {len(extractor.pricing_data)} pricing entries")
    if extractor.pricing_data:
        df = pd.DataFrame(extractor.pricing_data)
        print(f"Sizes available: {df['size'].unique()}")
        print(f"Quantity range: {df['quantity'].min()} - {df['quantity'].max()}")
        print(f"Price range: {df['price_vnd'].min():,} - {df['price_vnd'].max():,} VND")

if __name__ == "__main__":
    asyncio.run(main())
