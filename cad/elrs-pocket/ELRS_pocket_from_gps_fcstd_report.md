# ELRS pocket – measured from `SO1V6_GPS_ELRS_combo_v3_43.FCStd`

Source: Jakob's attachment, copied to `/workspace/elrs-mount/gps_elrs.FCStd`.
Measured directly on the exact B-rep (OpenCascade/OCP, same kernel as FreeCAD). All values in **mm**, in the file's own coordinates (Z up).

## 1. Document structure
- **1 object only**: `GPS_ELRS_combo` (`Part::Feature`, label `GPS_ELRS_combo`), a dumb solid (imported/refined shape).
- **No Body, no PartDesign features, no sketches, no constraints, no spreadsheet** – so no constraint values to pull. All numbers below come from the geometry (199 faces: 167 planar, 32 cylindrical; 1 solid).
- Doc created/modified 2026-09-16 (FreeCAD 1.0).

## 2. Whole part
- Bounding box: X −17.0…26.5, Y −67.0…19.0, Z −7.0…72.5 → **43.5 × 86.0 × 79.5**
  (X 26.5 is the end of the horizontal antenna tube; the body itself is ±17 wide.)
- Volume 25 871.5 mm³ (≈32 g PLA at 1.24 g/cm³ if 100 % infill).
- Parts of the shape:
  - **Base plate** 30.0 × 38.0 × 6.3 (X ±15, Y ±19, Z 0…6.3), with small edge steps (Z 5.0 at Y ±18…19).
  - **2 mounting holes** Ø2.5 at X ±11.0, Y −14.75 (22.0 c-c), through Z −7…4.2, counterbore Ø8.0 (Z 4.2–4.95) + Ø10.0 recess (Z 4.95–6.3).
  - Mast base block 18×18 (Z 6.3–10.5) + cap 20×20 (Z 10.5–13), centre (0, 4).
  - **Mast** Ø11.0 solid round, tilted **41.66° from vertical toward −Y** (dir 0, −0.6647, 0.7471), from (0, 4, 3.5) up to the GPS cup.
  - **GPS cup** (top): outer 34 × 34 (X ±17, Y −67…−33), floor top Z 67.2, wall 0.8 thick up to Z 72.5 → inner **32.4 × 32.4 × 5.3 deep**; 4 bosses Ø5.5 with Ø1.8 holes on **26 × 26** (centre (0,−50)); 9.0-wide cable notch in the −Y wall; small V orientation mark on +Y wall. Underside 32×32 (Z 60.5–65).
  - **2 antenna tubes** (ELRS T-diversity antennas), both **OD 7.1 / ID 5.1, 28.0 long, open both ends**:
    - vertical: axis X 12.5, Y −22.8, Z −2…26;
    - horizontal (along X): axis Y −30.8, Z 0.5, X −1.5…26.5.
    - joined to the plate by a block X 9.5–15.5 / 9–16, Y ≈ −31…−17.8, Z −1.5…7.
- **ELRS pocket ("sled") hangs under the base plate**, Z −7…0, i.e. under the GPS mast base. The GPS cup itself is ~50 mm toward −Y and ~60 mm higher.

## 3. ELRS pocket (holds Matek ELRS-R24-TD, PCB 28 × 16)
Pocket is a **tunnel/slide-in pocket**: roof = underside of base plate (Z 0), two side walls, floor with ledges, **open at both Y ends**, floor mostly open.

