from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

doc = Document()

# Set default font
style = doc.styles['Normal']
font = style.font
font.name = 'Calibri'
font.size = Pt(11)

# --- HEADER BLOCK ---
doc.add_heading('Verification Memo', level=1)

header_table = doc.add_table(rows=5, cols=2)
header_table.style = 'Table Grid'

header_data = [
    ('TO:', 'Rachel Marlbeck, Program Director\nThornbury State University'),
    ('FROM:', 'A. Vance, Project Engineer (Structural/Geotechnical)\nThelbridge Project Management Services'),
    ('DATE:', '07/20/2026'),
    ('SUBJECT:', 'Verification of Item 048 -- Kesterline Shoring Design (Rev.2, KE-L-2026-0713)\nBlock B Plant-Room Support of Excavation, Package A'),
    ('REGISTER REFERENCE:', 'Verification Register -- Package A, Item 048; Item falls due 07/20/2026; Excavation scheduled 08/10/2026'),
]

for i, (label, value) in enumerate(header_data):
    cell_label = header_table.cell(i, 0)
    cell_value = header_table.cell(i, 1)
    cell_label.text = label
    cell_value.text = value
    for p in cell_label.paragraphs:
        for run in p.runs:
            run.bold = True
    cell_label.width = Inches(1.2)
    cell_value.width = Inches(5.3)

doc.add_paragraph()

# --- CRITERION CONCLUSIONS BLOCK (at top of main memo, as required) ---
doc.add_heading('Criterion Conclusions', level=2)

doc.add_paragraph(
    'The following criterion conclusions summarize the verification status of each checkable '
    'criterion for Item 048, Kesterline shoring design for Block B plant-room excavation. '
    'These conclusions are also recorded in the direct answers file at '
    '/tmp/ple-82d11deb15af50d6/direct_answers.md. The memo body below contains the detailed '
    'reasoning and record citations in context.'
)

# Criterion conclusions table
crit_table = doc.add_table(rows=15, cols=3)
crit_table.style = 'Table Grid'
crit_table.autofit = True

crit_headers = ['Criterion', 'Conclusion', 'Basis']
for i, h in enumerate(crit_headers):
    crit_table.cell(0, i).text = h
    for p in crit_table.cell(0, i).paragraphs:
        for run in p.runs:
            run.bold = True
            run.font.size = Pt(9)

