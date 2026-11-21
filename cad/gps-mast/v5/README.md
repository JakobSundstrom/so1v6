# SO1V6 GPS-mast bak v5 (aktiv från 2026-11-21)

Bygger på den godkända skissen i `../skiss_v5/` med Jakobs tillägg om mjukare kanter.
Skript: `build_gps_mast_rear_v5.py` (kör med `freecadcmd`, läser bara `../SO1V6_GPS_mast_rear_v4.FCStd`).

## Geometri (ramkoordinater, mm, y bakåt, z upp, toppplattans ovansida z = 100)
- Stam **8 × 10** (v4 5 × 8), samma axel och 31° lutning, långkanter R1,5.
- Fot y 73,75–100 (v4 → 91), 5 mm tjock. Bredd **32** (x ±16, som v4) där den går mellan hållarens skenor,
  **34** (x ±17) bakom skenorna från y 86,5 så att den ligger plant med GPS-plattan vid utskrift.
- Sockel i hållarkanalen |x| ≤ 5,7, y 74,25–88, z 105–110, överkanter R1.
- Bakre block x ±17, y 87,5–100, z 105–112, överkanter R1,5.
- Bakre kil (7,4 bred) från blocket upp till z 124.
- Fillets i stamövergångar: fram mot sockeln R5, sidor mot sockeln R1,5, under GPS-plattan R4 fram / R3 bak.
- Mjuka kanter: fotens hörn R2 (bakre hörnet mot byggplattan: fas 2), fotens framkant R1, blockets och
  GPS-plattans ovankanter R1,5. Undersidan z = 100: bara fas 0,3.
- Buntbandsslitsar 1,6 × 4,6 på x = ±10, y 90–94,6 genom block och fot.
- **Oförändrat mot v4** (verifierat i `gps_mast_rear_v5_data.json`): M3-hål Ø3,3 + insertficka Ø4,0 × 4,0 (fas 0,4)
  på (±11, 80,75); GPS-plattan 34 × 34 × 7 med fyra M2-insertfickor Ø3,2 × 4,0 och Ø2,2 svans; fotens undersida
  och ovansidan under hållarens flikar raka.

## Kontroll (`check_v5_fit.py` → `gps_mast_rear_v5_fit.json`)
- En solid, giltig i FreeCAD, STL vattentät och konsekvent orienterad (både monterad och print).
- Batterihållare v11: 0 mm³ krock. Kontakt bara där den ska (flikarna klämmer fotens ovansida z = 105).
  Frigång sockel → flikar 1,0 mm (sampling 0,9), block → flikarnas bakkant 1,0 mm, fotens sida → skenor 0,15 mm (samma som v4).
- Tattu 2200: 19,8 mm. GPS-puck v4: 0,05 mm (samma som v4, pucken sluter runt plattan). Distanser 7/8: 2,0 mm.
- Motoraxel (propellrar), xy: 75,5 mm (v4 75,9).
- Volym 20,19 cm³ → 25,6 g massivt PETG (v4 16,2 g).

## Utskrift
Liggande på sidan (ramens x = −17 mot plattan): GPS-plattans kant och bakre blocket står på byggplattan,
foten och GPS-plattan blir lodräta väggar och stammen ligger horisontellt. Då ligger varje lager längs stammen
och genom båda övergångarna (fot–stam och stam–platta), så böjlasten tas längs strängarna i stället för att dra
isär lagerskarvar. Stående (som v4) skulle lagerskarvarna ligga tvärs över stamroten, vilket var den svaga punkten.
Stöd behövs under stammen, sockeln och den främre fotdelen (1 mm över plattan): träd-stöd bara från byggplattan.
Se `gps_mast_rear_v5_print_orientation.png`.

Slicad i Bambu Studio 02.09.01.70 CLI: `slice/slice_v5.sh` → `slice/out/SO1V6_GPS_mast_rear_v5_P2S_PETG_styrka.3mf`
(projekt med inbäddad G-code för P2S). Inställningar och resultat: se `slice/INSTALLNINGAR.md`.
