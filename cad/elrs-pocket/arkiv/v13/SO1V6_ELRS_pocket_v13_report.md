# SO1V6 ELRS-ficka v13 (v12 + 2 mm tjockare M3-fläns)

Skript: `build_elrs_pocket_v13.py`, byggd från v12.

## Ändring
- **M3-flänsen mot kolet** (sidolisterna med de fyra M3-öronen på 29,2 × 25) är nu **4,0 mm tjock**. Den var 2,0 mm. Ovansidan ligger kvar mot kolet (Z 0), så de extra 2 mm sitter på undersidan.
- **M3-hålen är droppformade** med ett 45°-tak uppåt i utskriften. Hålen blev dubbelt så långa och hade annars fått ett platt tak som måste brygga. Skruven går som förut: Ø3,2 med en 0,66 mm spets.
- **Skruvar:** använd **2 mm längre M3** än i v12.

## Oförändrat från v12
- Fickan är 16,5 × 32,6 och PCB-sätet sitter 4,0 mm under kolet.
- Framslitsen är 5,5 × 5,5.
- LED-tuberna har ID 5,4 och det är plant bakom dem.
- Antenntuberna har ID 5,1.
- T:n och 45°-kilen fram är som förut.

## Utskrift
- Delen skrivs ut stående på T-spetsen, samma som i v12.
- **Inga supports** behövs. Det som är brantare än 45° är totalt ca 10 mm² och består bara av små mesh-rester. I v12 var det 30 mm², mest hålens tak.
- Använd **brim 5 mm**.
- Utskriftsmått 43 × 20 × 64 mm. Vikt ≈ 10,3 g massiv PETG (v12: 9,5 g).

## Kontroll i monteringen
- Alla bores är fria.
- 0 mm³ krock med bottenplatta och kameraplattor. Avståndet till kameraplattorna är 0,5 mm, samma som i v12.
- GPS-masten är kvar på **v3**. v4 hörde ihop med den missförstådda begäran om tjockare GPS-platta.

## Filer
- I `/workspace/elrs-mount/`:
  - `SO1V6_ELRS_pocket_v13.stl` (utskrift), `.FCStd`, `.step`, `_mounted_local.stl`, `_global.stl`
  - `SO1V6_ELRS_pocket_v13_preview.png`
- Montering i `/workspace/so1v6-assembly/`:
  - `SO1V6_assembly_ELRS_v13.stl`
  - `SO1V6_assembly_ELRS_v13_*.png`
  - Viewer: `web-viewer/SO1V6_assembly_ELRS_v13_viewer.html`
