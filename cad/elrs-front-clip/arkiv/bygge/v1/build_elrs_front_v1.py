# -*- coding: utf-8 -*-
"""SO1V6 FRONT ELRS mount v1 for Matek ELRS-R24-TD (PCB 28x16) -- hangs under the bottom plate.
FreeCAD 1.1 (freecadcmd), mm.  Built from sketch v1 (ELRS_front_mount_sketch_v1.md / sketch_v1.py).
LOCAL frame: origin = centre of the front 29.2x25 M3 pattern = GLOBAL (0, -40.38, 65.5)
             X across, FRAM = -Y, BAK = +Y, Z=0 = bottom-plate UNDERSIDE (flange face), part hangs to -Z.
Pocket = 1:1 copy of the GPS+ELRS combo sled (ELRS_pocket_from_gps_fcstd_report.md), shifted
Z -2 (2.0 flange instead of 6.3 plate) and Y +2 (inner -14.8..+17.8).
Print: flange face (Z=0) DOWN on the bed, support-free PETG.
Hardware: 4x M3x4x5 heat-set (pocket D5.2x4.0 + 90deg cone), 4x M3x6 from above through 2.5 carbon.
Antenna A vertical tube (down), antenna B sideways (-X) in a snap U-groove on the tab underside.
Signal wires leave the open +Y end and go up through plate D4.0 holes at (+-8, glob Y -19.75).
"""
import FreeCAD as App, Part, Mesh, MeshPart, Import, json, math, os
from FreeCAD import Vector as V
OUT = '/workspace/elrs-mount'
NAME = 'SO1V6_ELRS_front_mount_v1'
GY, GZ = -40.38, 65.5                       # local origin in global (assembly) coords
P = dict(
  # hole pattern / ears
  HX=14.6, HY=12.5, BOSS_D=9.0, BOSS_H=7.0,   # sketch 6.6 -> 7.0 so the 90deg cone tip stays closed (0.4 skin)
  INS_D=5.2, INS_H=4.0, CONE_TIP=6.6, ARM_W=9.0, ARM_T=2.0, WEB_W=6.0,
  # flange / roof
  ROOF=2.0, WIN_X=6.0, WIN_Y=(-8.0, 12.0),
  # body / pocket (from GPS combo, shifted)
  WO=9.85, WI=8.25, BAY_HW=8.75, LED_I=6.55, SLOT=6.35,
  SEAT=4.0, LED_H=1.4, FLOOR=1.6, BAY_FLOOR=1.4,
  Y_REAR=17.8, Y_IN_F=-14.8, Y_BAY=-17.8, Y_TAB=-30.5,
  LED_Y=(-13.8, 15.8), NUB_Y=(-13.8, -11.8), NUB_IN=0.55, NUB_H=1.0, BRIDGE=(-2.0, 2.0),
  # antenna A (vertical tube)
  TA_X=6.0, TA_Y=-21.0, TA_OD=7.1, TA_ID=5.1, TA_L=22.0, TA_SLOT_W=3.0, TA_SLOT_H=4.0,
  # antenna B (sideways -X U-groove, open down, snap lips)
  GB_Y=-26.5, GB_X=(-9.85, 1.5), GB_ID=5.2, GB_RAIL=1.2, GB_D=8.0, GB_LIP=0.45, GB_LIP_H=0.8,
  # wire holes in plate (reference only)
  WIRE_X=8.0, WIRE_GY=-19.75, WIRE_D=4.0,
  PETG=1.27)
p = P
Z_SEAT = -(p['ROOF'] + p['SEAT'])                 # -6.0  PCB seat (ledge top)
Z_LED  = Z_SEAT - p['LED_H']                     # -7.4  ledge bottom = floor top
Z_FL   = Z_LED - p['FLOOR']                      # -9.0  floor underside
Z_BAYF = Z_FL + p['BAY_FLOOR']                   # -7.6  bay floor top
def box(x0, x1, y0, y1, z0, z1):
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    return Part.makeBox(x1-x0, y1-y0, z1-z0, V(x0, y0, z0))
def cylz(x, y, d, z0, z1):
    z0, z1 = sorted((z0, z1)); return Part.makeCylinder(d/2, z1-z0, V(x, y, z0))
