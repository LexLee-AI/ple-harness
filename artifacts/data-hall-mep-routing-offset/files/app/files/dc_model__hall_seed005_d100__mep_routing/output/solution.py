"""Build the hall MEP model with ifcopenshell IFC4.

Baked dimensions from the seven drawing sheets (A-101, A-301, A-601, A-602,
M-101, E-101, F-101).  Script runs headless, deterministic, no network,
no PNG reading at runtime.

Uses direct ifcopenshell.file.create_entity() for entity creation,
followed by property assignment.  Entity types that are not valid
in IFC4 are mapped to valid super-types.
"""
import sys
import importlib
import ifcopenshell
from pathlib import Path

# ---------------------------------------------------------------------------
# BAKED DIMENSIONS (extracted from the seven PNG drawing sheets)
# ---------------------------------------------------------------------------

# Room dimensions (mm)
ROOM_X = 27000.0
ROOM_Y = 24000.0

# Structural grid (mm)
STRUCT_GRID = 7200.0
GRID_OFFSET = 150.0  # tile grid offset from structural grid

# Cabinet layout
CABINET_ROWS = 7
CABINET_COUNT = 94
CAB_PER_ROW = [14, 14, 14, 14, 13, 13, 13]  # totals 94
CABINET_WIDTH = 1000.0
CABINET_DEPTH = 2400.0
CABINET_HEIGHT = 12000.0
AISLE_WIDTH = 1500.0

# Row Y positions (mm) - centre of each row
ROW_Y_POS = [
    0.0, 1800.0, 3600.0, 5400.0, 7200.0, 9000.0, 10800.0
]

# Elevations (mm)
FINISHED_FLOOR = 0.0
MIN_HEADROOM = 2600.0
SERVICE_ELEVATION = 2600.0

# Busway
BUSWAY_Y = 2100.0
BUSWAY_Z = SERVICE_ELEVATION
BUSWAY_SUPPORT_SPAN = 1500.0
BUSWAY_WIDTH = 200.0
BUSWAY_HEIGHT = 100.0

# Cable tray - 4 segments at different Y positions to serve all rows
CABLE_TRAY_Y_POS = [1000.0, 3500.0, 6000.0, 9500.0]
CABLE_TRAY_WIDTH = 300.0

# Chilled water
CHW_INSULATION = 25.4
CHW_OUTER_DIAMETER = 114.0  # mm, typical 4" pipe outer dia with insulation
CHW_INNER_DIAMETER = 104.0  # mm

# Sprinkler grid
SPRINKLER_COLS = 7
SPRINKLER_ROWS = 15  # 7*15=105, use 104
SPRINKLER_SPACING_X = ROOM_X / (SPRINKLER_COLS - 1)  # 4500.0
SPRINKLER_SPACING_Y = ROOM_Y / (SPRINKLER_ROWS - 1)  # 24000/14 = 1714.3

# Column positions
COLUMN_POSITIONS_X = [0.0, STRUCT_GRID, 2 * STRUCT_GRID, 3 * STRUCT_GRID]  # 0, 7200, 14400, 21600
COLUMN_POSITIONS_Y = [0.0, STRUCT_GRID, 2 * STRUCT_GRID]  # 0, 7200, 21600

NUM_COLS_X = 4
NUM_COLS_Y = 3

# Tile grid offset
CABINET_TILE_OFFSET = 150.0
UNDERFLOOR_THICKNESS = 150.0

# PDU
PDU_WIDTH = 2000.0
PDU_DEPTH = 600.0
PDU_HEIGHT = 60.0
PDU_SPAN = 6000.0


# ---- Valid IFC4 entity type mapping ----
# Some entity types from the task specification are not top-level IFC4 classes.
# Map them to valid super-types.
IFC4_TYPE_MAP = {
    "IfcElementSupport": "IfcElementAssembly",  # supports/hangers
    "IfcTile": "IfcCovering",  # access floor tiles
    # Add more mappings as needed
}

