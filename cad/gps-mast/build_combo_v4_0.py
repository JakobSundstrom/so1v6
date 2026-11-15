# -*- coding: utf-8 -*-
"""v4.0 — ELRS pocket along the boom (diagonal), not under the base; rest from v3.38."""
import FreeCAD as App
import Part
import MeshPart
import math

OUT = "/workspace/gps-mount"
P = dict(
    screw_cc=22.0, screw_d=2.5,
    base_l=38.0, base_w=30.0, base_thk=5.0,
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
    foot_cy=4.0,
    # Where along boom the ELRS pocket sits (0=foot, 1=GPS)
    elrs_along=0.32,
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

def make_boss(x, y, z0, p):
    return cyl(p["boss_od"] / 2, p["boss_h"], x, y, z0)

def make_l_flaps_on_base():
    """Frame L-flaps under the base (no ELRS pocket under base)."""
    p = P
    l_foot_thk = 2.5
    l_foot_y = 14.0
    drop = 4.5
    target_half = p["base_w"] / 2
    # Verticals sit just inside base edges, feet flush to ±base_w/2
    parts = None
    for sx in (-1, 1):
        wall_x = sx * (target_half - 1.6)
        hz0 = -drop
        l_foot_out = max(2.0, abs(target_half) - abs(wall_x) + 1.6)
        total_x = l_foot_out + 2.0
        hx = wall_x + sx * ((l_foot_out - 2.0) / 2)
        foot = box(total_x, l_foot_y, l_foot_thk, cx=hx, cy=-2.0, cz=hz0)
        rise = box(3.0, l_foot_y, drop + 1.2,
                   cx=wall_x, cy=-2.0, cz=hz0)
        foot = foot.fuse(rise)
        parts = foot if parts is None else parts.fuse(foot)
    return parts

def boom_basis(axis):
    """Orthonormal frame: along=axis, radial≈+X, across = along×radial."""
    ax = App.Vector(axis); ax.normalize()
    world_x = App.Vector(1, 0, 0)
    radial = world_x.sub(App.Vector(ax.dot(world_x) * ax.x,
                                    ax.dot(world_x) * ax.y,
                                    ax.dot(world_x) * ax.z))
    if radial.Length < 1e-3:
        world_y = App.Vector(0, 1, 0)
        radial = world_y.sub(App.Vector(ax.dot(world_y) * ax.x,
                                        ax.dot(world_y) * ax.y,
                                        ax.dot(world_y) * ax.z))
    radial.normalize()
    across = ax.cross(radial); across.normalize()
    radial = across.cross(ax); radial.normalize()
    return ax, radial, across

def place_local(shape, origin, along, radial, across):
    """Local X=across, Y=along boom, Z=radial out from boom."""
    mat = App.Matrix()
    mat.A11, mat.A21, mat.A31 = across.x, across.y, across.z
    mat.A12, mat.A22, mat.A32 = along.x, along.y, along.z
    mat.A13, mat.A23, mat.A33 = radial.x, radial.y, radial.z
    mat.A14, mat.A24, mat.A34 = origin.x, origin.y, origin.z
    return shape.transformGeometry(mat)

def make_elrs_local():
    """ELRS rear-slide pocket in local coords. Y=length, Z=depth, X=width.
    Open at -Y (toward base) for wire-end-first insert. Floor at z=0 (against boom)."""
    p = P
    bay_l = p["elrs_l"] + 6.0
    bay_w = p["elrs_w"] + 2 * p["elrs_wall"]
    rail_h = p["elrs_wire_relief"]
    cavity_h = rail_h + p["elrs_board_z"]
    floor_t = p["elrs_wall"]
    ph = floor_t + cavity_h
    # Center bay on Y=0, floor at z=0
    outer = box(bay_w, bay_l, ph, cz=0)
    cavity = box(p["elrs_w"], bay_l + 4.0, cavity_h + 0.1, cy=-1.0, cz=floor_t)
    shell = outer.cut(cavity)
    for sx in (-1, 1):
        rx = sx * (p["elrs_w"] / 2 - p["elrs_rail_w"] / 2)
        shell = shell.fuse(box(p["elrs_rail_w"], p["elrs_l"] + 2.0, rail_h,
                               cx=rx, cy=1.0, cz=floor_t))
    # Open insert end at -Y
    shell = shell.cut(box(p["elrs_w"] + 1.0, 8.0, cavity_h + floor_t + 0.5,
                          cy=-bay_l / 2, cz=floor_t - 0.2))
    # Wire relief cut in floor (center strip)
    shell = shell.cut(box(p["elrs_w"] - 2 * p["elrs_rail_w"] - 0.4, bay_l + 2,
                          floor_t + 0.4, cy=0, cz=-0.1))
    # Small retention lips near open end
    for sx in (-1, 1):
        shell = shell.fuse(box(p["elrs_lip"], 2.0, 1.0,
                               cx=sx * (p["elrs_w"] / 2 - p["elrs_lip"] / 2),
                               cy=-bay_l / 2 + 5.0, cz=ph - 1.0))
    if len(shell.Solids) != 1:
        s0 = shell.Solids[0]
        for s in shell.Solids[1:]:
            s0 = s0.fuse(s)
        shell = s0
    return shell, bay_l, bay_w, ph

def make_base_and_stem():
    p = P
    hy = hole_y(p)

    base = box(p["base_w"], p["base_l"], p["base_thk"], cy=0, cz=0)
    spine_w = p["screw_cc"] + 8.0
    spine = box(spine_w, p["base_l"] - 2.0, 1.5, cy=0, cz=p["base_thk"] - 0.2)
    for x in (-p["screw_cc"]/2, p["screw_cc"]/2):
        base = base.cut(cyl(p["screw_d"]/2, p["base_thk"] + 0.4, x, hy, -0.1))

    flaps = make_l_flaps_on_base()
    base = base.fuse(spine).fuse(flaps)
    log(f"base+flaps solids={len(base.Solids)}")

    foot_z0 = p["base_thk"] - p["embed"]
    foot = box(p["foot_xy"], p["foot_xy"], p["foot_h"] + p["embed"],
               cy=p["foot_cy"], cz=foot_z0)
    foot_top_z = foot_z0 + p["foot_h"] + p["embed"]
    rein = box(p["foot_xy"] + 2, p["foot_xy"] + 2, 2.5,
               cy=p["foot_cy"], cz=foot_top_z - 0.5)

    z_u = p["base_thk"] + p["rise"]
    boom_start = V(0, p["foot_cy"], foot_z0 + 1.0)
    boom_aim = V(0, -p["aft"], z_u - 0.8)
    direction = boom_aim.sub(boom_start)
    axis = App.Vector(direction); axis.normalize()
    boom_len = (z_u + 0.5 - boom_start.z) / axis.z
    boom = Part.makeCylinder(p["boom_r"], boom_len, boom_start, axis)

    pad = box(p["pad_xy"], p["pad_xy"], p["pad_thk"], cy=-p["aft"], cz=z_u - p["pad_thk"])
    boom_cap = cyl(p["boom_r"] + 2.5, p["pad_thk"] + 1.0,
                   0, -p["aft"], z_u - p["pad_thk"] - 0.3)

    stem = base.fuse(foot).fuse(rein).fuse(boom).fuse(pad).fuse(boom_cap)
    log(f"base+boom solids={len(stem.Solids)}")
    if len(stem.Solids) != 1:
        bridge = box(p["foot_xy"] - 2, p["foot_xy"] - 2, 8.0,
                     cy=p["foot_cy"], cz=p["base_thk"] - 1)
        stem = stem.fuse(bridge)
        log(f"after bridge solids={len(stem.Solids)}")

    for x in (-p["screw_cc"]/2, p["screw_cc"]/2):
        stem = stem.cut(cyl(4.0, 40.0, x, hy, p["base_thk"] - 0.8))
        stem = stem.cut(cyl(p["screw_d"]/2, p["base_thk"] + 0.4, x, hy, -0.1))

    # --- ELRS along boom (diagonal) ---
    along, radial, across = boom_basis(axis)
    elrs_local, bay_l, bay_w, ph = make_elrs_local()
    # Origin: on boom surface, mid pocket; floor (z=0) against boom
    t_along = p["elrs_along"] * boom_len
    origin = boom_start.add(App.Vector(along.x * t_along, along.y * t_along, along.z * t_along))
    origin = origin.add(App.Vector(radial.x * p["boom_r"], radial.y * p["boom_r"], radial.z * p["boom_r"]))
    elrs = place_local(elrs_local, origin, along, radial, across)
    # Web fuse into boom
    web = Part.makeCylinder(p["boom_r"] + 2.2, bay_l * 0.7,
                            origin.add(App.Vector(along.x * (-bay_l * 0.25),
                                                  along.y * (-bay_l * 0.25),
                                                  along.z * (-bay_l * 0.25))),
                            along)
    # Hollow the web so it doesn't fill boom? Keep solid for strength - it's fused to boom
    stem = stem.fuse(elrs).fuse(web)
    log(f"after diagonal ELRS solids={len(stem.Solids)}")
    if len(stem.Solids) != 1:
        # Extra collar at attach
        collar = Part.makeCylinder(p["boom_r"] + 3.0, 12.0, origin.add(App.Vector(-along.x*4, -along.y*4, -along.z*4)), along)
        stem = stem.fuse(collar)
        log(f"after collar solids={len(stem.Solids)}")

    # Antennas on outer face of ELRS (+radial), near GPS-end of pocket (+along)
    ant_origin = origin.add(App.Vector(
        along.x * (bay_l * 0.35) + radial.x * (ph + 1.0),
        along.y * (bay_l * 0.35) + radial.y * (ph + 1.0),
        along.z * (bay_l * 0.35) + radial.z * (ph + 1.0)))
    # V tube along radial (out from boom)
    v_tube = Part.makeCylinder(p["ant_od"]/2, p["ant_len_v"], ant_origin, radial).cut(
        Part.makeCylinder(p["ant_id"]/2, p["ant_len_v"] + 0.4,
                          ant_origin.add(App.Vector(-radial.x*0.2, -radial.y*0.2, -radial.z*0.2)), radial))
    # H tube along across, offset further along boom
    h_origin = ant_origin.add(App.Vector(along.x * 8.0, along.y * 8.0, along.z * 8.0))
    h_start = h_origin.add(App.Vector(-across.x * p["ant_len_h"]/2,
                                      -across.y * p["ant_len_h"]/2,
                                      -across.z * p["ant_len_h"]/2))
    h_tube = Part.makeCylinder(p["ant_od"]/2, p["ant_len_h"], h_start, across).cut(
        Part.makeCylinder(p["ant_id"]/2, p["ant_len_h"] + 0.4,
                          h_start.add(App.Vector(-across.x*0.2, -across.y*0.2, -across.z*0.2)), across))
    join = Part.makeBox(10, 10, 8)
    join.translate(ant_origin.add(App.Vector(-5, -5, -4)))
    # Better join as local box placed
    join_local = box(8.0, 12.0, 6.0, cz=0)
    join = place_local(join_local,
                       ant_origin.add(App.Vector(-radial.x*1, -radial.y*1, -radial.z*1)),
                       along, radial, across)
    stem = stem.fuse(v_tube).fuse(h_tube).fuse(join)
    # Re-bore IDs
    stem = stem.cut(Part.makeCylinder(p["ant_id"]/2, p["ant_len_v"] + 2,
                                      ant_origin.add(App.Vector(-radial.x*1, -radial.y*1, -radial.z*1)), radial))
    stem = stem.cut(Part.makeCylinder(p["ant_id"]/2, p["ant_len_h"] + 2,
                                      h_start.add(App.Vector(-across.x*0.5, -across.y*0.5, -across.z*0.5)), across))
    log(f"after antennas solids={len(stem.Solids)}")

    # GPS deck
    cy = -p["aft"]
    half = p["m2_spacing"] / 2
    exit_cy = cy - p["gps_xy"] / 2 + 2.5
    keep_r = p["boom_r"] + 1.8
    keep = cyl(keep_r, p["pad_thk"] + p["plate_floor"] + 4.0, 0, cy, z_u - p["pad_thk"] - 1.0)
    cut1 = box(p["cable_exit_w"], 6.5, p["pad_thk"] + p["plate_floor"] + 2.0,
               cy=exit_cy, cz=z_u - p["pad_thk"] - 0.5).cut(keep)
    stem = stem.cut(cut1)

    floor = box(p["plate"], p["plate"], p["plate_floor"], cy=cy, cz=z_u)
    floor_cut = box(p["cable_exit_w"], 7.0, p["plate_floor"] + 0.6, cy=exit_cy, cz=z_u - 0.2).cut(keep)
    floor = floor.cut(floor_cut)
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

    deck_bridge = box(18, 18, p["pad_thk"] + p["plate_floor"] + 2.0,
                      cy=cy, cz=z_u - p["pad_thk"] - 0.5)
    shape = stem.fuse(deck_bridge).fuse(deck)
    log(f"stem+deck solids={len(shape.Solids)} vol={shape.Volume/1000:.1f}")
    if len(shape.Solids) != 1:
        s0 = shape.Solids[0]
        for s in shape.Solids[1:]:
            s0 = s0.fuse(s)
        shape = s0
        log(f"deck force-fuse solids={len(shape.Solids)}")

    m2_depth = p["boss_h"] + p["plate_floor"] + p["pad_thk"] + 1.0
    for x in (-half, half):
        for yoff in (-half, half):
            shape = shape.cut(cyl(p["m2_d"]/2, m2_depth, x, cy + yoff, z_u - p["pad_thk"] - 0.2))
    log(f"after m2 vol={shape.Volume/1000:.1f} solids={len(shape.Solids)}")

    # Open GPS well above floor, keep bosses
    well = box(p["gps_xy"] - 0.3, p["gps_xy"] - 0.3, 15.0, cy=cy, cz=z_u + p["plate_floor"] + 0.02)
    well_cutter = well
    for x in (-half, half):
        for yoff in (-half, half):
            keepb = cyl(p["boss_od"]/2 + 0.1, p["boss_h"] + 0.3, x, cy + yoff, z_u + p["plate_floor"] - 0.05)
            well_cutter = well_cutter.cut(keepb)
    shape = shape.cut(well_cutter)
    log(f"after well vol={shape.Volume/1000:.1f} solids={len(shape.Solids)}")

    later = box(p["cable_exit_w"], 6.5, p["plate_floor"] + p["pad_thk"] + 1.0,
                cy=exit_cy, cz=z_u - p["pad_thk"] - 0.3)
    later = later.cut(cyl(p["boom_r"] + 1.8, p["pad_thk"] + p["plate_floor"] + 4.0,
                          0, cy, z_u - p["pad_thk"] - 1.0))
    shape = shape.cut(later)

    for x in (-half, half):
        for yoff in (-half, half):
            shape = shape.cut(cyl(p["m2_d"]/2, m2_depth, x, cy + yoff, z_u - p["pad_thk"] - 0.2))

    for x in (-p["screw_cc"]/2, p["screw_cc"]/2):
        shape = shape.cut(cyl(4.0, 40.0, x, hy, p["base_thk"] - 0.8))
        shape = shape.cut(cyl(p["screw_d"]/2, p["base_thk"] + 2.0, x, hy, -1.5))
    log(f"pre-return vol={shape.Volume/1000:.1f} solids={len(shape.Solids)}")
    # Drop zero-volume junk shells left by boolean crumbs
    keep = [s for s in shape.Solids if s.Volume > 1.0]
    if not keep:
        raise SystemExit("no solid volume left")
    shape = keep[0]
    for s in keep[1:]:
        shape = shape.fuse(s)
    if len(shape.Solids) != 1:
        s0 = shape.Solids[0]
        for s in shape.Solids[1:]:
            s0 = s0.fuse(s)
        shape = s0
    log(f"cleaned solids={len(shape.Solids)} vol={shape.Volume/1000:.1f}")
    if len(shape.Solids) != 1:
        raise SystemExit(f"still bad solids {len(shape.Solids)}")
    return shape

doc = App.newDocument("SO1V6_GPS_ELRS_v4_0")
shape = make_base_and_stem()
log(f"FINAL solids={len(shape.Solids)} vol={shape.Volume/1000:.1f}")
keep = [s for s in shape.Solids if s.Volume > 1.0]
shape = keep[0]
for s in keep[1:]:
    shape = shape.fuse(s)
if len(shape.Solids) != 1:
    s0 = shape.Solids[0]
    for s in shape.Solids[1:]:
        s0 = s0.fuse(s)
    shape = s0
log(f"export solids={len(shape.Solids)} vol={shape.Volume/1000:.1f}")
if len(shape.Solids) != 1 or shape.Volume < 1000:
    raise SystemExit(f"bad export solids={len(shape.Solids)} vol={shape.Volume}")

p = P
hy = hole_y(p)
log(f"base_w={p['base_w']:.1f} elrs_w={p['elrs_w']:.1f} cable_exit={p['cable_exit_w']:.1f}")
for _sx, _x in (("L", -p["screw_cc"]/2), ("R", p["screw_cc"]/2)):
    access = box(5, 5, 6, cx=_x, cy=hy, cz=p["base_thk"] + 1)
    log(f"above-M3 clutter {_sx}={shape.common(access).Volume:.1f}")

obj = doc.addObject("Part::Feature", "GPS_ELRS_combo")
obj.Shape = shape
doc.recompute()
stl = f"{OUT}/SO1V6_GPS_ELRS_combo_v4_0.stl"
MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.08, AngularDeflection=0.1, Relative=False).write(stl)
doc.saveAs(f"{OUT}/SO1V6_GPS_ELRS_combo_v4_0.FCStd")
bb = shape.BoundBox
log(f"Wrote {stl} vol={shape.Volume/1000:.2f} cm3  bbox X={bb.XLength:.1f} Y={bb.YLength:.1f} Z={bb.ZLength:.1f}")
log("DONE")
