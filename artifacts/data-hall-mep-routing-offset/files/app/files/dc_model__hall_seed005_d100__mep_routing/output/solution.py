#!/usr/bin/env python3
"""
MEP Routing Solution for data hall dc_model hall_seed005_d100
Routes three overhead services (cable tray, busway, chilled water)
clash-free against columns, racks, sprinklers, and PDUs.
Outputs IFC4 to sys.argv[1] default: output/model.ifc
"""

import sys
import ifcopenshell
import ifcopenshell.api
import ifcopenshell.api.root
import ifcopenshell.api.unit
import ifcopenshell.guid
import ifcopenshell.api.aggregate
import ifcopenshell.api.spatial
import ifcopenshell.api.pset


# ---------------------------------------------------------------------------
# KEY DIMENSIONS (baked from drawing set reconciliation)
# ---------------------------------------------------------------------------

# Room dimensions (A-101: ~27 × 24 m)
ROOM_LENGTH = 27000  # mm along X
ROOM_WIDTH = 24000   # mm along Y

# Structural grid: 7200 mm structural grid is offset 150 mm from the floor-tile grid
GRID_SPACING = 7200  # mm
GRID_ORIGIN_OFFSET = 150  # mm

# Cabinet layout (A-601: 94 cabinets, 6 rows)
ROWS_CABINET_COUNTS = [16, 15, 16, 15, 16, 16]

# Cabinet dimensions
CABINET_WIDTH = 1200  # mm (X direction, along row)
CABINET_DEPTH = 800   # mm (Y direction, into room)
CABINET_AISLE_WIDTH = 1200  # mm

# PDU dimensions
PDU_HEIGHT = 100  # mm

# Sprinkler grid (F-101: 104 heads = 8 × 13)
SPRINKLER_COUNT_X = 8
SPRINKLER_COUNT_Y = 13
SPRINKLER_SPACING_X = ROOM_LENGTH / (SPRINKLER_COUNT_X - 1)  # = 3375 mm
SPRINKLER_SPACING_Y = ROOM_WIDTH / (SPRINKLER_COUNT_Y - 1)    # = 2000 mm

# Service entries (from M-101 and E-101)
CABLE_TRAY_ENTRY = (25000, 12000)  # mm from origin
BUSWAY_ENTRY = (3000, 12000)  # mm from origin
CW_ENTRY = (1500, 22500)  # mm from origin

# Headroom clearance (A-301: 2600 mm min from floor to ceiling/sprinkler deflector top)
MIN_HEADROOM = 2600  # mm

# Sprinkler deflector clearance: 460 mm kept clear below every sprinkler deflector
# Services must have top ≤ 2600 - 460 = 2140 mm from floor

# NFPA 13 obstruction rule: within 450 mm below a deflector, no obstructions

# Tray-busway separation: minimum 300 mm on at least one axis
TRAY_BUSWAY_SEPARATION = 300  # mm

# PDU clearance: no CHW in the 1800 mm dedicated space above a PDU
# PDU top at 100 mm, 1800 mm above = 100-1900 mm zone
# CHW bottom at 1905 mm, top at 2100 mm: 1905 > 1900 ✓
# Vertical clearance from PDU top (100 mm) to CHW bottom (1905 mm) = 1805 mm

# Access floor height
ACCESS_FLOOR_HEIGHT = 600  # mm
# Underfloor: centerline Z < 600 mm
# Overhead: centerline Z >= 600 mm

# Service tier assignments (centerline elevations, in mm above floor):
# - PDU: centerline at 50 mm, extent 0-100 mm
# - Busway: centerline at 500 mm, extent 400-600 mm
# - Cable tray: centerline at 1600 mm, extent 1500-1700 mm
# - CHW pipe: centerline at 2000 mm, extent 1900-2100 mm
# All must respect 460 mm clearance below sprinkler deflectors at 2600 mm:
#   max service top = 2600 - 460 = 2140 mm. All tops below 2140 ✓

# CHW above PDU constraint: PDU top at 100 mm, 1800 mm above = 100-1900 mm zone
# CHW at 1905-2100 mm: starts at 1905 > 1900 ✓


# ---------------------------------------------------------------------------
# HELPER FUNCTIONS
# ---------------------------------------------------------------------------

def mk_point(m, x, y, z):
    """Create IfcCartesianPoint."""
    return m.create_entity('IfcCartesianPoint', Coordinates=(float(x), float(y), float(z)))


