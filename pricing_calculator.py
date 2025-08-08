#!/usr/bin/env python3
"""
Vietnamese Printing Service Price Calculator
Based on reverse-engineered pricing formulas from An Tạo Printing Company

This calculator implements the derived pricing formulas for label/sticker printing
and provides a foundation for extending to other printing services.
"""

import json
from typing import Dict, List, Tuple
from dataclasses import dataclass

@dataclass
class PriceQuote:
    """Data structure for price quotes"""
    product_type: str
    size: str
    quantity: int
    total_price: float
    price_per_unit: float
    tier: str
    formula_used: str

class AnTaoPricingCalculator:
    """Price calculator for An Tạo Printing Company services"""
    
    def __init__(self):
        # Base prices for small quantities (1 unit)
        self.small_quantity_base_prices = {
            "Ø 3 cm": 338000,
            "Ø 3.5 cm": 387000,
            "Ø 4 cm": 404000,
            "Ø 5 cm": 474000
        }
        
        # Base prices for bulk quantities (100 units)
        self.bulk_base_prices = {
            "Ø 3 cm": 142000,
            "Ø 3.5 cm": 142000,
            "Ø 4 cm": 142000,
            "Ø 5 cm": 166000
        }
        
        # Marginal cost reductions for small quantities
        self.small_quantity_marginal_costs = {
            1: 0,
            2: 132750,
            3: 121750,
            4: 115500,
            5: 113250
        }
        
        # Tier rates for bulk quantities (per 100 units)
        self.bulk_tier_rates = [
            (100, 200, 415),   # 100-200: 415 VND per 100 units
            (200, 300, 415),   # 200-300: 415 VND per 100 units
            (300, 400, 360),   # 300-400: 360 VND per 100 units
            (400, 500, 342.5), # 400-500: 342.5 VND per 100 units
            (500, 600, 280),   # 500-600: 280 VND per 100 units
            (600, 700, 187.5), # 600-700: 187.5 VND per 100 units
            (700, 800, 202.5), # 700-800: 202.5 VND per 100 units
            (800, 900, 160),   # 800-900: 160 VND per 100 units
            (900, 1000, 160)   # 900+: 160 VND per 100 units
        ]
    
    def calculate_label_price(self, size: str, quantity: int) -> PriceQuote:
        """Calculate price for label/sticker printing"""
        
        if size not in self.small_quantity_base_prices:
            raise ValueError(f"Invalid size: {size}. Available sizes: {list(self.small_quantity_base_prices.keys())}")
        
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        
        # Determine pricing tier
        if quantity <= 5:
            return self._calculate_small_quantity_price(size, quantity)
        elif quantity >= 100:
            return self._calculate_bulk_price(size, quantity)
        else:
            # Gap between 5 and 100 - interpolate or use bulk pricing
            return self._calculate_bulk_price(size, max(100, quantity))
    
    def _calculate_small_quantity_price(self, size: str, quantity: int) -> PriceQuote:
        """Calculate price for small quantities (1-5 units)"""
        base_price = self.small_quantity_base_prices[size]
        
        # Apply marginal cost reductions
        total_marginal_cost = 0
        for q in range(2, min(quantity + 1, 6)):
            if q in self.small_quantity_marginal_costs:
                total_marginal_cost += self.small_quantity_marginal_costs[q]
        
        total_price = base_price + total_marginal_cost
        
        return PriceQuote(
            product_type="label_sticker",
            size=size,
            quantity=quantity,
            total_price=total_price,
            price_per_unit=total_price / quantity,
            tier="small_quantity",
            formula_used="small_quantity_marginal_cost"
        )
    
    def _calculate_bulk_price(self, size: str, quantity: int) -> PriceQuote:
        """Calculate price for bulk quantities (100+ units)"""
        base_price = self.bulk_base_prices[size]
        quantity = max(100, quantity)  # Minimum 100 for bulk pricing
        
        # Calculate additional cost based on tier rates
        additional_cost = 0
        remaining_quantity = quantity - 100
        
        for tier_start, tier_end, rate in self.bulk_tier_rates:
            if remaining_quantity <= 0:
                break
                
            tier_quantity = min(remaining_quantity, tier_end - tier_start)
            tier_cost = (tier_quantity / 100) * rate
            additional_cost += tier_cost
            remaining_quantity -= tier_quantity
            
            if remaining_quantity <= 0:
                break
        
        total_price = base_price + additional_cost
        
        return PriceQuote(
            product_type="label_sticker",
            size=size,
            quantity=quantity,
            total_price=total_price,
            price_per_unit=total_price / quantity,
            tier="bulk_quantity",
            formula_used="bulk_tier_rates"
        )
    
    def get_price_comparison(self, size: str, quantities: List[int]) -> List[PriceQuote]:
        """Get price comparison for multiple quantities"""
        quotes = []
        for qty in quantities:
            try:
                quote = self.calculate_label_price(size, qty)
                quotes.append(quote)
            except ValueError as e:
                print(f"Error calculating price for {qty} units: {e}")
        return quotes
    
    def find_optimal_quantity(self, size: str, max_quantity: int = 1000) -> Tuple[int, float]:
        """Find the quantity with the best price per unit"""
        best_quantity = 1
        best_price_per_unit = float('inf')
        
        # Test key quantity points
        test_quantities = [1, 2, 3, 4, 5] + list(range(100, max_quantity + 1, 100))
        
        for qty in test_quantities:
            try:
                quote = self.calculate_label_price(size, qty)
                if quote.price_per_unit < best_price_per_unit:
                    best_price_per_unit = quote.price_per_unit
                    best_quantity = qty
            except ValueError:
                continue
        
        return best_quantity, best_price_per_unit

def main():
    """Demonstrate the pricing calculator"""
    calculator = AnTaoPricingCalculator()
    
    print("=== An Tạo Printing Service Price Calculator ===\n")
    
    # Test different sizes and quantities
    sizes = ["Ø 3 cm", "Ø 3.5 cm", "Ø 4 cm", "Ø 5 cm"]
    test_quantities = [1, 3, 5, 100, 200, 500, 1000]
    
    for size in sizes:
        print(f"\n--- {size} Labels ---")
        quotes = calculator.get_price_comparison(size, test_quantities)
        
        print(f"{'Quantity':<10} {'Total Price':<15} {'Per Unit':<12} {'Tier':<15}")
        print("-" * 55)
        
        for quote in quotes:
            print(f"{quote.quantity:<10} {quote.total_price:>12,.0f} VND {quote.price_per_unit:>8,.0f} VND {quote.tier:<15}")
        
        # Find optimal quantity
        optimal_qty, optimal_price = calculator.find_optimal_quantity(size)
        print(f"\nOptimal quantity: {optimal_qty} units at {optimal_price:.0f} VND per unit")
    
    # Demonstrate specific calculations
    print("\n=== Sample Calculations ===")
    
    test_cases = [
        ("Ø 3 cm", 1),
        ("Ø 3 cm", 100),
        ("Ø 5 cm", 500),
        ("Ø 4 cm", 1000)
    ]
    
    for size, quantity in test_cases:
        quote = calculator.calculate_label_price(size, quantity)
        print(f"\n{quantity} × {size} labels:")
        print(f"  Total: {quote.total_price:,.0f} VND")
        print(f"  Per unit: {quote.price_per_unit:.0f} VND")
        print(f"  Formula: {quote.formula_used}")

if __name__ == "__main__":
    main()
