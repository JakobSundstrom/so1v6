# -*- coding: utf-8 -*-
"""v3.41 — concave M3 relief where ELRS outer wall crowds the holes; rails unmoved."""
import FreeCAD as App
import Part
import MeshPart
import os

OUT = "/workspace/gps-mount"
P = dict(
    screw_cc=22.0, screw_d=2.5,
    # Wider L/R contact on carbon tabs; a bit longer along tabs
    base_l=38.0, base_w=30.0, base_thk=5.0,
    # Thin side wings beyond the thick spine (same Z bottom = full contact)
    wing_extra_x=0.0,  # already in base_w
    # Keep a clear tool/bolt zone around each M3 (radius)
    m3_access_r=5.0,
    elrs_l=27.6, elrs_w=16.5,
    elrs_board_z=4.0, elrs_wire_relief=1.4,
    elrs_wall=1.6, elrs_rail_w=1.7, elrs_lip=0.55,
    ant_id=5.1, ant_od=7.1, ant_len_v=28.0, ant_len_h=28.0,
    rise=60.0, aft=50.0,
    boom_r=5.5,
    plate=34.0, plate_floor=2.2,
    gps_xy=32.4,
    m2_spacing=26.0, m2_d=1.8,
    boss_h=5.0, boss_od=5.5, boss_top_od=3.6,
    fence_h=7.5, cable_exit_w=9.0,
    pad_xy=32.0, pad_thk=4.5,
    corner_r=3.2,
    foot_xy=18.0, foot_h=6.0,
    embed=2.5,
    # Foot sits forward of M3 wells so it does not cover bolt access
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
    # EXISTING side L's: grow the horizontal foot outward from each ELRS side wall
    # (do NOT add a second pair — only stretch these)
    # L-flaps align with base width (outer tip at ±base_w/2)
    l_foot_thk = 1.6  # was 2.5; bottom pad thinner
    l_foot_y = 14.0
    target_half = p["base_w"] / 2  # 15 mm
    for sx in (-1, 1):
        wall_x = sx * (bay_w / 2)
        hz0 = -ph
        l_foot_out = max(2.0, abs(target_half) - abs(wall_x))
        total_x = l_foot_out + 2.0
        hx = wall_x + sx * ((l_foot_out - 2.0) / 2)
        foot = box(total_x, l_foot_y, l_foot_thk, cx=hx, cy=bay_cy, cz=hz0)
        # Thin rise at wall only — leaves open gap above outward pad
        rise_w = 1.6
        rise = box(rise_w, l_foot_y, ph + 1.2,
                   cx=wall_x + sx * (rise_w / 2),
                   cy=bay_cy, cz=hz0)
        shell = shell.fuse(foot.fuse(rise))
    # Carve open channel above outward pads (pad top → underside of base)
    for sx in (-1, 1):
        wall_x = sx * (bay_w / 2)
        l_foot_out = max(2.0, abs(target_half) - abs(wall_x))
        clear_w = max(1.2, l_foot_out - 1.6)
        clear_cx = wall_x + sx * (1.6 + clear_w / 2)
        clear = box(clear_w, l_foot_y + 0.5, ph - l_foot_thk - 0.15,
                    cx=clear_cx, cy=bay_cy, cz=-ph + l_foot_thk + 0.05)
        shell = shell.cut(clear)
    if len(shell.Solids) != 1:
        bridge = box(bay_w + 4.0, 4.0, l_foot_thk, cy=bay_cy, cz=-ph)
        shell = shell.fuse(bridge)
        log(f"ELRS after L-bridge solids={len(shell.Solids)}")
    return shell, bay_cy, bay_l

def make_boss(x, y, z0, p):
    # Flat-top cylinder bosses (no taper cone)
    return cyl(p["boss_od"] / 2, p["boss_h"], x, y, z0)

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
    base = base.fuse(elrs).fuse(spine)

    # Foot forward of M3 wells so bolts stay open from above
    foot_z0 = p["base_thk"] - p["embed"]
    foot = box(p["foot_xy"], p["foot_xy"], p["foot_h"] + p["embed"],
               cy=p["foot_cy"], cz=foot_z0)
    foot_top_z = foot_z0 + p["foot_h"] + p["embed"]
    rein = box(p["foot_xy"] + 2, p["foot_xy"] + 2, 2.5,
               cy=p["foot_cy"], cz=foot_top_z - 0.5)

    # Boom from inside foot up into GPS pad (thick tube) — pad must fully cover it
    z_u = p["base_thk"] + p["rise"]
    boom_start = V(0, p["foot_cy"], foot_z0 + 1.0)
    # Aim near top of pad so cylinder is buried in pad material
    boom_aim = V(0, -p["aft"], z_u - 0.8)
    direction = boom_aim.sub(boom_start)
    axis = App.Vector(direction); axis.normalize()
    boom_len = (z_u + 0.5 - boom_start.z) / axis.z
    boom = Part.makeCylinder(p["boom_r"], boom_len, boom_start, axis)

    pad = box(p["pad_xy"], p["pad_xy"], p["pad_thk"], cy=-p["aft"], cz=z_u - p["pad_thk"])
    # Solid vertical cap: fully covers boom OD in pad (+ into floor later)
    boom_cap = cyl(p["boom_r"] + 2.5, p["pad_thk"] + 1.0,
                   0, -p["aft"], z_u - p["pad_thk"] - 0.3)

    stem = base.fuse(foot).fuse(rein).fuse(boom).fuse(pad).fuse(boom_cap)
    log(f"base+foot+boom solids={len(stem.Solids)} foot_cy={p['foot_cy']} hole_y={hy:.2f}")
    if len(stem.Solids) != 1:
        bridge = box(p["foot_xy"] - 2, p["foot_xy"] - 2, 8.0,
                     cy=p["foot_cy"], cz=p["base_thk"] - 1)
        stem = stem.fuse(bridge)
        log(f"after bridge solids={len(stem.Solids)}")

    # Clear M3 screw-down wells: anything ABOVE the plate near each hole is cut away
    # so a driver/bolt head has room. Plate itself keeps the pilot only.
    for x in (-p["screw_cc"]/2, p["screw_cc"]/2):
        # Concave relief around M3: notches ELRS outer wall where it crowds the hole
        # (rails inside the pocket stay put — this only clears around the screw)
        stem = stem.cut(cyl(3.8, 20.0, x, hy, -8.0))
        # Modest top access well
        stem = stem.cut(cyl(4.0, 40.0, x, hy, p["base_thk"] - 0.8))
        stem = stem.cut(cyl(p["screw_d"]/2, p["base_thk"] + 0.4, x, hy, -0.1))

    # Antennas on ELRS side
    vx, vy = 12.5, bay_cy - bay_l / 2 - 3.0  # +X clear of boom (was 7.0)
    v_tube = cyl(p["ant_od"]/2, p["ant_len_v"], vx, vy, -2.0).cut(
        cyl(p["ant_id"]/2, p["ant_len_v"] + 0.4, vx, vy, -2.1))
    # Offset H tube aft of V (centerline clearance > OD) so solids do not cut through
    hx, hy_ant, hz = vx, vy - 8.0, 0.5
    h_tube = cyl(p["ant_od"]/2, p["ant_len_h"], hx - p["ant_len_h"]/2, hy_ant, hz, axis=V(1, 0, 0)).cut(
        cyl(p["ant_id"]/2, p["ant_len_h"] + 0.4, hx - p["ant_len_h"]/2 - 0.2, hy_ant, hz, axis=V(1, 0, 0)))
    # Slim join around V/H (aft of ELRS — solid bridge, not carved by M3 keepouts)
    join = box(7.0, abs(vy - hy_ant) + 4.0, 5.0,
               cx=vx, cy=(vy + hy_ant) / 2, cz=-1.0)
    elrs_aft = bay_cy - bay_l / 2
    base_aft = -p["base_l"] / 2
    # Riser: join up into base plate (no M3 cylinder carved through this)
    riser = box(6.0, 7.0, p["base_thk"] + 3.5, cx=vx, cy=vy + 1.5, cz=-1.5)
    # Tongue: extend plate aft over riser/join — closes the gap
    tongue_back = min(vy - 1.0, hy_ant)
    tongue_front = base_aft + 2.0
    tongue = box(6.0, abs(tongue_front - tongue_back) + 0.5, p["base_thk"],
                 cx=vx, cy=(tongue_front + tongue_back) / 2, cz=0)
    # Extra filler slab right at the former slit (base aft edge ↔ antenna block)
    filler = box(6.0, 5.0, p["base_thk"] + 2.0,
                 cx=vx, cy=(base_aft + vy) / 2, cz=-0.5)
    stem = stem.fuse(join).fuse(riser).fuse(tongue).fuse(filler).fuse(v_tube).fuse(h_tube)
    stem = stem.cut(cyl(p["ant_id"]/2, p["ant_len_v"] + 1, vx, vy, -2.2))
    stem = stem.cut(cyl(p["ant_id"]/2, p["ant_len_h"] + 1, hx - p["ant_len_h"]/2 - 0.3, hy_ant, hz, axis=V(1, 0, 0)))
    # M3: pilot through full stack + modest TOP access well only (above plate)
    # Do NOT carve a deep keepout through the underside bridge (that reopened the gap)
    for x in (-p["screw_cc"]/2, p["screw_cc"]/2):
        stem = stem.cut(cyl(3.8, 20.0, x, hy, -8.0))  # concave relief vs ELRS outer
        stem = stem.cut(cyl(p["screw_d"]/2, p["base_thk"] + 3.0, x, hy, -1.5))
        stem = stem.cut(cyl(4.0, 40.0, x, hy, p["base_thk"] - 0.8))

    # GPS deck
    cy = -p["aft"]
    half = p["m2_spacing"] / 2
    exit_cy = cy - p["gps_xy"] / 2 + 2.5
    # Cable exits stay OUTSIDE boom OD so pad fully covers the thick tube
    keep_r = p["boom_r"] + 1.8
    keep = cyl(keep_r, p["pad_thk"] + p["plate_floor"] + 4.0, 0, cy, z_u - p["pad_thk"] - 1.0)
    cut1 = box(p["cable_exit_w"], 6.5, p["pad_thk"] + p["plate_floor"] + 2.0,
               cy=exit_cy, cz=z_u - p["pad_thk"] - 0.5).cut(keep)
    # No long center pad cut over the boom — that was carving the crescent
    stem = stem.cut(cut1)

    floor = box(p["plate"], p["plate"], p["plate_floor"], cy=cy, cz=z_u)
    # Floor cable notch only at aft lip, protected around boom
    floor_cut = box(p["cable_exit_w"], 7.0, p["plate_floor"] + 0.6, cy=exit_cy, cz=z_u - 0.2).cut(keep)
    floor = floor.cut(floor_cut)
    # Extra floor plug over boom so top surface is solid over the tube
    floor = floor.fuse(cyl(keep_r, p["plate_floor"] + 0.2, 0, cy, z_u - 0.05))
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
    later = box(p["cable_exit_w"], 6.5, p["plate_floor"] + p["pad_thk"] + 1.0,
                cy=exit_cy, cz=z_u - p["pad_thk"] - 0.3)
    later = later.cut(cyl(p["boom_r"] + 1.8, p["pad_thk"] + p["plate_floor"] + 4.0,
                          0, cy, z_u - p["pad_thk"] - 1.0))
    shape = shape.cut(later)
    for x in (-half, half):
        for yoff in (-half, half):
            shape = shape.cut(cyl(p["m2_d"]/2, m2_depth, x, cy + yoff, z_u - p["pad_thk"] - 0.2))

    # Final M3 access pass (in case fuse reintroduced material)
    for x in (-p["screw_cc"]/2, p["screw_cc"]/2):
        shape = shape.cut(cyl(p["m3_access_r"], 40.0, x, hy, p["base_thk"] - 0.05))
        shape = shape.cut(cyl(p["screw_d"]/2, p["base_thk"] + 0.4, x, hy, -0.1))

    return shape.removeSplitter()

doc = App.newDocument("SO1V6_GPS_ELRS_v3_41")
shape = make_base_and_stem()
shape = shape.removeSplitter()
log(f"FINAL solids={len(shape.Solids)}")
if len(shape.Solids) != 1:
    s0 = shape.Solids[0]
    for s in shape.Solids[1:]:
        s0 = s0.fuse(s)
    shape = s0.removeSplitter()
    log(f"after force-fuse solids={len(shape.Solids)}")
if len(shape.Solids) != 1:
    raise SystemExit(f"bad solids {len(shape.Solids)}")

p = P
hy = hole_y(p)
# Probe: wings exist at ±X outer edge
wing_probe = box(2, 10, p["base_thk"], cx=p["base_w"]/2 - 1, cy=0, cz=0)
log(f"wing material L/R tip={shape.common(wing_probe).Volume:.1f}")
# Tip of EXTENDED original L (ELRS wall + 14mm out) — should exist
bay_w = p["elrs_w"] + 2 * p["elrs_wall"]
ph = p["elrs_wall"] + p["elrs_wire_relief"] + p["elrs_board_z"]
ltip_x = p["base_w"]/2 - 1.0
ltip = box(2, 8, 2.0, cx=ltip_x, cy=-2.0, cz=-ph)
log(f"L tip at base edge={shape.common(ltip).Volume:.1f} at x={ltip_x:.1f}")
log(f"base_w={p['base_w']:.1f}")
# Gap check: material just under base above the L rise (z=-0.5) should be solid
gap = box(2, 8, 0.8, cx=bay_w/2 + 1.0, cy=-2.0, cz=-0.6)
log(f"L-to-base connection (want >>0)={shape.common(gap).Volume:.1f}")
# GPS pad solid over boom OD at underside of floor (no crescent)
zu = P["base_thk"] + P["rise"]
ring = cyl(P["boom_r"] + 0.3, 1.0, 0, -P["aft"], zu + 0.2).cut(
    cyl(1.0, 1.2, 0, -P["aft"], zu + 0.1))
log(f"GPS pad cover over boom (want >>0)={shape.common(ring).Volume:.1f}")
# Gap between antenna block and base should be filled
gap = box(2, 2, 4, cx=12.5, cy=-20.5, cz=0.5)
log(f"ant-to-base fill (want >>0)={shape.common(gap).Volume:.1f}")
# Antenna V/H should not heavily intersect (common volume of solid tubes ~0 ideal)
# Approximate: probe at old crossing — weak check via separate OD shells

# Ensure NO extra outer L far out (v3.22 had tip ~32)
far = box(2, 8, 2.5, cx=30.0, cy=0, cz=-4.5)
log(f"spurious far L at x=30 (want 0)={shape.common(far).Volume:.1f}")
# Probe: open air above M3 (access well) — common with a probe ABOVE plate should be ~0
access_probe = box(6, 6, 8, cx=p["screw_cc"]/2, cy=hy, cz=p["base_thk"] + 1)
log(f"above-M3 clutter (want ~0)={shape.common(access_probe).Volume:.1f}")
# Junction still solid
jprobe = box(10, 10, 1.0, cy=p["foot_cy"], cz=p["base_thk"] - 0.5)
log(f"junction material={shape.common(jprobe).Volume:.1f}")

obj = doc.addObject("Part::Feature", "GPS_ELRS_combo")
obj.Shape = shape
doc.recompute()
stl = f"{OUT}/SO1V6_GPS_ELRS_combo_v3_41.stl"
MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.08, AngularDeflection=0.1, Relative=False).write(stl)
doc.saveAs(f"{OUT}/SO1V6_GPS_ELRS_combo_v3_41.FCStd")
bb = shape.BoundBox
log(f"Wrote {stl} vol={shape.Volume/1000:.2f} cm3  bbox X={bb.XLength:.1f} Y={bb.YLength:.1f}")
log("DONE")
