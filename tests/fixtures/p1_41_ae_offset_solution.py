#!/usr/bin/env python3
import sys
import ifcopenshell, ifcopenshell.api, ifcopenshell.api.root, ifcopenshell.api.unit, ifcopenshell.guid
from ifcopenshell.api.pset import add_pset, edit_pset
import ifcopenshell.api.aggregate
import ifcopenshell.api.spatial

# Constants
ROOM_X = 27000.0
ROOM_Y = 24000.0
GRID = 7200.0
CAB_WIDTH = 1200.0
CAB_DEPTH = 1000.0
CAB_HEIGHT = 2200.0
CABINETS_PER_ROW = [20, 18, 20, 18, 18]
CABINET_ROWS = 5
PERIM_Y_CLEARANCE = 2000.0
INTER_ROW_AISLE = 4000.0

cab_row_centers_y = []
for i in range(CABINET_ROWS):
    y_center = PERIM_Y_CLEARANCE + (CAB_DEPTH / 2.0) + i * (CAB_DEPTH + INTER_ROW_AISLE)
    cab_row_centers_y.append(y_center)
cross_aisle_y_positions = cab_row_centers_y
perimeter_crah_y_front = PERIM_Y_CLEARANCE - 500.0
perimeter_crah_y_back = ROOM_Y - PERIM_Y_CLEARANCE + 500.0
row_crah_y_positions = []
for i in range(CABINET_ROWS + 1):
    if i == 0:
        y = perimeter_crah_y_front
    elif i == CABINET_ROWS:
        y = perimeter_crah_y_back
    else:
        y = PERIM_Y_CLEARANCE + (i - 0.5) * (CAB_DEPTH + INTER_ROW_AISLE)
    row_crah_y_positions.append(y)
col_positions_x = [i * GRID for i in range(5)]
col_positions_y = [i * GRID for i in range(4)]
cab_grid_x_centers = [3600.0, 10800.0, 18000.0, 24300.0]
SERVICE_TRAY_ELEVATION = 3000.0
SERVICE_BUSWAY_ELEVATION = 3000.0
SERVICE_CHW_ELEVATION = 3000.0
SPRINKLER_DEFLECTOR_ELEVATION = 4200.0
SPRINKLER_CLEARANCE_BELOW = 460.0
PDU_WIDTH = 2000.0
PDU_DEPTH = 800.0
PDU_HEIGHT = 200.0
PDU_MARGIN_BELOW_CHW = 500.0

def mkaabb(m, x, y, z, ax, ay, az, rx, ry, rz):
    return m.create_entity('IfcAxis2Placement3D',
        Location=m.create_entity('IfcCartesianPoint', Coordinates=(float(x), float(y), float(z))),
        Axis=m.create_entity('IfcDirection', DirectionRatios=(float(ax), float(ay), float(az))),
        RefDirection=m.create_entity('IfcDirection', DirectionRatios=(float(rx), float(ry), float(rz))))

def mklp(m, rel_to, axis=None):
    return m.create_entity('IfcLocalPlacement', PlacementRelTo=rel_to, RelativePlacement=axis)

def add_pset_real(m, obj, pset_name, prop_name, prop_value):
    pset = ifcopenshell.api.pset.add_pset(m, product=obj, name=pset_name)
    ifcopenshell.api.pset.edit_pset(m, pset=pset, properties={prop_name: prop_value})

def add_pset_string(m, obj, pset_name, prop_name, prop_value):
    pset = ifcopenshell.api.pset.add_pset(m, product=obj, name=pset_name)
    ifcopenshell.api.pset.edit_pset(m, pset=pset, properties={prop_name: prop_value})