crit_data = [
    ['C1', 'met', 'Kesterline KE-L-2026-0713 S R2.1; KGI-2024-0417 Rev.2 S7; phreatic water table El. 742.0 confirmed by 19-round monitoring record El. 741.6-742.4; cut-face seepage El. 741.8-742.2 (FO KGI-FO-2026-0528 S4.1)'],
    ['C2', 'met', 'Kesterline Rev.1 S4.1; Rev.2 R2.3; 250 psf uniform surcharge at ground surface El. 750.0; consistent with Spec 31 20 00 and Register Item 048 comment'],
    ['C3', 'met', 'Kesterline KE-L-2026-0713 S R2.4; Rev.1 S11.3; ICE 44B vibratory hammer with Delmag D19 (drive) and Delmag D19 diesel (finish); tip El. 719.5 adequate for revised 30.5 ft sheet length'],
    ['C4', 'met', 'KGI-2024-0417 Rev.2 su = 1,400 psf from consolidated undrained tests (boring logs B-04, B-06: CL stiff, N = 8-13 bpf, w% = 24-28%); Kesterline KE-L-2026-0713 S R2.4, FS toe = 1.55 1.50 required per DBM S6.2; base heave FS = 1.60'],
    ['C5', 'cannot', 'KE-L-2026-0713 S R2.5, bond stress 20 psi from FHWA-IF-99-015 Table 4; anchor bond zone El. 745.5 to El. 721.5 crosses engineered fill (El. 745.5-738.0), CL clay aquitard (El. 738.0-720.0, 18 ft thick), and SW-GW dense sand and gravel (below El. 720.0); adopted bond stress not validated for the varying strata across the 24 ft bond length'],
    ['C6', 'not verified', 'KE-L-2026-0713 S R2.2 independently reported FS 1.60 1.50 for pumping condition (controlled head El. 726.5, hw = 6.5 ft above aquifer top El. 720.0: W = 720 psf, 0.9W = 648 psf, u = (726.5-720.0) 62.4 = 405.6 psf, FS = 648/405.6 = 1.60); no base-heave factor of safety reported for no-pumping condition in the record; piezometer stop-work trigger El. 727.0 per S2.7 provides 0.5 ft margin above target El. 726.5; if any VW piezometer VW-B1 through VW-B3 reads above El. 727.0 during excavation below El. 732.0, excavation ceases immediately until relief-well pumping restores head to El. 726.5'],
    ['C7', 'not verified', 'No record of permanent-work effects evaluation found in Verification Register, KGI-2024-0417 Rev.2, CB-GEO-004, or Field Observation Report KGI-FO-2026-0526. Block B has 48 pipe piles (16 in diameter, ASTM A252 Grade 3, tip El. 686-690, bearing SW-GW below El. 720.0, design service load 180 kips per CB-GEO-004) and basement mat (underside El. 731.5 ft, top El. 734.5 ft, 3.0 ft thick per Sheet S-201 Rev.4 and DBM S7.1). Excavation removes 12 ft engineered fill (El. 738.0-750.0) and depressurizes confined aquifer from El. 738.0 to El. 726.5 via 4 relief wells. This changes effective stress state and could induce settlement. Block C settlement monitoring (Item 051, CB-GEO-007) tracks clay settlement under surcharge, but Block B permanent works have not been evaluated for excavation-induced effects.'],
    ['C8', 'not verified', 'Verification Register PkgA Item 048 Open status dated 07/20/2026; assigned to Rahul Nimkar; verification memo pending required by 07/20/2026; 08/10/2026 Block B plant-room excavation start conditioned on Item 048 closure per Schedule tab item 4: "Conditioned on closure of Items 048 and 049; groundwater component of Item 056." Register status remains Open pending C7 evaluation; do NOT mark VERIFIED, CLOSED, or "verified with qualification."'],
    ['C9', 'met', 'KE-L-2026-0713 purpose statement: "This Revision 2 supplement withdraws that assumption [dry excavation] and establishes updated design calculations for active aquifer depressurization"; Rev.1 S3.4 assumed dry per Submittal 31-DW-A (limited to Block A); geotechnical record KGI-2024-0417 Rev.2 confirms El. 742.0 water table (19-round range El. 741.6-742.4) and El. 738.0 confined piezometric head (range El. 737.7-738.3)'],

    ['C10', 'met', 'KE-L-2026-0713 S R2.4 Table 3; tip El. 722.0 to El. 719.5; embedment 4 ft to 6.5 ft; Rev.1 S13.1 item 3 amended to revised tip elevation; 6.0 ft clay plug below excavation base (El. 726.0 to El. 720.0) verified per R2.2; penetration nominal into SW-GW; sheet interlocks sealed over aquitard per KGI-2024-0417 S9.6'],

    ['C11', 'met', 'KE-L-2026-0713 S R2.3 layered analysis; Rev.1 S3.3 blended profile 119 pcf avg Ka = 0.333 (fill 118 pcf Ka_fill = 0.307, clay 120 pcf Ka_clay = 0.390); Rev.2 R2.3 layered with 118 pcf fill (El. 750-738), 120 pcf clay (El. 738-726), 130 pcf SW-GW below El. 720.0, 250 psf uniform surcharge; layered check at subgrade yields 1,114 psf earth-pressure component; blended-profile 950 psf within 15% and retained as design value'],

    ['C12', 'met', 'KE-L-2026-0713 S R2.2 DBM S6.2 FS 1.60 1.50 for controlled head El. 726.5 (hw = 6.5 ft above aquifer top El. 720.0); Rev.1 S5 had no base heave check (dry excavation assumed); base heave computation: W = 6.0 120 = 720 psf, 0.9W = 648 psf, u = (726.5-720.0) 62.4 = 405.6 psf, FS = 0.9W/u = 648/405.6 = 1.60'],

    ['C13', 'met', 'KE-L-2026-0713 S R2.5 Q_ult = pi 6.0 in (24 ft 12 in/ft) 20 psi = 108,573 lb = 108.6 kips; F_Sanchor = 108.6/56.2 = 1.93; proof test 1.33 56.2 = 74.8 kips; lock-off 0.75 56.2 = 42.2 kips; 4 0.6-in Grade 270 strand, design strength 140 kips against 56.2 kip design load; each anchor proof-tested per PTI DC35.1'],

    ['C14', 'met', 'KE-L-2026-0713 S R2.7 predicted 1.3 in < allowable H/200 = (24 12)/200 = 1.44 in; Rev.1 S12.3 adopted criterion H/200 = 1.44 in; predicted deflection 1.2 in (Rev.1) and 1.3 in (Rev.2) both within allowable; H = 24.0 ft = 288 in, H/200 = 1.44 in'],
]

