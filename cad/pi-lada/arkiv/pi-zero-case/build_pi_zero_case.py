# -*- coding: utf-8 -*-
"""SO1V6 bottom plate — Raspberry Pi Zero 2 W case on the INNER 20x20 mm M3 holes.

Hangs on the underside of the carbon so a 30.5 mm stack on the top face is untouched.
CSI end points at the long bay (world -Y), toward the 29.2x25 mm hole group,
and stops short of those holes so a later IMX477 pod can sit there.

Run: freecadcmd /workspace/pi-zero-case/build_pi_zero_case.py
"""
import math
import FreeCAD as App
import Part
import MeshPart

OUT = "/workspace/pi-zero-case"

# Plate measurements taken from bottom_plate.stl (mm, world frame of that file).
STACK_X = 431.469
STACK_Y = 1509.473
# Part +Y is toward the long end of the plate (world -Y), where the
# 29.2 x 25 mm holes sit, centered 40.35 mm from the stack.
CAM_PATTERN_Y = 40.346
CAM_PATTERN_NEAR = 26.4   # nearest edge of those Ø3 holes

P = dict(
    # M3 on 20x20
    hole_cc=20.0,
    hole_d=3.3,
    nut_af=5.70,       # M3 nut is 5.5 AF; 0.2 mm print clearance
    nut_depth=2.55,    # nut is 2.4; pocket slightly deeper so it doesn't stand proud
    boss_od=9.0,
    boss_z=3.30,       # includes ~0.75 mm web over the nut
    # Pi Zero 2 W, RP-008358-DS. CSI short-edge is +Y.
    pi_l=65.0,
    pi_w=30.0,
    pi_t=1.2,
    pi_front=14.2,     # PCB edge on the CSI / camera side
    clr=0.45,
    # Official port centers measured from the CSI short-edge
    hdmi_from_csi=12.4,
    usb_from_csi=41.4,
    pwr_from_csi=54.0,
    # Vertical stack. Z=0 is the face against the carbon. +Z hangs away from the plate.
    roof_t=1.6,
    pcb_z=6.2,         # solder-side of the PCB (toward the plate)
    comp_room=4.3,     # above the component face, clears mini-HDMI / micro-USB shells
    lid_t=1.4,
    wall=1.50,
    # Strap slots beside the stack: inner edge ~15.27 mm off center, |Y| < ~7.6
    slot_x=15.05,
    slot_y=8.20,
    # Case extents
    wall_y=9.35,       # side walls only outside the strap-slot band
    front_out=16.6,    # hard stop well before CAM_PATTERN_NEAR (26.4)
    rear_out_extra=2.3,
    m2_pilot=1.8,
    m2_clear=2.30,
)


def V(x, y=0, z=0):
    return App.Vector(float(x), float(y), float(z))


def box(x, y, z, cx=0, cy=0, cz=0):
    b = Part.makeBox(x, y, z)
    b.translate(V(cx - x / 2.0, cy - y / 2.0, cz))
    return b


def cyl(r, h, cx=0, cy=0, cz=0, axis=None):
    if axis is None:
        axis = V(0, 0, 1)
    return Part.makeCylinder(r, h, V(cx, cy, cz), axis)


def hex_prism(af, z0, z1, cx, cy):
    """Regular hex, flat-to-flat = af, axis Z. Flats parallel to X."""
    R = (af / 2.0) / math.cos(math.radians(30.0))
    pts = []
    for i in range(6):
        a = math.radians(60 * i + 30)
        pts.append(V(cx + R * math.cos(a), cy + R * math.sin(a), z0))
    pts.append(pts[0])
    face = Part.Face(Part.makePolygon(pts))
    return face.extrude(V(0, 0, z1 - z0))


def fuse_all(shapes):
    acc = shapes[0]
    for s in shapes[1:]:
        acc = acc.fuse(s)
    return acc.removeSplitter()


def log(m):
    print(m, flush=True)


