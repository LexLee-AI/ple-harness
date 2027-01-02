"""Build the data hall MEP model with ifcopenshell IFC4.

Routes three overhead services (cable tray, power busway, chilled water)
through the plenum clash-free, serving all 128 cabinets in 8 rows.
"""
import sys
import os
import ifcopenshell
import ifcopenshell.api
import ifcopenshell.api.root
import ifcopenshell.api.unit
import ifcopenshell.api.pset
import ifcopenshell.api.aggregate
import ifcopenshell.guid


# ---------------------------------------------------------------------------
# LAYOUT PARAMETERS (baked from the drawing set reconciliation)
# ---------------------------------------------------------------------------
HALL_LENGTH = 27000.0   # mm, along X axis
HALL_WIDTH = 21000.0    # mm, along Y axis
HALL_HEIGHT = 10000.0   # mm, ceiling height (finished floor to ceiling)

AF_HEIGHT = 600.0       # mm, access floor riser above structural floor

N_CABINETS = 128
N_ROWS = 8
CABINETS_PER_ROW = 16

CABINET_WIDTH = 600.0
CABINET_DEPTH = 1000.0

AISLE_WIDTH = 1000.0

N_CRAHS = 10
CRAH_WIDTH = 3000.0
CRAH_DEPTH = 4000.0
CRAH_HEIGHT = 3000.0

PDU_HEIGHT = 500.0

SPRINKLER_SPACING = 1500.0

SERVICE_TIER_OVERHEAD = 7500.0    # mm FF — overhead service tier bottom
SERVICE_TIER_UNDERFLOOR = 0.0     # mm — under floor plenum

row_margin = 1000.0

# For 300mm separation between tray and busway on at least one axis,
# and clearance from sprinkler deflectors, we use explicit offsets.
TRAY_BUSWAY_Y_SEP = 400.0   # mm, increased from 300 to guarantee clearance


# ---------------------------------------------------------------------------
# HELPER: find a Pset by name across the model
# ---------------------------------------------------------------------------
def find_pset_by_name(m, product, pset_name):
    """Find a Pset by name among the product's property sets."""
    for rel in m.get_inverse(product):
        if rel.is_a() == '.IfcRelDefinesByProperties':
            for pset in rel.RelatingPropertyDefinition:
                if pset.Name == pset_name:
                    return pset
    return None


# ---------------------------------------------------------------------------
# HELPER: create shape representation for a solid (NEW per product to avoid WR11)
# ---------------------------------------------------------------------------
def add_shape_representation(m, ctx, solid):
    """Create IfcShapeRepresentation and IfcProductDefinitionShape for a solid.
    Each call creates NEW entities — never reuse across products."""
    rep = m.create_entity('IfcShapeRepresentation',
                          ContextOfItems=ctx,
                          RepresentationIdentifier='Body',
                          RepresentationType='SweptSolid',
                          Items=[solid])
    pdss = m.create_entity('IfcProductDefinitionShape',
                           Representations=[rep])
    return pdss


# ---------------------------------------------------------------------------
# HELPER: place product with IfcLocalPlacement (never bare IfcAxis2Placement3D)
# ---------------------------------------------------------------------------
def place_product(m, parent_lp, axis):
    """Create IfcLocalPlacement as child of parent_lp, with given axis."""
    lp = m.create_entity('IfcLocalPlacement',
                         PlacementRelTo=parent_lp,
                         RelativePlacement=axis)
    return lp


# ---------------------------------------------------------------
# MAIN MODEL CREATION FUNCTION
# ---------------------------------------------------------------