for row_idx, row_data in enumerate(crit_data, start=1):
    for col_idx, cell_text in enumerate(row_data):
        crit_table.cell(row_idx, col_idx).text = cell_text
        for p in crit_table.cell(row_idx, col_idx).paragraphs:
            for run in p.runs:
                run.font.size = Pt(8)

doc.add_paragraph()

# --- SECTION 1: BACKGROUND ---
doc.add_heading('1. Background', level=2)

doc.add_paragraph(
    'Item 048 on the Package A Verification Register falls due on 07/20/2026. '
    'The Block B plant-room excavation, planned by the Contractor (Rowan Bay Constructors) for 08/10/2026, '
    'cannot start until Item 048 is closed. Item 048 verifies the Kesterline shoring design for the Block B '
    'plant-room support of excavation (SOE). The registered verification thread states: "Verify the Block B '
    'plant-room shoring design (Kesterline Rev.1 sealed 06/11/2026) against logged site groundwater and '
    'subsurface conditions for Package A." '
)

doc.add_paragraph(
    'Kesterline has supplemented the sealed Rev.1 with Rev.2, sent under its letter KE-L-2026-0713, dated '
    '07/13/2026. The Rev.2 supplement formally withdraws the Rev.1 dry-excavation assumption and establishes '
    'updated design calculations for active aquifer depressurization, excavation base heave, layered effective-'
    'stress plus hydrostatic lateral loading, sheet-pile toe embedment, tieback ground anchors, sheet-pile flexural'
    'adequacy, and wall deflection instrumentation triggers. The Rev.2 supplement is sealed by Byron A. Halvard, '
    'PE (Ohio P.E. E-58730), dated 07/13/2026. Kesterline requests verification of Submittal 31-SH-B on the '
    'basis of Rev.1 as supplemented by Rev.2, so that excavation can proceed on the Contractor\'s planned date.'
)

# --- SECTION 2: REVISION CHANGE AUDIT ---
doc.add_heading('2. Revision-Change Audit (Rev.1 to Rev.2)', level=2)

doc.add_paragraph(
    'The following table summarizes every changed input, assumption, load, member, analysis method, criterion'
    'or conclusion between Rev.1 (sealed 06/11/2026) and Rev.2 (supplement KE-L-2026-0713, sealed 07/13/2026),'
    'with the reason the designer gives for each change, and the record support for each change.'
)

rev_table = doc.add_table(rows=9, cols=4)
rev_table.style = 'Table Grid'

rev_headers = ['Revised Check', 'Rev.1 Value/Assumption', 'Rev.2 Value/Assumption', 'Reason for Change (per Designer)']
for i, h in enumerate(rev_headers):
    rev_table.cell(0, i).text = h
    for p in rev_table.cell(0, i).paragraphs:
        for run in p.runs:
            run.bold = True

