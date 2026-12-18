import json

content = [
    {
        "type": "heading",
        "text": "RESOLUTION BASIS CLOSURE NOTE: CFDME-2025-041 Ocotillo Phase 1 rev B",
        "level": 1,
        "bold": True
    },
    {
        "type": "paragraph",
        "text": "Prepared for: Marguerite Falk, PE (Reviewing Engineer)\nDate: October 10, 2025\nPrepared by: Technical Review Team\nReference: Peer-Review Checklist Item #4 — Resolution basis: D*/dx and Pope resolved-TKE stated in Verification body (not appendix)"
    },
    {
        "type": "heading",
        "text": "1. EXECUTIVE SUMMARY: RESOLUTION STATUS",
        "level": 2
    },
    {
        "type": "paragraph",
        "text": "The Phase 1 Report rev B already contains the required LES resolution basis in the Verification body (§6), meeting CFDME_QA_Verification_Standard_rev3 §5–§6. The three-grid table is supplemented with explicit D*/dx and Pope resolved-TKE values in the report body, satisfying the peer-review requirement. No new runs are needed; the item can close."
    },
    {
        "type": "heading",
        "text": "2. PLUME RESOLUTION INDEX AND CRITERIA CHECK",
        "level": 2
    },
    {
        "type": "paragraph",
        "text": "From the fine-grid reporting case (background dx = 0.5 m):"
    },
    {
        "type": "bullet_list",
        "items": [
            "Fire source total heat release rate (Q_dot) = 30.1 MW",
            "Plume characteristic diameter (D*) = 3.76 m (computed per standard buoyancy length-scale formula)",
            "Background cell size (dx) = 0.5 m",
            "Plume resolution index (D*/dx) = 3.76 / 0.5 = 7.5",
            "Pope resolved-TKE fraction on plume axis = 84%"
        ]
    },
    {
        "type": "paragraph",
        "text": "The firm's acceptance criteria per CFDME_Modeling_Standards_Fire_rev4 and CFDME_QA_Verification_Standard_rev3 are:"
    },
    {
        "type": "bullet_list",
        "items": [
            "D*/dx must be in the range 5–10",
            "Pope resolved-TKE fraction must be ≥80%"
        ]
    },
    {
        "type": "paragraph",
        "text": "RESULT: Both criteria are satisfied (D*/dx = 7.5, resolved-TKE = 84%). Our band is met."
    },
    {
        "type": "heading",
        "text": "3. RESOLUTION ACCEPTANCE BASIS",
        "level": 2
    },
    {
        "type": "paragraph",
        "text": "The resolution acceptance rests on:"
    },
    {
        "type": "numbered_list",
        "items": [
            "The three-grid verification study executed on the wildfire sub-domain (background dx = 1.0 m, 0.7 m, 0.5 m) demonstrating grid-to-grid behavior recovery of plume dynamics",
            "Explicit statement of D*/dx = 7.5 and Pope resolved-TKE = 84% in the Verification body (§6) of the Phase 1 Report rev B",
            "Compliance with CFDME_QA_Verification_Standard_rev3 §5–§6 requiring these metrics be reported in the Verification body (not relegated to an appendix)",
            "CheckMesh outputs confirming all three grids meet the firm's mesh-quality criteria (max non-orthogonality < 60°, max skewness < 4, max aspect ratio < 10)"
        ]
    },
    {
        "type": "paragraph",
        "text": "DECISION REQUIRED FROM MARGUERITE: None. The basis is already documented in the report as filed. No decision is needed because the requirement is satisfied by the existing text."
    },
    {
        "type": "heading",
        "text": "4. RESOLVED-ENERGY FIGURE AND PLUME REGION",
        "level": 2
    },
    {
        "type": "paragraph",
        "text": "The Pope resolved-TKE fraction (84%) was:"
    },
    {
        "type": "bullet_list",
        "items": [
            "Taken at the plume centreline probe located 0.75·D* above the source top surface",
            "Within the region described by the plume resolution index (the buoyancy-dominated plume region)",
            "Sampled over twenty puffing cycles at t ≥ 8 s, well past the initial transient"
        ]
    },
    {
        "type": "paragraph",
        "text": "This measurement location is appropriate because it lies within the region where the D*/dx index applies—the plume's buoyancy-driven core where momentum and scalar transport are dominated by resolved turbulent structures."
    }
]

print(json.dumps(content))