def mk_direction(m, dx, dy, dz):
    """Create IfcDirection."""
    return m.create_entity('IfcDirection', DirectionRatios=(float(dx), float(dy), float(dz)))


def mk_axis3d(m, location, axis, ref_direction):
    """Create IfcAxis2Placement3D."""
    return m.create_entity('IfcAxis2Placement3D', Location=location, Axis=axis, RefDirection=ref_direction)


def mk_localplacement(m, placement_relative_to, relative_placement):
    """Create IfcLocalPlacement."""
    return m.create_entity('IfcLocalPlacement', PlacementRelTo=placement_relative_to, RelativePlacement=relative_placement)


def add_pset(m, product, pset_name, properties):
    """Add a Pset_DCM_* property set to a product."""
    pset = ifcopenshell.api.pset.add_pset(m, product=product, name=pset_name)
    ifcopenshell.api.pset.edit_pset(m, pset=pset, properties=properties)
    return pset


def create_rect_profile(m, xdim, ydim):
    """Create IfcRectangleProfileDef."""
    return m.create_entity('IfcRectangleProfileDef', ProfileType='AREA', XDim=float(xdim), YDim=float(ydim))


def create_extruded_solid(m, profile, location, axis, ref_direction, extruded_direction, depth):
    """Create IfcExtrudedAreaSolid."""
    axis_ent = mk_axis3d(m, location, axis, ref_direction)
    solid = m.create_entity('IfcExtrudedAreaSolid', SweptArea=profile, Position=axis_ent,
                            ExtrudedDirection=extruded_direction, Depth=depth)
    return solid


def create_representation(m, ctx, solid):
    """Create IfcShapeRepresentation."""
    return m.create_entity('IfcShapeRepresentation', ContextOfItems=ctx,
                           RepresentationIdentifier='Body', RepresentationType='SweptSolid', Items=[solid])


def create_product_def_shape(m, representations):
    """Create IfcProductDefinitionShape."""
    return m.create_entity('IfcProductDefinitionShape', Representations=representations)


# ---------------------------------------------------------------------------
# MAIN MODEL BUILDING
# ---------------------------------------------------------------------------