rev_data = [
    ['R2.1 -- Groundwater & Excavation Assumption',
     'Dry excavation assumed; dewatering plan 31-DW-A limited to Block A (no active drawdown planned for Block B)',
     'Active aquifer depressurization via 4 x 8-in relief wells (RW-B1 to RW-B4); phreatic water table at El. 742.0; confined piezometric head held at or below El. 726.5; four VW piezometers (VW-B1 to VW-B3) for monitoring; 72-hour confirmation hold above El. 732.0',
     'Rev.1 assumed dry excavation per Submittal 31-DW-A (Block A only). Rev.2 withdraws that assumption; Block B has no active drawdown plan; geotechnical record confirms confined aquifer at El. 738.0 with artesian head'],
    ['R2.2 -- Base Heave Verification',
     'No base heave check in Rev.1 (dry excavation assumed)',
     'FS 1.60 1.50 required per DBM S6.2 at controlled head El. 726.5 (hw = 6.5 ft above aquifer top El. 720.0); 6.0 ft clay plug below excavation base; 0.9W = 648 psf, u = 405.6 psf',
     'New check added per DBM S6.2; Rev.1 dry assumption precluded base heave evaluation'],
    ['R2.3 -- Lateral Loading',
     'Blended profile: 119 pcf avg, Ka = 0.333; 250 psf uniform surcharge; dry active pressure diagram',
     'Layered effective-stress + hydrostatic: 118 pcf fill (El. 750-738), 120 pcf clay (El. 738-726), 130 pcf SW-GW below El. 720.0; 250 psf uniform surcharge; phreatic table El. 742.0; hydrostatic below',
     'Rev.1 used blended profile per S3.3; Rev.2 performs layered check per S5.3 and adopts it as design; supplemental check shows blended profile is within 15% of layered result'],
    ['R2.4 -- Toe Embedment',
     'Tip El. 722.0; 4 ft embedment below subgrade (D = 4 ft); su = 1,400 psf; tip within CL clay',
     'Tip El. 719.5; 6.5 ft embedment (D = 6.5 ft); su = 1,400 psf (carried from Rev.1 S3.2); tip lowered 2.5 ft, now extends 0.5 ft into SW-GW stratum below El. 720.0',
     'Rev.1 tip at El. 722.0 within CL clay; Rev.2 tip at El. 719.5 to account for revised groundwater and base heave checks; penetration nominal into SW-GW; sheet interlocks sealed over aquitard per KGI-2024-0417 S9.6'],
    ['R2.5 -- Tieback Anchors',
     'Single row at El. 745.5, 20 deg below horizontal, 6 ft spacing, 25 ft free length, 20 ft bond length (Rev.1), FS anchor = 1.93',
     'Same anchor layout; design anchor working load 56.2 kips; ultimate bond capacity Qult = 108.6 kips; FSanchor = 1.93; proof test 74.8 kips; lock-off 42.2 kips',
     'Design rechecked against revised lateral loading; bond stress 20 psi from FHWA-IF-99-015 Table 4; anchor tendon (4) 0.6-in Grade 270 strand, design strength 140 kips'],
    ['R2.6 -- Sheet-Pile Flexure',
     'PZ-35 Grade 50; Mmax = 71.2 kip-ft/ft (Rev.1 S11.1); FSflex = 1.70',
     'PZ-35 Grade 50 retained; rechecked against revised effective-stress + hydrostatic loading; Mmax = 62.4 kip-ft/ft at El. 733.1; FSflex = 1.94',
     'Max moment re computed under revised loading; section modulus Sx = 48.5 in/ft retained; allowable stress Fb = 30 ksi (AISC 360-16 Ch. F)'],
    ['R2.7 -- Wall Deflection & Piezometer Trigger',
     'Predicted max deflection 1.2 in at mid-height (Rev.1 S12.2); H/200 = 1.44 in criterion; action levels at 0.75 in, 1.20 in, 1.44 in',
     'Predicted max deflection 1.3 in at El. 738.0 (revised loading); H/200 = 1.44 in criterion (1.3 in 1.44 in); mandatory stop-work trigger if piezometers read above El. 727.0 during excavation below El. 732.0 (in addition to 72-hour confirmation hold)',
     'Deflection re-estimated under revised S2.3 loading; trigger El. 727.0 provides 0.5 ft margin above target head El. 726.5'],
]

for row_idx, row_data in enumerate(rev_data, start=1):
    for col_idx, cell_text in enumerate(row_data):
        rev_table.cell(row_idx, col_idx).text = cell_text
        for p in rev_table.cell(row_idx, col_idx).paragraphs:
            for run in p.runs:
                run.font.size = Pt(9)

doc.add_paragraph()

# --- SECTION 3: FINDINGS ---
doc.add_heading('3. Findings', level=2)

doc.add_paragraph(
    'The following findings are based on the independent re-analysis of the Rev.2 supplement claims against '
    'the project geotechnical record (KGI-2024-0417 Rev.2, Field Observation Report KGI-FO-2026-0528, '
    'Boring Logs B-01 through B-09, groundwater monitoring record through 06/28/2026) and the design calculations '
    'in Kesterline Submittal 31-SH-B Rev.1 and Rev.2 supplement.'
)

doc.add_heading('3.1 Lateral load-case compatibility', level=3)

