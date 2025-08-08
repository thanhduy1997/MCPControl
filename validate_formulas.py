#!/usr/bin/env python3
"""
Formula Validation Script
Compares calculated prices from our derived formulas against the original extracted data
"""

import json
import pandas as pd
from pricing_calculator import AnTaoPricingCalculator

def load_original_data():
    """Load the original extracted pricing data"""
    # Load the most recent pricing data file
    try:
        with open('pricing_data_20250808_061612.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data
    except FileNotFoundError:
        print("Original pricing data file not found. Please run extract_pricing_data.py first.")
        return None

def validate_formulas():
    """Validate our pricing formulas against original data"""
    original_data = load_original_data()
    if not original_data:
        return
    
    calculator = AnTaoPricingCalculator()
    
    print("=== Formula Validation Report ===\n")
    
    validation_results = []
    total_comparisons = 0
    accurate_predictions = 0
    
    # Group original data by size for easier comparison
    df = pd.DataFrame(original_data)
    
    for size in df['size'].unique():
        print(f"\n--- Validating {size} ---")
        size_data = df[df['size'] == size].sort_values('quantity')
        
        print(f"{'Quantity':<10} {'Original':<12} {'Calculated':<12} {'Difference':<12} {'Accuracy':<10}")
        print("-" * 65)
        
        for _, row in size_data.iterrows():
            quantity = row['quantity']
            original_price = row['price_vnd']
            
            try:
                # Calculate price using our formula
                quote = calculator.calculate_label_price(size, quantity)
                calculated_price = quote.total_price
                
                # Calculate difference and accuracy
                difference = abs(calculated_price - original_price)
                accuracy_percent = (1 - difference / original_price) * 100
                
                # Store results
                validation_results.append({
                    'size': size,
                    'quantity': quantity,
                    'original_price': original_price,
                    'calculated_price': calculated_price,
                    'difference': difference,
                    'accuracy_percent': accuracy_percent
                })
                
                total_comparisons += 1
                if accuracy_percent >= 95:  # Consider 95%+ as accurate
                    accurate_predictions += 1
                
                # Format output
                accuracy_str = f"{accuracy_percent:.1f}%"
                if accuracy_percent >= 99:
                    accuracy_str += " ✓"
                elif accuracy_percent >= 95:
                    accuracy_str += " ~"
                else:
                    accuracy_str += " ✗"
                
                print(f"{quantity:<10} {original_price:>10,.0f} {calculated_price:>10,.0f} {difference:>10,.0f} {accuracy_str:<10}")
                
            except Exception as e:
                print(f"{quantity:<10} {original_price:>10,.0f} {'ERROR':<12} {'N/A':<12} {'FAIL':<10}")
                print(f"Error: {e}")
    
    # Summary statistics
    print(f"\n=== Validation Summary ===")
    print(f"Total comparisons: {total_comparisons}")
    print(f"Accurate predictions (≥95%): {accurate_predictions}")
    print(f"Overall accuracy rate: {(accurate_predictions/total_comparisons)*100:.1f}%")
    
    # Detailed statistics
    if validation_results:
        df_results = pd.DataFrame(validation_results)
        
        print(f"\n=== Statistical Analysis ===")
        print(f"Mean accuracy: {df_results['accuracy_percent'].mean():.2f}%")
        print(f"Median accuracy: {df_results['accuracy_percent'].median():.2f}%")
        print(f"Min accuracy: {df_results['accuracy_percent'].min():.2f}%")
        print(f"Max accuracy: {df_results['accuracy_percent'].max():.2f}%")
        print(f"Standard deviation: {df_results['accuracy_percent'].std():.2f}%")
        
        # Identify problematic cases
        low_accuracy = df_results[df_results['accuracy_percent'] < 95]
        if not low_accuracy.empty:
            print(f"\n=== Cases with <95% Accuracy ===")
            for _, row in low_accuracy.iterrows():
                print(f"{row['size']} - {row['quantity']} units: {row['accuracy_percent']:.1f}% accuracy")
                print(f"  Original: {row['original_price']:,.0f} VND")
                print(f"  Calculated: {row['calculated_price']:,.0f} VND")
                print(f"  Difference: {row['difference']:,.0f} VND")
        
        # Save validation results
        timestamp = "20250808_validation"
        df_results.to_csv(f'formula_validation_{timestamp}.csv', index=False)
        print(f"\nValidation results saved to formula_validation_{timestamp}.csv")

def test_edge_cases():
    """Test edge cases and boundary conditions"""
    calculator = AnTaoPricingCalculator()
    
    print(f"\n=== Edge Case Testing ===")
    
    edge_cases = [
        ("Ø 3 cm", 1),      # Minimum quantity
        ("Ø 5 cm", 5),      # Maximum small quantity
        ("Ø 3 cm", 100),    # Minimum bulk quantity
        ("Ø 5 cm", 1000),   # Large bulk quantity
        ("Ø 4 cm", 50),     # Gap between small and bulk
    ]
    
    print(f"{'Size':<10} {'Quantity':<10} {'Price':<15} {'Per Unit':<12} {'Tier':<15}")
    print("-" * 70)
    
    for size, quantity in edge_cases:
        try:
            quote = calculator.calculate_label_price(size, quantity)
            print(f"{size:<10} {quantity:<10} {quote.total_price:>12,.0f} VND {quote.price_per_unit:>8,.0f} VND {quote.tier:<15}")
        except Exception as e:
            print(f"{size:<10} {quantity:<10} {'ERROR':<15} {'N/A':<12} {str(e):<15}")

def main():
    """Run complete validation suite"""
    print("Vietnamese Printing Service Formula Validation")
    print("=" * 50)
    
    # Validate against original data
    validate_formulas()
    
    # Test edge cases
    test_edge_cases()
    
    print(f"\n=== Validation Complete ===")
    print("Review the results above to assess formula accuracy.")
    print("Consider refining formulas for any cases with <95% accuracy.")

if __name__ == "__main__":
    main()