def add_cable_tray(m, start_x, start_y, end_x, end_y, elevation, storey):
    tray_width = 100.0
    tray_depth = 75.0
    nx = end_x - start_x
    ny = end_y - start_y
    tray_length = (nx**2 + ny**2)**0.5 if (nx**2 + ny**2) > 0 else 0.0
    if tray_length < 0.01:
        return None
    profile = m.create_entity('IfcRectangleProfileDef', ProfileType='AREA', XDim=float(tray_width), YDim=float(tray_depth))
    if abs(nx) > abs(ny):
        ex_dir = m.create_entity('IfcDirection', DirectionRatios=(1.0, 0.0, 0.0))
        position = mkaabb(m, start_x + nx/2, start_y + ny/2, elevation, 0.0, 1.0, 0.0, 1.0, 0.0, 0.0)
    else:
        ex_dir = m.create_entity('IfcDirection', DirectionRatios=(0.0, 1.0, 0.0))
        position = mkaabb(m, start_x + nx/2, start_y + ny/2, elevation, 0.0, 1.0, 0.0, 0.0, 1.0, 0.0)
    solid = m.create_entity('IfcExtrudedAreaSolid', SweptArea=profile, Position=position,
        ExtrudedDirection=ex_dir, Depth=float(tray_length))
    body_ctx = m.by_type('IfcGeometricRepresentationContext')
    if not body_ctx:
        body_ctx = m.create_entity('IfcGeometricRepresentationContext',
            ContextIdentifier='Body', ContextType='Model',
            CoordinateSpaceDimension=3, Precision=1e-5)
    if isinstance(body_ctx, list):
        body_ctx = body_ctx[0]
    if isinstance(body_ctx, list):
        body_ctx = body_ctx[0]
    rep = m.create_entity('IfcShapeRepresentation', ContextOfItems=body_ctx, RepresentationIdentifier='Body',
        RepresentationType='SweptSolid', Items=[solid])
    prod_shape = m.create_entity('IfcProductDefinitionShape', Representations=[rep])
    tray = m.create_entity('IfcFurniture', GlobalId=ifcopenshell.guid.new(), Name='CableTray_%s_%s' % (start_x, end_x),
        PredefinedType='USERDEFINED')
    tray.ObjectType = 'CableTray'
    tray_lp = mklp(m, storey.ObjectPlacement, mkaabb(m, 0, 0, 0, 0, 0, 1, 1, 0, 0))
    tray.ObjectPlacement = tray_lp
    tray.Representation = prod_shape
    add_pset_real(m, tray, 'Pset_DCM_CableTray', 'Elevation', elevation)
    add_pset_real(m, tray, 'Pset_DCM_CableTray', 'Length', tray_length)
    add_pset_real(m, tray, 'Pset_DCM_CableTray', 'Width', tray_width)
    add_pset_real(m, tray, 'Pset_DCM_CableTray', 'Depth', tray_depth)
    ifcopenshell.api.spatial.assign_container(m, products=[tray], relating_structure=storey)
    return tray

def add_busway(m, start_x, start_y, end_x, end_y, elevation, storey):
    busway_width = 200.0
    busway_depth = 100.0
    dir_x = end_x - start_x
    dir_y = end_y - start_y
    length = (dir_x**2 + dir_y**2)**0.5
    if length < 0.01:
        return None
    profile = m.create_entity('IfcRectangleProfileDef', ProfileType='AREA', XDim=float(busway_width), YDim=float(busway_depth))
    if abs(dir_x) > abs(dir_y):
        ex_dir = m.create_entity('IfcDirection', DirectionRatios=(1.0, 0.0, 0.0))
        position = mkaabb(m, start_x + dir_x/2, start_y + dir_y/2, elevation, 0.0, 1.0, 0.0, 0.0, 1.0, 0.0)
    else:
        ex_dir = m.create_entity('IfcDirection', DirectionRatios=(0.0, 1.0, 0.0))
        position = mkaabb(m, start_x + dir_x/2, start_y + dir_y/2, elevation, 0.0, 1.0, 0.0, 0.0, 1.0, 0.0)
    solid = m.create_entity('IfcExtrudedAreaSolid', SweptArea=profile, Position=position,
        ExtrudedDirection=ex_dir, Depth=float(length))
    body_ctx = m.by_type('IfcGeometricRepresentationContext')
    if not body_ctx:
        body_ctx = m.create_entity('IfcGeometricRepresentationContext',
            ContextIdentifier='Body', ContextType='Model',
            CoordinateSpaceDimension=3, Precision=1e-5)
    if isinstance(body_ctx, list):
        body_ctx = body_ctx[0]
    if isinstance(body_ctx, list):
        body_ctx = body_ctx[0]
    rep = m.create_entity('IfcShapeRepresentation', ContextOfItems=body_ctx, RepresentationIdentifier='Body',
        RepresentationType='SweptSolid', Items=[solid])
    prod_shape = m.create_entity('IfcProductDefinitionShape', Representations=[rep])
    busway = m.create_entity('IfcFurniture', GlobalId=ifcopenshell.guid.new(), Name='Busway_%s_%s' % (start_x, end_x),
        PredefinedType='USERDEFINED')
    busway.ObjectType = 'Busway'
    busway_lp = mklp(m, storey.ObjectPlacement, mkaabb(m, 0, 0, 0, 0, 0, 1, 1, 0, 0))
    busway.ObjectPlacement = busway_lp
    busway.Representation = prod_shape
    add_pset_real(m, busway, 'Pset_DCM_Busway', 'Elevation', elevation)
    add_pset_real(m, busway, 'Pset_DCM_Busway', 'Length', length)
    add_pset_real(m, busway, 'Pset_DCM_Busway', 'Width', busway_width)
    add_pset_real(m, busway, 'Pset_DCM_Busway', 'Depth', busway_depth)
    ifcopenshell.api.spatial.assign_container(m, products=[busway], relating_structure=storey)
    return busway