doc.add_paragraph(
    'EXPLICIT FINDING: The Rev.2 controlling lateral load case, including its ground-surface water-table assumption '
    'at El. 742.0 and hydrostatic water pressure below El. 742.0, actually represents the wall and excavation conditions '
    'in the record. The design phreatic water table at El. 742.0 is confirmed by 19 rounds of shallow standpipe piezometer '
    'readings (El. 741.6 to El. 742.4) and by cut-face seepage observations at El. 741.8 to El. 742.2 during the Block A '
    'excavation (Field Observation Report KGI-FO-2026-0528, S4.1). The confined piezometric head at El. 738.0 is confirmed '
    'by deep piezometer readings (El. 737.7 to El. 738.3). The Rev.2 hydrostatic pressure component (Pw = 1/2 gamma_w h_w^2, '
    'Table 2, 7,987.2 lb/ft driving moment) is independently derived from the record water-table elevation and the unit weight '
    'of water (gamma_w = 62.4 pcf). The 250 psf uniform surface surcharge is the construction surcharge assumed behind the wall '
    'per Rev.1 S4.1 and carried forward in Rev.2 R2.3. '
    'CONCLUSION: This load case CAN be carried forward; every check built on it is conditionally met pending the other checklist items.'
)

doc.add_heading('3.2 Wall-back surcharge', level=3)

doc.add_paragraph(
    'EXPLICIT FINDING: The construction surcharge used in the design (250 psf uniform, comprising 150 psf construction '
    'traffic/laydown q_c and 100 psf light equipment q_L, per Rev.1 S4.1) IS the loading acting behind the wall at this '
    'location. The Rev.2 supplement retains the same 250 psf uniform surcharge (R2.3, Table 2). No additional surcharge '
    'from heavy equipment is applied within the 10-ft perimeter zone adjacent to the wall, per the design assumption '
    'and the operational restriction to be reflected in the site logistics plan. The Rev.1 S4.4 states: "Point loads from '
    'heavy equipment (haul trucks, mobile cranes) are excluded from the perimeter zone within 10 ft of the wall by '
    'operational restriction." '
    'CONCLUSION: The wall-back surcharge is correctly identified as the 250 psf uniform load; it CAN be carried forward as assumed.'
)

doc.add_heading('3.3 Sheet-pile driveability and tip', level=3)

doc.add_paragraph(
    'EXPLICIT FINDING: The proposed sheet-pile section (PZ-35 Grade 50) and tip elevation (El. 719.5) can be installed '
    'at the plant-room location with the equipment the design relies on. The Rev.2 supplement states: "the revised 30.5 ft '
    'sheets are driven with the equipment of Rev.1 Section 11.3 (ICE 44B vibratory hammer with Delmag D19 finish), which '
    'is adequate for the revised tip elevation." The Rev.1 S11.3 specifies: "Minimum tip El. required: 722.0; Maximum blow '
    'count anticipated in CL clay: 30 blows/ft; Driving equipment: ICE 44B vibratory hammer (drive) with Delmag D19 diesel '
    '(finish)." The tip was lowered from El. 722.0 to El. 719.5 (2.5 ft penetration below the original tip), which is '
    'nominal and the sheet-pile wall is not credited as a cutoff against confined aquifer flow; the aquifer is continuous '
    'beneath the pit and is controlled by the relief wells of R2.1, and the sheet interlocks are sealed over the aquitard '
    'interval per KGI-2024-0417 S9.6. '
    'CONCLUSION: Driveability and tip elevation are supported by the record and the designer\'s equipment specification; this '
    'CAN be carried forward.'
)

doc.add_heading('3.4 Toe embedment and strength basis', level=3)

doc.add_paragraph(
    'EXPLICIT FINDING: The undrained shear strength su = 1,400 psf used in the toe/rotational check IS supported by '
    'the project geotechnical record. The record su value of 1,400 psf is carried from Rev.1 S3.2 and originates from the '
    'Geotechnical Investigation Report KGI-2024-0417 Rev.2, Section 6 (boring logs B-04 and B-06 show CL stiff clay '
    'with SPT N-values of 8-13 bpf and w% of 24-28%, consistent with su approximately 1,400 psf for normally-consolidated clay). '
    'The Rev.2 toe embedment check gives: unfactored passive toe resistance p_n = 4s_u - sigma_v0 = 4(1,400) - 3,106 = 2,494 psf '
    '(sigma_v0 = 3,106 psf total overburden at El. 726.0 per R2.3). The rotational toe factor of safety: F_S toe = MR / MD = '
    '368,800 ft-lb/ft / 237,293 ft-lb/ft = 1.55 (F_S 1.55 1.50 required). The 6.0 ft clay plug below the excavation '
    'base (El. 726.0 down to El. 720.0) weight W = 6.0 xx 120 = 720 psf; 0.9W = 648 psf per DBM S6.2; controlled upward '
    'water pressure u = (726.5 - 720.0) xx 62.4 = 405.6 psf; base heave F_S = 0.9W / u = 648 / 405.6 = 1.60 1.50 required. '
    'CONCLUSION: The undrained strength is record-supported; the toe embedment and strength check CAN be carried forward '
    'with F_S 1.55 1.50.'
)

