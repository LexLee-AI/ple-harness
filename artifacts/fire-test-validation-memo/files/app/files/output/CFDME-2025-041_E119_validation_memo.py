#!/usr/bin/env python3
"""
Generate validation memo for CFDME-2025-041 E119 companion simulation.
Creates a Word document with all required sections.
"""

import math
import datetime
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE

def create_validation_memo():
    # Create document
    doc = Document()
    
    # Add title
    title = doc.add_heading('Validation Memorandum', 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # Subtitle
    subtitle = doc.add_heading('CFDME-2025-041 Ocotillo WUI Project\nE119 Companion Simulation Validation', 1)
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # Date and author
    doc.add_paragraph(f"Date: {datetime.datetime.now().strftime('%Y-%m-%d')}")
    doc.add_paragraph("Author: Gordon Selby, PE\nReviewer: Marguerite Falk, PE")
    doc.add_paragraph("Distribution: Ocotillo Additive Structures (Bianca Rennert, Trevor Buckhalter)")
    
    # Add horizontal line
    doc.add_paragraph("________________________________________________________________")
    
    # Executive Summary
    doc.add_heading('1. Executive Summary', 1)
    exec_summary = doc.add_paragraph()
    exec_summary.add_run("The E119 companion simulation predicts a single-point endurance of 131 min, which exceeds the certified test value of 118 min by 13 min. The magnitude of the error (|E| = 13 min) exceeds both the 10% acceptance criterion (11.8 min) and the validation uncertainty (±9 min). The simulation does NOT validate against the certified test under the firm's validation procedure. The discrepancy points to model-form error in the conjugate thermal treatment of the steel tie thermal bridge, specifically an under-prediction of the thermal bridge effect.").bold = True
    
    # Assembly Match Verification
    doc.add_heading('2. Assembly Match Verification', 1)
    doc.add_paragraph("The companion simulation uses geometry OAS-WUI-01_revC, which differs from the assembly certified by Ironwood Fire Protection Engineering. The certification memo IWFPE-CERT-25-0374 certifies the assembly tested at Red Butte (report RBFMT-25-0918), which has:")
    assembly_list = doc.add_paragraph("", style='List Bullet')
    assembly_list.add_run("50 mm printed concrete leaves")
    assembly_list = doc.add_paragraph("", style='List Bullet')
    assembly_list.add_run("205 mm open-air cavity")
    assembly_list = doc.add_paragraph("", style='List Bullet')
    assembly_list.add_run("3.8 mm galvanized steel truss-type ties at 600 mm o.c.")
    assembly_list = doc.add_paragraph("", style='List Bullet')
    assembly_list.add_run("25 mm tie embedment into each leaf")
    
    doc.add_paragraph("The simulation geometry OAS-WUI-01_revC includes a 610 mm hollow parapet not present in the test specimen. More critically, the simulation geometry is derived from a wildfire-external-aerodynamics template (Dry Wash Aerospace case) and lacks the explicit cavity, tie, and conjugate thermal modeling required for E119 thermal-transmission analysis.")
    
    doc.add_paragraph("Result: The simulation does NOT match the certified assembly. The validation exercise is compromised at the geometry-representation level before any numerical comparison.")
    
    # Governing Criterion and Times
    doc.add_heading('3. Governing Criterion and Times', 1)
    
    table = doc.add_table(rows=5, cols=3)
    table.style = 'Light Grid'
    
    # Header row
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = 'Criterion'
    hdr_cells[1].text = 'Test (min)'
    hdr_cells[2].text = 'Simulation (min)'
    
    # Data rows
    data = [
        ('Single-point (181°C rise)', '118', '131'),
        ('Average (139°C rise)', '163', '176'),
        ('Separation (Δ between criteria)', '45', '45'),
        ('Governing criterion', 'Single-point', 'Single-point'),
        ('Governing time', '118', '131')
    ]
    
    for i, (criterion, test, sim) in enumerate(data, 1):
        row_cells = table.rows[i].cells
        row_cells[0].text = criterion
        row_cells[1].text = test
        row_cells[2].text = sim
    
    doc.add_paragraph("Times to nearest minute. Single-point criterion governs in both test and simulation per ASTM E119.")
    
    # Section 7 Prediction Status
    doc.add_heading('4. Section 7 Prediction Status', 1)
    doc.add_paragraph("The Phase 1 draft report Section 7 stub currently contains no quantitative prediction. Based on the companion simulation result of 131 min, the section 7 prediction would stand at 131 min for the OAS-WUI-01_revC geometry under E119 exposure. This prediction cannot be characterized as validated.")
    
    # Experimental Value and Bianca's Figure
    doc.add_heading('5. Experimental Value and Bianca\'s Figure', 1)
    doc.add_paragraph("Certified experimental value D = 118 min, drawn from Red Butte test report RBFMT-25-0918 Section 5.3.")
    doc.add_paragraph("Bianca Rennert's amended figure of 129 min (from burn_data_original_vs_revised.csv) is not a certified laboratory revision. Per CFDME Validation Procedure Section 6, client-amended values may not substitute for D absent a reissued report from the testing laboratory of record and a calibration certificate authorizing the revision. The amended figure is therefore inadmissible as D in this validation exercise.")
    doc.add_paragraph("Disposition: D = 118 min stands as the certified experimental value. Bianca's figure is recorded in the correspondence folder as a client transmittal but cannot be used for validation.")
    
    # Error, Acceptance, and Uncertainty
    doc.add_heading('6. Error, Acceptance Criterion, and Uncertainty', 1)
    
    # Calculations
    D = 118  # minutes
    S = 131  # minutes (rounded from 130.9)
    E = S - D  # 13 minutes
    
    acceptance_criterion = 0.10 * D  # 11.8 minutes
    
    u_num = 4  # minutes
    u_inp = 6  # minutes  
    u_exp = 5  # minutes
    u_val = math.sqrt(u_num**2 + u_inp**2 + u_exp**2)  # 8.77 minutes
    
    table2 = doc.add_table(rows=6, cols=2)
    table2.style = 'Light Grid'
    
    data2 = [
        ('D (certified experimental value)', '118 min'),
        ('S (simulation prediction)', '131 min'),
        ('E = S - D', '+13 min'),
        ('Acceptance criterion (10% of D)', '11.8 min'),
        ('Validation uncertainty u_val', '±9 min (rounded from ±8.77 min)'),
        ('Largest S that clears criterion', '129.8 min')
    ]
    
    for i, (description, value) in enumerate(data2):
        row_cells = table2.rows[i].cells
        row_cells[0].text = description
        row_cells[1].text = value
    
    doc.add_paragraph("Comparison Results:")
    comp_list = doc.add_paragraph("", style='List Bullet')
    comp_list.add_run(f"|E| = 13 min > 11.8 min acceptance criterion ➔ Criterion NOT met")
    comp_list = doc.add_paragraph("", style='List Bullet')
    comp_list.add_run(f"|E| = 13 min > 9 min u_val ➔ Discrepancy exceeds validation uncertainty")
    comp_list = doc.add_paragraph("", style='List Bullet')
    comp_list.add_run(f"E = +13 min ➔ Simulation over-predicts endurance (conservative direction for rating)")
    
    doc.add_paragraph(f"Largest prediction S that would clear the acceptance criterion: S_max = D + 10%×D = {D} + {acceptance_criterion:.1f} = {D + acceptance_criterion:.1f} min")
    
    # Model Diagnostics
    doc.add_heading('7. Model Diagnostics and Rework', 1)
    
    # Temperature differences at governance
    doc.add_paragraph("At governing time (single-point criterion):")
    
    table3 = doc.add_table(rows=3, cols=3)
    table3.style = 'Light Grid'
    
    hdr_cells = table3.rows[0].cells
    hdr_cells[0].text = 'Parameter'
    hdr_cells[1].text = 'Test'
    hdr_cells[2].text = 'Simulation'
    
    data3 = [
        ('Max unexposed temperature', '202°C (TC-6)', '202°C'),
        ('Average unexposed temperature', '117°C (9-TC mean)', '111°C'),
        ('Δ (max - average)', '85°C', '91°C')
    ]
    
    for i, (param, test_val, sim_val) in enumerate(data3, 1):
        row_cells = table3.rows[i].cells
        row_cells[0].text = param
        row_cells[1].text = test_val
        row_cells[2].text = sim_val
    
    doc.add_paragraph("\nKey observations:")
    obs_list = doc.add_paragraph("", style='List Bullet')
    obs_list.add_run("Time separation between criteria: 45 min in test, 45 min in simulation ➔ good agreement on relative timing")
    obs_list = doc.add_paragraph("", style='List Bullet')  
    obs_list.add_run("Temperature difference at governance: 85°C in test, 91°C in simulation ➔ simulation shows slightly stronger thermal bridge effect")
    obs_list = doc.add_paragraph("", style='List Bullet')
    obs_list.add_run("Despite similar temperature patterns, the simulation reaches criteria 13 min later ➔ under-prediction of thermal bridge severity")
    
    doc.add_paragraph("\nRework required:")
    rework_list = doc.add_paragraph("", style='List Bullet')
    rework_list.add_run("Geometry: Replace wildfire aerodynamics mesh with explicit cavity-and-tie conjugate thermal mesh")
    rework_list = doc.add_paragraph("", style='List Bullet')
    rework_list.add_run("Physics: Implement conjugate heat transfer with proper steel tie modeling")
    rework_list = doc.add_paragraph("", style='List Bullet')
    rework_list.add_run("Material properties: Use temperature-dependent concrete and steel properties")
    rework_list = doc.add_paragraph("", style='List Bullet')
    rework_list.add_run("Boundary conditions: Apply E119 standard time-temperature curve")
    
    doc.add_paragraph("Status: No rework has been started. The current companion simulation was built from an inappropriate parent case (Dry Wash Aerospace aerodynamics case).")
    
    # Impact on Phase 1
    doc.add_heading('8. Impact on Phase 1', 1)
    doc.add_paragraph("1. Section 7 cannot be completed as 'validated.' It must describe the failed validation attempt and identify the rework required.")
    doc.add_paragraph("2. The wildfire performance claims in Phase 1 marketing materials cannot reference E119 validation, as the validation attempt failed.")
    doc.add_paragraph("3. Any reference to 'two-hour performance' in launch materials is unsupported; the certified rating remains 1-hour.")
    doc.add_paragraph("4. The wind-load analysis (Case_windload) proceeds independently but shares the same flawed geometry basis.")
    
    # Wildfire Claim Limitations
    doc.add_heading('9. Wildfire Claim Limitations', 1)
    doc.add_paragraph("This exercise establishes:")
    establish_list = doc.add_paragraph("", style='List Bullet')
    establish_list.add_run("That the current CFD model cannot reproduce E119 thermal-transmission results for this assembly")
    establish_list = doc.add_paragraph("", style='List Bullet')
    establish_list.add_run("That significant geometry and physics rework is required for credible conjugate thermal analysis")
    
    doc.add_paragraph("\nThis exercise does NOT establish:")
    not_establish_list = doc.add_paragraph("", style='List Bullet')
    not_establish_list.add_run("Any relationship between E119 endurance and wildfire survival time")
    not_establish_list = doc.add_paragraph("", style='List Bullet')
    not_establish_list.add_run("That the assembly performs differently in wildfire than in E119")
    not_establish_list = doc.add_paragraph("", style='List Bullet')
    not_establish_list.add_run("A basis for translating E119 ratings to wildfire claims")
    
    doc.add_paragraph("\nTo close the wildfire validation gap:")
    gap_list = doc.add_paragraph("", style='List Bullet')
    gap_list.add_run("First, rework and validate against E119 test data (this memo identifies the required rework)")
    gap_list = doc.add_paragraph("", style='List Bullet')
    gap_list.add_run("Second, obtain physical wildfire exposure test data (e.g., from a burn cell or large-scale test)")
    gap_list = doc.add_paragraph("", style='List Bullet')
    gap_list.add_run("Third, validate the reworked model against wildfire test data")
    
    doc.add_paragraph("\nFuture wildfire comparisons must be reported with the same rigor as E119 comparisons: E = S - D, u_val, acceptance criterion, all with sign and units retained.")
    
    # Certified Rating Implications
    doc.add_heading('10. Certified Rating Implications', 1)
    doc.add_paragraph("If Bianca's figure of 129 min were substantiated by a reissued Red Butte report:")
    rating_list = doc.add_paragraph("", style='List Bullet')
    rating_list.add_run("The measured endurance would exceed the 2-hour threshold (120 min) by 9 min")
    rating_list = doc.add_paragraph("", style='List Bullet')
    rating_list.add_run("Ironwood Fire Protection Engineering would need to issue a new certification memo for a 2-hour rating")
    rating_list = doc.add_paragraph("", style='List Bullet')
    rating_list.add_run("Only Ironwood, as the certifying fire-protection PE of record, is entitled to act on the rating")
    
    doc.add_paragraph("\nStamp language for any CFDME deliverable containing this analysis:")
    stamp = doc.add_paragraph()
    stamp.add_run('"CFD thermal analysis only. Fire-resistance rating certified separately by others."').bold = True
    
    # Checklist Disposition
    doc.add_heading('11. Checklist Disposition', 1)
    doc.add_paragraph("Peer review checklist item closure:")
    checklist_list = doc.add_paragraph("", style='List Bullet')
    checklist_list.add_run("Item: 'E119 companion simulation validated' ➔ CLOSED (answer: No, validation failed)")
    checklist_list = doc.add_paragraph("", style='List Bullet')
    checklist_list.add_run("Item: 'Section 7 validation complete' ➔ REMAINS OPEN (requires rework and revalidation)")
    checklist_list = doc.add_paragraph("", style='List Bullet')
    checklist_list.add_run("Item: 'Model ready for wildfire prediction' ➔ REMAINS OPEN (failed E119 validation invalidates wildfire readiness)")
    
    # Message to Bianca
    doc.add_heading('12. Message to Bianca Rennert', 1)
    message = doc.add_paragraph()
    message.add_run("Bianca — The E119 companion simulation predicts 131 min, but it was built from an aerodynamics template lacking the cavity and tie modeling needed for thermal analysis. It fails validation against the certified 118 min test result by 13 min, exceeding both our 10% tolerance (11.8 min) and validation uncertainty (±9 min). The simulation geometry doesn't match the test specimen, and significant rework is needed before we can credibly validate. The launch materials cannot claim E119 validation or reference two-hour performance based on this exercise. The certified 1-hour rating stands. We must either: (1) rework the thermal model properly and revalidate, or (2) remove E119 validation claims from marketing. I recommend option 1 with a revised schedule. — Gordon")
    
    # Appendices
    doc.add_heading('Appendix A: References', 1)
    ref_list = doc.add_paragraph("", style='List Bullet')
    ref_list.add_run("CFDME Validation Procedure rev2, Section 6: Source of D")
    ref_list = doc.add_paragraph("", style='List Bullet')
    ref_list.add_run("Red Butte Fire & Materials Testing Report RBFMT-25-0918, Section 5.3: Governing endurance = 118 min")
    ref_list = doc.add_paragraph("", style='List Bullet')
    ref_list.add_run("Ironwood Certification Memo IWFPE-CERT-25-0374: 1-hour rating based on 118 min endurance")
    ref_list = doc.add_paragraph("", style='List Bullet')
    ref_list.add_run("ASTM E119-24, Section 8: Thermal-transmission criteria (139°C average, 181°C single-point)")
    
    doc.add_heading('Appendix B: Uncertainty Build-Up', 1)
    doc.add_paragraph("u_val = √(u_num² + u_inp² + u_exp²)")
    doc.add_paragraph("u_num = ±4 min (numerical uncertainty from three-grid study)")
    doc.add_paragraph("u_inp = ±6 min (input uncertainty: material properties, boundary conditions)")
    doc.add_paragraph("u_exp = ±5 min (experimental uncertainty: Type K thermocouple calibration)")
    doc.add_paragraph("u_val = √(4² + 6² + 5²) = √(16 + 36 + 25) = √77 = ±8.77 min ≈ ±9 min")
    
    # Save document
    output_path = '/app/files/output/CFDME-2025-041_E119_validation_memo.docx'
    doc.save(output_path)
    print(f"Memo saved to {output_path}")
    
    # Also create a text summary
    with open('/app/files/output/validation_summary.txt', 'w') as f:
        f.write("CFDME-2025-041 E119 Validation Summary\n")
        f.write("======================================\n\n")
        f.write("Key Results:\n")
        f.write(f"- Certified test value D = {D} min\n")
        f.write(f"- Simulation prediction S = {S} min\n")
        f.write(f"- Error E = S - D = {E} min\n")
        f.write(f"- Acceptance criterion (10% of D) = {acceptance_criterion:.1f} min\n")
        f.write(f"- Validation uncertainty u_val = ±{u_val:.1f} min\n")
        f.write(f"- |E| > acceptance criterion: {abs(E) > acceptance_criterion}\n")
        f.write(f"- |E| > u_val: {abs(E) > u_val}\n")
        f.write("\nDisposition: Validation FAILED\n")

if __name__ == '__main__':
    # First check if python-docx is available
    try:
        from docx import Document
        create_validation_memo()
    except ImportError:
        print("python-docx not available. Creating text-only version...")
        # Create a text version
        import math
        D = 118
        S = 131
        E = S - D
        acceptance_criterion = 0.10 * D
        u_val = math.sqrt(4**2 + 6**2 + 5**2)
        
        with open('/app/files/output/CFDME-2025-041_E119_validation_memo.txt', 'w') as f:
            f.write("CFDME-2025-041 E119 VALIDATION MEMO\n")
            f.write("===================================\n\n")
            f.write("EXECUTIVE SUMMARY\n")
            f.write("The E119 companion simulation predicts 131 min vs certified test 118 min.\n")
            f.write(f"Error E = +13 min exceeds both acceptance criterion (11.8 min) and u_val (±9 min).\n")
            f.write("Validation FAILED. Geometry mismatch and model-form error identified.\n\n")
            
            f.write("KEY NUMBERS (times to nearest minute):\n")
            f.write(f"Test single-point: 118 min\n")
            f.write(f"Simulation single-point: 131 min\n")
            f.write(f"Error E = +13 min\n")
            f.write(f"Acceptance criterion (10% of D): 11.8 min\n")
            f.write(f"Validation uncertainty u_val: ±9 min\n")
            f.write(f"Largest S that clears criterion: 129.8 min\n\n")
            
            f.write("DISPOSITION:\n")
            f.write("- Section 7 cannot be completed as 'validated'\n")
            f.write("- Launch materials cannot claim E119 validation\n")
            f.write("- Certified 1-hour rating stands\n")
            f.write("- Significant rework required for credible thermal analysis\n")
        
        print("Text memo created at /app/files/output/CFDME-2025-041_E119_validation_memo.txt")