# SO1V6 ELRS-ficka v14 (v13 + 2 mm tjockare T-balk)

Skript: `build_elrs_pocket_v14.py`, byggd från v13.

## Ändring
- **T-balken** (tvärbalken och stammen över LED-tuberna) är **5,5 mm** tjock i stället för 3,5 mm. De extra 2 mm sitter på undersidan, bort från kolet. Fickan och PCB-sätet ligger kvar på samma ställe.
- **Antenntuberna** följer T:ns mittplan och sitter därför 1 mm längre ned. Den liggande tuben är centrerad på den tjockare balken.
- **Stammen bakom LED-tuberna** är som förut, plan i nivå med toppen av LED-hålen, så det är fortfarande helt plant bakom tuberna.
- **Kvar från v13:** M3-flänsen på 4 mm med droppformade hål, ficka 16,5 × 32,6, framslits 5,5, LED-tuber Ø5,4 och antenntuber Ø5,1.

## Utskrift
- Delen skrivs ut stående på T-spetsen.
- **Inga supports.** Den tjockare T:n ger större anliggningsyta mot bädden: 297 mm² mot 269 mm² i v13. Det som är brantare än 45° är bara små mesh-rester, ca 10 mm².
- Använd brim 5 mm.
- Vikt ≈ 10,5 g massiv PETG. Utskriftsmått 43 × 20 × 64 mm.

## Kontroll
- Alla hål och tuber är fria.
- 0 mm³ krock med bottenplattan.
- Avståndet till kameraplattorna är 0,5 mm, samma som förut.
- Delen sticker 1 mm längre ned under kolet: lägsta punkt Z 45,75 i monteringen.
- GPS-masten är v3.

## Filer
- I `/workspace/elrs-mount/`:
  - `SO1V6_ELRS_pocket_v14.stl` (utskrift), `.FCStd`, `.step`, `_mounted_local.stl`, `_global.stl`
  - `SO1V6_ELRS_pocket_v14_preview.png` (snitt v13/v14)
- Montering i `/workspace/so1v6-assembly/`:
  - `SO1V6_assembly_ELRS_v14.stl`
  - `SO1V6_assembly_ELRS_v14_*.png`
  - Viewer: `web-viewer/SO1V6_assembly_ELRS_v14_viewer.html`
