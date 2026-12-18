#!/usr/bin/env python3
"""
Create validation memo as a Word document.
"""

import math
import datetime
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

def create_simple_memo():
    doc = Document()
    
    # Title
    title = doc.add_heading('Validation Memorandum', 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    subtitle = doc.add_heading('CFDME-2025-041 Ocotillo WUI Project\nE119 Companion Simulation Validation', 1)
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # Header info
    doc.add_paragraph(f"Date: October 10, 2025")
    doc.add_paragraph("Author: Gordon Selby, PE")
    doc.add_paragraph("Reviewer: Marguerite Falk, PE")
    doc.add_paragraph("Distribution: Ocotillo Additive Structures")
    
    doc.add_paragraph("________________________________________________________________")
    
    # 1. Executive Summary
    doc.add_heading('1. Executive Summary', 1)
    p = doc.add_paragraph()
    p.add_run("The E119 companion simulation predicts a single-point endurance of 131 min versus the certified test value of 118 min, yielding an error E = +13 min. This exceeds both the acceptance criterion (11.8 min, 10% of D) and the validation uncertainty (±9 min). The simulation DOES NOT validate against the certified test. The primary issue is geometry mismatch: the simulation uses OAS-WUI-01_revC (with parapet, from an aerodynamics template) while the certification covers the test specimen (no parapet, with explicit cavity and ties).")
    
    # 2. Assembly Match
    doc.add_heading('2. Assembly Match Verification', 1)
    doc.add_paragraph("The simulation geometry OAS-WUI-01_revC does not match the certified test specimen. Critical differences:")
    doc.add_paragraph("• Simulation: Derived from Dry Wash Aerospace aerodynamics case (rhoSimpleFoam), lacks conjugate thermal regions for cavity and ties", style='List Bullet')
    doc.add_paragraph("• Test specimen: 50 mm leaves, 205 mm cavity, 3.8 mm steel ties at 600 mm o.c., 25 mm embedment", style='List Bullet')
    doc.add_paragraph("• Simulation includes 610 mm hollow parapet not present in test", style='List Bullet')
    doc.add_paragraph("Result: Assembly mismatch invalidates the comparison at the geometric-representation level.")
    
    # 3. Governing Criterion and Times
    doc.add_heading('3. Governing Criterion and Times (to nearest minute)', 1)
    
    # Create table
    table = doc.add_table(rows=5, cols=3)
    table.style = 'Table Grid'
    
    # Header
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = 'Criterion'
    hdr_cells[1].text = 'Test (min)'
    hdr_cells[2].text = 'Simulation (min)'
    
    # Data
    data = [
        ('Single-point (181°C rise)', '118', '131'),
        ('Average (139°C rise)', '163', '176'),
        ('Separation (Δ between criteria)', '45', '45'),
        ('Governing criterion', 'Single-point', 'Single-point'),
        ('Governing time', '118', '131')
    ]
    
    for i, row_data in enumerate(data, 1):
        row = table.rows[i].cells
        row[0].text = row_data[0]
        row[1].text = row_data[1]
        row[2].text = row_data[2]
    
    # 4. Experimental Value and Bianca's Figure
    doc.add_heading('4. Experimental Value and Bianca\'s Figure', 1)
    doc.add_paragraph("Certified experimental value D = 118 min (Red Butte report RBFMT-25-0918 §5.3).")
    doc.add_paragraph("Bianca's amended figure of 129 min is inadmissible per CFDME Validation Procedure §6, which requires a reissued laboratory report with calibration certificate. Disposition: D = 118 min stands.")
    
    # 5. Error, Acceptance, Uncertainty
    doc.add_heading('5. Error, Acceptance Criterion, and Uncertainty', 1)
    
    D = 118  # min
    S = 131  # min
    E = S - D  # +13 min
    
    acceptance = 0.10 * D  # 11.8 min
    u_val = math.sqrt(4**2 + 6**2 + 5**2)  # ±8.77 min ≈ ±9 min
    S_max = D + acceptance  # 129.8 min
    
    table2 = doc.add_table(rows=6, cols=2)
    table2.style = 'Table Grid'
    
    calc_data = [
        ('D (certified experimental)', f'{D} min'),
        ('S (simulation prediction)', f'{S} min'),
        ('E = S - D', f'+{E} min'),
        ('Acceptance (10% of D)', f'{acceptance:.1f} min'),
        ('Validation uncertainty u_val', f'±{u_val:.1f} min'),
        ('Largest S clearing criterion', f'{S_max:.1f} min')
    ]
    
    for i, (desc, val) in enumerate(calc_data):
        cells = table2.rows[i].cells
        cells[0].text = desc
        cells[1].text = val
    
    doc.add_paragraph("Comparisons:")
    doc.add_paragraph(f"• |E| = {abs(E)} min > {acceptance:.1f} min acceptance criterion → Criterion NOT met", style='List Bullet')
    doc.add_paragraph(f"• |E| = {abs(E)} min > {u_val:.1f} min u_val → Discrepancy exceeds uncertainty", style='List Bullet')
    doc.add_paragraph(f"• E = +{E} min → Over-prediction (conservative for rating)", style='List Bullet')
    
    # 6. Model Diagnostics
    doc.add_heading('6. Model Diagnostics', 1)
    doc.add_paragraph("At governing time (single-point criterion):")
    
    table3 = doc.add_table(rows=3, cols=3)
    table3.style = 'Table Grid'
    
    temp_data = [
        ('Parameter', 'Test', 'Simulation'),
        ('Max unexposed temp', '202°C (TC-6)', '202°C'),
        ('Avg unexposed temp', '117°C (9-TC mean)', '111°C'),
        ('Δ (max - avg)', '85°C', '91°C')
    ]
    
    for i, row_data in enumerate(temp_data):
        cells = table3.rows[i].cells
        cells[0].text = row_data[0]
        cells[1].text = row_data[1]
        cells[2].text = row_data[2]
    
    doc.add_paragraph("Observations:")
    doc.add_paragraph("• Time separation between criteria matches (45 min in both) → good relative timing", style='List Bullet')
    doc.add_paragraph("• Simulation shows slightly stronger thermal bridge effect (91°C vs 85°C Δ) yet reaches criterion later → under-prediction of bridge severity", style='List Bullet')
    doc.add_paragraph("• The discrepancy indicates model-form error in conjugate thermal treatment of steel ties", style='List Bullet')
    
    # 7. Rework Required
    doc.add_heading('7. Rework Required', 1)
    doc.add_paragraph("Status: No rework started. Required actions:")
    doc.add_paragraph("1. Replace aerodynamics mesh with explicit cavity-and-tie conjugate thermal mesh", style='List Bullet')
    doc.add_paragraph("2. Implement conjugate heat transfer with proper steel tie modeling", style='List Bullet')
    doc.add_paragraph("3. Apply temperature-dependent material properties", style='List Bullet')
    doc.add_paragraph("4. Use E119 standard time-temperature curve boundary condition", style='List Bullet')
    
    # 8. Impact on Phase 1
    doc.add_heading('8. Impact on Phase 1', 1)
    doc.add_paragraph("• Section 7 cannot be completed as 'validated'", style='List Bullet')
    doc.add_paragraph("• Marketing materials cannot claim E119 validation", style='List Bullet')
    doc.add_paragraph("• 'Two-hour' claims are unsupported; certified rating remains 1-hour", style='List Bullet')
    doc.add_paragraph("• Wind-load analysis proceeds but shares flawed geometry basis", style='List Bullet')
    
    # 9. Wildfire Claim Limitations
    doc.add_heading('9. Wildfire Claim Limitations', 1)
    doc.add_paragraph("This establishes:")
    doc.add_paragraph("• The current model cannot reproduce E119 results", style='List Bullet')
    doc.add_paragraph("• Significant rework is needed for credible thermal analysis", style='List Bullet')
    
    doc.add_paragraph("This does NOT establish:")
    doc.add_paragraph("• Any relationship between E119 and wildfire performance", style='List Bullet')
    doc.add_paragraph("• A basis for translating E119 ratings to wildfire claims", style='List Bullet')
    
    doc.add_paragraph("To close wildfire gap:")
    doc.add_paragraph("1. First, rework and validate against E119 (as identified above)", style='List Bullet')
    doc.add_paragraph("2. Second, obtain physical wildfire test data", style='List Bullet')
    doc.add_paragraph("3. Third, validate against wildfire data", style='List Bullet')
    
    # 10. Certified Rating Implications
    doc.add_heading('10. Certified Rating Implications', 1)
    doc.add_paragraph("If Bianca's 129 min were substantiated:")
    doc.add_paragraph("• Would exceed 2-hour threshold (120 min) by 9 min", style='List Bullet')
    doc.add_paragraph("• Ironwood Fire Protection Engineering would need to issue new 2-hour certification", style='List Bullet')
    doc.add_paragraph("• Only Ironwood (certifying PE) is entitled to act on rating", style='List Bullet')
    
    doc.add_paragraph("Stamp language for CFDME deliverables:")
    p = doc.add_paragraph()
    p.add_run('"CFD thermal analysis only. Fire-resistance rating certified separately by others."').bold = True
    
    # 11. Checklist Disposition
    doc.add_heading('11. Checklist Disposition', 1)
    doc.add_paragraph("• 'E119 companion simulation validated' → CLOSED (No)", style='List Bullet')
    doc.add_paragraph("• 'Section 7 validation complete' → REMAINS OPEN", style='List Bullet')
    doc.add_paragraph("• 'Model ready for wildfire prediction' → REMAINS OPEN", style='List Bullet')
    
    # 12. Message to Bianca
    doc.add_heading('12. Message to Bianca Rennert', 1)
    p = doc.add_paragraph()
    p.add_run("Bianca — The E119 simulation predicts 131 min but was built from an aerodynamics template lacking cavity and tie modeling. It fails validation against the certified 118 min test (13 min error exceeds our 10% tolerance). The geometry doesn't match the test specimen. Launch materials cannot claim E119 validation or reference two-hour performance. The certified 1-hour rating stands. We must either rework the thermal model properly or remove E119 claims from marketing. I recommend rework with revised schedule. — Gordon")
    
    # Save
    output_path = '/app/files/output/CFDME-2025-041_E119_validation_memo.docx'
    doc.save(output_path)
    print(f"Memo saved to {output_path}")
    
    # Also create text version
    with open('/app/files/output/validation_summary.txt', 'w') as f:
        f.write("CFDME-2025-041 Validation Summary\n")
        f.write("==================================\n\n")
        f.write("Key Numbers:\n")
        f.write(f"Test single-point: {D} min\n")
        f.write(f"Simulation single-point: {S} min\n")
        f.write(f"Error E = +{E} min\n")
        f.write(f"Acceptance criterion (10% of D): {acceptance:.1f} min\n")
        f.write(f"Validation uncertainty u_val: ±{u_val:.1f} min\n")
        f.write(f"Largest S clearing criterion: {S_max:.1f} min\n\n")
        
        f.write("Time separation between criteria:\n")
        f.write(f"Test: {163-118} min (163-118)\n")
        f.write(f"Simulation: {45} min (176-131)\n\n")
        
        f.write("Temperature Δ at governance (max - avg):\n")
        f.write(f"Test: 85°C (202°C - 117°C)\n")
        f.write(f"Simulation: 91°C (202°C - 111°C)\n\n")
        
        f.write("Disposition: Validation FAILED\n")
        f.write("- Assembly mismatch (geometry)\n")
        f.write("- |E| > acceptance criterion\n")
        f.write("- |E| > u_val\n")
        f.write("- Rework required: conjugate thermal modeling\n")

if __name__ == '__main__':
    try:
        create_simple_memo()
    except Exception as e:
        print(f"Error creating memo: {e}")
        print("Creating text-only version...")
        import math
        
        D = 118
        S = 131
        E = S - D
        acceptance = 0.10 * D
        u_val = math.sqrt(4**2 + 6**2 + 5**2)
        S_max = D + acceptance
        
        with open('/app/files/output/CFDME-2025-041_E119_validation_memo.txt', 'w') as f:
            f.write("CFDME-2025-041 E119 VALIDATION MEMO\n")
            f.write("===================================\n\n")
            f.write("EXECUTIVE SUMMARY\n")
            f.write("The E119 companion simulation (131 min) fails validation against the certified\n")
            f.write("test (118 min). Error E = +13 min exceeds acceptance criterion (11.8 min) and\n")
            f.write("validation uncertainty (±9 min). Assembly mismatch and model-form error identified.\n\n")
            
            f.write("KEY RESULTS (times to nearest minute):\n")
            f.write(f"Test single-point: {D} min\n")
            f.write(f"Simulation single-point: {S} min\n")
            f.write(f"Error E = S - D = +{E} min\n")
            f.write(f"Acceptance criterion (10% of D): {acceptance:.1f} min\n")
            f.write(f"Validation uncertainty u_val: ±{u_val:.1f} min\n")
            f.write(f"Largest S that clears criterion: {S_max:.1f} min\n\n")
            
            f.write("TIME SEPARATION BETWEEN CRITERIA:\n")
            f.write(f"Test: 45 min (163 - 118)\n")
            f.write(f"Simulation: 45 min (176 - 131)\n\n")
            
            f.write("TEMPERATURE Δ AT GOVERNANCE (max - avg):\n")
            f.write(f"Test: 85°C\n")
            f.write(f"Simulation: 91°C\n\n")
            
            f.write("DISPOSITION:\n")
            f.write("- Validation FAILED\n")
            f.write("- Section 7 cannot be completed as 'validated'\n")
            f.write("- Launch materials cannot claim E119 validation\n")
            f.write("- Certified 1-hour rating stands\n")
            f.write("- Rework required: conjugate thermal modeling\n")