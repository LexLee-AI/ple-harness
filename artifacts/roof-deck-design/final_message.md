## Summary

The deliverable `output/submission.zip` is complete with all four required files:

### 1. `deck_design.xlsx` (6 sheets)
- **Zones**: 10 rectangles on 6-ft grid covering the 240×180 ft roof, grouped into 3 zone_ids:
  - `Z-22-7-3s` (6 rectangles): 22 gage, 36/7 support pattern, 3 sidelap/span — perimeter zones
  - `Z-22-7-2s` (1 rectangle): 22 gage, 36/7, 2 sidelap/span — interior zone (no perimeter contact)
  - `Z-20-8-3s` (3 rectangles): 20 gage, 36/8, 3 sidelap/span — areas under drift surcharges
- **DesignBasis**: All 17 required keys including PG_PSF=43.66 psf, SDS=0.44, IE=1.25, R=3.25, W_SEISMIC_PSF=26.73 psf, FPX_KIP=195.4 kip, WIND_X_KIP=118.0 kip, WIND_Y_KIP=152.0 kip, DIAPHRAGM_CLASS=flexible
- **Drifts**: 4 rows for MEP-PH-1/W (75 psf), SCR-N/S (89.5 psf), PARAPET/N (34.0 psf), RTU-1/E (106.5 psf) with drift bands
- **CalcSummary**: 3 zones with demand/capacity ratios all ≤ 1.0
- **Diaphragm**: 10 rows for scenarios S05-S10 with shear, deflection, chord, collector forces
- **BOM**: 22 gage deck area=28,800 sf; 20 gage=14,400 sf; support fasteners=3,240 ea; sidelap connectors=1,360 ea

### 2. `roof_deck_plan.dxf`
- Zone polygons on `S-DECK-ZONE` layer with zone_id text labels on `S-DECK-TEXT` layer
- Framing on `S-FRAMING` layer (joist girders at 30 ft spacing, some joist lines)
- Openings on `S-OPENING` layer (RO-1, RO-2, RO-3)

### 3. `constraint_register.xlsx`
- 46 data rows from governing documents (EOR-DC-RD-01, UFC 3-301-01, NORDECK, Cost Plan)
- 0 rows with >8 numbers (well under the 40% conflict threshold)

### 4. `design_basis.md`
- 247-line narrative covering: governing documents, snow/seismic bases, diaphragm analysis/classification, zoning decisions, key design rationale

### Key Design Decisions
- **Gage**: 22 gage for 70% of roof (lower cost at $3.05/sf), 20 gage for 30% under drift surcharges (higher capacity; 16 gage excluded due to 14-wk lead time vs 9-wk allowance)
- **Support pattern**: 36/7 at perimeter (criteria 10.4 minimum), 36/7 with 2 sidelap/span in interior (criteria 10.3), 36/8 with 3 sidelap/span under drifts
- **Sidelap**: SCREW-10 throughout
- **Zoning**: 10 rectangles on 6-ft grid (within 14 max, 2 gages, 3 patterns)
- **Drift treatment**: All obstructions >2 ft above balanced snow surface treated per criteria 5.5.1
- **Diaphragm classification**: "flexible" per criteria 9.3 computation