def build():
    p = P
    half_w = p["pi_w"] / 2.0
    pi_rear = p["pi_front"] - p["pi_l"]          # -50.8
    cav_x = half_w + p["clr"]                     # 15.45 inner wall
    wall_out = cav_x + p["wall"]                  # 16.95
    lid_z = p["pcb_z"] + p["pi_t"] + p["comp_room"]
    rear_in = pi_rear - p["clr"]                  # stop face, just behind the PCB
    rear_out = pi_rear - p["clr"] - p["rear_out_extra"]
    front_in = p["pi_front"] + p["clr"]
    # Pull the outer front face back to front_out even if the lip is thicker.
    front_out = max(front_in + 1.3, p["front_out"])
    # Never cross the camera-pattern keep-out.
    if front_out > 17.2:
        raise RuntimeError("front face would crowd the 29.2x25 pattern")

    hdmi_y = p["pi_front"] - p["hdmi_from_csi"]
    usb_y = p["pi_front"] - p["usb_from_csi"]
    pwr_y = p["pi_front"] - p["pwr_from_csi"]

    parts = []

    # --- roof: narrow through the strap-slot band, wider at the ends ---
    parts.append(box(p["slot_x"] * 2 - 0.10, front_out - rear_out, p["roof_t"],
                     cy=(front_out + rear_out) / 2.0, cz=0))
    for y0, y1 in ((rear_out, -p["wall_y"]), (p["wall_y"], front_out)):
        parts.append(box(wall_out * 2, (y1 - y0) + 0.08,
                         p["roof_t"], cy=(y0 + y1) / 2.0, cz=0))

    # Longitudinal stiffness rib under the roof, clear of the PCB and the nuts.
    parts.append(box(5.0, (p["pi_front"] - 2) - (pi_rear + 2), 2.4,
                     cy=((p["pi_front"] - 2) + (pi_rear + 2)) / 2.0,
                     cz=p["roof_t"] - 0.05))

    # Nut bosses
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(cyl(p["boss_od"] / 2.0, p["boss_z"],
                             sx * p["hole_cc"] / 2.0, sy * p["hole_cc"] / 2.0, 0))

    # Side walls (end bays only — middle stays open for the strap slots,
    # HDMI, and GPIO wires)
    wall_h = lid_z
    for sx in (-1, 1):
        for y0, y1 in ((rear_out, -p["wall_y"]), (p["wall_y"], front_in + 0.4)):
            parts.append(box(p["wall"], (y1 - y0), wall_h,
                             cx=sx * (cav_x + p["wall"] / 2.0),
                             cy=(y0 + y1) / 2.0, cz=0))

    # Shelves the solder-side of the PCB sits on. Inboard of the strap slots.
    shelf_top = p["pcb_z"]
    shelf_z0 = p["pcb_z"] - 1.8
    shelf_y0 = pi_rear + 1.2
    shelf_y1 = p["pi_front"] - 1.2
    shelf_cy = (shelf_y0 + shelf_y1) / 2.0
    shelf_len = shelf_y1 - shelf_y0
    for sx in (-1, 1):
        # Ledge under the solder-side edge of the PCB.
        parts.append(box(2.3, shelf_len, shelf_top - shelf_z0,
                         cx=sx * (half_w - 1.35), cy=shelf_cy, cz=shelf_z0))
        # Web down to the roof (the ledge would otherwise be a loose solid).
        parts.append(box(1.8, shelf_len, shelf_top - (p["roof_t"] - 0.05),
                         cx=sx * (half_w - 2.55), cy=shelf_cy, cz=p["roof_t"] - 0.05))
        # Bridge the ledge into the side walls, outside the strap-slot band.
        for y0, y1 in ((shelf_y0, -p["wall_y"] - 0.3), (p["wall_y"] + 0.3, shelf_y1)):
            parts.append(box(wall_out - (half_w - 2.7), (y1 - y0),
                             shelf_top - shelf_z0,
                             cx=sx * ((half_w - 2.7) + wall_out) / 2.0,
                             cy=(y0 + y1) / 2.0, cz=shelf_z0))

    # Front lip: in front of the PCB only. Sill captures the board edge;
    # the CSI window is cut later through the upper part of this lip.
    parts.append(box(wall_out * 2, front_out - front_in, p["pcb_z"] + p["pi_t"] + 0.2 - 4.6,
                     cy=(front_out + front_in) / 2.0, cz=4.6))

    # Rear lip: behind the PCB only. Center opens later for the microSD card.
    parts.append(box(wall_out * 2, rear_in - rear_out, p["pcb_z"] + 0.55,
                     cy=(rear_in + rear_out) / 2.0, cz=0))

    # M2 posts sit OUTBOARD of the PCB (|X| > 15), clear of the strap-slot
    # band and of the USB mouths. Local towers bulge past the 1.5 mm wall.
    post_r = 2.35
    post_xy = [
        (-18.05,  12.2),
        ( 18.05,  12.2),
        (-18.05, -48.6),
        ( 18.05, -48.6),
    ]
    for x, y in post_xy:
        parts.append(box(post_r * 2 + 1.4, post_r * 2 + 1.6, wall_h,
                         cx=x, cy=y, cz=0))
        parts.append(cyl(post_r, wall_h - p["roof_t"] + 0.05, x, y, p["roof_t"] - 0.05))

    log("fusing base...")
    base = fuse_all(parts)

    # --- cuts ---
    cuts = []
    # M3 clearance + nut pockets. Pocket opens at the plate face (Z=0).
    for sx in (-1, 1):
        for sy in (-1, 1):
            hx, hy = sx * 10.0, sy * 10.0
            cuts.append(cyl(p["hole_d"] / 2.0, p["boss_z"] + 0.4, hx, hy, -0.2))
            cuts.append(hex_prism(p["nut_af"], -0.05, p["nut_depth"], hx, hy))
    # CSI window: above the PCB, through the front lip, open forward.
    cuts.append(box(24.0, (front_out - front_in) + 1.2, lid_z,
                    cy=(front_in + front_out) / 2.0 + 0.2,
                    cz=p["pcb_z"] + p["pi_t"] - 0.15))
    # microSD mouth at the rear, above the PCB, centered.
    cuts.append(box(15.0, (rear_in - rear_out) + 1.4, lid_z,
                    cy=(rear_in + rear_out) / 2.0 - 0.2,
                    cz=p["pcb_z"] + 0.55))
    # Port cutouts on +X (mini HDMI is already in the open middle bay).
    for cy, w in ((usb_y, 11.0), (pwr_y, 11.0), (hdmi_y, 11.0)):
        cuts.append(box(8.0, w, lid_z, cx=wall_out - 1.0, cy=cy, cz=p["pcb_z"] + 0.2))
    # GPIO / wire gate on -X, between the open middle and the USB mouths.
    cuts.append(box(8.0, 12.0, lid_z, cx=-(wall_out - 1.0), cy=-16.0, cz=p["pcb_z"] + 0.2))
    # Guarantee the PCB volume itself stays empty (shelves stop at pcb_z).
    cuts.append(box(p["pi_w"] + 0.50, p["pi_l"] + 0.50, lid_z,
                    cy=(p["pi_front"] + pi_rear) / 2.0, cz=p["pcb_z"] + 0.04))
    # M2 pilots, from the lid face down into the posts. Stop short of the roof.
    for x, y in post_xy:
        cuts.append(cyl(p["m2_pilot"] / 2.0, 6.2, x, y, lid_z - 6.2))
    # Strap-slot keep-out. Anything in this volume would block the plate slots.
    for sx in (-1, 1):
        cuts.append(box(8.0, p["slot_y"] * 2, lid_z + 4.0,
                        cx=sx * (p["slot_x"] + 4.0), cy=0, cz=-1.0))

    log("cutting base...")
    base = base.cut(fuse_all(cuts)).removeSplitter()

    # --- lid ---
    # Flat plate that lands on the wall tops. Notched like the base so the
    # strap slots, CSI window and USB mouths stay open. Print it flipped.
    lid_parts = []
    lid_parts.append(box((p["slot_x"] - 0.05) * 2, front_out - rear_out, p["lid_t"],
                         cy=(front_out + rear_out) / 2.0, cz=lid_z))
    for y0, y1 in ((rear_out, -p["wall_y"]), (p["wall_y"], front_out)):
        lid_parts.append(box(wall_out * 2 + 0.4, (y1 - y0) + 0.06, p["lid_t"],
                             cy=(y0 + y1) / 2.0, cz=lid_z))
    for x, y in post_xy:
        lid_parts.append(box(6.4, 6.6, p["lid_t"], cx=x, cy=y, cz=lid_z))
    # Corner pads stop the PCB rattling. They land 0.35 mm above the
    # component face, inboard of the connectors.
    for sx in (-1, 1):
        for y in (8.0, -44.0):
            lid_parts.append(cyl(2.0, (lid_z + p["lid_t"]) - 7.85,
                                 sx * 11.0, y, 7.85))
    log("fusing lid...")
    lid = fuse_all(lid_parts)
    lid_cuts = []
    # Vent over the middle of the board
    lid_cuts.append(box(16.0, 10.0, p["lid_t"] + 0.4,
                        cy=(p["pi_front"] + pi_rear) / 2.0, cz=lid_z - 0.2))
    # Clear the CSI mouth and the SD mouth so a cable / card isn't pinched
    lid_cuts.append(box(24.0, (front_out - front_in) + 0.8, p["lid_t"] + 0.4,
                        cy=(front_in + front_out) / 2.0, cz=lid_z - 0.2))
    lid_cuts.append(box(15.0, (rear_in - rear_out) + 0.8, p["lid_t"] + 0.4,
                        cy=(rear_in + rear_out) / 2.0, cz=lid_z - 0.2))
    # USB / HDMI notches: lid stops at the PCB edge so the plug shell is outside
    for cy, w in ((usb_y, 12.0), (pwr_y, 12.0), (hdmi_y, 12.0)):
        lid_cuts.append(box(8.0, w, p["lid_t"] + 0.4,
                            cx=wall_out - 0.5, cy=cy, cz=lid_z - 0.2))
    lid_cuts.append(box(8.0, 12.0, p["lid_t"] + 0.4,
                        cx=-(wall_out - 0.5), cy=-16.0, cz=lid_z - 0.2))
    for x, y in post_xy:
        lid_cuts.append(cyl(p["m2_clear"] / 2.0, p["lid_t"] + 0.4, x, y, lid_z - 0.2))
    for sx in (-1, 1):
        lid_cuts.append(box(8.0, p["slot_y"] * 2, p["lid_t"] + 1.0,
                            cx=sx * (p["slot_x"] + 4.0), cy=0, cz=lid_z - 0.3))
    log("cutting lid...")
    lid = lid.cut(fuse_all(lid_cuts)).removeSplitter()

    meta = dict(
        pi_rear=pi_rear, pi_front=p["pi_front"], cav_x=cav_x, wall_out=wall_out,
        lid_z=lid_z, rear_out=rear_out, front_out=front_out, front_in=front_in,
        rear_in=rear_in, hdmi_y=hdmi_y, usb_y=usb_y, pwr_y=pwr_y,
        post_xy=post_xy, outer_z=lid_z + p["lid_t"],
    )
    return base, lid, meta


