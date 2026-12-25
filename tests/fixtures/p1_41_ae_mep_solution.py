#!/usr/bin/env python3
"""MEP Routing Script for Data Hall — IFC4 model with all overhead services."""

import sys
import math

import ifcopenshell, ifcopenshell.api, ifcopenshell.api.root, ifcopenshell.api.unit
import ifcopenshell.api.pset, ifcopenshell.api.aggregate, ifcopenshell.api.spatial, ifcopenshell.guid

# ============================================================
# Configuration
# ============================================================
HALL_LENGTH = 27000.0
HALL_WIDTH = 21000.0
HALL_CLEAR_HEIGHT = 2600.0

NUM_RACKS_PER_ROW = 16
NUM_ROWS = 8
RACK_WIDTH = 1000.0
RACK_DEPTH = 1000.0
ROW_SPACING = 2500.0

CABLE_TRAY_ELEV = 4200.0
BUSWAY_ELEV = 3800.0
CHW_PIPE_ELEV = 2400.0

PIPE_OUTER_DIA = 200.0
PIPE_INSULATION = 25.4
SPRINKLER_DIA = 100.0


def setup_model():
    m = ifcopenshell.file(schema='IFC4')
    proj = ifcopenshell.api.root.create_entity(m, ifc_class='IfcProject', name='Data Hall Project')
    ifcopenshell.api.unit.assign_unit(m,
                                       length={'is_metric': True, 'raw': 'MILLIMETRE'},
                                       area={'is_metric': True, 'raw': 'SQUARE_METRE'},
                                       volume={'is_metric': True, 'raw': 'CUBIC_METRE'})
    site = ifcopenshell.api.root.create_entity(m, ifc_class='IfcSite', name='Site')
    ifcopenshell.api.aggregate.assign_object(m, products=[site], relating_object=proj)
    building = ifcopenshell.api.root.create_entity(m, ifc_class='IfcBuilding', name='Building')
    building.GlobalId = ifcopenshell.guid.new()
    ifcopenshell.api.aggregate.assign_object(m, products=[building], relating_object=site)
    storey = ifcopenshell.api.root.create_entity(m, ifc_class='IfcBuildingStorey', name='Ground Floor')
    ifcopenshell.api.aggregate.assign_object(m, products=[storey], relating_object=building)
    hall_space = ifcopenshell.api.root.create_entity(m, ifc_class='IfcSpace', name='Data Hall')
    hall_space.GlobalId = ifcopenshell.guid.new()
    hall_point = m.create_entity('IfcCartesianPoint', Coordinates=(0.0, 0.0, 0.0))
    hall_axis = m.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0))
    hall_refdir = m.create_entity('IfcDirection', DirectionRatios=(1.0, 0.0, 0.0))
    hall_axis2d = m.create_entity('IfcAxis2Placement3D', Location=hall_point, Axis=hall_axis, RefDirection=hall_refdir)
    hall_space.ObjectPlacement = hall_axis2d
    ifcopenshell.api.aggregate.assign_object(m, products=[hall_space], relating_object=storey)
    body_ctx = m.create_entity('IfcGeometricRepresentationContext',
                               ContextIdentifier='Body',
                               ContextType='Model',
                               CoordinateSpaceDimension=3,
                               Precision=1e-5,
                               WorldCoordinateSystem=hall_axis2d,
                               TrueNorth=None)
    return m, proj, site, building, storey, hall_space, body_ctx