E = 0.5   # overcut
WO, WI = p['WO'], p['WI']
# ---------------- additive ----------------
add = []
add.append(box(-WO, WO, p['Y_TAB'], p['Y_REAR'], 0, -p['ROOF']))                  # flange/roof + front tab
add.append(box(-WO, WO, p['Y_BAY'], p['Y_REAR'], 0, Z_FL))                        # pocket block
for sx in (-1, 1):
    for sy in (-1, 1):
        x, y = sx*p['HX'], sy*p['HY']
        add.append(box(sx*(WO-0.5), x, y-p['ARM_W']/2, y+p['ARM_W']/2, 0, -p['ARM_T']))   # arm (overlaps wall 0.5)
        add.append(cylz(x, y, p['BOSS_D'], 0, -p['BOSS_H']))                     # boss
        add.append(box(sx*(WO-0.5), x, y-p['WEB_W']/2, y+p['WEB_W']/2, 0, -p['BOSS_H']))  # full-height web boss<->wall (no 0.26 sliver gap)
add2 = [cylz(p['TA_X'], p['TA_Y'], p['TA_OD'], 0, -p['TA_L'])]          # antenna A tube (fused AFTER pocket cuts)
# antenna B rails with snap lips (YZ profile extruded along X)
gy, r, hw = p['GB_Y'], p['GB_RAIL'], p['GB_ID']/2
zb = -p['GB_D']; zl = zb + p['GB_LIP_H']
for s in (-1, 1):
    yo, yi = gy + s*(hw + r), gy + s*hw
    yl = yi - s*p['GB_LIP']
    pts = [(yo, -p['ROOF']+0.01), (yo, zb), (yi, zb), (yl, zl), (yi, zl+p['GB_LIP']), (yi, -p['ROOF']+0.01)]
    pts = [V(p['GB_X'][0], yy, zz) for yy, zz in pts]; pts.append(pts[0])
    if s < 0: pts = pts[::-1]
    add2.append(Part.Face(Part.makePolygon(pts)).extrude(V(p['GB_X'][1]-p['GB_X'][0], 0, 0)))
body = add[0]
body = body.fuse(add[1:])
# ---------------- subtractive ----------------
cut = []
cut.append(box(-WI, WI, p['Y_IN_F'], p['Y_REAR']+E, -p['ROOF'], Z_LED))          # main cavity roof->floor top
cut.append(box(-p['BAY_HW'], p['BAY_HW'], p['Y_BAY']-E, p['Y_IN_F'], -p['ROOF'], Z_BAYF))   # -Y bay
cut.append(box(-p['SLOT'], p['SLOT'], p['Y_BAY']-E, p['BRIDGE'][0], Z_FL-E, Z_LED+0.01))           # floor slot front
cut.append(box(-p['SLOT'], p['SLOT'], p['BRIDGE'][1], p['Y_REAR']+E, Z_FL-E, Z_LED+0.01))          # floor slot rear
cut.append(box(-p['WIN_X'], p['WIN_X'], p['WIN_Y'][0], p['WIN_Y'][1], E, -p['ROOF']-0.01))        # roof window
for sx in (-1, 1):
    for sy in (-1, 1):
        x, y = sx*p['HX'], sy*p['HY']
        cut.append(cylz(x, y, p['INS_D'], E, -p['INS_H']))
        ch = p['CONE_TIP'] - p['INS_H']
        cut.append(Part.makeCone(p['INS_D']/2, 0, ch, V(x, y, -p['INS_H']), V(0, 0, -1)))
for c in cut: body = body.cut(c)
body = body.fuse(add2)          # tube A + groove B rails, so pocket overcuts never touch them
cut = []
cut.append(cylz(p['TA_X'], p['TA_Y'], p['TA_ID'], E, -p['TA_L']-E))              # tube A bore (through flange)
cut.append(box(p['TA_X']-p['TA_SLOT_W']/2, p['TA_X']+p['TA_SLOT_W']/2, p['TA_Y'], p['TA_Y']+p['TA_OD']/2+1,
               -p['ROOF']+0.01, -p['ROOF']-p['TA_SLOT_H']))                       # coax slot, top rear of tube A
cut.append(box(p['GB_X'][0]-E, p['GB_X'][1]+E, gy-hw, gy+hw, -p['ROOF']+0.01, zb-E))  # keep groove B clear
for c in cut: body = body.cut(c)
# ledges + roof nubs (added after the cavity cut)
led = []
for sx in (-1, 1):
    led.append(box(sx*p['LED_I'], sx*(WI+0.01), p['LED_Y'][0], p['LED_Y'][1], Z_SEAT, Z_LED-0.01))
    led.append(box(sx*(WI-p['NUB_IN']), sx*(WI+0.01), p['NUB_Y'][0], p['NUB_Y'][1], -p['ROOF']+0.01, -p['ROOF']-p['NUB_H']))
