# SO1V6 – ELRS-ficka v3 = v2 + T under (Matek ELRS-R24-TD)

All of v2 is kept unchanged: pocket 16,50 × 32,60, ledges 1,7×1,4, solid floor 1,6, closed front wall (−Y) with coax notch 10×2, open rear, 4× Ø3,2 through holes on 29,200 × 25,000, no inserts, carbon plate as roof.
**New:** a flat T that is 3,5 mm thick and sits right under the pocket floor, pointing forward (seen from above/below it looks like a T).
Script: `build_elrs_pocket_v3.py` (FreeCAD 1.1 freecadcmd; T parameters `T_LEN, T_W, T_T, T_STEM_W, T_BAR_D` in `P`). Valid B-rep, 1 solid, watertight STL.

## T – measured on the solid
| | |
|---|---|
| Thickness | **3,5** (Z −7,0 … −10,5, flush under the pocket floor) |
| Protrudes forward of the front wall | **30,0** (Y −17,9 → −47,9) |
| Crossbar (front tip) | **30,0 wide** (X ±15) × 6 deep (Y) |
| Stem | 10 wide (X ±5); runs back under the whole floor to the rear edge (+16,3) for a strong joint |
| Total T length | 64,2 (30 free + 34,2 under the pocket) |
| T volume | 2 667 mm³ ≈ 3,4 g |

## Whole part
- Overall 36,2 × 64,2 × 10,5 (local X ±18,1, Y −47,9…+16,3, Z −10,5…0).
- Solid volume 5 337 mm³ → **6,8 g PETG** solid (all walls ≤3,5 mm, so the printed part comes out about 6–6,8 g).
- Global: Y −88,28 … −24,08. The plate nose is at −82,46, so the T tip sticks out ~5,8 mm in front of the carbon, 7 mm below it.
- Interference with bottom-plate 0, with PCB 28×16 0. 93 % of the top face sits against carbon (same as v2).

## Files (/workspace/elrs-mount/)
`SO1V6_ELRS_pocket_v3.stl` (print, T down) · `.FCStd` (+ reference PCB) · `.step` (mounted local) · `_mounted_local.stl` / `_global.stl` · `_preview_iso.png` (iso top/bottom, side, plan) · `build_elrs_pocket_v3_out.json`.

## Print – changed from v2
The STL lies with the **T face down on the bed** (not the carbon side as in v2). The 30 mm forward T would otherwise hang free in the air.
The pocket floor now rests on the stem and the ledges sit on the floor, so there is nothing to bridge inside.
**But** the screw ears (2,0 thick at the top in this orientation) stick out 4,6–8,3 mm from the side walls with nothing under them, so they need **supports under the four ears** (tree/"touching buildplate" is enough). PETG 0,2 mm, 3 perimeters.

## Mounting (same as v2)
M3 from below through the ear (2,0) and up through the carbon. M3×8 + lock nut, or M3×6 if the plate is threaded. The stem (X ±5) does not get in the way of the screw heads (X ±14,6).