def solid_report(name, shape):
    shape = shape.removeSplitter()
    nsol = len(shape.Solids) if shape.ShapeType == "Compound" or shape.Solids else 0
    # After removeSplitter a single solid often has ShapeType Solid
    if shape.ShapeType == "Solid":
        nsol = 1
        vol = shape.Volume
        bb = shape.BoundBox
    else:
        nsol = len(shape.Solids)
        vol = sum(s.Volume for s in shape.Solids)
        bb = shape.BoundBox
    log(f"{name}: type={shape.ShapeType} solids={nsol} valid={shape.isValid()} "
        f"vol={vol:.1f} mm3  "
        f"X[{bb.XMin:.2f},{bb.XMax:.2f}] Y[{bb.YMin:.2f},{bb.YMax:.2f}] "
        f"Z[{bb.ZMin:.2f},{bb.ZMax:.2f}]")
    return vol


def check(base, lid, meta):
    p = P
    bb = base.BoundBox
    assert bb.YMax <= 17.25, bb.YMax
    assert bb.YMax < CAM_PATTERN_NEAR - 8.0, (bb.YMax, CAM_PATTERN_NEAR)
    # Hole centers empty, roof present, cavity empty, strap slots clear.
    probes_out = [
        (10, 10, 1.0), (-10, -10, 1.0), (10, -10, 1.6), (-10, 10, 2.2),
        (0, 0, 8.0),
        (16.4, 0.0, 5.0), (-16.4, 0.0, 5.0),
        (0, meta["front_out"] + 1.0, 5.0),
    ]
    probes_in = [
        (0, 0, 0.8),          # roof
        (0, -16, 2.5),        # rib
        (16.2, 13.5, 5.0),    # side wall
        (-16.2, -20.0, 5.0),
    ]
    for x, y, z in probes_out:
        if base.isInside(V(x, y, z), 0.02, True):
            raise RuntimeError(f"expected void at {(x, y, z)}")
    for x, y, z in probes_in:
        if not base.isInside(V(x, y, z), 0.02, True):
            raise RuntimeError(f"expected material at {(x, y, z)}")
    # PCB box must not intersect the base (0.15 mm shrink to ignore grazing contacts)
    pcb = box(p["pi_w"] - 0.3, p["pi_l"] - 0.3, p["pi_t"] - 0.05,
              cy=(meta["pi_front"] + meta["pi_rear"]) / 2.0,
              cz=p["pcb_z"] + 0.08)
    inter = base.common(pcb)
    iv = inter.Volume if inter.Solids or inter.ShapeType == "Solid" else 0
    log(f"PCB intersection volume {iv:.3f} mm3")
    if iv > 2.0:
        raise RuntimeError("base collides with the PCB")
    gap = base.common(lid)
    gv = gap.Volume if (gap.ShapeType == "Solid" or gap.Solids) else 0
    log(f"base/lid intersection volume {gv:.3f} mm3")
    if gv > 5.0:
        raise RuntimeError("lid intersects base")
    # 20 mm check is by construction; confirm both diagonals via bound of bosses
    # by emptiness of all 4 holes already probed.
    nsol = 1 if base.ShapeType == "Solid" else len(base.Solids)
    if nsol != 1:
        raise RuntimeError(f"base is {nsol} solids, expected 1")
    nlid = 1 if lid.ShapeType == "Solid" else len(lid.Solids)
    if nlid != 1:
        raise RuntimeError(f"lid is {nlid} solids, expected 1")
    log("checks ok")
    log(f"CSI exit: +Y face, case front Y={meta['front_out']:.2f}  "
        f"(29.2x25 holes begin at Y={CAM_PATTERN_NEAR:.1f}, gap "
        f"{CAM_PATTERN_NEAR - meta['front_out']:.1f} mm)")
    log(f"ports +X: HDMI Y={meta['hdmi_y']:.2f}  USB Y={meta['usb_y']:.2f}  "
        f"PWR Y={meta['pwr_y']:.2f}")
    log(f"outer height under the plate {meta['outer_z']:.2f} mm")
    log(f"PCB Y [{meta['pi_rear']:.2f}, {meta['pi_front']:.2f}]  "
        f"rear overhang past plate edge "
        f"{abs(meta['rear_out']) - 24.69:.1f} mm")


