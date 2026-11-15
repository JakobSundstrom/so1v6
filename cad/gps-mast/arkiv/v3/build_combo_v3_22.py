# -*- coding: utf-8 -*-
"""v3.22 — v3.20 + simple L-feet extended outward both sides (no under-deck sandwich)."""
import FreeCAD as App
import Part
import MeshPart
import os

OUT = "/workspace/gps-mount"
P = dict(
    screw_cc=22.0, screw_d=2.5,
    # Wider L/R contact on carbon tabs; a bit longer along tabs
    base_l=38.0, base_w=48.0, base_thk=5.0,
    # Thin side wings beyond the thick spine (same Z bottom = full contact)
    wing_extra_x=0.0,  # already in base_w
    # Keep a clear tool/bolt zone around each M3 (radius)
    m3_access_r=5.0,
    elrs_l=27.6, elrs_w=15.5,
    elrs_board_z=4.0, elrs_wire_relief=1.4,
    elrs_wall=1.6, elrs_rail_w=1.7, elrs_lip=0.55,
    ant_id=3.6, ant_od=5.6, ant_len_v=28.0, ant_len_h=28.0,
    rise=60.0, aft=50.0,
    boom_r=5.5,
    plate=34.0, plate_floor=2.2,
    gps_xy=32.4,
    m2_spacing=26.0, m2_d=1.8,
    boss_h=5.0, boss_od=5.5, boss_top_od=3.6,
    fence_h=7.5, cable_exit_w=8.0,
    pad_xy=32.0, pad_thk=4.5,
    corner_r=3.2,
    foot_xy=18.0, foot_h=6.0,
    embed=2.5,
    # Foot sits forward of M3 wells so it does not cover bolt access
    foot_cy=4.0,
    # L-feet under base (contact pads on drone): vertical drop + outward horizontal
    l_drop=4.5,          # how far L hangs below base bottom (z=0)
    l_vert_t=3.2,        # vertical wall thickness
    l_foot_thk=2.5,      # horizontal pad thickness
    l_foot_out=16.0,     # how far horizontal arm extends outward (the green face moves out)
    l_foot_y=18.0,       # length along carbon tabs (Y)
    l_outboard=5.0,      # vertical sits this far outboard of each M3 center (keeps bolt clear)
)

def make_l_feet():
    """Two L brackets under the base — only these extend for frame contact."""
    p = P
    hy = hole_y(p)
    parts = []
    for sx in (-1, 1):
        # Vertical column: outboard of M3 so screw-down stays clear
        vx = sx * (p["screw_cc"] / 2 + p["l_outboard"])
        vert = box(p["l_vert_t"], p["l_foot_y"], p["l_drop"] + 0.8,
                   cx=vx, cy=0, cz=-p["l_drop"])
        # Overlap up into base for a solid fuse
        # Horizontal arm: from vertical outward (green end-face moves further out)
        # Inner edge of horiz at outer face of vert
        outer_face = vx + sx * (p["l_vert_t"] / 2)
        hx = outer_face + sx * (p["l_foot_out"] / 2)
        horiz = box(p["l_foot_out"], p["l_foot_y"], p["l_foot_thk"],
                    cx=hx, cy=0, cz=-p["l_drop"])
        # Small fillet-ish join block at the corner (keeps L one piece)
        corner = box(p["l_vert_t"] + 1.0, p["l_foot_y"], p["l_foot_thk"],
                     cx=vx + sx * 0.5, cy=0, cz=-p["l_drop"])
        foot = vert.fuse(horiz).fuse(corner)
        parts.append(foot)
    both = parts[0].fuse(parts[1])
    # Do not cover M3 from below with extra material near hole — trim if needed
    for x in (-p["screw_cc"]/2, p["screw_cc"]/2):
        both = both.cut(cyl(p["m3_access_r"] - 0.5, p["l_drop"] + 2,
                            x, hy, -p["l_drop"] - 0.5))
    return both


def V(x, y=0, z=0):
    return App.Vector(float(x), float(y), float(z))

def box(x, y, z, cx=0, cy=0, cz=0):
    b = Part.makeBox(x, y, z)
    b.translate(V(cx - x/2, cy - y/2, cz))
    return b

def cyl(r, h, cx=0, cy=0, cz=0, axis=V(0, 0, 1)):
    return Part.makeCylinder(r, h, V(cx, cy, cz), axis)

def log(m):
    print(m, flush=True)

def hole_y(p):
    # M3 near aft edge of base (toward boom / carbon tab slot end)
    return -p["base_l"]/2 + (p["screw_d"]/2 + 3.0)