| Item | Value |
|---|---|
| Pocket long axis | **Y** (same direction as the mast tilt), PCB lies flat (XY) |
| Inner width between side walls | **16.50** (X ±8.25) → 0.25/side on a 16.0 PCB |
| Inner length (side walls) | **32.60** (Y −16.8…+15.8) |
| Extra end bay at −Y | 17.50 wide (X ±8.75) × 3.0 long (Y −19.8…−16.8), floor Z −5.6 – connector/antenna-coax end |
| Total pocket length incl. end bay | **35.6** (Y −19.8…+15.8), both ends open |
| PCB support ledges | 2 rails, **1.70 wide** (X 6.55…8.25), **1.40 high** (Z −5.4…−4.0), **29.6 long** (Y −15.8…+13.8) |
| PCB seat plane | **Z −4.0** |
| Height above PCB seat to roof | **4.00** (Z −4.0…0) – top-side component space |
| Under-PCB channel between ledges | **13.10 wide** (X ±6.55) × 1.40 deep (to Z −5.4) |
| Total inner height floor→roof | 5.40 (5.60 in −Y end bay) |
| Floor | 1.60 thick (Z −7.0…−5.4); 1.40 under end bay |
| Floor opening | central slot **12.70 wide** (X ±6.35) through floor, Y −19.8…−4.0 and 0…15.8; **4.0 cross-bridge** at Y −4…0 |
| Ledge-free zones | Y 13.8…15.8 (2.0, +Y entry) and Y −16.8…−15.8 (1.0) – floor at Z −5.4 there |

**Walls / outer**
- Side wall thickness **1.60** (inner X 8.25 → outer X 9.85); outer sled width **19.70**.
- Thickened wall section Y −9…+5 (14 long): wall to X ±11.45 (**3.20** thick), plus floor flanges out to X ±15 (Z −7…−5.4, 1.6 thick, 3.55 wide each) – flush with plate width 30.
- Outer sled: 19.7 (30.0 at flanges) × 35.6 × 7.0 high below plate.
- Plate (roof) above pocket: 6.3 thick (4.2 at counterbores).
- The Ø2.5 mounting holes at X ±11 nick the outer side wall (arc cut at Y −15.24…−14.26).
- Sled vs plate: sled extends 0.8 beyond plate at −Y (−19.8 vs −19.0); plate overhangs 3.2 at +Y (19.0 vs 15.8).

**Retention features**
- **2 hold-down nubs** hanging from the roof against each side wall at the −Y end: 0.55 inward (X ±7.70…±8.25) × 2.0 long (Y −15.8…−13.8) × **1.0 tall** (Z −1…0). Local width there 15.4. They press on top-side parts / give a friction stop near the connector end.
- **No snap clips / no latch** – retention is: ledges below + roof above (4.0 gap) + side walls (16.5) + nubs; ends are open (rely on friction/tape/zip-tie or the antenna coax).
- No dedicated wire-exit holes: wires/coax leave through the open ±Y ends and the 12.7 floor slot. The −Y end (17.5 wide bay) faces the antenna tubes.
- Tiny artefact: mast cylinder pokes 0.16 mm into the roof at (0,0) – ignore.

## 4. Fit check vs Matek ELRS-R24-TD (28 × 16)
- Width 16.5 for 16.0 PCB → 0.25 clearance/side (snug, good for FDM; use 16.4–16.6 depending on printer).
- Ledge length 29.6 for 28.0 PCB → 1.6 slack; full pocket 32.6 (+3.0 bay).
- 4.0 above seat and 1.4 below between ledges (+open slot) for components.

## 5. Reuse recipe for a new front mount (SO1V6)
Inner 16.5 × 32.6, PCB seat 1.4 ledges (1.7 wide) giving 4.0 to roof and 13.1 centre channel, 1.6 walls, 1.6 floor with 12.7 slot, 2 roof nubs 0.55 × 2 × 1.0, open both ends, −Y end bay 17.5 × 3.0 for IPEX/coax. Total outer ≈ 19.7 × 35.6 × (7.0 + roof thickness).

## Files
- `measure.py` – bbox, volume, full face list (`measure_out.txt`)
- `slices.py` – planar sections, e.g. `venv/bin/python slices.py z=-2 y=-2 x=7.5` → PNGs in `sections/` + coords
- `export.py` – STLs + mast angle
- `SO1V6_GPS_ELRS_combo_full.stl` – whole part
- `ELRS_sled_only_z-7_to_0.stl` / `ELRS_sled_only.brep` – everything in X ±16, Y −20.5…16.5, Z −7.5…0 (sled + small bits of antenna-tube support), ≈1716 mm³ ≈ 2.1 g PLA
- Env: `python3 -m venv venv && venv/bin/pip install cadquery-ocp matplotlib` (FreeCAD is not installed on the box; OCP reads the FCStd's `.brp` directly, unzip FCStd to `unz/`).
