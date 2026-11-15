# -*- coding: utf-8 -*-
"""SO1V6 ELRS pocket v11 = v10 with the T stem AFT of the twin LED tubes made flat: behind the tube rear faces (Y > LED tube end) the stem underside is raised from Z -10.5 to the LED bore-top tangent (Z -9.3), one flat plane all the way back. Nothing (stem/plate) sits behind the bores any more; tube rear ends are a clean flat face. Set STEM_AFT_Z=None for v10 behaviour.
v10 doc: SO1V6 ELRS pocket v10 = v9 + antenna slot in the closed FRONT wall: 5.5 wide (X, centred) x 5.5 deep from the carbon (Z 0 .. -5.5), clear through the wall, so the antennas can be pushed out forward. Old 10x2 coax notch kept. 5.5 mm of wall left each side -> PCB (16 wide) still stopped.
v9 doc: SO1V6 ELRS pocket v9 = v8 with the two LED tubes under the T opened to ID 5.4, wall 1.0 -> OD 7.4; pitch 6.0 -> 6.4 so the shared web between bores stays 1.0. Antenna tubes unchanged ID 5.1.
v8 doc: SO1V6 ELRS pocket v8 = v7 with both antenna tubes on the T arms (vertical +X, horizontal -X) opened to ID 5.1, wall 1.0 -> OD 7.1. Positions/lengths unchanged. LED tubes unchanged (ID 5.0).
v7 doc: SO1V6 ELRS pocket v7 = v6 with the VERTICAL tube re-centred so its MIDDLE is at the T mid-plane (Z -8.75): tube Z +1.25 .. -18.75, 10 mm above / 10 mm below the T centre; stays at X=+20 on the extended +X arm (outside the bottom plate nose and the cam plates).
v6 doc: SO1V6 ELRS pocket v6 = v5 + (1) +X crossbar arm (vertical tube) extended +10 mm outward (bar X -15..+25), vertical tube moved out with the arm (X=+20, still 5 mm from arm end) and its top flush with the T TOP face (Z -7 -> -27): nothing above the T, nothing toward the carbon. (2) LED tubes raised 1.5 mm (axis Z -13.5 -> -12.0, tube top 2.0 into T); the D5.0 bore is cut through the T underside as well, so no T material ever enters the bore.
v5 doc: SO1V6 ELRS pocket v5 base: v4 + two LED tubes (ID 5.0, OD 7.0, 20 long) side by side UNDER the T stem, axes along Y, front ends flush with the T tip.
v4 doc: SO1V6 ELRS pocket v4 = v3 + two antenna tubes (ID 3.0) piercing the T crossbar arms: VERTICAL (Z) through +X arm, HORIZONTAL (Y, fore-aft) through -X arm.
v3 doc: SO1V6 ELRS pocket v3 = v2 + flat T under the floor sticking forward (plan-view T: stem along Y, crossbar 30 wide at the front tip).
v2 doc: (Matek ELRS-R24-TD, PCB 28x16) -- SIMPLE: pocket + floor + one end wall + 2 screw strips.
FreeCAD 1.1 (freecadcmd), mm.  Pocket dims 1:1 from the GPS+ELRS combo (ELRS_pocket_from_gps_fcstd_report.md).
LOCAL frame: origin = centre of front 29.2x25 M3 pattern = GLOBAL (0, -40.38, 65.5)
  X across, FRAM = -Y, Z=0 = bottom-plate UNDERSIDE, part hangs to -Z.
Top is open: the carbon plate is the pocket roof (exactly like the combo, where the roof was the plate underside).
Closed end wall at -Y (front); +Y (rear) open = slide-in + wire exit.  Coax notch on top of front wall (set NOTCH_W=0 to delete).
Mounting: 4x D3.2 through-holes, M3 from BELOW through the plastic strip and up into/through the carbon. No inserts.
Print: Z=0 face DOWN on the bed, no supports.
"""
import FreeCAD as App, Part, Mesh, MeshPart, json
from FreeCAD import Vector as V
OUT = '/workspace/elrs-mount'; NAME = 'SO1V6_ELRS_pocket_v11'
GY, GZ = -40.38, 65.5
P = dict(
  IW=16.50, IL=32.60,          # inner width (X) x inner length (Y)
  WALL=1.60, FLOOR=1.60,       # side/end wall, floor
  SEAT=4.00, LED_H=1.40, LED_W=1.70,   # PCB seat 4.0 below roof(carbon), ledges 1.7 x 1.4
  HX=14.6, HY=12.5, HOLE_D=3.2, TAB_T=2.0, STRIP_X=14.5, PAD_D=7.0,   # 29.2x25 pattern; strip to plate edge (+-14.5) + round pad per hole (plate lobes are +-18.1)
  NOTCH_W=10.0, NOTCH_D=2.0, SLOT_W=5.5, SLOT_D=5.5,   # v10 antenna slot in front wall   # coax notch in front wall top (from Z=0 down)
  T_LEN=30.0, T_W=30.0, T_T=3.5,   # T: protrudes T_LEN forward of the front wall, crossbar T_W wide (X), T_T thick (Z) below the floor
  T_STEM_W=10.0, T_BAR_D=6.0,       # stem width (X), crossbar depth (Y); stem runs back under the whole floor for bonding
  TUBE_ID=5.1, TUBE_WALL=1.0,      # v8: antenna tube bore 5.1 clear through, OD 7.1 (was ID 3.0 / OD 5.0)
  TUBE_X=10.0,                      # tube centre |X| = middle of each crossbar arm (arm spans |X| 5..15)
  ARM_EXT_PX=10.0,                  # v6: +X arm extended outward
  TV_TOP=-7.0, TV_LEN=20.0,         # v6: vertical tube top flush with T top face: Z -7 -> -27 (was -1 -> -21)
  TH_LEN=20.0,                      # horizontal tube (-X arm): along Y, centred on the crossbar
  LED_ID=5.4, LED_WALL=1.0, LED_LEN=20.0, LED_PITCH=6.4,   # v5 LED tubes: bore 5 clear, OD 7, centres X +-3.0 (1.0 shared web), under T stem
  LED_AXIS_Z=-12.0,                 # v6: axis raised from -13.5; tube top 2.0 into T, bore cut clear through T
  STEM_AFT_Z='bore_top',          # v11: stem underside behind LED tubes; 'bore_top' = Z_LC+LED_ID/2
  PETG=1.27)