def make_elrs_rear_slide():
    p = P
    bay_l = p["elrs_l"] + 8.0
    bay_w = p["elrs_w"] + 2 * p["elrs_wall"]
    rail_h = p["elrs_wire_relief"]
    cavity_h = rail_h + p["elrs_board_z"]
    floor_t = p["elrs_wall"]
    ph = floor_t + cavity_h
    bay_cy = -2.0
    outer = box(bay_w, bay_l, ph, cy=bay_cy, cz=-ph)
    cavity = box(p["elrs_w"], bay_l + 4.0, cavity_h + 0.1, cy=bay_cy - 1.0, cz=-cavity_h)
    shell = outer.cut(cavity)
    for sx in (-1, 1):
        rx = sx * (p["elrs_w"] / 2 - p["elrs_rail_w"] / 2)
        shell = shell.fuse(box(p["elrs_rail_w"], p["elrs_l"] + 2.0, rail_h,
                               cx=rx, cy=bay_cy + 1.0, cz=-cavity_h))
    shell = shell.cut(box(7.0, p["elrs_wall"] + 6.0, cavity_h + floor_t + 0.5,
                          cy=bay_cy + bay_l / 2 - 1.0, cz=-cavity_h - 0.2))
    shell = shell.cut(box(p["elrs_w"] - 2 * p["elrs_rail_w"] - 0.4, bay_l + 2,
                          floor_t + 0.4, cy=bay_cy, cz=-ph - 0.1))
    shell = shell.cut(box(p["elrs_w"] + 1.0, 6.0, cavity_h + floor_t + 0.5,
                          cy=bay_cy - bay_l / 2, cz=-cavity_h - 0.2))
    for sx in (-1, 1):
        shell = shell.fuse(box(p["elrs_lip"], 2.0, 1.0,
                               cx=sx * (p["elrs_w"] / 2 - p["elrs_lip"] / 2),
                               cy=bay_cy - bay_l / 2 + 5.0, cz=-1.0))
    for x in (-bay_w / 2 - 1.2, bay_w / 2 + 1.2):
        ear = box(3.0, 6.0, 2.0, cx=x, cy=bay_cy, cz=-ph + 0.5)
        ear = ear.cut(cyl(1.4, 4, x, bay_cy - 3.2, -ph + 1.5, axis=V(0, 1, 0)))
        shell = shell.fuse(ear)
    return shell, bay_cy, bay_l

def make_boss(x, y, z0, p):
    h1 = p["boss_h"] - 1.5
    h2 = 1.5
    return cyl(p["boss_od"] / 2, h1 + 0.05, x, y, z0).fuse(
        Part.makeCone(p["boss_od"] / 2, p["boss_top_od"] / 2, h2, V(x, y, z0 + h1)))