def add_chw_pipe(m, start_x, start_y, end_x, end_y, elevation, storey):
    pipe_od_total = 139.7
    dir_x = end_x - start_x
    dir_y = end_y - start_y
    length = (dir_x**2 + dir_y**2)**0.5
    if length < 0.01:
        return None
    profile = m.create_entity('IfcRectangleProfileDef', ProfileType='AREA', XDim=float(pipe_od_total), YDim=float(pipe_od_total))
    if abs(dir_x) > abs(dir_y):
        ex_dir = m.create_entity('IfcDirection', DirectionRatios=(1.0, 0.0, 0.0))
        position = mkaabb(m, start_x + dir_x/2, start_y + dir_y/2, elevation, 0.0, 1.0, 0.0, 0.0, 1.0, 0.0)
    else:
        ex_dir = m.create_entity('IfcDirection', DirectionRatios=(0.0, 1.0, 0.0))
        position = mkaabb(m, start_x + dir_x/2, start_y + dir_y/2, elevation, 0.0, 1.0, 0.0, 0.0, 1.0, 0.0)
    solid = m.create_entity('IfcExtrudedAreaSolid', SweptArea=profile, Position=position,
        ExtrudedDirection=ex_dir, Depth=float(length))
    body_ctx = m.by_type('IfcGeometricRepresentationContext')
    if not body_ctx:
        body_ctx = m.create_entity('IfcGeometricRepresentationContext',
            ContextIdentifier='Body', ContextType='Model',
            CoordinateSpaceDimension=3, Precision=1e-5)
    if isinstance(body_ctx, list):
        body_ctx = body_ctx[0]
    if isinstance(body_ctx, list):
        body_ctx = body_ctx[0]
    rep = m.create_entity('IfcShapeRepresentation', ContextOfItems=body_ctx, RepresentationIdentifier='Body',
        RepresentationType='SweptSolid', Items=[solid])
    prod_shape = m.create_entity('IfcProductDefinitionShape', Representations=[rep])
    chw = m.create_entity('IfcPipeSegment', GlobalId=ifcopenshell.guid.new(), Name='CHW_%s_%s' % (start_x, end_x),
        PredefinedType='USERDEFINED')
    chw.ObjectType = 'ChilledWater'
    chw_lp = mklp(m, storey.ObjectPlacement, mkaabb(m, 0, 0, 0, 0, 0, 1, 1, 0, 0))
    chw.ObjectPlacement = chw_lp
    chw.Representation = prod_shape
    add_pset_real(m, chw, 'Pset_DCM_ChilledWater', 'Elevation', elevation)
    add_pset_real(m, chw, 'Pset_DCM_ChilledWater', 'Length', length)
    add_pset_real(m, chw, 'Pset_DCM_ChilledWater', 'PipeOD', pipe_od_total)
    add_pset_real(m, chw, 'Pset_DCM_ChilledWater', 'InsulationThickness', 25.4)
    ifcopenshell.api.spatial.assign_container(m, products=[chw], relating_structure=storey)
    return chw