body = body.fuse(led)
body = body.removeSplitter()
assert body.isValid() and len(body.Solids) == 1, (body.isValid(), len(body.Solids))
bb = body.BoundBox
vol = body.Volume
print('volume %.1f mm3 -> %.2f g PETG solid' % (vol, vol*p['PETG']/1000), 'bbox', bb)
# ---------------- measurements / checks ----------------
def probe_x(y, z):   # inner wall-to-wall width along X at (y,z)
    l = Part.makeLine(V(-30, y, z), V(30, y, z)); s = body.common(l)
    segs = sorted([(min(e.Vertexes[0].X, e.Vertexes[-1].X), max(e.Vertexes[0].X, e.Vertexes[-1].X)) for e in s.Edges])
    gaps = [(segs[i][1], segs[i+1][0]) for i in range(len(segs)-1)]
    return segs, gaps
def probe_y(x, z):
    l = Part.makeLine(V(x, -40, z), V(x, 30, z)); s = body.common(l)
    return sorted([(round(min(e.Vertexes[0].Y, e.Vertexes[-1].Y), 3), round(max(e.Vertexes[0].Y, e.Vertexes[-1].Y), 3)) for e in s.Edges])
def probe_z(x, y):
    l = Part.makeLine(V(x, y, 5), V(x, y, -30)); s = body.common(l)
    return sorted([(round(min(e.Vertexes[0].Z, e.Vertexes[-1].Z), 3), round(max(e.Vertexes[0].Z, e.Vertexes[-1].Z), 3)) for e in s.Edges])
M = {}
_, g = probe_x(5.0, -4.0);  M['inner_width_at_seat_space'] = [round(b-a, 3) for a, b in g]
_, g = probe_x(5.0, -6.7);  M['channel_between_ledges'] = [round(b-a, 3) for a, b in g]
_, g = probe_x(-16.3, -4.0); M['bay_width'] = [round(b-a, 3) for a, b in g]
_, g = probe_x(-12.8, -2.5); M['width_at_nubs'] = [round(b-a, 3) for a, b in g]
_, g = probe_x(5.0, -8.2);  M['floor_slot'] = [round(b-a, 3) for a, b in g]
M['wall_Y_extent_x9'] = probe_y(9.0, -4.0)          # side wall outer
M['inner_length_x8.5'] = probe_y(8.5, -4.0)         # wall at x 8.5 (bay starts at 8.75) -> inner length
_, g = probe_x(-12.5, -4.5); M['gaps_at_boss_row'] = [round(b-a, 3) for a, b in g]
M['ledge_Y_extent_x7.5'] = probe_y(7.5, -6.7)
M['Z_stack_x7.5_y5'] = probe_z(7.5, 5.0)             # roof | ledge+floor
M['Z_stack_x0_y0'] = probe_z(0.0, 0.0)               # window -> bridge
M['Z_stack_x0_y-12'] = probe_z(0.0, -12.0)           # roof only (slot)
M['Z_stack_x9_y5'] = probe_z(9.0, 5.0)               # wall full height
M['Z_stack_boss'] = probe_z(14.6+3.5, 12.5)
M['Z_stack_boss_centre'] = probe_z(14.6, 12.5)
holes = []
for sx in (-1, 1):
    for sy in (-1, 1):
        x, y = sx*p['HX'], sy*p['HY']
        # find the insert-pocket cylinder face centre
        cf = [f for f in body.Faces if f.Surface.TypeId == 'Part::GeomCylinder' and abs(f.Surface.Radius-p['INS_D']/2) < 1e-6
              and abs(f.Surface.Center.x-x) < 0.01 and abs(f.Surface.Center.y-y) < 0.01]
        c = cf[0].Surface.Center
        holes.append(dict(local=[round(c.x, 3), round(c.y, 3)], global_=[round(c.x, 3), round(c.y+GY, 3)], d=p['INS_D']))
M['insert_pockets'] = holes
xs = sorted(set(h['local'][0] for h in holes)); ys = sorted(set(h['local'][1] for h in holes))
M['hole_cc'] = [round(xs[1]-xs[0], 3), round(ys[1]-ys[0], 3)]
# min wall around insert
M['insert_wall'] = round((p['BOSS_D']-p['INS_D'])/2, 3)
# overhang check for flange-down printing: downward faces in print = faces with +Z normal (mounted) that are not on bed (Z=0)
over = []
for f in body.Faces:
    if f.Surface.TypeId != 'Part::GeomPlane': continue
    u0, u1, v0, v1 = f.ParameterRange; n = f.normalAt((u0+u1)/2, (v0+v1)/2)
    if n.z > 0.99 and f.CenterOfMass.z < -0.01:
        fb = f.BoundBox
        over.append(dict(z=round(f.CenterOfMass.z, 2), area=round(f.Area, 2), x=[round(fb.XMin, 2), round(fb.XMax, 2)], y=[round(fb.YMin, 2), round(fb.YMax, 2)]))