def make_base_and_stem():
    p = P
    hy = hole_y(p)

    # Full-width contact plate (extends L/R past the 22 mm C–C screws)
    base = box(p["base_w"], p["base_l"], p["base_thk"], cy=0, cz=0)

    # Slightly thicker spine only in the middle for stiffness (still one solid)
    spine_w = p["screw_cc"] + 8.0  # between/over tabs, not past wing tips
    spine = box(spine_w, p["base_l"] - 2.0, 1.5, cy=0, cz=p["base_thk"] - 0.2)

    # M3 pilots through plate
    for x in (-p["screw_cc"]/2, p["screw_cc"]/2):
        base = base.cut(cyl(p["screw_d"]/2, p["base_thk"] + 0.4, x, hy, -0.1))

    elrs, bay_cy, bay_l = make_elrs_rear_slide()
    lfeet = make_l_feet()
    base = base.fuse(elrs).fuse(spine).fuse(lfeet)
    log(f"base+elrs+L solids={len(base.Solids)}")

    # Foot forward of M3 wells so bolts stay open from above
    foot_z0 = p["base_thk"] - p["embed"]
    foot = box(p["foot_xy"], p["foot_xy"], p["foot_h"] + p["embed"],
               cy=p["foot_cy"], cz=foot_z0)
    foot_top_z = foot_z0 + p["foot_h"] + p["embed"]
    rein = box(p["foot_xy"] + 2, p["foot_xy"] + 2, 2.5,
               cy=p["foot_cy"], cz=foot_top_z - 0.5)

    # Boom from inside foot up to GPS pad
    z_u = p["base_thk"] + p["rise"]
    boom_start = V(0, p["foot_cy"], foot_z0 + 1.0)
    boom_aim = V(0, -p["aft"], z_u - p["pad_thk"] / 2)
    direction = boom_aim.sub(boom_start)
    axis = App.Vector(direction); axis.normalize()
    boom_len = (z_u - 1.0 - boom_start.z) / axis.z
    boom = Part.makeCylinder(p["boom_r"], boom_len, boom_start, axis)

    pad = box(p["pad_xy"], p["pad_xy"], p["pad_thk"], cy=-p["aft"], cz=z_u - p["pad_thk"])

    stem = base.fuse(foot).fuse(rein).fuse(boom).fuse(pad)
    log(f"base+foot+boom solids={len(stem.Solids)} foot_cy={p['foot_cy']} hole_y={hy:.2f}")
    if len(stem.Solids) != 1:
        bridge = box(p["foot_xy"] - 2, p["foot_xy"] - 2, 8.0,
                     cy=p["foot_cy"], cz=p["base_thk"] - 1)
        stem = stem.fuse(bridge)
        log(f"after bridge solids={len(stem.Solids)}")

    # Clear M3 screw-down wells: anything ABOVE the plate near each hole is cut away
    # so a driver/bolt head has room. Plate itself keeps the pilot only.
    for x in (-p["screw_cc"]/2, p["screw_cc"]/2):
        well = cyl(p["m3_access_r"], 40.0, x, hy, p["base_thk"] - 0.05)
        stem = stem.cut(well)
        # Re-cut pilot through plate (well starts at plate top)
        stem = stem.cut(cyl(p["screw_d"]/2, p["base_thk"] + 0.4, x, hy, -0.1))

    # Antennas on ELRS side
    vx, vy = 7.0, bay_cy - bay_l / 2 - 3.0
    v_tube = cyl(p["ant_od"]/2, p["ant_len_v"], vx, vy, -2.0).cut(
        cyl(p["ant_id"]/2, p["ant_len_v"] + 0.4, vx, vy, -2.1))
    hx, hy_ant, hz = vx - 2, vy - 2.0, 2.0
    h_tube = cyl(p["ant_od"]/2, p["ant_len_h"], hx - p["ant_len_h"]/2, hy_ant, hz, axis=V(1, 0, 0)).cut(
        cyl(p["ant_id"]/2, p["ant_len_h"] + 0.4, hx - p["ant_len_h"]/2 - 0.2, hy_ant, hz, axis=V(1, 0, 0)))
    join = box(12.0, 8.0, 4.0, cx=vx - 2, cy=vy + 2, cz=0)
    stem = stem.fuse(v_tube).fuse(h_tube).fuse(join)
    stem = stem.cut(cyl(p["ant_id"]/2, p["ant_len_v"] + 1, vx, vy, -2.2))
    stem = stem.cut(cyl(p["ant_id"]/2, p["ant_len_h"] + 1, hx - p["ant_len_h"]/2 - 0.3, hy_ant, hz, axis=V(1, 0, 0)))

    # GPS deck
    cy = -p["aft"]
    half = p["m2_spacing"] / 2
    exit_cy = cy - p["gps_xy"] / 2 + 2.5
    stem = stem.cut(box(p["cable_exit_w"], 6.5, p["pad_thk"] + p["plate_floor"] + 2.0,
                        cy=exit_cy, cz=z_u - p["pad_thk"] - 0.5))
    stem = stem.cut(box(p["cable_exit_w"], 14.0, p["pad_thk"] + 0.5, cy=cy - 4.0, cz=z_u - p["pad_thk"] - 0.2))

    floor = box(p["plate"], p["plate"], p["plate_floor"], cy=cy, cz=z_u)
    floor = floor.cut(box(p["cable_exit_w"], 7.0, p["plate_floor"] + 0.6, cy=exit_cy, cz=z_u - 0.2))
    fence_outer = box(p["plate"], p["plate"], p["fence_h"] - p["plate_floor"], cy=cy, cz=z_u + p["plate_floor"])
    fence = fence_outer.cut(box(p["gps_xy"], p["gps_xy"], p["fence_h"], cy=cy, cz=z_u + p["plate_floor"] - 0.05))
    fence = fence.cut(box(p["cable_exit_w"], 8.0, p["fence_h"],
                          cy=cy - p["plate"]/2 + 2, cz=z_u + p["plate_floor"] - 0.05))
    for sx in (-1, 1):
        for sy in (-1, 1):
            fence = fence.cut(cyl(p["corner_r"], p["fence_h"] + 0.4,
                                  sx * (p["gps_xy"] / 2), cy + sy * (p["gps_xy"] / 2),
                                  z_u + p["plate_floor"] - 0.1))
    deck = floor.fuse(fence)
    for x in (-half, half):
        for yoff in (-half, half):
            deck = deck.fuse(make_boss(x, cy + yoff, z_u + p["plate_floor"], p))

    shape = stem.fuse(deck)
    m2_depth = p["boss_h"] + p["plate_floor"] + p["pad_thk"] + 1.0
    for x in (-half, half):
        for yoff in (-half, half):
            shape = shape.cut(cyl(p["m2_d"]/2, m2_depth, x, cy + yoff, z_u - p["pad_thk"] - 0.2))

    tip = Part.makePolygon([
        V(0, cy + p["plate"]/2 - 0.01, z_u + p["fence_h"] - 0.35),
        V(-1.5, cy + p["plate"]/2 - 2.4, z_u + p["fence_h"] - 0.35),
        V(1.5, cy + p["plate"]/2 - 2.4, z_u + p["fence_h"] - 0.35),
        V(0, cy + p["plate"]/2 - 0.01, z_u + p["fence_h"] - 0.35),
    ])
    shape = shape.cut(Part.Face(tip).extrude(V(0, 0, 0.45)))

    well = box(p["gps_xy"] - 0.3, p["gps_xy"] - 0.3, 15.0, cy=cy, cz=z_u + p["plate_floor"] + 0.02)
    well_cutter = well
    for x in (-half, half):
        for yoff in (-half, half):
            keep = cyl(p["boss_od"]/2 + 0.1, p["boss_h"] + 0.3, x, cy + yoff, z_u + p["plate_floor"] - 0.05)
            well_cutter = well_cutter.cut(keep)
    shape = shape.cut(well_cutter)
    shape = shape.cut(box(p["cable_exit_w"], 6.5, p["plate_floor"] + p["pad_thk"] + 1.0,
                          cy=exit_cy, cz=z_u - p["pad_thk"] - 0.3))
    for x in (-half, half):
        for yoff in (-half, half):
            shape = shape.cut(cyl(p["m2_d"]/2, m2_depth, x, cy + yoff, z_u - p["pad_thk"] - 0.2))

    # Final M3 access pass (in case fuse reintroduced material)
    for x in (-p["screw_cc"]/2, p["screw_cc"]/2):
        shape = shape.cut(cyl(p["m3_access_r"], 40.0, x, hy, p["base_thk"] - 0.05))
        shape = shape.cut(cyl(p["screw_d"]/2, p["base_thk"] + 0.4, x, hy, -0.1))

    return shape.removeSplitter()

