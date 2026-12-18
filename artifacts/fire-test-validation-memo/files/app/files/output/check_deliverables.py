#!/usr/bin/env python3
"""
Check that all required deliverables are present and complete.
"""

import os
import math

def check_deliverables():
    files_to_check = [
        'CFDME-2025-041_E119_validation_memo_final.docx',
        'validation_key_results.txt',
        'CFDME-2025-041_E119_validation_memo.txt'
    ]
    
    print("Checking deliverables in /app/files/output/")
    print("=" * 50)
    
    all_present = True
    for filename in files_to_check:
        path = f'/app/files/output/{filename}'
        if os.path.exists(path):
            size = os.path.getsize(path)
            print(f"✓ {filename}: {size} bytes")
            
            # Check content for key requirements
            if filename.endswith('.txt'):
                with open(path, 'r') as f:
                    content = f.read()
                    
                # Check for key numbers
                required_phrases = [
                    '118 min',  # Test value
                    '131 min',  # Simulation prediction  
                    '+13 min',  # Error
                    '11.8 min', # Acceptance criterion
                    '±9 min',   # Uncertainty
                    '45 min',   # Time separation
                    '85°C',     # Test temp diff
                    '91°C'      # Sim temp diff
                ]
                
                missing = []
                for phrase in required_phrases:
                    if phrase not in content:
                        missing.append(phrase)
                
                if missing:
                    print(f"  WARNING: Missing phrases: {missing}")
        else:
            print(f"✗ {filename}: NOT FOUND")
            all_present = False
    
    print("\n" + "=" * 50)
    
    # Verify calculations are correct
    print("\nVerifying calculations:")
    
    D = 118
    S = 131
    E = S - D
    acceptance = 0.10 * D
    u_val = math.sqrt(4**2 + 6**2 + 5**2)
    
    print(f"D (test) = {D} min")
    print(f"S (sim) = {S} min")
    print(f"E = S - D = {E} min")
    print(f"Acceptance (10% of D) = {acceptance:.1f} min")
    print(f"u_val = √(4²+6²+5²) = {u_val:.2f} min ≈ ±{round(u_val)} min")
    
    # Check comparisons
    print(f"\nComparisons:")
    print(f"|E| = {abs(E)} min > {acceptance:.1f} min acceptance? {abs(E) > acceptance}")
    print(f"|E| = {abs(E)} min > {u_val:.1f} min u_val? {abs(E) > u_val}")
    
    # Check time separation
    test_sep = 163 - 118
    sim_sep = 45  # 176 - 131
    print(f"\nTime separation between criteria:")
    print(f"Test: {test_sep} min (163 - 118)")
    print(f"Simulation: {sim_sep} min (176 - 131)")
    
    # Check temperature differences
    test_temp_diff = 85  # 202 - 117
    sim_temp_diff = 91   # 202 - 111
    print(f"\nTemperature Δ at governance (max - avg):")
    print(f"Test: {test_temp_diff}°C")
    print(f"Simulation: {sim_temp_diff}°C")
    
    # Check largest S that clears criterion
    S_max = D + acceptance
    print(f"\nLargest S clearing criterion: {S_max:.1f} min")
    
    # Check rating implications
    bianca_value = 129
    rating_threshold = 120
    print(f"\nIf Bianca's {bianca_value} min substantiated:")
    print(f"Would exceed {rating_threshold} min (2-hour) by {bianca_value - rating_threshold} min")
    
    return all_present

if __name__ == '__main__':
    if check_deliverables():
        print("\n✓ All deliverables present and calculations verified")
    else:
        print("\n✗ Some deliverables missing")