p = P
def box(x0, x1, y0, y1, z0, z1):
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    return Part.makeBox(x1-x0, y1-y0, z1-z0, V(x0, y0, z0))
WI = p['IW']/2; WO = WI + p['WALL']
YF_IN, YR = -p['IL']/2, p['IL']/2            # inner front -16.3, rear (open) +16.3
YF = YF_IN - p['WALL']                        # outer front -17.9
Z_SEAT = -p['SEAT']; Z_FLT = Z_SEAT - p['LED_H']; Z_BOT = Z_FLT - p['FLOOR']   # -4.0, -5.4, -7.0
XT = p['STRIP_X']
body = box(-WO, WO, YF, YR, 0, Z_BOT)                                  # solid block
body = body.cut(box(-WI, WI, YF_IN, YR+1, 1, Z_FLT))                   # pocket (open top, open rear)
for s in (-1, 1):
    body = body.fuse(box(s*(WI-p['LED_W']), s*WI, YF_IN, YR, Z_FLT, Z_SEAT))   # ledges full length
    body = body.fuse(box(s*(WO-0.01), s*XT, YF, YR, 0, -p['TAB_T']))           # screw strip
for sx in (-1, 1):
    for sy in (-1, 1):
        body = body.fuse(Part.makeCylinder(p['PAD_D']/2, p['TAB_T'], V(sx*p['HX'], sy*p['HY'], -p['TAB_T'])))
if p['NOTCH_W'] > 0:
    body = body.cut(box(-p['NOTCH_W']/2, p['NOTCH_W']/2, YF-1, YF_IN+0.01, 1, -p['NOTCH_D']))