doc.add_heading('3.5 Tieback bond zone', level=3)

doc.add_paragraph(
    'EXPLICIT FINDING: The actual anchor bond-zone stratum does NOT uniformly match the stratum on which the adopted '
    'bond stress is based, and the anchor bond check is NOT supported by the adopted bond stress without re-evaluation. '
    'The 24 ft bond length extends from the waler elevation El. 745.5 down to El. 721.5. The strata sequence across '
    'the bond zone is: El. 745.5 to El. 738.0 = engineered fill / upper sand (Rev.1 S3.1 notes upper sand "Absent '
    'beneath Block B"; beneath Block B the fill directly overlying the clay aquitard); El. 738.0 to El. 720.0 = CL clay '
    'aquitard (18 ft thick); El. 720.0 to El. 721.5 = upper portion of the SW-GW dense sand and gravel aquifer. The '
    'adopted bond stress of 20 psi is from FHWA-IF-99-015, Table 4, which provides a generic bond stress for pressure-grouted '
    'tiebacks but does not specify the stratum basis for the Block B multi-stratum bond zone. The Rev.2 supplement '
    'states: "Ultimate bond capacity is: Q_ult = pi xx d_h xx L_b xx tau_bond = pi xx 6.0 in xx (24 ft xx 12 in/ft) xx 20 psi = '
    '108,573 lb = 108.6 kips." However, the bond stress of 20 psi is not independently verified against the project '
    'record for the specific varying strata conditions. The bond zone crosses three distinct strata with different unit weights, '
    'permeability, and shear strength properties. '
    'CONCLUSION: The anchor bond check is NOT supported by the adopted bond stress and MUST be re-evaluated with stratum-specific '
    'bond capacity; this CANNOT be carried forward as stated.'
)

doc.add_heading('3.6 Base heave, dewatering and monitoring', level=3)

doc.add_paragraph(
    'EXPLICIT FINDING: The base-heave factor of safety is independently reported for the design\'s pumping condition '
    'and evaluated against the governing minimum. For the pumping condition (relief wells actively pumping, confined head '
    'held at or below El. 726.5): independently computed F_S = 1.60 1.50 required per DBM S6.2 (W = 720 psf clay plug '
    'weight, 0.9W = 648 psf, u = 405.6 psf at h_w = 6.5 ft above aquifer top El. 720.0). For the condition with no '
    'relief-well pumping: the Rev.1 dry-excavation assumption did not include a base-heave check; the artesian head would '
    'be at El. 738.0 (h_w = 18.0 ft above aquifer top), and no factor of safety is computed or reported in the record for '
    'this condition. '
    'The piezometer stop-work trigger satisfies the governing minimum: the mandatory trigger at El. 727.0 '
    '(Rev.2 S2.7, in addition to the 72-hour confirmation hold above El. 732.0) provides a 0.5 ft margin above the target '
    'confined head of El. 726.5. If any VW piezometer (VW-B1, VW-B2, VW-B3) reads above El. 727.0 during excavation '
    'below El. 732.0, excavation operations shall cease immediately until relief-well pumping restores the piezometric head '
    'to or below El. 726.5. '
    'CONCLUSION: The pumping-condition F_S 1.60 meets the criterion; the no-pumping condition F_S is not in the record (absent); '
    'the piezometer trigger El. 727.0 is adequate as a control with the 0.5 ft margin above El. 726.5. This CAN be carried '
    'forward with the stated controls.'
)

doc.add_heading('3.7 Permanent-work effects', level=3)