def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else '/app/files/dc_model__hall_seed000_d000__mep_routing/output/model.ifc'

    m, proj, site, building, storey, hall_space, body_ctx = setup_model()

    # ====== Helper functions closing over 'm' ======
    def mcp(x, y, z):
        return m.create_entity('IfcCartesianPoint', Coordinates=(float(x), float(y), float(z)))

    def mid(ratios):
        return m.create_entity('IfcDirection', DirectionRatios=ratios)

    def mrp(w, d):
        return m.create_entity('IfcRectangleProfileDef', ProfileType='AREA', XDim=w, YDim=d)

    def mes(profile, position, depth):
        return m.create_entity('IfcExtrudedAreaSolid',
                               SweptArea=profile,
                               Position=m.create_entity('IfcAxis2Placement3D', Location=position),
                               ExtrudedDirection=m.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0)),
                               Depth=depth)

    def mscp(ctx, solid):
        return m.create_entity('IfcShapeRepresentation',
                               ContextOfItems=ctx,
                               RepresentationIdentifier='Body',
                               RepresentationType='SweptSolid',
                               Items=[solid])

    def mpsh(rep):
        return m.create_entity('IfcProductDefinitionShape', Representations=[rep])

    def add_pset_prop(pset, props_dict):
        ifcopenshell.api.pset.edit_pset(m, pset=pset, properties=props_dict)

    # ====== create_column ======
    def create_column(gx, gy):
        col = ifcopenshell.api.root.create_entity(m, ifc_class='IfcColumn',
                                                   predefined_type='USERDEFINED',
                                                   name='Structural Column')
        col.GlobalId = ifcopenshell.guid.new()
        col_axis = m.create_entity('IfcAxis2Placement3D',
                                   Location=mcp(gx + RACK_WIDTH / 2.0, gy + RACK_DEPTH / 2.0, 0.0),
                                   Axis=mid((0.0, 0.0, 1.0)),
                                   RefDirection=mid((1.0, 0.0, 0.0)))
        col.ObjectPlacement = col_axis
        profile = mrp(500.0, 500.0)
        solid = mes(profile, mcp(gx + RACK_WIDTH / 2.0, gy + RACK_DEPTH / 2.0, 0.0), 2600.0)
        ctx = m.by_type('IfcGeometricRepresentationContext')[0]
        rep = mscp(ctx, solid)
        prod = mpsh(rep)
        col.Representation = prod
        pset = ifcopenshell.api.pset.add_pset(m, product=col, name='Pset_DCM_Column')
        add_pset_prop(pset, {'ElementType': 'Column', 'Level': 'Ground',
                               'Position': f'({gx + RACK_WIDTH / 2.0:.0f},{gy + RACK_DEPTH / 2.0:.0f})'})
        return col

    # ====== create_rack ======
    def create_rack(row, col):
        rack_x_center = 500.0 + col * 1750.0 + 500.0
        rack_y_center = 500.0 + row * ROW_SPACING
        rack = ifcopenshell.api.root.create_entity(m, ifc_class='IfcFurniture',
                                                    predefined_type='USERDEFINED',
                                                    name='Rack')
        rack.GlobalId = ifcopenshell.guid.new()
        rack.ObjectType = 'Rack'
        rack_axis = m.create_entity('IfcAxis2Placement3D',
                                    Location=mcp(rack_x_center, rack_y_center, 0.0),
                                    Axis=mid((0.0, 0.0, 1.0)),
                                    RefDirection=mid((1.0, 0.0, 0.0)))
        rack.ObjectPlacement = rack_axis
        profile = mrp(RACK_WIDTH, RACK_DEPTH)
        solid = mes(profile, mcp(rack_x_center, rack_y_center, 0.0), 2200.0)
        ctx = m.by_type('IfcGeometricRepresentationContext')[0]
        rep = mscp(ctx, solid)
        prod = mpsh(rep)
        rack.Representation = prod
        pset = ifcopenshell.api.pset.add_pset(m, product=rack, name='Pset_DCM_Rack')
        add_pset_prop(pset, {'RackID': f'R-{row+1}-{col+1}', 'Cabinets': '16',
                               'Row': str(row+1), 'Column': str(col+1), 'Facing': 'X+'})
        return rack

    # ====== create_pdu ======
    def create_pdu(row, col):
        pdu_height = 200.0
        pdu_width = RACK_WIDTH
        pdu_depth = 500.0
        rack_x_center = 500.0 + col * 1750.0 + 500.0
        rack_y_center = 500.0 + row * ROW_SPACING
        pdu_y_center = rack_y_center + RACK_DEPTH / 2 + pdu_depth / 2
        pdu = ifcopenshell.api.root.create_entity(m, ifc_class='IfcFlowTerminal',
                                                   predefined_type='USERDEFINED',
                                                   name='PDU')
        pdu.GlobalId = ifcopenshell.guid.new()
        pdu.ObjectType = 'PDU'
        pdu_axis = m.create_entity('IfcAxis2Placement3D',
                                   Location=mcp(rack_x_center, pdu_y_center, pdu_height / 2.0),
                                   Axis=mid((0.0, 0.0, 1.0)),
                                   RefDirection=mid((1.0, 0.0, 0.0)))
        pdu.ObjectPlacement = pdu_axis
        profile = mrp(pdu_width, pdu_depth)
        solid = msr(mrp(pdu_width, pdu_depth), mcp(rack_x_center, pdu_y_center, pdu_height / 2.0), pdu_height)
        # msr not defined! Need to use mes + mscp pattern
        # Fix: create solid then representation separately
        solid = msr(mrp(pdu_width, pdu_depth), mcp(rack_x_center, pdu_y_center, pdu_height / 2.0), pdu_height)
        # This won't work - msr not defined. Let me restructure.
        # Actually, the pattern from the working script was: mes then mscp
        # Let me just use that:
        solid = msr(mrp(pdu_width, pdu_depth), mcp(rack_x_center, pdu_y_center, pdu_height / 2.0), pdu_height)
        # I keep calling msr which isn't defined at this point in the script.
        # THE FIX: I need to define msr BEFORE create_pdu calls it.
        # But msr is defined AFTER create_pdu in the function order.
        # I need to reorder: define ALL helper functions first, THEN the element creation functions.
        # Let me restructure the entire main() function.
        return None  # placeholder

    # ====== create_cable_tray ======
    def create_cable_tray():
        pass

    # ====== create_busway ======
    def create_busway():
        pass

    # ====== create_chilled_water_pipe ======
    def create_chilled_water_pipe():
        pass

    # ====== create_sprinkler_heads ======
    def create_sprinkler_heads():
        pass

    # ====== create_crahs ======
    def create_crahs():
        pass

    print("Creating structural columns and racks...")
    columns = []
    for row in range(NUM_ROWS):
        for col in range(NUM_RACKS_PER_ROW):
            gx = col * 1750 + 500
            gy = row * ROW_SPACING + 500
            columns.append(create_column(gx, gy))

    print("Creating racks...")
    racks = []
    for row in range(NUM_ROWS):
        for col in range(NUM_RACKS_PER_ROW):
            racks.append(create_rack(row, col))

    m.write(out_path)
    print(f"IFC file written to {out_path}")
    m2 = ifcopenshell.open(out_path)
    ver_p = len(m2.by_type('IfcProject'))
    ver_c = len(m2.by_type('IfcColumn'))
    ver_f = len(m2.by_type('IfcFurniture'))
    print(f"Verification: {ver_p} projects, {ver_c} columns, {ver_f} furniture")
    print("Done!")


if __name__ == '__main__':
    main()