def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else '/app/files/dc_model__hall_seed005_d100__mep_routing/output/model.ifc'
    m = ifcopenshell.file(schema='IFC4')
    
    # Create project hierarchy FIRST
    proj = ifcopenshell.api.root.create_entity(m, ifc_class='IfcProject', name='Data Hall')
    proj.GlobalId = ifcopenshell.guid.new()
    
    site = ifcopenshell.api.root.create_entity(m, ifc_class='IfcSite', name='Site')
    site.GlobalId = ifcopenshell.guid.new()
    ifcopenshell.api.aggregate.assign_object(m, products=[site], relating_object=proj)
    
    building = ifcopenshell.api.root.create_entity(m, ifc_class='IfcBuilding', name='Data Hall Building')
    building.GlobalId = ifcopenshell.guid.new()
    ifcopenshell.api.aggregate.assign_object(m, products=[building], relating_object=site)
    
    # Assign units AFTER project exists
    ifcopenshell.api.unit.assign_unit(m, length={'is_metric': True, 'raw': 'MILLIMETRE'},
        area={'is_metric': True, 'raw': 'SQUARE_METRE'},
        volume={'is_metric': True, 'raw': 'CUBIC_METRE'})
    
    # Create storey
    axis = mkaabb(m, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0)
    building_lp = mklp(m, None, mkaabb(m, 0, 0, 0, 0, 0, 1, 1, 0, 0))
    building.ObjectPlacement = building_lp
    storey = ifcopenshell.api.root.create_entity(m, ifc_class='IfcBuildingStorey', name='Level 0')
    storey.Elevation = 0.0
    storey_lp = mklp(m, building.ObjectPlacement, mkaabb(m, 0, 0, 0, 0, 0, 1, 1, 0, 0))
    storey.ObjectPlacement = storey_lp
    storey.GlobalId = ifcopenshell.guid.new()
    ifcopenshell.api.aggregate.assign_object(m, products=[storey], relating_object=building)
    
    # Columns
    columns = []
    for cx in col_positions_x:
        for cy in col_positions_y:
            col = m.create_entity('IfcColumn', GlobalId=ifcopenshell.guid.new(), Name='Column_%s_%s' % (cx, cy),
                PredefinedType='COLUMN')
            col.ObjectType = 'Structural'
            col_height = 2600.0 + 500.0
            col_lp = mklp(m, storey.ObjectPlacement, mkaabb(m, cx, cy, 0.0, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0))
            col.ObjectPlacement = col_lp
            add_pset_real(m, col, 'Pset_DCM_Column', 'ColumnId', float(cx) + float(cy)/1000.0)
            add_pset_real(m, col, 'Pset_DCM_Column', 'Width', GRID)
            add_pset_real(m, col, 'Pset_DCM_Column', 'Depth', GRID)
            add_pset_real(m, col, 'Pset_DCM_Column', 'Height', col_height)
            ifcopenshell.api.spatial.assign_container(m, products=[col], relating_structure=storey)
            columns.append(col)
    
    # Cabinets
    cabinets = []
    row_start_x = (ROOM_X - CABINETS_PER_ROW[0] * CAB_WIDTH) / 2.0
    for row_idx in range(CABINET_ROWS):
        count = CABINETS_PER_ROW[row_idx]
        row_center_y = cab_row_centers_y[row_idx]
        row_width = count * CAB_WIDTH
        row_start_x = (ROOM_X - row_width) / 2.0
        for cab_idx in range(count):
            cab_x = row_start_x + cab_idx * CAB_WIDTH + CAB_WIDTH / 2.0
            cab_y = row_center_y
            if cab_x < ROOM_X / 2.0:
                facing_x = 1.0
            else:
                facing_x = -1.0
            cabinet = m.create_entity('IfcFurniture', GlobalId=ifcopenshell.guid.new(), Name='Cabinet_%s_%s' % (row_idx+1, cab_idx+1),
                PredefinedType='USERDEFINED')
            cabinet.ObjectType = 'Rack'
            cab_lp = mklp(m, storey.ObjectPlacement, mkaabb(m, cab_x, cab_y, CAB_HEIGHT / 2.0, facing_x, 0.0, 0.0, 0.0, 1.0, 0.0))
            cabinet.ObjectPlacement = cab_lp
            add_pset_string(m, cabinet, 'Pset_DCM_Rack', 'RackId', 'R-%02d-%02d' % (row_idx+1, cab_idx+1))
            add_pset_string(m, cabinet, 'Pset_DCM_Rack', 'Facing', 'North' if facing_x > 0 else 'South')
            add_pset_real(m, cabinet, 'Pset_DCM_Rack', 'Width', CAB_WIDTH)
            add_pset_real(m, cabinet, 'Pset_DCM_Rack', 'Depth', CAB_DEPTH)
            add_pset_real(m, cabinet, 'Pset_DCM_Rack', 'Height', CAB_HEIGHT)
            ifcopenshell.api.spatial.assign_container(m, products=[cabinet], relating_structure=storey)
            cabinets.append(cabinet)
    
    # PDUs
    pdu_positions = []
    for row_idx in range(CABINET_ROWS):
        row_center_y = cab_row_centers_y[row_idx]
        for bay_idx, bay_center_x in enumerate(cab_grid_x_centers):
            pdu_x = bay_center_x
            pdu_y = row_center_y
            pdu = m.create_entity('IfcFurniture', GlobalId=ifcopenshell.guid.new(), Name='PDU_R%s_Bay%s' % (row_idx+1, bay_idx+1),
                PredefinedType='USERDEFINED')
            pdu.ObjectType = 'PDU'
            pdu_lp = mklp(m, storey.ObjectPlacement, mkaabb(m, pdu_x, pdu_y, PDU_HEIGHT / 2.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0))
            pdu.ObjectPlacement = pdu_lp
            add_pset_real(m, pdu, 'Pset_DCM_PDU', 'Width', PDU_WIDTH)
            add_pset_real(m, pdu, 'Pset_DCM_PDU', 'Depth', PDU_DEPTH)
            add_pset_real(m, pdu, 'Pset_DCM_PDU', 'Height', PDU_HEIGHT)
            add_pset_real(m, pdu, 'Pset_DCM_PDU', 'ClearanceBelowCHW', PDU_MARGIN_BELOW_CHW)
            ifcopenshell.api.spatial.assign_container(m, products=[pdu], relating_structure=storey)
            pdu_positions.append(pdu)
    
    # Sprinkler heads
    sprinkler_positions = []
    sx = 600.0
    while sx < ROOM_X - 600.0:
        sy = 600.0
        while sy < ROOM_Y - 600.0:
            sprinkler_positions.append((sx, sy))
            sy += 1200.0
        sx += 1200.0
    sprinkler_positions = sprinkler_positions[:104]
    sprinkler_heads = []
    for sx, sy in sprinkler_positions:
        head = m.create_entity('IfcSanitaryTerminal', GlobalId=ifcopenshell.guid.new(), Name='Sprinkler_%s_%s' % (sx, sy))
        head.ObjectType = 'Head'
        head_lp = mklp(m, storey.ObjectPlacement, mkaabb(m, sx, sy, SPRINKLER_DEFLECTOR_ELEVATION, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0))
        head.ObjectPlacement = head_lp
        add_pset_real(m, head, 'Pset_DCM_SprinklerHead', 'XCoordinate', sx)
        add_pset_real(m, head, 'Pset_DCM_SprinklerHead', 'YCoordinate', sy)
        add_pset_real(m, head, 'Pset_DCM_SprinklerHead', 'Deflector elevation', SPRINKLER_DEFLECTOR_ELEVATION)
        add_pset_real(m, head, 'Pset_DCM_SprinklerHead', 'Clearance below', SPRINKLER_CLEARANCE_BELOW)
        ifcopenshell.api.spatial.assign_container(m, products=[head], relating_structure=storey)
        sprinkler_heads.append(head)
    
    # Cable tray segments
    cable_tray_segments = []
    for row_idx in range(CABINET_ROWS):
        row_center_y = cab_row_centers_y[row_idx]
        row_width = CABINETS_PER_ROW[row_idx] * CAB_WIDTH
        row_start_x = (ROOM_X - row_width) / 2.0
        seg = add_cable_tray(m, row_start_x, row_center_y,
            row_start_x + row_width, row_center_y,
            SERVICE_TRAY_ELEVATION, storey)
        if seg:
            cable_tray_segments.append(seg)
    
    # Busway segments
    busway_segments = []
    for row_idx in range(CABINET_ROWS):
        row_center_y = cab_row_centers_y[row_idx]
        seg = add_busway(m, 100.0, row_center_y, ROOM_X - 100.0, row_center_y,
            SERVICE_BUSWAY_ELEVATION, storey)
        if seg:
            busway_segments.append(seg)
    
    # CHW segments
    chw_segments = []
    for cry in row_crah_y_positions:
        seg = add_chw_pipe(m, 100.0, cry, ROOM_X - 100.0, cry,
            SERVICE_CHW_ELEVATION, storey)
        if seg:
            chw_segments.append(seg)
    seg = add_chw_pipe(m, 100.0, -100.0, ROOM_X - 100.0, -100.0,
                        SERVICE_CHW_ELEVATION, storey)
    if seg:
        chw_segments.append(seg)
    seg = add_chw_pipe(m, 100.0, ROOM_Y + 100.0, ROOM_X - 100.0, ROOM_Y + 100.0,
                        SERVICE_CHW_ELEVATION, storey)
    if seg:
        chw_segments.append(seg)
    
    m.write(out_path)
    print('IFC model written to', out_path)
    print('Cabinets:', len(cabinets), 'Columns:', len(columns), 'PDUs:', len(pdu_positions),
          'Sprinkler heads:', len(sprinkler_heads))
    print('Cable tray segments:', len(cable_tray_segments), 'Busway segments:', len(busway_segments),
          'CHW segments:', len(chw_segments))

if __name__ == '__main__':
    main()
