# -*- coding: utf-8 -*-
"""v3.21 — ELRS underside extended: under-lips + wide shoulders for more frame contact."""
import FreeCAD as App
import Part
import MeshPart

OUT = "/workspace/gps-mount"
P = dict(
    screw_cc=22.0, screw_d=2.5,
    base_l=38.0, base_w=48.0, base_thk=5.0,
    m3_access_r=5.0,
    # Carbon tab sandwich (under-lips)
    carbon_thk=2.2,      # clearance for carbon between base and lip
    lip_thk=2.2,         # under-lip thickness
    tab_pad_w=14.0,      # contact width under each tab (X)
    # ELRS bay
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
    foot_cy=4.0,
)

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
    # Small antenna ears kept
    for x in (-bay_w / 2 - 1.2, bay_w / 2 + 1.2):
        ear = box(3.0, 6.0, 2.0, cx=x, cy=bay_cy, cz=-ph + 0.5)
        ear = ear.cut(cyl(1.4, 4, x, bay_cy - 3.2, -ph + 1.5, axis=V(0, 1, 0)))
        shell = shell.fuse(ear)
    return shell, bay_cy, bay_l, ph

def make_frame_under_contact():
    """Wide under-shoulders + carbon-tab under-lips fused up into base bottom (z=0)."""
    p = P
    hy = hole_y(p)
    gap = p["carbon_thk"]
    lip_z0 = -gap - p["lip_thk"]  # bottom of under-lip
    pad_l = p["base_l"] - 2.0

    # Center shoulder under base: bridges ELRS bay to outer pads (hangs below z=0)
    # Top of shoulder fuses into base at z=0; bottom stops above lip so tabs can slide in at sides
    shoulder_h = gap + p["lip_thk"]
    # Inner span between tabs (doesn't block carbon) — fills the gap between the two tabs
    inner_w = p["screw_cc"] - p["tab_pad_w"] + 2.0
    if inner_w < 8.0:
        inner_w = 8.0
    # Full-width under-deck: contacts frame area, open carbon channels at tab X
    under = box(p["base_w"] - 2.0, pad_l, p["lip_thk"], cy=0, cz=lip_z0)

    # Vertical webs linking under-deck up to base bottom (at z=0), OUTBOARD and INBOARD of tabs
    # Leave a carbon channel: no web in the tab pad band at each screw_cc
    for sx in (-1, 1):
        # Outboard wall (outside each tab) — extends contact to the side
        ox = sx * (p["screw_cc"]/2 + p["tab_pad_w"]/2 - 1.0)
        out_wall = box(2.5, pad_l, shoulder_h, cx=ox, cy=0, cz=lip_z0)
        under = under.fuse(out_wall)
        # Inboard wall (toward center from each tab)
        ix = sx * (p["screw_cc"]/2 - p["tab_pad_w"]/2 + 1.0)
        in_wall = box(2.5, pad_l, shoulder_h, cx=ix, cy=0, cz=lip_z0)
        under = under.fuse(in_wall)

    # Extra side wings: extend under-deck tips further under base wings for more contact
    for sx in (-1, 1):
        wing = box(6.0, pad_l, p["lip_thk"],
                   cx=sx * (p["base_w"]/2 - 4.0), cy=0, cz=lip_z0)
        wing_wall = box(2.0, pad_l, shoulder_h,
                        cx=sx * (p["base_w"]/2 - 2.5), cy=0, cz=lip_z0)
        under = under.fuse(wing).fuse(wing_wall)

    # Front/aft end walls (close the sandwich a bit, leave aft open enough for ELRS slide)
    for cy_end, ysz in ((pad_l/2 - 1.5, 3.0),):
        end = box(p["base_w"] - 6.0, ysz, shoulder_h, cy=cy_end, cz=lip_z0)
        # Cut carbon tab channels through the end wall
        for x in (-p["screw_cc"]/2, p["screw_cc"]/2):
            end = end.cut(box(p["tab_pad_w"] + 1.0, ysz + 1.0, gap + 0.4,
                              cx=x, cy=cy_end, cz=-gap - 0.1))
        under = under.fuse(end)

    # Screw clearance through under-lips (so M3 can pass the carbon slot)
    for x in (-p["screw_cc"]/2, p["screw_cc"]/2):
        under = under.cut(cyl(2.0, shoulder_h + 1.0, x, hy, lip_z0 - 0.2))

    # Carbon channel: ensure open slot under each tab between base and lip
    for x in (-p["screw_cc"]/2, p["screw_cc"]/2):
        channel = box(p["tab_pad_w"], pad_l + 2.0, gap + 0.15, cx=x, cy=0, cz=-gap - 0.05)
        under = under.cut(channel)

    return under

def make_boss(x, y, z0, p):
    h1 = p["boss_h"] - 1.5
    h2 = 1.5
    return cyl(p["boss_od"] / 2, h1 + 0.05, x, y, z0).fuse(
        Part.makeCone(p["boss_od"] / 2, p["boss_top_od"] / 2, h2, V(x, y, z0 + h1)))