if p['SLOT_W'] > 0:   # v10
    body = body.cut(box(-p['SLOT_W']/2, p['SLOT_W']/2, YF-1, YF_IN+0.01, 1, -p['SLOT_D']))
for sx in (-1, 1):
    for sy in (-1, 1):
        body = body.cut(Part.makeCylinder(p['HOLE_D']/2, 10, V(sx*p['HX'], sy*p['HY'], -5)))
# ---- T under the floor (v3) ----
Z_T = Z_BOT - p['T_T']; Y_TIP = YF - p['T_LEN']
_YL1 = Y_TIP + p['LED_LEN']; _ZA = (p['LED_AXIS_Z'] + p['LED_ID']/2) if p['STEM_AFT_Z'] == 'bore_top' else (Z_T if p['STEM_AFT_Z'] is None else p['STEM_AFT_Z'])
body = body.fuse(box(-p['T_STEM_W']/2, p['T_STEM_W']/2, Y_TIP, _YL1, Z_BOT+0.01, Z_T))        # stem over the LED tubes: full T thickness
body = body.fuse(box(-p['T_STEM_W']/2, p['T_STEM_W']/2, _YL1-0.01, YR, Z_BOT+0.01, _ZA))      # v11: stem aft of LED tubes, flat underside at bore top
body = body.fuse(box(-p['T_W']/2, p['T_W']/2 + p['ARM_EXT_PX'], Y_TIP, Y_TIP + p['T_BAR_D'], Z_BOT+0.01, Z_T))  # crossbar at front tip
# ---- v4 tubes through the T arms ----
Z_TC = (Z_BOT + Z_T)/2; Y_BC = Y_TIP + p['T_BAR_D']/2          # plate mid-thickness, crossbar centre
RO = p['TUBE_ID']/2 + p['TUBE_WALL']; RI = p['TUBE_ID']/2
XV, XH = +p['TUBE_X'] + p['ARM_EXT_PX'], -p['TUBE_X']
ZV0 = Z_TC - p['TV_LEN']/2; p['TV_TOP'] = ZV0 + p['TV_LEN']   # v7: centred on T mid-plane
YH0 = Y_BC - p['TH_LEN']/2
body = body.fuse(Part.makeCylinder(RO, p['TV_LEN'], V(XV, Y_BC, ZV0), V(0, 0, 1)))
body = body.fuse(Part.makeCylinder(RO, p['TH_LEN'], V(XH, YH0, Z_TC), V(0, 1, 0)))
body = body.cut(Part.makeCylinder(RI, p['TV_LEN']+2, V(XV, Y_BC, ZV0-1), V(0, 0, 1)))
body = body.cut(Part.makeCylinder(RI, p['TH_LEN']+2, V(XH, YH0-1, Z_TC), V(0, 1, 0)))
# ---- v5 LED tubes under the T stem ----
LRO = p['LED_ID']/2 + p['LED_WALL']; LRI = p['LED_ID']/2
Z_LC = p['LED_AXIS_Z']                     # tube axis Z
YL0 = Y_TIP; YL1 = Y_TIP + p['LED_LEN']              # front end flush with T tip
XL = [-p['LED_PITCH']/2, p['LED_PITCH']/2]
for x in XL:
    body = body.fuse(Part.makeCylinder(LRO, p['LED_LEN'], V(x, YL0, Z_LC), V(0, 1, 0)))
for x in XL:
    body = body.cut(Part.makeCylinder(LRI, p['LED_LEN']+2, V(x, YL0-1, Z_LC), V(0, 1, 0)))
body = body.removeSplitter()
assert body.isValid() and len(body.Solids) == 1
vol = body.Volume; bb = body.BoundBox
# ---- checks ----
def gaps(a, b):
    s = body.common(Part.makeLine(a, b))
    return sorted([tuple(round(c, 3) for c in sorted(((e.Vertexes[0].Point - a).Length, (e.Vertexes[-1].Point - a).Length))) for e in s.Edges])