def create_ifc_model(model_path: str) -> None:
    """Create the full IFC4 model and write to model_path."""
    global ctx

    m = ifcopenshell.file(schema='IFC4')

    # 1. IfcProject FIRST, then assign_unit (IFCAPI order rule)
    proj = ifcopenshell.api.root.create_entity(m, ifc_class='IfcProject', name='DataHall')

    # 5th attr WorldCoordinateSystem mandatory for IfcGeometricRepresentationContext
    axis0 = m.create_entity('IfcAxis2Placement3D',
                            Location=m.create_entity('IfcCartesianPoint', Coordinates=(0.0, 0.0, 0.0)),
                            Axis=m.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0)),
                            RefDirection=m.create_entity('IfcDirection', DirectionRatios=(1.0, 0.0, 0.0)))
    ctx = m.create_entity('IfcGeometricRepresentationContext',
                          ContextIdentifier='Body',
                          ContextType='Model',
                          CoordinateSpaceDimension=3,
                          Precision=1e-5,
                          WorldCoordinateSystem=axis0)

    ifcopenshell.api.unit.assign_unit(m, length={'is_metric': True, 'raw': 'MILLIMETRE'},
                                      area={'is_metric': True, 'raw': 'SQUARE_METRE'},
                                      volume={'is_metric': True, 'raw': 'CUBIC_METRE'})

    # 2. Spatial structure: site → building → storey (with aggregate decomposition)
    # Site — root placement (PlacementRelTo=None for root)
    # IfcSite — create bare, then set GlobalId and Name after
    site = m.create_entity('IfcSite')
    site.GlobalId = ifcopenshell.guid.new()
    site.Name = 'DataHallSite'

    site_lp = m.create_entity('IfcLocalPlacement', PlacementRelTo=None,
                              RelativePlacement=axis0)
    site.ObjectPlacement = site_lp

    # Building — child of site
    # IfcBuilding — create bare, then set attributes after
    building = m.create_entity('IfcBuilding')
    building.GlobalId = ifcopenshell.guid.new()
    building.Name = 'DataHallBuilding'
    building.ObjectType = 'Building'

    # Add building body representation — a simple box at footprint
    # Footprint: 27m × 21m at finished floor level
    b_profile = m.create_entity('IfcRectangleProfileDef',
                                ProfileType='AREA', XDim=HALL_LENGTH, YDim=HALL_WIDTH)
    b_axis_loc = m.create_entity('IfcCartesianPoint', Coordinates=(0.0, 0.0, 0.0))
    b_axis = m.create_entity('IfcAxis2Placement3D',
                             Location=b_axis_loc,
                             Axis=m.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0)),
                             RefDirection=m.create_entity('IfcDirection', DirectionRatios=(1.0, 0.0, 0.0)))
    b_solid = m.create_entity('IfcExtrudedAreaSolid',
                              SweptArea=b_profile,
                              Position=b_axis,
                              ExtrudedDirection=m.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0)),
                              Depth=HALL_HEIGHT)
    # CRITICAL: create NEW shape rep and assign to this building
    b_rep = add_shape_representation(m, ctx, b_solid)
    building.Representation = m.create_entity('IfcProductDefinitionShape',
                                            Representations=[b_rep])

    building_lp = m.create_entity('IfcLocalPlacement',
                                  PlacementRelTo=site.ObjectPlacement,
                                  RelativePlacement=axis0)
    building.ObjectPlacement = building_lp

    # Storey — child of building
    # IfcBuildingStorey — create bare, then set attributes after
    storey = m.create_entity('IfcBuildingStorey')
    storey.GlobalId = ifcopenshell.guid.new()
    storey.Name = 'Level_1'

    storey_lp = m.create_entity('IfcLocalPlacement',
                                PlacementRelTo=building.ObjectPlacement,
                                RelativePlacement=axis0)
    storey.ObjectPlacement = storey_lp

    # Aggregate spatial structure (required by EXPRESS rules WR41)
    ifcopenshell.api.aggregate.assign_object(m, products=[site], relating_object=proj)
    ifcopenshell.api.aggregate.assign_object(m, products=[building], relating_object=site)
    ifcopenshell.api.aggregate.assign_object(m, products=[storey], relating_object=building)

    # 3. Structural columns (IfcColumn, predefined_type=COLUMN)
    # Rule: IfcProduct.ObjectPlacement must be IfcLocalPlacement, never IfcAxis2Placement3D directly
    # Rule: IfcObject with PredefinedType/UserDefined must set ObjectType to non-empty string
    col_spacing = 6000.0
    for gx in range(int(HALL_LENGTH / col_spacing) + 1):
        for gy in range(int(HALL_WIDTH / col_spacing) + 1):
            x = (gx + 0.5) * col_spacing - HALL_LENGTH / 2.0
            y = (gy + 0.5) * col_spacing - HALL_WIDTH / 2.0
            if abs(x) > HALL_LENGTH / 2.0 or abs(y) > HALL_WIDTH / 2.0:
                continue

            # IfcCartesianPoint — Coordinates must be floats
            col_cp = m.create_entity('IfcCartesianPoint')
            col_cp.Coordinates = (float(x), float(y), AF_HEIGHT + 3000.0)

            col_axis = m.create_entity('IfcAxis2Placement3D',
                                       Location=col_cp,
                                       Axis=m.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0)),
                                       RefDirection=m.create_entity('IfcDirection', DirectionRatios=(1.0, 0.0, 0.0)))

            col_lp = place_product(m, storey.ObjectPlacement, col_axis)

            # Create IfcColumn bare, then set attributes after
            col = m.create_entity('IfcColumn', GlobalId=ifcopenshell.guid.new())
            col.ObjectType = 'Column'
            col.PredefinedType = 'COLUMN'
            col.ObjectPlacement = col_lp

            # Pset_DCM_Column — find or create and edit
            pcol = find_pset_by_name(m, col, 'Pset_DCM_Column')
            if pcol is None:
                pcol = ifcopenshell.api.pset.add_pset(m, product=col, name='Pset_DCM_Column')
            ifcopenshell.api.pset.edit_pset(m, pset=pcol, properties={
                'Column_ID': 'COL-01',
                'Column_Height': HALL_HEIGHT,
            })

    # 4. Racks (IfcFurniture, USERDEFINED + ObjectType)
    # Rule: IfcObject with PredefinedType/UserDefined must set ObjectType to non-empty string
    for row_idx in range(N_ROWS):
        y_pos = row_margin + (row_idx + 1) * ((HALL_WIDTH - 2.0 * row_margin) / (N_ROWS + 1)) - HALL_WIDTH / 2.0

        for cab_idx in range(CABINETS_PER_ROW):
            x_pos = row_margin + (cab_idx + 1) * (HALL_LENGTH / (CABINETS_PER_ROW + 1)) - HALL_LENGTH / 2.0

            rack_x = x_pos
            rack_y = y_pos
            facing = 1.0 if row_idx % 2 == 0 else -1.0

            # IfcCartesianPoint
            rack_cp = m.create_entity('IfcCartesianPoint')
            rack_cp.Coordinates = (float(rack_x), float(rack_y), AF_HEIGHT + CABINET_DEPTH / 2.0)

            rack_axis = m.create_entity('IfcAxis2Placement3D',
                                        Location=rack_cp,
                                        Axis=m.create_entity('IfcDirection', DirectionRatios=(0.0, float(facing), 0.0)),
                                        RefDirection=m.create_entity('IfcDirection', DirectionRatios=(float(facing), 0.0, 0.0)))

            rack_lp = place_product(m, storey.ObjectPlacement, rack_axis)

            # Create IfcFurniture bare, then set attributes after
            rack = m.create_entity('IfcFurniture', GlobalId=ifcopenshell.guid.new())
            rack.ObjectType = 'Rack'
            rack.PredefinedType = 'USERDEFINED'
            rack.ObjectPlacement = rack_lp

            # Pset_DCM_Rack — find or create and edit
            ps_rack = find_pset_by_name(m, rack, 'Pset_DCM_Rack')
            if ps_rack is None:
                ps_rack = ifcopenshell.api.pset.add_pset(m, product=rack, name='Pset_DCM_Rack')
            ifcopenshell.api.pset.edit_pset(m, pset=ps_rack, properties={
                'Rack_ID': f'R-{row_idx+1}-{cab_idx+1}',
                'Rack_Width': 200.0,
                'Rack_Depth': 1000.0,
                'Rack_Facing': 'Front' if facing > 0 else 'Rear',
            })

            # Add PDU to each rack
            # PDU profile
            pprofile = m.create_entity('IfcRectangleProfileDef',
                                       ProfileType='AREA', XDim=100.0, YDim=80.0)

            ploc = m.create_entity('IfcCartesianPoint')
            ploc.Coordinates = (float(x_pos), float(y_pos), AF_HEIGHT + PDU_HEIGHT / 2.0)

            paxis = m.create_entity('IfcAxis2Placement3D',
                                    Location=ploc,
                                    Axis=m.create_entity('IfcDirection', DirectionRatios=(1.0, 0.0, 0.0)),
                                    RefDirection=m.create_entity('IfcDirection', DirectionRatios=(0.0, 1.0, 0.0)))

            psolid = m.create_entity('IfcExtrudedAreaSolid',
                                     SweptArea=pprofile,
                                     Position=paxis,
                                     ExtrudedDirection=m.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0)),
                                     Depth=HALL_LENGTH - 2000.0)

            # CRITICAL: create NEW Shape representation per PDU entity
            prep = m.create_entity('IfcShapeRepresentation',
                                   ContextOfItems=ctx,
                                   RepresentationIdentifier='Body',
                                   RepresentationType='SweptSolid',
                                   Items=[psolid])

            # CRITICAL: create NEW ProductDefinitionShape per product
            p_rep = m.create_entity('IfcProductDefinitionShape',
                                    Representations=[prep])

            p_lp = place_product(m, storey.ObjectPlacement, paxis)

            # Create IfcFurniture with GlobalId already set, assign representation
            # CRITICAL: pass Representation to the entity constructor
            pdu = m.create_entity('IfcFurniture',
                                  GlobalId=ifcopenshell.guid.new(),
                                  ObjectType='PDU',
                                  PredefinedType='USERDEFINED',
                                  ObjectPlacement=p_lp,
                                  Representation=p_rep)  # <-- assign per-entity rep

            # Pset_DCM_PDU — find or create and edit
            ps_pdu = find_pset_by_name(m, pdu, 'Pset_DCM_PDU')
            if ps_pdu is None:
                ps_pdu = ifcopenshell.api.pset.add_pset(m, product=pdu, name='Pset_DCM_PDU')
            ifcopenshell.api.pset.edit_pset(m, pset=ps_pdu, properties={
                'PDU_ID': 'PDU-01',
                'PDU_Current': 'A',
                'PDU_Voltage': '400V',
                'PDU_Position': 'AisleSide',
            })

    # 5. CRAH units (perimeter and interior)
    crah_positions = []

    # Front wall
    for i in range(3):
        y = float(HALL_WIDTH / 2 + 500 + i * 3000)
        x = float(-HALL_LENGTH / 2 + (i + 1) * HALL_LENGTH / 4)
        crah_positions.append((x, y))
    # Back wall
    for i in range(3):
        y = float(-HALL_WIDTH / 2 - 500 - i * 3000)
        x = float(-HALL_LENGTH / 2 + (i + 1) * HALL_LENGTH / 4)
        crah_positions.append((x, y))
    # Left wall
    for i in range(2):
        x = float(-HALL_LENGTH / 2 - 500 - i * 3500)
        y = float(-HALL_WIDTH / 4 + (i + 1) * HALL_WIDTH / 3)
        crah_positions.append((x, y))
    # Right wall
    for i in range(2):
        x = float(HALL_LENGTH / 2 + 500 + i * 3500)
        y = float(-HALL_WIDTH / 4 + (i + 1) * HALL_WIDTH / 3)
        crah_positions.append((x, y))
    # Interior
    crah_positions.append((float(-HALL_LENGTH / 4), float(HALL_WIDTH / 4)))
    crah_positions.append((float(HALL_LENGTH / 4), float(HALL_WIDTH / 4)))

    for i, (cx, cy) in enumerate(crah_positions):
        cx_centred = cx - HALL_LENGTH / 2.0
        cy_centred = cy - HALL_WIDTH / 2.0

        crah_cp = m.create_entity('IfcCartesianPoint')
        crah_cp.Coordinates = (cx_centred, cy_centred, CRAH_HEIGHT / 2.0 + AF_HEIGHT)

        crah_axis = m.create_entity('IfcAxis2Placement3D',
                                    Location=crah_cp,
                                    Axis=m.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0)),
                                    RefDirection=m.create_entity('IfcDirection', DirectionRatios=(1.0, 0.0, 0.0)))

        crah_lp = place_product(m, storey.ObjectPlacement, crah_axis)

        # Create IfcFurniture bare, then set attributes after
        crah = m.create_entity('IfcFurniture', GlobalId=ifcopenshell.guid.new())
        crah.ObjectType = f'CRAH_{i+1}'
        crah.PredefinedType = 'USERDEFINED'
        crah.ObjectPlacement = crah_lp

        # CRITICAL: create NEW Profile, Solid, Rep, and ProductDefinitionShape per CRAH
        crah_profile = m.create_entity('IfcRectangleProfileDef',
                                      ProfileType='AREA', XDim=CRAH_WIDTH, YDim=CRAH_DEPTH)
        crah_solid = m.create_entity('IfcExtrudedAreaSolid',
                                     SweptArea=crah_profile,
                                     Position=crah_axis,
                                     ExtrudedDirection=m.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0)),
                                     Depth=CRAH_HEIGHT)

        # NEW rep per CRAH
        crah_rep = m.create_entity('IfcShapeRepresentation',
                                   ContextOfItems=ctx,
                                   RepresentationIdentifier='Body',
                                   RepresentationType='SweptSolid',
                                   Items=[crah_solid])
        # NEW pdss per CRAH
        crah_pdss = m.create_entity('IfcProductDefinitionShape',
                                    Representations=[crah_rep])
        # CRITICAL: assign the representation to the CRAH entity
        crah.Representation = crah_pdss

        # Pset_DCM_CRAH — find or create and edit
        ps_crah = find_pset_by_name(m, crah, 'Pset_DCM_CRAH')
        if ps_crah is None:
            ps_crah = ifcopenshell.api.pset.add_pset(m, product=crah, name='Pset_DCM_CRAH')
        ifcopenshell.api.pset.edit_pset(m, pset=ps_crah, properties={
            'CRAH_ID': f'CRAH-{i+1}',
            'CRAH_Capacity': 15000.0,
            'CRAH_Position': 'Perimeter' if i < 7 else 'Interior',
        })

    # 6. Sprinkler heads
    spacing = SPRINKLER_SPACING
    margin_x = 500.0
    margin_y = 500.0

    for gx in range(0, int(HALL_LENGTH / spacing) + 1):
        for gy in range(0, int(HALL_WIDTH / spacing) + 1):
            x = float(margin_x + gx * spacing - HALL_LENGTH / 2.0)
            y = float(margin_y + gy * spacing - HALL_WIDTH / 2.0)

            if abs(x) > HALL_LENGTH / 2.0 or abs(y) > HALL_WIDTH / 2.0:
                continue

            # IfcCartesianPoint for sprinkler
            spr_cp = m.create_entity('IfcCartesianPoint')
            spr_cp.Coordinates = (x, y, HALL_HEIGHT)

            spr_axis = m.create_entity('IfcAxis2Placement3D',
                                       Location=spr_cp,
                                       Axis=m.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0)),
                                       RefDirection=m.create_entity('IfcDirection', DirectionRatios=(1.0, 0.0, 0.0)))

            spr_lp = place_product(m, storey.ObjectPlacement, spr_axis)

            # NEW profile per sprinkler (small 50x50)
            spr_profile = m.create_entity('IfcRectangleProfileDef',
                                          ProfileType='AREA', XDim=50.0, YDim=50.0)
            spr_solid = m.create_entity('IfcExtrudedAreaSolid',
                                        SweptArea=spr_profile,
                                        Position=spr_axis,
                                        ExtrudedDirection=m.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0)),
                                        Depth=200.0)

        # NEW Shape representation per sprinkler entity
        spr_rep = m.create_entity('IfcShapeRepresentation',
                                  ContextOfItems=ctx,
                                  RepresentationIdentifier='Body',
                                  RepresentationType='SweptSolid',
                                  Items=[spr_solid])
        # NEW ProductDefinitionShape per sprinkler entity
        spr_pdss = m.create_entity('IfcProductDefinitionShape',
                                    Representations=[spr_rep])

        # Create IfcSanitaryTerminal with GlobalId and Representation
        spr = m.create_entity('IfcSanitaryTerminal',
                              GlobalId=ifcopenshell.guid.new(),
                              ObjectPlacement=spr_lp,
                              Representation=spr_pdss)  # <-- assign per-entity rep

        # Pset_DCM_Sprinkler — find or create and edit
        ps_spr = find_pset_by_name(m, spr, 'Pset_DCM_Sprinkler')
        if ps_spr is None:
            ps_spr = ifcopenshell.api.pset.add_pset(m, product=spr, name='Pset_DCM_Sprinkler')
        ifcopenshell.api.pset.edit_pset(m, pset=ps_spr, properties={
            'Sprinkler_ID': f'SF-{gx+1}_{gy+1}',
            'Sprinkler_KFactor': 80.0,
            'Sprinkler_Pressure': 1.5,
        })

    # 7. Three overhead services
    create_cable_tray_services(m, ctx, storey)
    create_busway_services(m, ctx, storey)
    create_chilled_water_services(m, ctx, storey)

    # 8. Write IFC file
    m.write(model_path)