def export_mesh(shape, path):
    mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.06,
                                  AngularDeflection=0.35)
    mesh.write(path)
    log(f"wrote {path}  tris={mesh.CountFacets} verts={mesh.CountPoints}")
    return mesh


def main():
    base, lid, meta = build()
    solid_report("base", base)
    solid_report("lid", lid)
    check(base, lid, meta)

    doc = App.newDocument("SO1V6_PiZero2W_case")
    ob = doc.addObject("Part::Feature", "Base")
    ob.Shape = base
    ol = doc.addObject("Part::Feature", "Lid")
    ol.Shape = lid
    # Lid in print orientation: flat outer face on the bed, no mirror of the ports.
    # Rotate 180 deg about Y so +X stays +X (ports remain on +X) and the outer
    # face (max Z) lands on Z=0.
    lid_print = lid.copy()
    lid_print.rotate(V(0, 0, 0), V(0, 1, 0), 180)
    lid_print.translate(V(0, 0, -lid_print.BoundBox.ZMin))
    op = doc.addObject("Part::Feature", "Lid_printflat")
    op.Shape = lid_print

    fcstd = OUT + "/SO1V6_PiZero2W_case.FCStd"
    doc.saveAs(fcstd)
    log("wrote " + fcstd)

    base_out = base if base.ShapeType == "Solid" else base.Solids[0]
    lid_out = lid_print if lid_print.ShapeType == "Solid" else lid_print.Solids[0]
    lid_asm = lid if lid.ShapeType == "Solid" else lid.Solids[0]
    export_mesh(base_out, OUT + "/SO1V6_PiZero2W_base.stl")
    export_mesh(lid_out, OUT + "/SO1V6_PiZero2W_lid.stl")
    # Assembled view: lid seated on the base (design frame, not print frame).
    asm = MeshPart.meshFromShape(Shape=base_out, LinearDeflection=0.08, AngularDeflection=0.4)
    asm.addMesh(MeshPart.meshFromShape(Shape=lid_asm, LinearDeflection=0.08, AngularDeflection=0.4))
    asm.write(OUT + "/SO1V6_PiZero2W_assembly.stl")
    log(f"wrote assembly tris={asm.CountFacets}")

    # Mass estimate, PETG 1.27 g/cm3, TPU ~1.20
    bv = base.Volume if base.ShapeType == "Solid" else sum(s.Volume for s in base.Solids)
    lv = lid.Volume if lid.ShapeType == "Solid" else sum(s.Volume for s in lid.Solids)
    log(f"mass PETG base {bv/1000*1.27:.1f} g  lid {lv/1000*1.27:.1f} g  "
        f"total { (bv+lv)/1000*1.27:.1f} g")

    params = OUT + "/PARAMS.txt"
    with open(params, "w") as f:
        f.write(
            "SO1V6 Pi Zero 2 W case — inner 20x20 M3, hangs under the bottom plate\n"
            f"stack center in bottom_plate.stl: X={STACK_X:.3f} Y={STACK_Y:.3f}\n"
            "part +X = plate +X; part +Y = plate -Y (long bay, 29.2x25 holes);\n"
            "part +Z = away from the carbon (down when mounted underneath).\n"
            "place: Xw = 431.469 + Xp; Yw = 1509.473 - Yp; Zw = -Zp\n"
            "  (Zw assumes the STL Z=0 face is the underside of the plate).\n"
            f"hole C-C {P['hole_cc']:.1f} mm  clearance Ø{P['hole_d']:.2f}  "
            f"nut pocket {P['nut_af']:.2f} AF x {P['nut_depth']:.2f} deep (M3 nut 5.5 AF x 2.4)\n"
            "screws: 4x M3x6 button head, from the TOP of the bottom plate down into the nuts.\n"
            "  M3x8 reaches Z=5.5, only 0.7 mm clear of the PCB — do not use it. Do not use the outer 30.5 mm holes for this case.\n"
            f"PCB: {P['pi_l']:.0f} x {P['pi_w']:.0f} x {P['pi_t']:.1f}  "
            f"solder side toward the plate, component side toward the lid\n"
            f"PCB Y from {meta['pi_rear']:.2f} (SD end) to {meta['pi_front']:.2f} (CSI end)\n"
            f"CSI ribbon exits +Y through the front window. Case front Y={meta['front_out']:.2f}.\n"
            f"29.2x25 hole group center Y={CAM_PATTERN_Y:.2f}, nearest hole edge Y={CAM_PATTERN_NEAR:.1f}.\n"
            f"gap case-to-holes {CAM_PATTERN_NEAR - meta['front_out']:.1f} mm. "
            "Keep a future IMX477 pod at Y>=22, ideally Y>=28 for ribbon slack.\n"
            f"ports on +X (right, looking forward along +Y with the plate above):\n"
            f"  mini-HDMI Y={meta['hdmi_y']:.2f} (open middle bay)\n"
            f"  micro-USB data Y={meta['usb_y']:.2f}\n"
            f"  micro-USB power Y={meta['pwr_y']:.2f}\n"
            "GPIO edge is -X; middle bay and a rear gate are open for 5V/GND wires.\n"
            "microSD exits -Y (rear), in the overhang behind the short end of the plate.\n"
            f"lid: 4x M2x6 self-tap into Ø{P['m2_pilot']:.1f} pilots, clearance Ø{P['m2_clear']:.2f}\n"
            f"outer height below the plate {meta['outer_z']:.2f} mm\n"
            "print: base as exported (plate face on the bed, nuts inserted from the bed side).\n"
            "  lid as exported (outer face on the bed). PETG for the base; PETG or TPU for the lid.\n"
            "walls 1.5 mm, roof 1.6 mm. Strap slots at |X|>15.05, |Y|<8.2 are kept clear.\n"
        )
    log("wrote " + params)


main()