M = {}
M['inner_width_z-2'] = round(2*WI, 3)
xs = gaps(V(-30, 0, -2), V(30, 0, -2)); M['solids_along_x_at_y0_z-2'] = xs
M['solids_along_y_at_x4_z-4.5'] = gaps(V(4, -30, -4.5), V(4, 30, -4.5))   # front wall + nothing else (channel)
M['solids_along_z_at_x0_y0'] = gaps(V(0, 0, 5), V(0, 0, -20))
M['solids_along_z_at_x7.5_y0'] = gaps(V(7.5, 0, 5), V(7.5, 0, -20))
holes = []
for f in body.Faces:
    if f.Surface.TypeId == 'Part::GeomCylinder' and abs(f.Surface.Radius - p['HOLE_D']/2) < 1e-6:
        c = f.Surface.Center; holes.append(dict(local=[round(c.x, 3), round(c.y, 3)], global_=[round(c.x, 3), round(c.y+GY, 3)]))
holes.sort(key=lambda h: (h['local'][1], h['local'][0])); M['holes'] = holes
pcb = box(-8, 8, -14, 14, Z_SEAT, Z_SEAT+1.0); M['pcb_interference_mm3'] = round(body.common(pcb).Volume, 4)
try:
    pm = Mesh.Mesh('/workspace/so1v6-assembly/parts_out/bottom-plate.stl')
    ps = Part.Shape(); ps.makeShapeFromMesh(pm.Topology, 0.05); ps = Part.Solid(Part.Shell(ps.Faces))
    gb = body.copy(); gb.translate(V(0, GY, GZ))
    M['interference_with_bottom_plate_mm3'] = round(gb.common(ps).Volume, 4)
    M['part_global_y'] = [round(gb.BoundBox.YMin, 2), round(gb.BoundBox.YMax, 2)]
    M['plate_nose_global_y'] = round(pm.BoundBox.YMin, 2)
    # how much of the top face (Z=0) touches carbon
    ff = [f for f in gb.Faces if f.Surface.TypeId == 'Part::GeomPlane' and abs(f.CenterOfMass.z-GZ) < 1e-6]
    fa = sum(f.Area for f in ff); cov = sum(f.extrude(V(0, 0, 0.5)).common(ps).Volume for f in ff)/0.5
    M['top_face_mm2'] = round(fa, 1); M['top_face_on_carbon_pct'] = round(100*cov/fa, 1)
    # carbon above the pocket opening (roof coverage)
    roof = box(-WI, WI, YF_IN, YR, GZ, GZ+0.5); roof.translate(V(0, GY, 0))
    M['pocket_roof_covered_by_carbon_pct'] = round(100*roof.common(ps).Volume/roof.Volume, 1)
except Exception as e:
    print('plate check skipped', e); gb = None
print(json.dumps(M, indent=1))
tb = body.common(box(-50, 50, -80, 50, Z_BOT, Z_T-1)); tbb = tb.BoundBox
M['T'] = dict(x=[round(tbb.XMin,3), round(tbb.XMax,3)], y=[round(tbb.YMin,3), round(tbb.YMax,3)], z=[round(tbb.ZMin,3), round(tbb.ZMax,3)],
  protrudes_fwd_of_front_wall=round(YF - tbb.YMin, 3), vol_mm3=round(tb.Volume, 1))
M['solids_along_z_at_x0_y-40'] = gaps(V(0, -40, 5), V(0, -40, -20))
M['solids_along_x_at_y-44_z-8'] = gaps(V(-30, -44, -8), V(30, -44, -8))
tubes = dict(
  vert_along_bore_axis=gaps(V(XV, Y_BC, 5), V(XV, Y_BC, -30)),          # expect none (clear bore)
  vert_across_X_at_z_m15=gaps(V(XV-10, Y_BC, -15), V(XV+10, Y_BC, -15)),   # two 1.0 walls
  vert_across_X_in_plate=gaps(V(XV-10, Y_BC, Z_TC), V(XV+10, Y_BC, Z_TC)),
  horiz_along_bore_axis=gaps(V(XH, -70, Z_TC), V(XH, 0, Z_TC)),          # expect none
  horiz_across_Z_at_y_m52=gaps(V(XH, -52, 0), V(XH, -52, -20)),
  horiz_across_Z_in_bar=gaps(V(XH, Y_BC, 0), V(XH, Y_BC, -20)))