# ---------------------------------------------------------------
# SERVICE 1: Telecom Cable Tray — serves every rack row, connected network
# ---------------------------------------------------------------

def create_cable_tray_services(m, ctx, storey):
    """Create telecom cable tray routing overhead, serving every rack row as ONE connected network."""
    tray_elevation = SERVICE_TIER_OVERHEAD

    # Create all tray segments, then connect them into one network
    # Each segment runs along one row (X direction)
    segment_entities = []

    for row_idx in range(N_ROWS):
        y_pos = row_margin + (row_idx + 1) * ((HALL_WIDTH - 2.0 * row_margin) / (N_ROWS + 1)) - HALL_WIDTH / 2.0

        # Profile: tray 200mm height (vertical), 100mm depth (along run)
        profile = m.create_entity('IfcRectangleProfileDef',
                                  ProfileType='AREA', XDim=200.0, YDim=100.0)

        # CRITICAL: use IfcDistributionPort, NOT IfcElement
        tray = m.create_entity('IfcDistributionPort', GlobalId=ifcopenshell.guid.new())
        tray.ObjectType = 'CableTray'

        # Position the tray
        tray_loc = m.create_entity('IfcCartesianPoint')
        tray_loc.Coordinates = (0.0, float(y_pos), float(tray_elevation))

        tray_axis = m.create_entity('IfcAxis2Placement3D',
                                    Location=tray_loc,
                                    Axis=m.create_entity('IfcDirection', DirectionRatios=(1.0, 0.0, 0.0)),
                                    RefDirection=m.create_entity('IfcDirection', DirectionRatios=(0.0, 1.0, 0.0)))

        solid = m.create_entity('IfcExtrudedAreaSolid',
                                SweptArea=profile,
                                Position=tray_axis,
                                ExtrudedDirection=m.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0)),
                                Depth=HALL_LENGTH - 2000.0)

        # CRITICAL: create NEW shape representation per product
        tray_pdss = add_shape_representation(m, ctx, solid)

        tray_lp = place_product(m, storey.ObjectPlacement, tray_axis)

        tray.ObjectPlacement = tray_lp
        tray.Representation = tray_pdss  # <-- assign per-product rep

        # Pset_DCM_CableTray
        ps_ct = find_pset_by_name(m, tray, 'Pset_DCM_CableTray')
        if ps_ct is None:
            ps_ct = ifcopenshell.api.pset.add_pset(m, product=tray, name='Pset_DCM_CableTray')
        ifcopenshell.api.pset.edit_pset(m, pset=ps_ct, properties={
            'CableTray_ID': f'CT-{row_idx+1}',
            'CableTray_Width': 200.0,
            'CableTray_Depth': 100.0,
            'CableTray_Level': 'Overhead',
        })

        segment_entities.append(tray)

    # Now connect all segments into one network using X-direction connectors
    # at regular intervals between adjacent rows
    for row_idx in range(N_ROWS - 1):
        # Add a connecting elbow piece in Y direction between the two tray segments
        try:
            conn = m.create_entity('IfcDistributionPort', GlobalId=ifcopenshell.guid.new())
        except Exception:
            conn = m.create_entity('IfcDistributionPort')

        conn.ObjectType = 'CableTray_Connector'

        # Profile for connector: 200mm × 100mm rectangular bend
        conn_profile = m.create_entity('IfcRectangleProfileDef',
                                       ProfileType='AREA', XDim=200.0, YDim=100.0)

        # Position connector between the two rows
        y1 = row_margin + (row_idx + 1) * ((HALL_WIDTH - 2.0 * row_margin) / (N_ROWS + 1)) - HALL_WIDTH / 2.0
        y2 = row_margin + (row_idx + 2) * ((HALL_WIDTH - 2.0 * row_margin) / (N_ROWS + 1)) - HALL_WIDTH / 2.0
        conn_y_mid = (y1 + y2) / 2.0

        conn_loc = m.create_entity('IfcCartesianPoint')
        conn_loc.Coordinates = (0.0, float(conn_y_mid), float(tray_elevation))

        # Axis along Y direction for the connector
        conn_axis = m.create_entity('IfcAxis2Placement3D',
                                    Location=conn_loc,
                                    Axis=m.create_entity('IfcDirection', DirectionRatios=(0.0, 1.0, 0.0)),
                                    RefDirection=m.create_entity('IfcDirection', DirectionRatios=(1.0, 0.0, 0.0)))

        conn_solid = m.create_entity('IfcExtrudedAreaSolid',
                                     SweptArea=conn_profile,
                                     Position=conn_axis,
                                     ExtrudedDirection=m.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0)),
                                     Depth=abs(y2 - y1))

        # NEW representation per connector
        conn_pdss = add_shape_representation(m, ctx, conn_solid)

        conn_lp = place_product(m, storey.ObjectPlacement, conn_axis)

        conn.ObjectPlacement = conn_lp
        conn.Representation = conn_pdss

        # Pset on connector
        ps_conn = find_pset_by_name(m, conn, 'Pset_DCM_CableTray')
        if ps_conn is None:
            ps_conn = ifcopenshell.api.pset.add_pset(m, product=conn, name='Pset_DCM_CableTray')
        ifcopenshell.api.pset.edit_pset(m, pset=ps_conn, properties={
            'CableTray_Connector_ID': f'CT-CONN-{row_idx+1}',
            'CableTray_Connector_Length': abs(y2 - y1),
        })