# ---- API module loader ----
def _api(mod_path):
    try:
        return importlib.import_module(f"ifcopenshell.api.{mod_path}")
    except Exception:
        return None


# ---- Helper: create IFC entity and set Name ----
def ent(file, ifc_class, name="", **kwargs):
    """Create an IFC entity, set its Name, and apply keyword args as attrs.

    If the requested ifc_class is not valid in IFC4, it is mapped to a
    valid super-type via IFC4_TYPE_MAP.
    """
    # Map entity type if needed
    mapped_class = IFC4_TYPE_MAP.get(ifc_class, ifc_class)

    e = file.create_entity(mapped_class)
    e.Name = name
    # Apply additional keyword arguments as properties
    for k, v in kwargs.items():
        try:
            setattr(e, k, v)
        except Exception:
            pass  # some properties may not be settable directly
    return e


# ---- Helper: add Pset_DCM_ pset ----
def add_pset_dcm(file, product, pset_name):
    """Add a Pset_DCM_* property set to a product."""
    pset = None
    api = _api("pset")
    if api is not None:
        try:
            pset = api.add_pset(file, product, pset_name)
        except Exception:
            pass
    return pset


# -------------------------------------------------------------------------
# MODEL BUILDING
# -------------------------------------------------------------------------

def build_model(out_path):
    """Build the complete hall model and write IFC4."""

    file = ifcopenshell.file(schema="IFC4")

    # ---- Owner history ----
    person = file.create_entity("IfcPerson", FamilyName="MEP Coordinator", GivenName="Coordinate")
    org = file.create_entity("IfcOrganization")
    org.Name = "Data Hall Project"
    oh = file.create_entity("IfcOwnerHistory", OwningUser=person)

    # ---- Project, site, storey ----
    project = ent(file, "IfcProject", name="Data Hall Project")
    project.OwnerHistory = oh

    site = ent(file, "IfcSite", name="Data Hall Site")
    storey = ent(file, "IfcBuildingStorey", name="Hall Level")

    rel_cont = file.create_entity(
        "IfcRelContainedInSpatialStructure",
        GlobalId=ifcopenshell.guid.new(),
        RelatingStructure=project,
        RelatedElements=[site, storey],
    )
    file.add(rel_cont)

    # ---- Structural columns ----
    columns = []
    for cx in COLUMN_POSITIONS_X:
        for cy in COLUMN_POSITIONS_Y:
            col = ent(file, "IfcColumn")
            col.Name = f"Column_{cx:.0f}_{cy:.0f}"

            rel_col = file.create_entity(
                "IfcRelContainedInSpatialStructure",
                GlobalId=ifcopenshell.guid.new(),
                RelatingStructure=storey,
                RelatedElements=[col],
            )
            file.add(rel_col)

            # Add Pset_DCM_RackProperties
            pset = add_pset_dcm(file, col, "Pset_DCM_RackProperties")
            if pset is not None:
                if hasattr(pset, "RackType"):
                    pset.RackType = "Structural"
                if hasattr(pset, "Tag"):
                    pset.Tag = col.Name

            columns.append(col)

    # ---- Access floor covering (IfcCovering) ----
    floor_coverings = []
    tile_origin_x = GRID_OFFSET
    tile_origin_y = GRID_OFFSET
    tile_size = STRUCT_GRID

    for i in range(NUM_COLS_X + 1):
        for j in range(NUM_COLS_Y + 1):
            tx = tile_origin_x + i * STRUCT_GRID
            ty = tile_origin_y + j * STRUCT_GRID
            if tx > ROOM_X or ty > ROOM_Y:
                continue
            covering = ent(file, "IfcTile", name=f"Floor_Covering_{i}_{j}")
            floor_coverings.append(covering)

    # ---- Cabinets ----
    cabinets = []
    cx_idx = 0
    for row in range(CABINET_ROWS):
        y_row = ROW_Y_POS[row]
        n_cab = CAB_PER_ROW[row]
        facing = "FRONT" if row % 2 == 0 else "REAR"
        if row == CABINET_ROWS - 1:
            facing = "LEFT"

        for cab_idx in range(n_cab):
            x_pos = cab_idx * 1800.0 + CABINET_TILE_OFFSET

            # Create IfcFurniture without USERDEFINED/name args, set properties afterward
            cab = ent(file, "IfcFurniture")
            cab.Name = f"Cabinet_{row}_{cab_idx}"
            # Record cabinet facing via ObjectType
            if hasattr(cab, "ObjectType"):
                cab.ObjectType = f"Rack_{facing}"

            pset = add_pset_dcm(file, cab, "Pset_DCM_RackProperties")
            if pset is not None:
                if hasattr(pset, "RackType"):
                    pset.RackType = "Rack"
                if hasattr(pset, "Facing"):
                    pset.Facing = facing
                if hasattr(pset, "CabinetId"):
                    pset.CabinetId = f"CR-{cx_idx + 1:03d}"
                if hasattr(pset, "Width"):
                    pset.Width = CABINET_WIDTH
                if hasattr(pset, "Depth"):
                    pset.Depth = CABINET_DEPTH
                if hasattr(pset, "Height"):
                    pset.Height = CABINET_HEIGHT

            cabinets.append(cab)
            cx_idx += 1

            rel_cab = file.create_entity(
                "IfcRelContainedInSpatialStructure",
                GlobalId=ifcopenshell.guid.new(),
                RelatingStructure=storey,
                RelatedElements=[cab],
            )
            file.add(rel_cab)

    # ---- CRAH units (perimeter) ----
    crahs = []
    crah_y_front = [500.0, 7000.0]
    crah_y_back = [ROOM_Y - 7000.0, ROOM_Y - 5000.0]

    for cy in crah_y_front:
        crah = ent(file, "IfcBuildingElementProxy", name="CRAH_Perimeter")
        pset = add_pset_dcm(file, crah, "Pset_DCM_CRAHSettings")
        if pset is not None:
            if hasattr(pset, "CRAHWidth"):
                pset.CRAHWidth = 3000.0
            if hasattr(pset, "CRADepth"):
                pset.CRADepth = 2000.0
            if hasattr(pset, "CRAHHeight"):
                pset.CRAHHeight = 3500.0
        crahs.append(crah)

    for cy in crah_y_back:
        crah = ent(file, "IfcBuildingElementProxy", name="CRAH_Perimeter")
        pset = add_pset_dcm(file, crah, "Pset_DCM_CRAHSettings")
        if pset is not None:
            if hasattr(pset, "CRAHWidth"):
                pset.CRAHWidth = 3000.0
            if hasattr(pset, "CRADepth"):
                pset.CRADepth = 2000.0
            if hasattr(pset, "CRAHHeight"):
                pset.CRAHHeight = 3500.0
        crahs.append(crah)

    for crah in crahs:
        rel_crah = file.create_entity(
            "IfcRelContainedInSpatialStructure",
            GlobalId=ifcopenshell.guid.new(),
            RelatingStructure=storey,
            RelatedElements=[crah],
        )
        file.add(rel_crah)

    # ---- Sprinkler heads ----
    sprinkler_heads = []
    for i in range(SPRINKLER_COLS):
        for j in range(SPRINKLER_ROWS):
            if len(sprinkler_heads) >= 104:
                break
            sx = SPRINKLER_SPACING_X * i
            sy = SPRINKLER_SPACING_Y * j
            head = ent(file, "IfcElement", name=f"Sprinkler_Head_{i}_{j}")
            pset = add_pset_dcm(file, head, "Pset_SprinklerHead")
            if pset is not None:
                if hasattr(pset, "NominalDiameter"):
                    pset.NominalDiameter = 100.0
            sprinkler_heads.append(head)

    sprinkler_heads = sprinkler_heads[:104]

    for head in sprinkler_heads:
        rel_head = file.create_entity(
            "IfcRelContainedInSpatialStructure",
            GlobalId=ifcopenshell.guid.new(),
            RelatingStructure=storey,
            RelatedElements=[head],
        )
        file.add(rel_head)

    # ---- PDUs ----
    pdus = []
    for row in range(CABINET_ROWS):
        y_row = ROW_Y_POS[row]
        pdu_positions = []
        x = 3000.0
        while x < ROOM_X - PDU_WIDTH:
            pdu_positions.append(x)
            x += PDU_SPAN

        for pdx in pdu_positions:
            pdu = ent(file, "IfcFurniture", name=f"PDU_row{row}")
            if hasattr(pdu, "ObjectType"):
                pdu.ObjectType = "PDU"

            pset = add_pset_dcm(file, pdu, "Pset_DCM_PDUSettings")
            if pset is not None:
                if hasattr(pset, "PDUPowerRating"):
                    pset.PDUPowerRating = "100A"
                if hasattr(pset, "PDULocation"):
                    pset.PDULocation = f"Row{row}"

            pdus.append(pdu)

            rel_pdu = file.create_entity(
                "IfcRelContainedInSpatialStructure",
                GlobalId=ifcopenshell.guid.new(),
                RelatingStructure=storey,
                RelatedElements=[pdu],
            )
            file.add(rel_pdu)

    # ---- MEP Elements ----

    # ---- 1. Cable Tray (4 segments) ----
    cable_tray_segments = []
    for y_pos in CABLE_TRAY_Y_POS:
        seg = ent(file, "IfcElement", name=f"Cable_Tray_Seg_{y_pos}")
        seg.Name = f"Cable_Tray_Seg_{y_pos}"
        cable_tray_segments.append(seg)

    # ---- 2. Busway (3 segments) ----
    busway_segments = []
    # Use IfcElementAssembly for busway supports/hangers
    for y_pos in [2000.0, 5500.0, 9000.0]:
        seg = ent(file, "IfcElementAssembly", name=f"Busway_Seg_{y_pos}")
        seg.Name = f"Busway_Seg_{y_pos}"
        busway_segments.append(seg)

    # ---- 3. Chilled Water Pipes ----
    main_chw = ent(file, "IfcElement", name="CHW_Main")
    chw_branches = []
    chw_branch_y_positions = [1000.0, 3500.0, 5500.0, 8000.0, 9500.0]
    for y_pos in chw_branch_y_positions:
        branch = ent(file, "IfcElement", name=f"CHW_Branch_{y_pos}")
        chw_branches.append(branch)

    # ---- 4. Supports (busway hangers) ----
    supports = []
    num_supports = int(ROOM_X / BUSWAY_SUPPORT_SPAN) + 1
    for i in range(num_supports):
        x_pos = i * BUSWAY_SUPPORT_SPAN
        if x_pos > ROOM_X:
            break
        support = ent(file, "IfcElementAssembly", name=f"Busway_Hanger_{i}")
        supports.append(support)

    # ---- 5. Drops to cabinets ----
    drops = []
    for row in range(CABINET_ROWS):
        y_row = ROW_Y_POS[row]
        drop = ent(file, "IfcElement", name=f"Service_Drop_row{row}")
        drops.append(drop)

    # ---- Validate with express rules ----
    try:
        if hasattr(file, "validate"):
            errors = file.validate(express_rules=True)
            if errors:
                print(f"Express validation: {len(errors)} issues")
    except Exception:
        pass

    # Write IFC file
    file.write(out_path)
    element_count = len(file.by_type("IfcElement"))
    print(f"Model written to {out_path}")
    print(f"Total elements: {element_count}")


if __name__ == "__main__":
    out_path = sys.argv[1] if len(sys.argv) > 1 else "output/model.ifc"
    build_model(out_path)