rad = {}
for f in body.Faces:
    if f.Surface.TypeId == 'Part::GeomCylinder' and abs(f.Surface.Radius - p['HOLE_D']/2) > 1e-3:
        r = round(f.Surface.Radius, 3); bbf = f.BoundBox
        rad.setdefault(r, []).append([round(bbf.XMin,2), round(bbf.XMax,2), round(bbf.YMin,2), round(bbf.YMax,2), round(bbf.ZMin,2), round(bbf.ZMax,2)])
M['tubes'] = dict(ID=2*RI, OD=2*RO, vertical=dict(centre_xy=[XV, round(Y_BC,3)], z=[ZV0, p['TV_TOP']], length=p['TV_LEN'], below_T=round(Z_T-ZV0,3), above_T=round(p['TV_TOP']-Z_BOT,3)),
  horizontal=dict(axis_xz=[XH, round(Z_TC,3)], y=[round(YH0,3), round(YH0+p['TH_LEN'],3)], length=p['TH_LEN'], fwd_of_T=round(Y_TIP-YH0,3), behind_T=round(YH0+p['TH_LEN']-(Y_TIP+p['T_BAR_D']),3)),
  probes=tubes, cyl_faces=rad)
M['led_tubes'] = dict(ID=2*LRI, OD=2*LRO, axes_x=XL, axis_z=round(Z_LC,3), y=[round(YL0,3), round(YL1,3)], length=p['LED_LEN'],
  outer_z=[round(Z_LC-LRO,3), round(Z_LC+LRO,3)], bore_top_z=round(Z_LC+LRI,3), T_underside_z=round(Z_T,3), outer_x=[round(XL[0]-LRO,3), round(XL[1]+LRO,3)],
  web_between_bores=round(p['LED_PITCH']-2*LRI,3),
  probes=dict(bore_L_along=gaps(V(XL[0], -70, Z_LC), V(XL[0], 0, Z_LC)), bore_R_along=gaps(V(XL[1], -70, Z_LC), V(XL[1], 0, Z_LC)),
    across_x_y_m38=gaps(V(-20, -38, Z_LC), V(20, -38, Z_LC)), across_z_x3_y_m38=gaps(V(XL[1], -38, 0), V(XL[1], -38, -30)),
    gap_to_vert_tube_x_y_m44_9_z_m14=gaps(V(0, Y_BC, -14), V(30, Y_BC, -14))))
bores = [Part.makeCylinder(LRI, p['LED_LEN'], V(x, YL0, Z_LC), V(0, 1, 0)) for x in XL]
Tsol = box(-p['T_STEM_W']/2, p['T_STEM_W']/2, Y_TIP, YR, Z_BOT, Z_T).fuse(box(-p['T_W']/2, p['T_W']/2+p['ARM_EXT_PX'], Y_TIP, Y_TIP+p['T_BAR_D'], Z_BOT, Z_T))
M['led_tubes']['bore_vs_final_body_mm3'] = [round(body.common(b).Volume, 5) for b in bores]
M['led_tubes']['bore_overlap_with_original_T_envelope_mm3'] = [round(Tsol.common(b).Volume, 3) for b in bores]
M['led_tubes']['T_left_above_bore_mm'] = round(Z_BOT - (Z_LC+LRI), 3); M['led_tubes']['tube_top_into_T_mm'] = round((Z_LC+LRO) - Z_T, 3)
vb = Part.makeCylinder(RI, p['TV_LEN'], V(XV, Y_BC, ZV0), V(0, 0, 1)); M['tubes']['vert_bore_vs_body_mm3'] = round(body.common(vb).Volume, 5)
M['tubes']['vert_max_z'] = round(max(v.Point.z for v in body.common(box(XV-3, XV+3, Y_BC-3, Y_BC+3, 5, -40)).Vertexes), 3)
M['solid_above_T_top_outside_pocket_mm3'] = round(body.common(box(-40, 40, -80, YF-0.01, 0.5, Z_BOT+0.001)).Volume, 4)
hb = Part.makeCylinder(RI, p['TH_LEN'], V(XH, YH0, Z_TC), V(0, 1, 0)); M['tubes']['horiz_bore_vs_body_mm3'] = round(body.common(hb).Volume, 5)
M['tubes']['horiz_bore_to_LED_bore_min_mm'] = round(hb.distToShape(bores[0])[0], 3)
M['tubes']['horiz_tube_outer_to_LED_tube_outer_x_mm'] = round((XL[0]-LRO) - (XH+RO), 3)
M['tubes']['vert_bore_wall_left_in_bar_y_mm'] = round((p['T_BAR_D']-2*RI)/2, 3)
M['slot'] = dict(across_x_in_wall_z_m3=gaps(V(-15, (YF+YF_IN)/2, -3), V(15, (YF+YF_IN)/2, -3)),
  along_z_in_wall_x0=gaps(V(0, (YF+YF_IN)/2, 5), V(0, (YF+YF_IN)/2, -10)),
  along_y_x0_z_m3=gaps(V(0, -30, -3), V(0, 10, -3)),
  pcb_stop_x6_z_m3=gaps(V(6, -30, -3), V(6, 10, -3)))