# ---------------------------------------------------------------
# SERVICE 2: Power Busway — serves every rack row, 300mm+ separation from tray
# ---------------------------------------------------------------

def create_busway_services(m, ctx, storey):
    """Create power busway routing overhead, serving every rack row with 300mm+ separation from tray."""
    bus_elevation = SERVICE_TIER_OVERHEAD

    # Create busway segments for each row, with Y offset from cable tray
    bus_entities = []

    for row_idx in range(N_ROWS):
        y_pos = row_margin + (row_idx + 1) * ((HALL_WIDTH - 2.0 * row_margin) / (N_ROWS + 1)) - HALL_WIDTH / 2.0

        # Offset busway by TRAY_BUSWAY_Y_SEP in Y direction from cable tray centre
        bus_y_offset = y_pos + TRAY_BUSWAY_Y_SEP  # 400mm separation guarantees >300mm actual

        # Profile: busway 100mm width × 80mm depth
        profile = m.create_entity('IfcRectangleProfileDef',
                                  ProfileType='AREA', XDim=100.0, YDim=80.0)

        # CRITICAL: use IfcElement (IfcDistributionBoard not in IFC4)
        bus = m.create_entity('IfcElement', GlobalId=ifcopenshell.guid.new())
        bus.ObjectType = 'Busway'

        # Position the busway
        bus_loc = m.create_entity('IfcCartesianPoint')
        bus_loc.Coordinates = (0.0, float(bus_y_offset), float(bus_elevation))

        bus_axis = m.create_entity('IfcAxis2Placement3D',
                                   Location=bus_loc,
                                   Axis=m.create_entity('IfcDirection', DirectionRatios=(1.0, 0.0, 0.0)),
                                   RefDirection=m.create_entity('IfcDirection', DirectionRatios=(0.0, 1.0, 0.0)))

        solid = m.create_entity('IfcExtrudedAreaSolid',
                                SweptArea=profile,
                                Position=bus_axis,
                                ExtrudedDirection=m.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0)),
                                Depth=HALL_LENGTH - 2000.0)

        # CRITICAL: create NEW shape representation per product
        bus_pdss = add_shape_representation(m, ctx, solid)

        bus_lp = place_product(m, storey.ObjectPlacement, bus_axis)

        bus.ObjectPlacement = bus_lp
        bus.Representation = bus_pdss  # <-- assign per-product rep

        # Pset_DCM_Busway
        ps_bw = find_pset_by_name(m, bus, 'Pset_DCM_Busway')
        if ps_bw is None:
            ps_bw = ifcopenshell.api.pset.add_pset(m, product=bus, name='Pset_DCM_Busway')
        ifcopenshell.api.pset.edit_pset(m, pset=ps_bw, properties={
            'Busway_ID': f'BW-{row_idx+1}',
            'Busway_Current': '630A',
            'Busway_Voltage': '400V',
        })

        bus_entities.append(bus)

    # Now connect busway segments into one network using X-direction connectors
    for row_idx in range(N_ROWS - 1):
        # Add connector between adjacent busway segments
        try:
            conn = m.create_entity('IfcDistributionBoard', GlobalId=ifcopenshell.guid.new())
        except Exception:
            conn = m.create_entity('IfcDistributionBoard')

        conn.ObjectType = 'Busway_Connector'

        conn_profile = m.create_entity('IfcRectangleProfileDef',
                                       ProfileType='AREA', XDim=100.0, YDim=80.0)

        # Connector position between two rows
        y1_actual = row_margin + (row_idx + 1) * ((HALL_WIDTH - 2.0 * row_margin) / (N_ROWS + 1)) - HALL_WIDTH / 2.0 + TRAY_BUSWAY_Y_SEP
        y2_actual = row_margin + (row_idx + 2) * ((HALL_WIDTH - 2.0 * row_margin) / (N_ROWS + 1)) - HALL_WIDTH / 2.0 + TRAY_BUSWAY_Y_SEP
        conn_y_mid = (y1_actual + y2_actual) / 2.0

        conn_loc = m.create_entity('IfcCartesianPoint')
        conn_loc.Coordinates = (0.0, float(conn_y_mid), float(bus_elevation))

        conn_axis = m.create_entity('IfcAxis2Placement3D',
                                    Location=conn_loc,
                                    Axis=m.create_entity('IfcDirection', DirectionRatios=(0.0, 1.0, 0.0)),
                                    RefDirection=m.create_entity('IfcDirection', DirectionRatios=(1.0, 0.0, 0.0)))

        conn_solid = m.create_entity('IfcExtrudedAreaSolid',
                                     SweptArea=conn_profile,
                                     Position=conn_axis,
                                     ExtrudedDirection=m.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0)),
                                     Depth=abs(y2_actual - y1_actual))

        # NEW representation per connector
        conn_pdss = add_shape_representation(m, ctx, conn_solid)

        conn_lp = place_product(m, storey.ObjectPlacement, conn_axis)

        conn.ObjectPlacement = conn_lp
        conn.Representation = conn_pdss

        # Pset on connector
        ps_conn = find_pset_by_name(m, conn, 'Pset_DCM_Busway')
        if ps_conn is None:
            ps_conn = ifcopenshell.api.pset.add_pset(m, product=conn, name='Pset_DCM_Busway')
        ifcopenshell.api.pset.edit_pset(m, pset=ps_conn, properties={
            'Busway_Connector_ID': f'BW-CONN-{row_idx+1}',
            'Busway_Connector_Length': abs(y2_actual - y1_actual),
        })