def make_base_and_stem():
    p = P
    hy = hole_y(p)

    base = box(p["base_w"], p["base_l"], p["base_thk"], cy=0, cz=0)
    spine_w = p["screw_cc"] + 8.0
    spine = box(spine_w, p["base_l"] - 2.0, 1.5, cy=0, cz=p["base_thk"] - 0.2)

    for x in (-p["screw_cc"]/2, p["screw_cc"]/2):
        base = base.cut(cyl(p["screw_d"]/2, p["base_thk"] + 0.4, x, hy, -0.1))

    elrs, bay_cy, bay_l, ph = make_elrs_rear_slide()
    under = make_frame_under_contact()
    # Fuse ELRS + under-contact into base (overlap into z=0..1)
    bridge = box(p["base_w"] - 4.0, p["base_l"] - 4.0, 2.0, cy=0, cz=-1.0)
    base = base.fuse(elrs).fuse(under).fuse(bridge).fuse(spine)
    log(f"base+elrs+under solids={len(base.Solids)}")

    foot_z0 = p["base_thk"] - p["embed"]
    foot = box(p["foot_xy"], p["foot_xy"], p["foot_h"] + p["embed"],
               cy=p["foot_cy"], cz=foot_z0)
    foot_top_z = foot_z0 + p["foot_h"] + p["embed"]
    rein = box(p["foot_xy"] + 2, p["foot_xy"] + 2, 2.5,
               cy=p["foot_cy"], cz=foot_top_z - 0.5)

    z_u = p["base_thk"] + p["rise"]
    boom_start = V(0, p["foot_cy"], foot_z0 + 1.0)
    boom_aim = V(0, -p["aft"], z_u - p["pad_thk"] / 2)
    direction = boom_aim.sub(boom_start)
    axis = App.Vector(direction); axis.normalize()
    boom_len = (z_u - 1.0 - boom_start.z) / axis.z
    boom = Part.makeCylinder(p["boom_r"], boom_len, boom_start, axis)

    pad = box(p["pad_xy"], p["pad_xy"], p["pad_thk"], cy=-p["aft"], cz=z_u - p["pad_thk"])

    stem = base.fuse(foot).fuse(rein).fuse(boom).fuse(pad)
    log(f"base+foot+boom solids={len(stem.Solids)}")
    if len(stem.Solids) != 1:
        b2 = box(p["foot_xy"] - 2, p["foot_xy"] - 2, 8.0,
                 cy=p["foot_cy"], cz=p["base_thk"] - 1)
        stem = stem.fuse(b2)
        log(f"after bridge solids={len(stem.Solids)}")

    for x in (-p["screw_cc"]/2, p["screw_cc"]/2):
        stem = stem.cut(cyl(p["m3_access_r"], 40.0, x, hy, p["base_thk"] - 0.05))
        stem = stem.cut(cyl(p["screw_d"]/2, p["base_thk"] + 0.4, x, hy, -0.1))
        # Keep under-lip screw clearance
        stem = stem.cut(cyl(2.0, 8.0, x, hy, -p["carbon_thk"] - p["lip_thk"] - 0.2))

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

    for x in (-p["screw_cc"]/2, p["screw_cc"]/2):
        shape = shape.cut(cyl(p["m3_access_r"], 40.0, x, hy, p["base_thk"] - 0.05))
        shape = shape.cut(cyl(p["screw_d"]/2, p["base_thk"] + 0.4, x, hy, -0.1))
        shape = shape.cut(cyl(2.0, 8.0, x, hy, -p["carbon_thk"] - p["lip_thk"] - 0.2))
        # Re-open carbon channel under tabs
        shape = shape.cut(box(p["tab_pad_w"], p["base_l"], p["carbon_thk"] + 0.1,
                              cx=x, cy=0, cz=-p["carbon_thk"] - 0.05))

    return shape.removeSplitter()

doc = App.newDocument("SO1V6_GPS_ELRS_v3_21")
shape = make_base_and_stem()
log(f"FINAL solids={len(shape.Solids)}")
if len(shape.Solids) != 1:
    raise SystemExit(f"bad solids {len(shape.Solids)}")

p = P
hy = hole_y(p)
lip_probe = box(8, 20, p["lip_thk"], cx=p["base_w"]/2 - 5, cy=0, cz=-p["carbon_thk"] - p["lip_thk"])
log(f"under-wing lip material={shape.common(lip_probe).Volume:.1f}")
chan = box(p["tab_pad_w"]-1, 10, p["carbon_thk"]-0.2, cx=p["screw_cc"]/2, cy=0, cz=-p["carbon_thk"]+0.1)
log(f"carbon channel free (want ~0 material)={shape.common(chan).Volume:.1f}")
access = box(6, 6, 8, cx=p["screw_cc"]/2, cy=hy, cz=p["base_thk"] + 1)
log(f"above-M3 clutter={shape.common(access).Volume:.1f}")

obj = doc.addObject("Part::Feature", "GPS_ELRS_combo")
obj.Shape = shape
doc.recompute()
stl = f"{OUT}/SO1V6_GPS_ELRS_combo_v3_21.stl"
MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.08, AngularDeflection=0.1, Relative=False).write(stl)
doc.saveAs(f"{OUT}/SO1V6_GPS_ELRS_combo_v3_21.FCStd")
bb = shape.BoundBox
log(f"Wrote {stl} vol={shape.Volume/1000:.2f} cm3  Zspan={bb.ZMin:.1f}..{bb.ZMax:.1f}")
log("DONE")