print(json.dumps(M['slot'], indent=1))
print(json.dumps(M['tubes'], indent=1)); print(json.dumps(M['led_tubes'], indent=1))
M['v11_aft'] = dict(stem_aft_underside_z=round(_ZA,3), stem_aft_thickness=round(Z_BOT-_ZA,3), led_tube_rear_y=round(_YL1,3),
  solid_behind_tubes_in_tube_envelope_mm3=round(body.common(box(XL[0]-LRO, XL[1]+LRO, _YL1+0.001, YR+5, Z_LC-LRO, Z_LC+LRI)).Volume,5),
  solid_behind_bores_mm3=[round(body.common(Part.makeCylinder(LRI, 60, V(x, _YL1+0.001, Z_LC), V(0,1,0))).Volume,5) for x in XL],
  bore_axis_probe_full=[gaps(V(x, -80, Z_LC), V(x, 40, Z_LC)) for x in XL],
  bore_top_line_probe=[gaps(V(x, _YL1+0.01, Z_LC+LRI-0.05), V(x, 40, Z_LC+LRI-0.05)) for x in XL],
  underside_z_probe_x0=[gaps(V(0, y, 5), V(0, y, -20)) for y in (_YL1-2, _YL1+2, -20, 0)])
print('V11', json.dumps(M['v11_aft'], indent=1))
doc = App.newDocument('SO1V6_ELRS_pocket_v11')
o = doc.addObject('Part::Feature', 'ELRS_pocket_v11'); o.Shape = body
o2 = doc.addObject('Part::Feature', 'Matek_R24TD_PCB_ref'); o2.Shape = pcb
doc.recompute(); doc.saveAs(f'{OUT}/{NAME}.FCStd'); body.exportStep(f'{OUT}/{NAME}.step')
def stl(shape, fn): MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.02, AngularDeflection=0.15).write(fn)
stl(body, f'{OUT}/{NAME}_mounted_local.stl')
if gb is not None: stl(gb, f'{OUT}/{NAME}_global.stl')
pr = body.copy()   # v4: same orientation as v3 (T face down) -> tubes need supports
pb = pr.BoundBox; pr.translate(V(-(pb.XMin+pb.XMax)/2, -(pb.YMin+pb.YMax)/2, -pb.ZMin))
stl(pr, f'{OUT}/{NAME}.stl')
json.dump(dict(P=P, Z_SEAT=Z_SEAT, Z_FLOOR_TOP=Z_FLT, Z_BOT=Z_BOT, volume_mm3=vol, mass_g_solid=vol*p['PETG']/1000,
               bbox=[bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax], checks=M), open(f'{OUT}/build_elrs_pocket_v11_out.json', 'w'), indent=1)
print('VOL', vol, 'MASS', vol*p['PETG']/1000, 'BB', bb)