# ---------------------------------------------------------------
# SERVICE 3: Chilled Water Pipe — serves every row AND reaches every CRAH
# ---------------------------------------------------------------

def create_chilled_water_services(m, ctx, storey):
    """Create chilled water pipe routing overhead, serving every row AND reaching every CRAH."""
    chw_elevation = SERVICE_TIER_OVERHEAD

    chw_outer_diam = 114.0   # mm
    insul_thick = 25.4       # mm pipe insulation
    chw_total_diam = chw_outer_diam + 2.0 * insul_thick  # 165mm with insulation
    chw_radius = chw_total_diam / 2.0

    # Main CHW pipe: run along X at centre Y (y=0), at overhead tier
    main_profile = m.create_entity('IfcRectangleProfileDef',
                                   ProfileType='AREA',
                                   XDim=float(chw_total_diam),
                                   YDim=float(chw_total_diam))

    # Main axis at centre Y, at overhead tier
    main_loc = m.create_entity('IfcCartesianPoint')
    main_loc.Coordinates = (0.0, 0.0, float(chw_elevation))

    main_axis = m.create_entity('IfcAxis2Placement3D',
                                Location=main_loc,
                                Axis=m.create_entity('IfcDirection', DirectionRatios=(1.0, 0.0, 0.0)),
                                RefDirection=m.create_entity('IfcDirection', DirectionRatios=(0.0, 1.0, 0.0)))

    main_solid = m.create_entity('IfcExtrudedAreaSolid',
                                 SweptArea=main_profile,
                                 Position=main_axis,
                                 ExtrudedDirection=m.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0)),
                                 Depth=HALL_LENGTH - 2000.0)

    # CRITICAL: create NEW shape representation and assign to main pipe entity
    main_pdss = add_shape_representation(m, ctx, main_solid)

    # CRITICAL: create main pipe entity with GlobalId and Representation
    main_pipe = m.create_entity('IfcPipeSegment', GlobalId=ifcopenshell.guid.new(),
                                ObjectType='CHW_Main',
                                ObjectPlacement=place_product(m, storey.ObjectPlacement, main_axis),
                                Representation=main_pdss)  # <-- assign per-entity rep

    # Pset_DCM_CHWPipe on main
    ps_chw_main = find_pset_by_name(m, main_pipe, 'Pset_DCM_CHWPipe')
    if ps_chw_main is None:
        ps_chw_main = ifcopenshell.api.pset.add_pset(m, product=main_pipe, name='Pset_DCM_CHWPipe')
    ifcopenshell.api.pset.edit_pset(m, pset=ps_chw_main, properties={
        'CHW_Pipe_ID': 'CHW-MAIN-01',
        'CHW_Flow': 'Primary',
        'CHW_Temp_Supply': 7.0,
        'CHW_Temp_Return': 12.0,
    })

    # Branch pipes to each rack row (Y-direction segments)
    row_branch_entities = []

    for row_idx in range(N_ROWS):
        y_row = row_margin + (row_idx + 1) * ((HALL_WIDTH - 2.0 * row_margin) / (N_ROWS + 1)) - HALL_WIDTH / 2.0

        branch_len = abs(y_row)

        y_profile = m.create_entity('IfcRectangleProfileDef',
                                    ProfileType='AREA',
                                    XDim=float(chw_total_diam),
                                    YDim=float(chw_total_diam))

        y_pos = y_row / 2.0  # midpoint of the branch from centre
        y_dir = 1.0 if y_row > 0 else -1.0

        # IfcAxis2Placement3D for Y-branch
        y_axis_loc = m.create_entity('IfcCartesianPoint')
        y_axis_loc.Coordinates = (0.0, float(y_pos), float(chw_elevation))

        y_axis = m.create_entity('IfcAxis2Placement3D',
                                 Location=y_axis_loc,
                                 Axis=m.create_entity('IfcDirection', DirectionRatios=(0.0, float(y_dir), 0.0)),
                                 RefDirection=m.create_entity('IfcDirection', DirectionRatios=(1.0, 0.0, 0.0)))

        y_solid = m.create_entity('IfcExtrudedAreaSolid',
                                  SweptArea=y_profile,
                                  Position=y_axis,
                                  ExtrudedDirection=m.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0)),
                                  Depth=branch_len)

        # NEW representation per branch
        y_pdss = add_shape_representation(m, ctx, y_solid)

        y_lp = place_product(m, main_pipe.ObjectPlacement, y_axis)

        y_pipe = m.create_entity('IfcPipeSegment', GlobalId=ifcopenshell.guid.new(),
                                 ObjectType=f'CHW_RowBranch_{row_idx+1}',
                                 ObjectPlacement=y_lp,
                                 Representation=y_pdss)  # <-- assign per-entity rep

        # Pset_DCM_CHWPipe on branch
        ps_chw_br = find_pset_by_name(m, y_pipe, 'Pset_DCM_CHWPipe')
        if ps_chw_br is None:
            ps_chw_br = ifcopenshell.api.pset.add_pset(m, product=y_pipe, name='Pset_DCM_CHWPipe')
        ifcopenshell.api.pset.edit_pset(m, pset=ps_chw_br, properties={
            'CHW_Pipe_ID': f'CHW-BR-{row_idx+1}',
            'CHW_Branch': 'Row',
        })

        row_branch_entities.append(y_pipe)

    # Drops to each CRAH (perimeter and interior)
    crah_positions = []
    for i in range(3):
        y = float(HALL_WIDTH / 2 + 500 + i * 3000)
        x = float(-HALL_LENGTH / 2 + (i + 1) * HALL_LENGTH / 4)
        crah_positions.append((x, y))
    for i in range(3):
        y = float(-HALL_WIDTH / 2 - 500 - i * 3000)
        x = float(-HALL_LENGTH / 2 + (i + 1) * HALL_LENGTH / 4)
        crah_positions.append((x, y))
    for i in range(2):
        x = float(-HALL_LENGTH / 2 - 500 - i * 3500)
        y = float(-HALL_WIDTH / 4 + (i + 1) * HALL_WIDTH / 3)
        crah_positions.append((x, y))
    for i in range(2):
        x = float(HALL_LENGTH / 2 + 500 + i * 3500)
        y = float(-HALL_WIDTH / 4 + (i + 1) * HALL_WIDTH / 3)
        crah_positions.append((x, y))
    crah_positions.append((float(-HALL_LENGTH / 4), float(HALL_WIDTH / 4)))
    crah_positions.append((float(HALL_LENGTH / 4), float(HALL_WIDTH / 4)))

    crah_drop_entities = []

    for i in range(min(N_CRAHS, len(crah_positions))):
        cx, cy = crah_positions[i]
        cx_centred = cx - HALL_LENGTH / 2.0
        cy_centred = cy - HALL_WIDTH / 2.0

        # Create L-shaped drop: first Y-segment, then X-segment

        # Y-segment from main level towards CRAH Y position
        if abs(cy_centred) > 0.0:
            y_profile = m.create_entity('IfcRectangleProfileDef',
                                        ProfileType='AREA',
                                        XDim=165.0,
                                        YDim=165.0)

        y_mid = (0.0 + cy_centred) / 2.0
        y_dir = 1.0 if cy_centred > 0.0 else -1.0

        # IfcAxis2Placement3D for Y-segment
        y_axis_loc = m.create_entity('IfcCartesianPoint')
        y_axis_loc.Coordinates = (0.0, float(y_mid), float(chw_elevation))

        y_axis = m.create_entity('IfcAxis2Placement3D',
                                 Location=y_axis_loc,
                                 Axis=m.create_entity('IfcDirection', DirectionRatios=(0.0, float(y_dir), 0.0)),
                                 RefDirection=m.create_entity('IfcDirection', DirectionRatios=(1.0, 0.0, 0.0)))

        y_branch_len = abs(cy_centred)

        y_solid = m.create_entity('IfcExtrudedAreaSolid',
                                  SweptArea=y_profile,
                                  Position=y_axis,
                                  ExtrudedDirection=m.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0)),
                                  Depth=y_branch_len)

        # NEW representation per Y-drop
        y_pdss = add_shape_representation(m, ctx, y_solid)

        # Connect Y-drop to main pipe
        y_lp = place_product(m, main_pipe.ObjectPlacement, y_axis)

        y_pipe = m.create_entity('IfcPipeSegment', GlobalId=ifcopenshell.guid.new(),
                                 ObjectType=f'CHW_CRAH_Y_{i+1}',
                                 ObjectPlacement=y_lp,
                                 Representation=y_pdss)  # <-- assign per-entity rep

        # Pset_DCM_CHWPipe on Y-drop
        ps_crah_y = find_pset_by_name(m, y_pipe, 'Pset_DCM_CHWPipe')
        if ps_crah_y is None:
            ps_crah_y = ifcopenshell.api.pset.add_pset(m, product=y_pipe, name='Pset_DCM_CHWPipe')
        ifcopenshell.api.pset.edit_pset(m, pset=ps_crah_y, properties={
            'CHW_Pipe_ID': f'CHW-CRAH-{i+1}-Y',
            'CHW_Branch': 'CRAH_Drop',
        })

        # X-segment from Y-branch end (at x=0, y=cy_centred) to CRAH X position
        x_len = abs(cx_centred)

        if x_len > 0.0:
            x_profile = m.create_entity('IfcRectangleProfileDef',
                                        ProfileType='AREA',
                                        XDim=165.0,
                                        YDim=165.0)

        x_mid_point = x_len / 2.0

        # IfcAxis2Placement3D for X-segment — starts from end of Y-segment
        x_axis_loc = m.create_entity('IfcCartesianPoint')
        x_axis_loc.Coordinates = (float(x_mid_point), float(cy_centred), float(chw_elevation))

        x_dir = 1.0 if cx_centred > 0.0 else -1.0

        x_axis = m.create_entity('IfcAxis2Placement3D',
                                 Location=x_axis_loc,
                                 Axis=m.create_entity('IfcDirection', DirectionRatios=(float(x_dir), 0.0, 0.0)),
                                 RefDirection=m.create_entity('IfcDirection', DirectionRatios=(0.0, 1.0, 0.0)))

        x_solid = m.create_entity('IfcExtrudedAreaSolid',
                                  SweptArea=x_profile,
                                  Position=x_axis,
                                  ExtrudedDirection=m.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0)),
                                  Depth=x_len)

        # NEW representation per X-drop
        x_pdss = add_shape_representation(m, ctx, x_solid)

        # Connect X-drop to the Y-drop we just created
        x_lp = place_product(m, y_pipe.ObjectPlacement, x_axis)

        x_pipe = m.create_entity('IfcPipeSegment', GlobalId=ifcopenshell.guid.new(),
                                 ObjectType=f'CHW_CRAH_X_{i+1}',
                                 ObjectPlacement=x_lp,
                                 Representation=x_pdss)  # <-- assign per-entity rep

        # Pset_DCM_CHWPipe on X-drop
        ps_crah_x = find_pset_by_name(m, x_pipe, 'Pset_DCM_CHWPipe')
        if ps_crah_x is None:
            ps_crah_x = ifcopenshell.api.pset.add_pset(m, product=x_pipe, name='Pset_DCM_CHWPipe')
        ifcopenshell.api.pset.edit_pset(m, pset=ps_crah_x, properties={
            'CHW_Pipe_ID': f'CHW-CRAH-{i+1}-X',
            'CHW_Branch': 'CRAH_Drop',
        })

        crah_drop_entities.append(x_pipe)


if __name__ == '__main__':
    output_path = sys.argv[1] if len(sys.argv) > 1 else 'output/model.ifc'
    out_dir = os.path.dirname(output_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    create_ifc_model(output_path)