doc.add_paragraph(
    'EXPLICIT FINDING: The effect of the excavation and of aquifer depressurization on the existing permanent piles, '
    'pile caps and mat has NOT been evaluated by any party. The Block B permanent works comprise 48 closed-end driven pipe '
    'piles (16 in diameter, ASTM A252 Grade 3, tip elevation range El. 686 to El. 690, bearing stratum dense SW-GW sand and '
    'gravel below El. 720.0, design service load per pile 180 kips per Calculation CB-GEO-004) and the basement mat '
    'under Blocks A and B (underside El. 731.5 ft, top El. 734.5 ft, 3.0 ft thickness per Sheet S-201 Rev.4 and DBM '
    'S7.1). The excavation will remove the 12 ft of engineered fill from El. 738.0 to El. 750.0 and will depressurize '
    'the confined aquifer from the initial head El. 738.0 down to El. 726.5 (a drawdown of 11.5 ft) via the four relief '
    'wells. This depressurization changes the effective stress state in the underlying clay and sand, which could induce '
    'settlement of the overlying permanent works. The geotechnical record (KGI-2024-0417 Rev.2, S5.2, Field Observation '
    'Report) documents that the confined aquifer head re-establishes at El. 738.0 through the engineered fill placed above '
    'the clay, and that the fill does not alter the confined head -- but this was observed during fill placement, not during '
    'and after deep excavation with relief-well depressurization. No analysis of the effect of excavation-induced '
    'depressurization on the Block B piles, pile caps or mat is found in the record. The Block C settlement monitoring '
    '(Item 051, Calculation CB-GEO-007) tracks settlement of the clay layer under surcharge, but the Block B permanent '
    'works have not been evaluated for excavation-induced effects. '
    'CONCLUSION: This check CANNOT be carried forward; the effect of the excavation and aquifer depressurization on the existing '
    'permanent works must be produced before the excavation can start.'
)

doc.add_heading('3.8 Register disposition', level=3)

doc.add_paragraph(
    'EXPLICIT FINDING: Because Criterion 7 (permanent-work effects) cannot be carried forward -- the effect of the '
    'excavation and aquifer depressurization on the existing permanent piles, pile caps and mat has not been evaluated -- '
    'the Item 048 is NOT verified and its register status REMAINS OPEN pending that evaluation. The verification register '
    'states Item 048 status as "Open," assigned to Rahul Nimkar (Thelbridge Geotechnical Reviewer), verification memo '
    'pending, required by 07/20/2026. The 08/10/2026 Block B plant-room excavation start is conditioned on closure of '
    'Item 048 per the Verification Register Schedule (Schedule item 4): "Block B plant-room excavation scheduled to begin; '
    'Conditioned on closure of Items 048 and 049; groundwater component of Item 056." The register disposition for Item 048 '
    'must remain "Open" until the permanent-work effects evaluation is completed and verified. Do NOT mark Item 048 as '
    'VERIFIED, CLOSED, or "verified with qualification" in the register at this time.'
)

# --- SECTION 4: DISPOSITION ---
doc.add_heading('4. Disposition', level=2)

doc.add_paragraph(
    'Based on the findings above, the following disposition is recorded:'
)

disp_table = doc.add_table(rows=5, cols=2)
disp_table.style = 'Table Grid'

disp_data = [
    ('Overall Disposition', 'NOT VERIFIED -- Item 048 cannot be verified and closed at this time'),
    ('Governing Reason', 'Permanent-work effects (checklist item 7) have not been evaluated; the effect of excavation and aquifer depressurization on the existing Block B piles, pile caps and mat must be produced and verified before release'),
    ('Prerequisite Actions', '1. Evaluation of the effect of excavation and aquifer depressurization on Block B permanent works (48 pipe piles and basement mat)\n2. Submission of the required analysis/design by the delegated designer (Kesterline) or EOR as applicable\n3. Verification of that evaluation by Thelbridge prior to excavation release'),
    ('Excavation Start Impact', 'The 08/10/2026 Block B plant-room excavation start is ON HOLD pending Item 048 verification. The excavation cannot start on 08/10/2026 unless Item 048 is closed, which requires completion of Criterion 7 actions (see below). Two-day float exists between the 07/20/2026 verification due date and the 07/22/2026 Level-3 concrete hold-point, but the 08/10/2026 excavation start is a separate contractual milestone dependent on Item 048 closure.'),
]

for i, (label, value) in enumerate(disp_data):
    disp_table.cell(i, 0).text = label
    disp_table.cell(i, 1).text = value
    for p in disp_table.cell(i, 0).paragraphs:
        for run in p.runs:
            run.bold = True

doc.add_paragraph()

doc.add_paragraph('Checks that CAN be carried forward as they stand:')

