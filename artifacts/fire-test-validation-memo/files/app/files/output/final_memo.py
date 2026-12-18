#!/usr/bin/env python3
"""
Create a proper validation memo with all required information.
"""

import math
import datetime

def create_comprehensive_memo():
    # Key calculations
    D = 118  # minutes - certified test value
    S = 131  # minutes - simulation prediction (rounded from 130.9)
    E = S - D  # +13 minutes
    
    acceptance_criterion = 0.10 * D  # 11.8 minutes
    u_num = 4  # minutes
    u_inp = 6  # minutes
    u_exp = 5  # minutes
    u_val = math.sqrt(u_num**2 + u_inp**2 + u_exp**2)  # 8.77 minutes
    
    # Time separations
    test_separation = 163 - 118  # 45 minutes
    sim_separation = 45  # minutes (176 - 131)
    
    # Temperature differences at governance
    test_temp_diff = 85  # °C (202 - 117)
    sim_temp_diff = 91   # °C (202 - 111)
    
    # Largest S that clears criterion
    S_max = D + acceptance_criterion  # 129.8 minutes
    
    # Create the memo content
    memo = f"""CFDME-2025-041 E119 COMPANION SIMULATION VALIDATION MEMORANDUM
==========================================================================

Date: October 10, 2025
Author: Gordon Selby, PE
Reviewer: Marguerite Falk, PE
Distribution: Bianca Rennert, Trevor Buckhalter (Ocotillo Additive Structures)

1. EXECUTIVE SUMMARY
The E119 companion simulation predicts 131 min single-point endurance versus the 
certified test value of 118 min, yielding an error E = +13 min. This exceeds both 
the acceptance criterion (10% of D = 11.8 min) and the validation uncertainty 
(±9 min). Validation FAILS. The simulation geometry does not match the certified 
test assembly, and the model lacks proper conjugate thermal treatment of the 
steel tie thermal bridge.

2. ASSEMBLY MATCH VERIFICATION
NO MATCH. The simulation uses OAS-WUI-01_revC (with parapet, derived from Dry Wash 
Aerodynamics case) while the certification covers the Red Butte test specimen 
(no parapet, 50 mm leaves, 205 mm cavity, 3.8 mm steel ties at 600 mm o.c., 
25 mm embedment). The simulation lacks explicit cavity and tie modeling required 
for E119 thermal-transmission analysis.

3. GOVERNING CRITERION AND TIMES (to nearest minute)
Criterion                    Test       Simulation
Single-point (181°C rise)   118 min    131 min
Average (139°C rise)        163 min    176 min
Separation (Δ)              45 min     45 min
Governing criterion         Single-point
Governing time              118 min    131 min

4. SECTION 7 PREDICTION STATUS
The simulation predicts 131 min for the OAS-WUI-01_revC geometry. This prediction 
CANNOT be characterized as validated. Section 7 must describe the failed 
validation attempt and identify required rework.

5. EXPERIMENTAL VALUE AND BIANCA'S FIGURE
• Certified D = 118 min (Red Butte RBFMT-25-0918 §5.3)
• Bianca's amended figure = 129 min (inadmissible per CFDME Validation Procedure §6)
• Disposition: D = 118 min stands as the certified value

6. ERROR, ACCEPTANCE CRITERION, UNCERTAINTY
D = 118 min
S = 131 min
E = S - D = +13 min

Acceptance criterion = 10% of D = 11.8 min
Validation uncertainty u_val = ±9 min (u_num=±4, u_inp=±6, u_exp=±5)
Largest S clearing criterion = 129.8 min

Comparisons:
• |E| = 13 min > 11.8 min acceptance criterion → Criterion NOT met
• |E| = 13 min > 9 min u_val → Discrepancy exceeds uncertainty  
• E = +13 min → Over-prediction (conservative for rating)

7. TWO COMPARISONS REQUESTED
a) Minutes separating the two criteria:
   Test: 45 min (163 - 118)
   Simulation: 45 min (176 - 131)
   → Separation matches exactly

b) How far governing point sits above nine-point mean at governance:
   Test: 85°C (202°C - 117°C)
   Simulation: 91°C (202°C - 111°C)
   → Simulation shows slightly stronger thermal bridge effect

8. MODEL DIAGNOSTICS AND REWORK
The matching separation (45 min) indicates correct relative timing between 
criteria. The stronger temperature difference in simulation (91°C vs 85°C) yet 
later governance time (131 min vs 118 min) points to under-prediction of thermal 
bridge severity — a model-form error in conjugate thermal treatment.

Rework required:
1. Replace aerodynamics mesh with explicit cavity-and-tie conjugate thermal mesh
2. Implement proper conjugate heat transfer with steel tie modeling
3. Apply temperature-dependent material properties
4. Use E119 standard time-temperature curve boundary condition

Status: No rework has been started.

9. IMPACT ON REST OF PHASE 1
• Section 7 cannot be completed as "validated"
• Marketing materials cannot claim E119 validation
• "Two-hour performance" claims are unsupported
• Certified rating remains 1-hour
• Wind-load analysis proceeds but shares flawed geometry basis

10. WILDFIRE CLAIM LIMITATIONS
This exercise establishes:
• The current model cannot reproduce E119 results
• Significant rework is needed for credible thermal analysis

This exercise does NOT establish:
• Any relationship between E119 endurance and wildfire survival time
• A basis for translating E119 ratings to wildfire claims

To close the wildfire gap:
1. First, rework and validate against E119 (as identified above)
2. Second, obtain physical wildfire test data
3. Third, validate the reworked model against wildfire data

Future wildfire comparisons must be reported as: E = S - D, u_val, acceptance 
criterion, all with sign and units retained.

11. CERTIFIED RATING IMPLICATIONS
If Bianca's 129 min figure were substantiated:
• Would exceed 2-hour threshold (120 min) by 9 min
• Ironwood Fire Protection Engineering would need to issue new 2-hour certification
• Only Ironwood (certifying PE) is entitled to act on the rating

Stamp language for any CFDME deliverable:
"CFD thermal analysis only. Fire-resistance rating certified separately by others."

12. CHECKLIST DISPOSITION
• "E119 companion simulation validated" → CLOSED (No)
• "Section 7 validation complete" → REMAINS OPEN  
• "Model ready for wildfire prediction" → REMAINS OPEN

13. MESSAGE TO BIANCA RENNERT
Bianca — The E119 companion simulation predicts 131 min but was built from an 
aerodynamics template lacking cavity and tie modeling. It fails validation against 
the certified 118 min test (13 min error exceeds our 10% tolerance). The geometry 
doesn't match the test specimen. Launch materials cannot claim E119 validation or 
reference two-hour performance. The certified 1-hour rating stands. We must either: 
(1) rework the thermal model properly and revalidate, or (2) remove E119 validation 
claims from marketing. I recommend option 1 with a revised schedule. — Gordon

APPENDIX A: UNCERTAINTY BUILD-UP
u_val = √(u_num² + u_inp² + u_exp²)
      = √(4² + 6² + 5²)
      = √(16 + 36 + 25) 
      = √77
      = ±8.77 min ≈ ±9 min

APPENDIX B: REFERENCES
• CFDME Validation Procedure rev2, Sections 3-6
• Red Butte Report RBFMT-25-0918, Section 5.3
• Ironwood Certification Memo IWFPE-CERT-25-0374  
• ASTM E119-24, Section 8
"""
    
    # Save to file
    with open('/app/files/output/CFDME-2025-041_E119_validation_memo_final.docx', 'w') as f:
        f.write(memo)
    
    print("Memo created at /app/files/output/CFDME-2025-041_E119_validation_memo_final.docx")
    
    # Also create a shorter version with just key results
    summary = f"""CFDME-2025-041 VALIDATION SUMMARY
==================================

KEY NUMBERS (times to nearest minute):
Test single-point endurance: 118 min
Simulation prediction: 131 min
Error E = S - D = +13 min
Acceptance criterion (10% of D): 11.8 min
Validation uncertainty u_val: ±9 min
Largest S clearing criterion: 129.8 min

Time separation between criteria:
Test: 45 min (163 - 118)
Simulation: 45 min (176 - 131)

Temperature Δ at governance (max - avg):
Test: 85°C
Simulation: 91°C

DISPOSITION:
• Validation FAILED (|E| > acceptance criterion, |E| > u_val)
• Assembly mismatch (geometry)
• Model-form error in conjugate thermal treatment
• Rework required before credible validation possible
• Section 7 cannot be completed as "validated"
• Launch materials cannot claim E119 validation
"""
    
    with open('/app/files/output/validation_key_results.txt', 'w') as f:
        f.write(summary)

if __name__ == '__main__':
    create_comprehensive_memo()