M['print_downfacing_faces'] = over
bed = sum(f.Area for f in body.Faces if f.Surface.TypeId == 'Part::GeomPlane' and abs(f.CenterOfMass.z) < 1e-6
          and f.normalAt(*f.ParameterRange[::2]).z > 0.99)
M['bed_contact_mm2'] = round(bed, 1)
# PCB fit (28x16x~1 board on seat, IPEX end toward -Y)
pcb = box(-8.0, 8.0, -14.0, 14.0, Z_SEAT, Z_SEAT+1.0)
M['pcb_interference_mm3'] = round(body.common(pcb).Volume, 4)
# global placement checks against the bottom plate
try:
    pm = Mesh.Mesh('/workspace/so1v6-assembly/parts_out/bottom-plate.stl')
    ps = Part.Shape(); ps.makeShapeFromMesh(pm.Topology, 0.05); ps = Part.Solid(Part.Shell(ps.Faces))
    gb = body.copy(); gb.translate(V(0, GY, GZ))
    M['interference_with_bottom_plate_mm3'] = round(gb.common(ps).Volume, 4)
    flange = gb.common(box(-30, 30, -100, 50, GZ-0.001, GZ))   # nothing; flange face is a face
    # coverage: extrude flange face up 0.5 and intersect plate
    ff = [f for f in gb.Faces if f.Surface.TypeId == 'Part::GeomPlane' and abs(f.CenterOfMass.z-GZ) < 1e-6]
    fl = Part.makeCompound([f.extrude(V(0, 0, 0.5)) for f in ff])
    fa = sum(f.Area for f in ff); cov = sum(s.common(ps).Volume for s in fl.Solids)/0.5
    M['flange_area_mm2'] = round(fa, 1); M['flange_area_under_plate_pct'] = round(100*cov/fa, 1)
    M['plate_nose_global_y'] = round(pm.BoundBox.YMin, 2)
    M['part_front_global_y'] = round(gb.BoundBox.YMin, 2); M['part_rear_global_y'] = round(gb.BoundBox.YMax, 2)
    # plate holes covered by the flange
    pl = Part.makeCylinder
except Exception as e:
    print('plate check skipped', e); gb = None
print(json.dumps(M, indent=1))
# ---------------- export ----------------
doc = App.newDocument(NAME.replace('-', '_'))
o = doc.addObject('Part::Feature', 'ELRS_front_mount_v1'); o.Shape = body
o.Label = 'ELRS_front_mount_v1 (local: Z0=plate underside, print flange-down)'
o2 = doc.addObject('Part::Feature', 'Matek_R24TD_PCB_ref'); o2.Shape = pcb
try:
    o2.ViewObject.Visibility = False
except Exception: pass
doc.recompute(); doc.saveAs(f'{OUT}/{NAME}.FCStd')
body.exportStep(f'{OUT}/{NAME}.step')
body.exportBrep(f'{OUT}/{NAME}.brep')
def stl(shape, fn):
    me = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.02, AngularDeflection=0.15); me.write(fn); return me
stl(body, f'{OUT}/{NAME}_mounted_local.stl')
if gb is not None: stl(gb, f'{OUT}/{NAME}_global.stl')
pr = body.copy(); pr.rotate(V(0, 0, 0), V(1, 0, 0), 180)    # flange face down on bed (Z=0), part grows +Z
pb = pr.BoundBox; pr.translate(V(-(pb.XMin+pb.XMax)/2, -(pb.YMin+pb.YMax)/2, -pb.ZMin))
stl(pr, f'{OUT}/{NAME}.stl')                                # print-ready
json.dump(dict(P=P, Z_SEAT=Z_SEAT, Z_LED=Z_LED, Z_FL=Z_FL, Z_BAYF=Z_BAYF, volume_mm3=vol, area_mm2=body.Area,
               mass_g_solid=vol*p['PETG']/1000, bbox=[bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax],
               print_bbox=[pr.BoundBox.XLength, pr.BoundBox.YLength, pr.BoundBox.ZLength], checks=M),
          open(f'{OUT}/build_elrs_front_v1_out.json', 'w'), indent=1)
print('done')