doc = App.newDocument("SO1V6_GPS_ELRS_v3_22")
shape = make_base_and_stem()
log(f"FINAL solids={len(shape.Solids)}")
if len(shape.Solids) != 1:
    raise SystemExit(f"bad solids {len(shape.Solids)}")

p = P
hy = hole_y(p)
# Probe: wings exist at ±X outer edge
wing_probe = box(2, 10, p["base_thk"], cx=p["base_w"]/2 - 1, cy=0, cz=0)
log(f"wing material L/R tip={shape.common(wing_probe).Volume:.1f}")
# Outer tip of L horizontal arm (should have material)
l_tip_x = p["screw_cc"]/2 + p["l_outboard"] + p["l_vert_t"]/2 + p["l_foot_out"] - 1.0
l_tip = box(2, 8, p["l_foot_thk"], cx=l_tip_x, cy=0, cz=-p["l_drop"])
log(f"L outer tip material={shape.common(l_tip).Volume:.1f} at x={l_tip_x:.1f}")
# Probe: open air above M3 (access well) — common with a probe ABOVE plate should be ~0
access_probe = box(6, 6, 8, cx=p["screw_cc"]/2, cy=hy, cz=p["base_thk"] + 1)
log(f"above-M3 clutter (want ~0)={shape.common(access_probe).Volume:.1f}")
# Junction still solid
jprobe = box(10, 10, 1.0, cy=p["foot_cy"], cz=p["base_thk"] - 0.5)
log(f"junction material={shape.common(jprobe).Volume:.1f}")

obj = doc.addObject("Part::Feature", "GPS_ELRS_combo")
obj.Shape = shape
doc.recompute()
stl = f"{OUT}/SO1V6_GPS_ELRS_combo_v3_22.stl"
MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.08, AngularDeflection=0.1, Relative=False).write(stl)
doc.saveAs(f"{OUT}/SO1V6_GPS_ELRS_combo_v3_22.FCStd")
bb = shape.BoundBox
log(f"Wrote {stl} vol={shape.Volume/1000:.2f} cm3  bbox X={bb.XLength:.1f} Y={bb.YLength:.1f}")
log("DONE")