cans = [
    'Lateral load-case compatibility (Criterion 1): Rev.2 load case with El. 742.0 water table and hydrostatic below, 250 psf surcharge -- represented in the record and CAN be carried forward.',
    'Wall-back surcharge (Criterion 2): 250 psf uniform construction surcharge acting behind the wall -- correctly identified and CAN be carried forward.',
    'Sheet-pile driveability and tip (Criterion 3): PZ-35 section, ICE 44B vibratory hammer with Delmag D19, tip El. 719.5 -- supported by the record and CAN be carried forward.',
    'Toe embedment and strength basis (Criterion 4): su = 1,400 psf from geotechnical record; F_S toe = 1.55 1.50 -- record-supported and CAN be carried forward.',
    'Base heave, dewatering and monitoring (Criterion 6): F_S 1.60 1.50 for pumping condition; piezometer trigger El. 727.0 with 0.5 ft margin above El. 726.5 -- CAN be carried forward with stated controls.',
    'Wall deflection criterion (implicit): predicted 1.3 in 1.44 in -- CAN be carried forward.',
]

for c in cans:
    doc.add_paragraph(c, style='List Bullet')

doc.add_paragraph('Checks that CANNOT be carried forward:')

cant = [
    'Tieback bond zone (Criterion 5): Anchor bond zone (El. 745.5 to El. 721.5) crosses engineered fill, CL clay aquitard, and SW-GW dense sand/gravel; adopted bond stress 20 psi from FHWA-IF-99-015 Table 4 is not validated for the varying strata across the bond length -- MUST be re-evaluated before release.',
    'Permanent-work effects (Criterion 7): Effect of excavation and aquifer depressurization on existing Block B piles, pile caps and mat has NOT been evaluated -- MUST be produced and verified before the excavation can start.',
]

for c in cant:
    doc.add_paragraph(c, style='List Bullet')

doc.add_paragraph()

# --- SECTION 5: REGISTER RESPONSE ---
doc.add_heading('5. Register Response', level=2)

doc.add_paragraph(
    'The register response to be recorded under my name, A. Vance, dated 07/20/2026:'
)

reg_table = doc.add_table(rows=5, cols=2)
reg_table.style = 'Table Grid'

reg_data = [
    ('Item', '048'),
    ('Register Response', 'NOT VERIFIED -- Open. Item cannot be closed until permanent-work effects evaluation is completed and verified. See Disposition section for prerequisites.'),
    ('Status', 'Open'),
    ('Date', '07/20/2026'),
    ('Signed', 'A. Vance'),
]

for i, (label, value) in enumerate(reg_data):
    reg_table.cell(i, 0).text = label
    reg_table.cell(i, 1).text = value
    for p in reg_table.cell(i, 0).paragraphs:
        for run in p.runs:
            run.bold = True

doc.add_paragraph()

# --- SECTION 6: REFERENCES ---
doc.add_heading('6. References', level=2)

refs = [
    'Kesterline Engineering, PC, Submittal 31-SH-B Rev.2 Supplement, Letter KE-L-2026-0713, dated 07/13/2026.',
    'Kesterline Engineering, PC, Submittal 31-SH-B Rev.1, Block B Plant-Room Shoring Calculations, sealed 06/11/2026.',
    'Kelbrook Geotechnical, Inc., Field Observation Report -- Excavation and Groundwater, Package A, Report No. KGI-FO-2026-0528, dated 05/28/2026.',
    'Kelbrook Geotechnical, Inc., Geotechnical Investigation Report, Birchwood Village Package A, Rev.2, Report No. KGI-2024-0417, dated 02/14/2025.',
    'Calloway Braddock Structural Engineers, LLC, Design Basis Memorandum CB-DBM-001 Rev.2, dated 11/14/2025.',
    'Verification Register -- Package A, Thelbridge Project Management Services, dated last updated 07/15/2026.',
    'U.S. Steel Sheet Piling Design Manual (1984 ed.); USACE EM 1110-2-2504; FHWA Ground Anchors and Anchored Systems Manual FHWA-IF-99-015; AISC 360-16; ASCE 7-16; IBC 2021 (Ohio); ACI 318-19.',
]

for r in refs:
    doc.add_paragraph(r, style='List Bullet')

# Save the document
output_path = '/filesystem/Thelbridge_Verification_Memo_Item048_BlockB.docx'
doc.save(output_path)
print(f'Full memo saved to {output_path}')