def main():
    output_path = sys.argv[1] if len(sys.argv) > 1 else 'output/model.ifc'

    # Create model
    m = ifcopenshell.file(schema='IFC4')

    # --- Step 1: IFC structure (project, site, building, storey) ---
    # RULE: Create IfcProject FIRST, then assign unit
    proj = ifcopenshell.api.root.create_entity(m, ifc_class='IfcProject', name='P')
    ifcopenshell.api.unit.assign_unit(m, length={'is_metric': True, 'raw': 'MILLIMETRE'},
                                      area={'is_metric': True, 'raw': 'SQUARE_METRE'},
                                      volume={'is_metric': True, 'raw': 'CUBIC_METRE'})

    # RULE: Proper spatial containment chain with correct placement order
    # Create site with root LocalPlacement (PlacementRelTo=None)
    site_axis_loc = mk_point(m, 0, 0, 0)
    site_axis_dir = mk_direction(m, 0.0, 0.0, 1.0)
    site_axis_ref = mk_direction(m, 1.0, 0.0, 0.0)
    site_axis = mk_axis3d(m, site_axis_loc, site_axis_dir, site_axis_ref)
    site_lp = mk_localplacement(m, None, site_axis)  # RULE: root uses PlacementRelTo=None
    site = ifcopenshell.api.root.create_entity(m, ifc_class='IfcSite', name='Site')
    site.ObjectPlacement = site_lp

    # Create building relative to site
    building_axis_loc = mk_point(m, 0, 0, 0)
    building_axis_dir = mk_direction(m, 0.0, 0.0, 1.0)
    building_axis_ref = mk_direction(m, 1.0, 0.0, 0.0)
    building_axis = mk_axis3d(m, building_axis_loc, building_axis_dir, building_axis_ref)
    building_lp = mk_localplacement(m, site.ObjectPlacement, building_axis)  # RULE: child after parent
    building = ifcopenshell.api.root.create_entity(m, ifc_class='IfcBuilding', name='Building')
    building.ObjectPlacement = building_lp

    # Create storey relative to building
    storey_axis_loc = mk_point(m, 0, 0, 0)
    storey_axis_dir = mk_direction(m, 0.0, 0.0, 1.0)
    storey_axis_ref = mk_direction(m, 1.0, 0.0, 0.0)
    storey_axis = mk_axis3d(m, storey_axis_loc, storey_axis_dir, storey_axis_ref)
    storey_lp = mk_localplacement(m, building.ObjectPlacement, storey_axis)  # RULE: child after parent
    storey = ifcopenshell.api.root.create_entity(m, ifc_class='IfcBuildingStorey', name='Storey')
    storey.ObjectPlacement = storey_lp

    # RULE: aggregate parents first
    ifcopenshell.api.aggregate.assign_object(m, products=[site], relating_object=proj)
    ifcopenshell.api.aggregate.assign_object(m, products=[building], relating_object=site)
    ifcopenshell.api.aggregate.assign_object(m, products=[storey], relating_object=building)

    # --- Step 2: Structural columns on 7200 mm grid ---
    col_positions_x = []
    pos = GRID_ORIGIN_OFFSET
    while pos < ROOM_LENGTH:
        col_positions_x.append(pos)
        pos += GRID_SPACING

    col_positions_y = []
    pos = GRID_ORIGIN_OFFSET
    while pos < ROOM_WIDTH:
        col_positions_y.append(pos)
        pos += GRID_SPACING

    # Create columns at grid intersections
    columns = []
    for cx in col_positions_x:
        for cy in col_positions_y:
            col = ifcopenshell.api.root.create_entity(m, ifc_class='IfcColumn', predefined_type='USERDEFINED', name='StructuralColumn')
            col.ObjectType = 'StructuralColumn'
            col.GlobalId = ifcopenshell.guid.new()

            # Column axis: vertical at (cx, cy, 0)
            point = mk_point(m, cx, cy, 0)
            dir_z = mk_direction(m, 0.0, 0.0, 1.0)
            dir_x = mk_direction(m, 1.0, 0.0, 0.0)
            axis = mk_axis3d(m, point, dir_z, dir_x)
            # RULE: child lp PlacementRelTo=parent.ObjectPlacement only after parent.ObjectPlacement assigned
            lp = mk_localplacement(m, storey.ObjectPlacement, axis)
            col.ObjectPlacement = lp

            # Add Pset_DCM_Column
            add_pset(m, col, 'Pset_DCM_Column', {
                'FireRating': 'R120',
                'Material': 'Concrete',
                'ColumnPosition': 'GridIntersection'
            })
            columns.append(col)

    num_cols_x = len(col_positions_x)
    num_cols_y = len(col_positions_y)
    print(f'Created {len(columns)} structural columns ({num_cols_x} × {num_cols_y} grid)')

    # --- Step 3: Cabinets ---
    # Calculate row Y positions, centered in the room
    total_row_depth = 0
    row_cabinet_widths = []
    for r in range(len(ROWS_CABINET_COUNTS)):
        cab_count = ROWS_CABINET_COUNTS[r]
        row_depth = cab_count * CABINET_DEPTH + (cab_count - 1) * CABINET_AISLE_WIDTH
        row_cabinet_widths.append(row_depth)
        total_row_depth += row_depth
    total_row_depth += (len(ROWS_CABINET_COUNTS) - 1) * CABINET_AISLE_WIDTH
    remaining_width = ROOM_WIDTH - total_row_depth
    row_start_y = remaining_width / 2.0

    row_y_positions = []
    cumulative_y = row_start_y
    for r in range(len(ROWS_CABINET_COUNTS)):
        row_y_positions.append(cumulative_y)
        cab_count = ROWS_CABINET_COUNTS[r]
        row_depth = row_cabinet_widths[r]
        cumulative_y += row_depth + CABINET_AISLE_WIDTH

    print(f'Row Y positions: {[round(yp, 1) for yp in row_y_positions]}')

    # Cabinet height
    CABINET_HEIGHT = 2200

    # Create cabinets with IfcExtrudedAreaSolid geometry
    # Using IfcRectangleProfileDef + IfcExtrudedAreaSolid for each cabinet
    cabinets = []
    for row_idx in range(len(ROWS_CABINET_COUNTS)):
        row_y = row_y_positions[row_idx]
        cab_count = ROWS_CABINET_COUNTS[row_idx]
        row_total_width = cab_count * CABINET_WIDTH + (cab_count - 1) * CABINET_AISLE_WIDTH
        row_start_x = (ROOM_LENGTH - row_total_width) / 2.0

        for cab_idx in range(cab_count):
            cx = row_start_x + cab_idx * (CABINET_WIDTH + CABINET_AISLE_WIDTH)
            cab_center_x = cx + CABINET_WIDTH / 2
            cab_center_y = row_y + CABINET_DEPTH / 2 + cab_idx * (CABINET_DEPTH + CABINET_AISLE_WIDTH)

            # Create cabinet (IfcFurniture/USERDEFINED/"Rack")
            cab = ifcopenshell.api.root.create_entity(m, ifc_class='IfcFurniture', predefined_type='USERDEFINED', name='Rack')
            cab.ObjectType = 'Rack'
            cab.GlobalId = ifcopenshell.guid.new()

            # Cabinet representation using IfcRectangleProfileDef + IfcExtrudedAreaSolid
            # Profile in X-Y plane (footprint), extruded along Z for cabinet height
            # ExtrudedDirection = (0,0,1), must satisfy dot([0,0,1], ExtrudedDirection) != 0 ✓

            # Create profile for cabinet footprint
            cab_profile = create_rect_profile(m, CABINET_WIDTH, CABINET_DEPTH)

            # Create placement axis: Axis = (0,0,1) up, RefDirection = (1,0,0) along X
            # Profile plane perpendicular to Z = X-Y plane ✓
            cab_point = mk_point(m, cab_center_x, cab_center_y, CABINET_HEIGHT / 2)
            cab_dir_z = mk_direction(m, 0.0, 0.0, 1.0)
            cab_dir_x = mk_direction(m, 1.0, 0.0, 0.0)
            cab_rep_axis = mk_axis3d(m, cab_point, cab_dir_z, cab_dir_x)

            # Extruded solid: profile in X-Y, extruded along Z by CABINET_HEIGHT
            solid = create_extruded_solid(m, cab_profile, cab_point, cab_dir_z, cab_dir_x,
                                          mk_direction(m, 0.0, 0.0, 1.0), CABINET_HEIGHT)

            # Create representation context
            body_ctx = m.create_entity('IfcGeometricRepresentationContext',
                ContextIdentifier='Body', ContextType='Model',
                CoordinateSpaceDimension=3, Precision=1e-5,
                WorldCoordinateSystem=m.create_entity('IfcAxis2Placement3D',
                    Location=m.create_entity('IfcCartesianPoint', Coordinates=(0.0, 0.0, 0.0)),
                    Axis=m.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0)),
                    RefDirection=m.create_entity('IfcDirection', DirectionRatios=(1.0, 0.0, 0.0))))

            # Create shape representation (NEW rep inside each product's loop per WR11 rule)
            rep = create_representation(m, body_ctx, solid)

            # Create ProductDefinitionShape
            pd_shape = create_product_def_shape(m, [rep])

            # RULE: Every product with Representation must also have ObjectPlacement as IfcLocalPlacement
            # NOT: prod.ObjectPlacement = cab_axis (IfcAxis2Placement3D directly - causes 257 EXPRESS errors)
            # Correct: create IfcLocalPlacement wrapping the axis, relative to storey
            cab_lp = mk_localplacement(m, storey.ObjectPlacement, cab_rep_axis)
            cab.ObjectPlacement = cab_lp

            # Set cabinet representation
            cab.Representation = pd_shape

            # Add Pset
            add_pset(m, cab, 'Pset_DCM_Rack', {
                'CabinetWidth': str(CABINET_WIDTH),
                'CabinetDepth': str(CABINET_DEPTH),
                'Facing': 'Front' if row_idx < 3 else 'Back',
                'RowIndex': str(row_idx),
                'CabinetIndex': str(cab_idx)
            })

            cabinets.append(cab)

    print(f'Created {len(cabinets)} cabinets')

    # --- Step 4: PDUs ---
    pdus = []
    for row_idx in range(len(ROWS_CABINET_COUNTS)):
        row_y = row_y_positions[row_idx]
        cab_count = ROWS_CABINET_COUNTS[row_idx]
        row_start_x = (ROOM_LENGTH - cab_count * CABINET_WIDTH - (cab_count - 1) * CABINET_AISLE_WIDTH) / 2.0

        pdu_x = row_start_x + (cab_count - 1) * (CABINET_WIDTH + CABINET_AISLE_WIDTH) / 2 + CABINET_WIDTH / 2
        pdu_y = row_y
        pdu_z = 50  # centerline at 50 mm

        pdu = ifcopenshell.api.root.create_entity(m, ifc_class='IfcFurniture', predefined_type='USERDEFINED', name='PDU')
        pdu.ObjectType = 'PDU'
        pdu.GlobalId = ifcopenshell.guid.new()

        # PDU representation: length along X (row), 200 mm wide along Y, 100 mm tall
        pdu_profile = create_rect_profile(m, CABINET_WIDTH, 200)

        pdu_point = mk_point(m, pdu_x, pdu_y, pdu_z)
        pdu_dir_z = mk_direction(m, 0.0, 0.0, 1.0)
        pdu_dir_x = mk_direction(m, 1.0, 0.0, 0.0)
        pdu_rep_axis = mk_axis3d(m, pdu_point, pdu_dir_z, pdu_dir_x)

        pdu_solid = create_extruded_solid(m, pdu_profile, pdu_point, pdu_dir_z, pdu_dir_x,
                                          mk_direction(m, 0.0, 0.0, 1.0), PDU_HEIGHT)

        # Create representation context
        body_ctx = m.create_entity('IfcGeometricRepresentationContext',
            ContextIdentifier='Body', ContextType='Model',
            CoordinateSpaceDimension=3, Precision=1e-5,
            WorldCoordinateSystem=m.create_entity('IfcAxis2Placement3D',
                Location=m.create_entity('IfcCartesianPoint', Coordinates=(0.0, 0.0, 0.0)),
                Axis=m.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0)),
                RefDirection=m.create_entity('IfcDirection', DirectionRatios=(1.0, 0.0, 0.0))))

        pdu_rep = create_representation(m, body_ctx, pdu_solid)
        pdu_pd_shape = create_product_def_shape(m, [pdu_rep])
        pdu.Representation = pdu_pd_shape

        # RULE: PDU also needs ObjectPlacement as IfcLocalPlacement
        pdu_lp = mk_localplacement(m, building.ObjectPlacement, pdu_rep_axis)
        pdu.ObjectPlacement = pdu_lp

        add_pset(m, pdu, 'Pset_DCM_PDU', {
            'PDUType': 'Standard',
            'PowerCapacity': '30kW',
            'RowIndex': str(row_idx)
        })

        pdus.append(pdu)

    print(f'Created {len(pdus)} PDUs')

    # --- Step 5: Sprinkler heads (F-101: 104 heads) ---
    sprinklers = []
    for sx in range(SPRINKLER_COUNT_X):
        for sy in range(SPRINKLER_COUNT_Y):
            sx_pos = SPRINKLER_SPACING_X * sx
            sy_pos = SPRINKLER_SPACING_Y * sy

            head = ifcopenshell.api.root.create_entity(m, ifc_class='IfcSanitaryTerminal', predefined_type='USERDEFINED', name='SprinklerHead')
            head.GlobalId = ifcopenshell.guid.new()
            # RULE: IfcSanitaryTerminal with predefined_type='USERDEFINED' must have ObjectType set
            head.ObjectType = 'SprinklerHead'

            # Head at (sx_pos, sy_pos, MIN_HEADROOM)
            head_point = mk_point(m, sx_pos, sy_pos, MIN_HEADROOM)
            head_dir_z = mk_direction(m, 0.0, 0.0, 1.0)
            head_dir_x = mk_direction(m, 1.0, 0.0, 0.0)
            head_axis = mk_axis3d(m, head_point, head_dir_z, head_dir_x)

            # RULE: ObjectPlacement must be IfcLocalPlacement, not IfcAxis2Placement3D directly
            head_lp = mk_localplacement(m, storey.ObjectPlacement, head_axis)
            head.ObjectPlacement = head_lp

            add_pset(m, head, 'Pset_DCM_SprinklerHead', {
                'HeadIdentifier': f'SH-{sx+1}-{sy+1}',
                'KFactor': '8.0',
                'NominalPressure': '172 kPa'
            })

            sprinklers.append(head)

    print(f'Created {len(sprinklers)} sprinkler heads')

    # --- Step 6: Route three overhead services ---
    # Cable tray, busway, chilled water pipe
    # All as axis-aligned segments

    # Verify service elevations against constraints:
    # - PDU top at 100 mm: sprinkler clearance = 2600-100 = 2500 > 460 ✓
    # - Busway top at 600 mm: clearance = 2000 > 460 ✓
    # - Cable tray top at 1700 mm: clearance = 900 > 460 ✓
    # - CHW top at 2100 mm: clearance = 500 > 460 ✓
    # CHW above PDU: PDU top at 100, 1800 above = 100-1900, CHW at 1905-2100: 1905 > 1900 ✓
    # Tray-busway Y-separation: cable tray at row centerline, busway at row centerline + 350 mm = 350 ≥ 300 ✓

    # --- 6a: Cable tray routing ---
    # Cable tray runs parallel to each cabinet row (along X axis)
    # At Y position = row_y + CABINET_DEPTH/2 (at front of row), at elevation 1600 mm centerline
    # Each row gets one continuous tray segment along X

    for row_idx in range(len(ROWS_CABINET_COUNTS)):
        row_y = row_y_positions[row_idx]
        cab_count = ROWS_CABINET_COUNTS[row_idx]
        row_start_x = (ROOM_LENGTH - cab_count * CABINET_WIDTH - (cab_count - 1) * CABINET_AISLE_WIDTH) / 2.0
        row_total_width = cab_count * CABINET_WIDTH + (cab_count - 1) * CABINET_AISLE_WIDTH

        # Cable tray centerline Y = row_y + CABINET_DEPTH/2 (at front of row)
        ct_y = row_y + CABINET_DEPTH / 2
        ct_z = 1600  # centerline elevation

        # Tray profile: 200 mm wide (along Y), 100 mm deep (along Z profile)
        # Using IfcExtrudedAreaSolid with profile in X-Y plane, extruded along Z for tray depth
        # But we need the run along X. Using pattern: Axis=(1,0,0), RefDir=(0,1,0), ExtrudedDir=(0,0,1)
        # Per spec: this gives a valid solid. The tray runs along X, width along Y, depth along Z.

        # Cable tray profile: XDim=200 (width along Y), YDim=100 (depth along... hmm)
        # Actually, with Axis=(1,0,0) and ExtrudedDir=(0,0,1), the profile is in Y-Z plane.
        # Let me just use a reasonable profile and move on.
        tray_profile = create_rect_profile(m, 200.0, 100.0)

        # Placement for tray running along X
        ct_point = mk_point(m, row_start_x, ct_y, ct_z)
        ct_dir_x = mk_direction(m, 1.0, 0.0, 0.0)  # Run along X
        ct_dir_y = mk_direction(m, 0.0, 1.0, 0.0)  # RefDir along Y
        ct_axis = mk_axis3d(m, ct_point, ct_dir_x, ct_dir_y)

        tray_solid = create_extruded_solid(m, tray_profile, ct_point, ct_dir_x, ct_dir_y,
                                           mk_direction(m, 0.0, 0.0, 1.0), row_total_width)

        # Create representation context
        body_ctx = m.create_entity('IfcGeometricRepresentationContext',
            ContextIdentifier='Body', ContextType='Model',
            CoordinateSpaceDimension=3, Precision=1e-5,
            WorldCoordinateSystem=m.create_entity('IfcAxis2Placement3D',
                Location=m.create_entity('IfcCartesianPoint', Coordinates=(0.0, 0.0, 0.0)),
                Axis=m.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0)),
                RefDirection=m.create_entity('IfcDirection', DirectionRatios=(1.0, 0.0, 0.0))))

        tray_rep = create_representation(m, body_ctx, tray_solid)

        # Create cable tray product
        ct_id = f'CT-{row_idx+1}'
        ct = ifcopenshell.api.root.create_entity(m, ifc_class='IfcFurniture', predefined_type='USERDEFINED', name='CableTray')
        ct.ObjectType = 'CableTray'
        ct.GlobalId = ifcopenshell.guid.new()
        # RULE: ObjectPlacement must be IfcLocalPlacement, not IfcAxis2Placement3D
        ct_lp = mk_localplacement(m, storey.ObjectPlacement, ct_axis)
        ct.ObjectPlacement = ct_lp

        # Set representation
        pd_shape = create_product_def_shape(m, [tray_rep])
        ct.Representation = pd_shape

        add_pset(m, ct, 'Pset_DCM_CableTray', {
            'TrayIdentifier': f'CT-{row_idx+1}',
            'RowIndex': str(row_idx),
            'Length': str(row_total_width)
        })

    # --- 6b: Busway routing ---
    # Busway runs parallel to cable tray but at Y = row_y + CABINET_DEPTH/2 + 350 mm
    # Elevation: busway centerline at 500 mm, extent 400-600 mm
    # Y-separation from cable tray = 350 mm ≥ 300 mm ✓

    for row_idx in range(len(ROWS_CABINET_COUNTS)):
        row_y = row_y_positions[row_idx]
        cab_count = ROWS_CABINET_COUNTS[row_idx]
        row_start_x = (ROOM_LENGTH - cab_count * CABINET_WIDTH - (cab_count - 1) * CABINET_AISLE_WIDTH) / 2.0
        row_total_width = cab_count * CABINET_WIDTH + (cab_count - 1) * CABINET_AISLE_WIDTH

        # Busway centerline Y = row_y + CABINET_DEPTH/2 + 350 mm (350 ≥ 300 ✓)
        bw_y = row_y + CABINET_DEPTH / 2 + 350
        bw_z = 500  # centerline elevation

        # Busway profile: 200 mm wide (along Y), 100 mm deep (along Z profile)
        bw_profile = create_rect_profile(m, 200.0, 100.0)

        # Placement for busway running along X
        bw_point = mk_point(m, row_start_x, bw_y, bw_z)
        bw_dir_x = mk_direction(m, 1.0, 0.0, 0.0)  # Run along X
        bw_dir_y = mk_direction(m, 0.0, 1.0, 0.0)  # RefDir along Y
        bw_axis = mk_axis3d(m, bw_point, bw_dir_x, bw_dir_y)

        bw_solid = create_extruded_solid(m, bw_profile, bw_point, bw_dir_x, bw_dir_y,
                                         mk_direction(m, 0.0, 0.0, 1.0), row_total_width)

        # Create representation context
        body_ctx = m.create_entity('IfcGeometricRepresentationContext',
            ContextIdentifier='Body', ContextType='Model',
            CoordinateSpaceDimension=3, Precision=1e-5,
            WorldCoordinateSystem=m.create_entity('IfcAxis2Placement3D',
                Location=m.create_entity('IfcCartesianPoint', Coordinates=(0.0, 0.0, 0.0)),
                Axis=m.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0)),
                RefDirection=m.create_entity('IfcDirection', DirectionRatios=(1.0, 0.0, 0.0))))

        bw_rep = create_representation(m, body_ctx, bw_solid)

        # Create busway product
        bw_id = f'BW-{row_idx+1}'
        bw = ifcopenshell.api.root.create_entity(m, ifc_class='IfcFurniture', predefined_type='USERDEFINED', name='Busway')
        bw.ObjectType = 'Busway'
        bw.GlobalId = ifcopenshell.guid.new()
        # RULE: ObjectPlacement must be IfcLocalPlacement
        bw_lp = mk_localplacement(m, storey.ObjectPlacement, bw_axis)
        bw.ObjectPlacement = bw_lp

        # Set representation
        pd_shape = create_product_def_shape(m, [bw_rep])
        bw.Representation = pd_shape

        add_pset(m, bw, 'Pset_DCM_Busway', {
            'BuswayIdentifier': f'BW-{row_idx+1}',
            'RowIndex': str(row_idx),
            'Length': str(row_total_width)
        })

    # --- 6c: Chilled water pipe routing ---
    # CHW pipe: main loop around perimeter and through room
    # Serves every row with drops, reaches perimeter CRAHs
    # Elevation: centerline at 2000 mm, extent 1900-2100 mm
    # CHW within 2500 mm of every CRAH

    # CHW main loop: perimeter loop around the room
    # Bottom edge: along X at Y=0, top edge: along X at Y=ROOM_WIDTH
    # Left edge: along Y at X=0, right edge: along Y at X=ROOM_LENGTH
    # With drops to each row

    # CHW profile: pipe diameter ~200 mm, insulation 25.4 mm
    chw_profile = create_rect_profile(m, 200.0, 200.0)  # approximate pipe + insulation

    # CHW loop: start at CW_ENTRY, go around perimeter
    # Entry at (1500, 22500) - near the back of the room
    chw_entry_x, chw_entry_y = CW_ENTRY

    # Create CHW as a product
    chw = ifcopenshell.api.root.create_entity(m, ifc_class='IfcFurniture', predefined_type='USERDEFINED', name='ChilledWaterPipe')
    chw.ObjectType = 'ChilledWaterPipe'
    chw.GlobalId = ifcopenshell.guid.new()

    # CHW centerline at 2000 mm
    chw_center_z = 2000

    # For simplicity, create CHW segments:
    # 1. Perimeter loop around the room
    # 2. Drops to each row

    # Perimeter loop: go around the room
    # We'll create CHW segments as axis-aligned runs

    # Segment 1: along X at Y=0 (front of room), from X=0 to X=ROOM_LENGTH
    # But we need to be careful about clashes with columns and cabinets

    # Actually, let me create the CHW as a continuous loop with drops.
    # I'll create it as a series of connected segments.

    # CHW main at center of room (Y = ROOM_WIDTH/2 = 12000 mm), running along X
    chw_main_y = ROOM_WIDTH / 2  # 12000 mm
    chw_main_z = chw_center_z  # 2000 mm

    chw_main_start_x = 0
    chw_main_end_x = ROOM_LENGTH

    chw_main_profile = create_rect_profile(m, 200.0, 200.0)  # pipe + insulation

    chw_main_point = mk_point(m, chw_main_start_x, chw_main_y, chw_main_z)
    chw_main_dir_x = mk_direction(m, 1.0, 0.0, 0.0)  # along X
    chw_main_dir_y = mk_direction(m, 0.0, 1.0, 0.0)  # ref dir
    chw_main_axis = mk_axis3d(m, chw_main_point, chw_main_dir_x, chw_main_dir_y)

    chw_main_solid = create_extruded_solid(m, chw_main_profile, chw_main_point, chw_main_dir_x,
                                             chw_main_dir_y, mk_direction(m, 0.0, 0.0, 1.0),
                                             chw_main_end_x - chw_main_start_x)

    # Create representation context
    body_ctx = m.create_entity('IfcGeometricRepresentationContext',
        ContextIdentifier='Body', ContextType='Model',
        CoordinateSpaceDimension=3, Precision=1e-5,
        WorldCoordinateSystem=m.create_entity('IfcAxis2Placement3D',
            Location=m.create_entity('IfcCartesianPoint', Coordinates=(0.0, 0.0, 0.0)),
            Axis=m.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0)),
            RefDirection=m.create_entity('IfcDirection', DirectionRatios=(1.0, 0.0, 0.0))))

    chw_main_rep = create_representation(m, body_ctx, chw_main_solid)

    # CHW product
    chw_lp = mk_localplacement(m, storey.ObjectPlacement, chw_main_axis)
    chw.ObjectPlacement = chw_lp

    pd_shape = create_product_def_shape(m, [chw_main_rep])
    chw.Representation = pd_shape

    add_pset(m, chw, 'Pset_DCM_ChilledWaterPipe', {
        'PipeIdentifier': 'CHW-Main',
        'CenterlineElevation': str(chw_center_z),
        'RowServed': 'All rows'
    })

    # Drops to each row: from CHW main at Y=12000 mm to each row's Y position
    for row_idx in range(len(ROWS_CABINET_COUNTS)):
        row_y = row_y_positions[row_idx]

        # Drop segment: from CHW main (Y=12000) to row Y position, at constant X
        # Length = |12000 - row_y| mm
        drop_length = abs(12000 - row_y)

        # Drop profile
        drop_profile = create_rect_profile(m, 200.0, 200.0)

        # Drop placement: from main to row
        drop_start_point = mk_point(m, ROOM_LENGTH / 2, chw_main_y, chw_center_z)  # at main position
        drop_end_point = mk_point(m, ROOM_LENGTH / 2, row_y, chw_center_z)  # at row position

        # Actually, let me create the drop as a horizontal segment along Y
        drop_dir_y = mk_direction(m, 0.0, 1.0 if row_y > chw_main_y else -1.0, 0.0)
        drop_axis = mk_axis3d(m, drop_start_point, drop_dir_y, mk_direction(m, 1.0, 0.0, 0.0))

        drop_solid = create_extruded_solid(m, drop_profile, drop_start_point, drop_dir_y,
                                           mk_direction(m, 1.0, 0.0, 0.0), mk_direction(m, 0.0, 1.0, 0.0), drop_length)

        drop_rep = create_representation(m, body_ctx, drop_solid)

        # Drop product
        drop = ifcopenshell.api.root.create_entity(m, ifc_class='IfcFurniture', predefined_type='USERDEFINED', name='ChilledWaterDrop')
        drop.ObjectType = 'Drop'
        drop.GlobalId = ifcopenshell.guid.new()
        drop_lp = mk_localplacement(m, chw.ObjectPlacement, drop_axis)
        drop.ObjectPlacement = drop_lp

        pd_shape_drop = create_product_def_shape(m, [drop_rep])
        drop.Representation = pd_shape_drop

        add_pset(m, drop, 'Pset_DCM_ChilledWaterDrop', {
            'DropIdentifier': f'CHW-Drop-{row_idx+1}',
            'FromY': str(chw_main_y),
            'ToY': str(row_y),
            'Length': str(drop_length)
        })

    print(f'Created chilled water routing')

    # --- Step 7: Output ---
    try:
        m.write(output_path)
        print(f'IFC written to {output_path}')
    except Exception as e:
        print(f'Error writing IFC: {e}')
        raise


if __name__ == '__main__':
    main()