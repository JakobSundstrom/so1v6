# SITL-ramar för SO1V6

Ramfilen beskriver fysiken i ArduCopter SITL, inte den riktiga flygkontrollern.
Syntaxen i den här versionen (Copter 4.7.2) är:

```bash
arducopter --model bfx:../../sim/frames/so1v6.json   # relativ till logs/sim/
```

`bfx` är BetaFlight X, samma motorordning som den riktiga 5-tumsramen.
Kommentarer med `#` är tillåtna: AP_JSON tar bort dem innan filen tolkas.

Sökvägen till JSON-filen måste vara **relativ till SITL:s arbetskatalog**
(`logs/sim/`). I SITL stryks inledande `/`, så en absolut sökväg som
`/workspace/so1v6/sim/frames/so1v6.json` letas upp som
`logs/sim/workspace/...` och misslyckas. `start_sim.sh` räknar ut
`../../sim/frames/so1v6.json` automatiskt.

`start_sim.sh` laddar `so1v6.json` som standard. Fallback till generisk quad:

```bash
./sim/start_sim.sh --frame generic
```

## `so1v6.json` – värden och källor

Alla siffror är en **uppskattning** tills de kalibreras mot en riktig Tattu-flygning
med logg. Osäkerheten är störst i hovringsström, luftmotstånd och packresistans.

| Fält | Värde | Källa / antagande |
|---|---|---|
| `mass` | 0,855 kg | All-up med Tattu 2200. Tidigare ~750 g med 247 g 1500 mAh-pack, torrvikt ~503 g. Tattu R-Line V5 2200 väger typiskt 346–358 g, vilket ger ~850–861 g. 855 g är den överenskomna skattningen, osäkerhet ca ±30 g. |
| `diagonal_size` | 0,22 m | Typisk motor-till-motor-diagonal för 5-tumsram (220 mm). Inte uppmätt på SO1V6 ännu. |
| `refSpd` | 10 m/s | Antagen förflyttningshastighet för inspektionsflyg, inte race. Används av SITL för att skatta luftmotstånd tillsammans med `refAngle`. Inget eget flygtest finns. |
| `refAngle` | 18° | Tillhörande lutning vid 10 m/s. Gissning. |
| `refVoltage` | 23,0 V | **Hovringsspänning** under last, ca 3,83 V/cell. SITL multiplicerar `refCurrent * refVoltage` och använder det som hovringseffekt (`hover_power` i `SIM_Frame.cpp`), trots att kommentaren i källkoden talar om konstantfartstest. Därför sätter vi hovringsvärden här, så att uthålligheten blir rätt. |
| `refCurrent` | 10,0 A | Uppskattad **total** hovringsström. iFlight-bänk för XING2 2207 1750KV / 6S / GF51466 (liknande 5x4x3): 588 g och 7,46 A *per motor* vid 50 %. Hovring 214 g/motor ligger klart under 50 %. Impulsteori ger närmare 6–8 A, bänkdata plus förluster ( Ethix S5, kablage, Pi + kamera) pekar mot ca 10 A. Ger ungefär 10 min hovring ner till 25 % reserv (1,65 Ah / 10 A). Tidigare grova 6–9 min är i samma storleksordning; 10 min är i överkant och ska kalibreras. |
| `refAlt` | 20 m | Hemhöjd i Skellefteå (samma som SITL `--home`). |
| `refTempC` | 15 °C | Typisk svensk utomhustemperatur, inte ISA 25 °C. |
| `refBatRes` | 0,024 Ω | 4 mΩ/cell × 6. En återförsäljare anger ~1,3 mΩ/cell för R-Line V5, vilket är ovanligt lågt och overifierat. 4 mΩ/cell är en konservativ skattning för ett 2200 mAh-pack mitt i livet. Spänningsfall vid 10 A blir bara ~0,24 V. |
| `maxVoltage` | 25,2 V | Fulladdad 6S (4,2 V/cell). |
| `battCapacityAh` | 2,2 Ah | Tattu R-Line V5 2200 mAh (48,84 Wh nominellt vid 22,2 V). |
| `propExpo` | 0,65 | Typiskt `MOT_THST_EXPO` för 5-tumspropeller (samma som ArduPilots standard-copter). |
| `refRotRate` | 200 °/s | Ungefärlig max girhastighet för en inspektionsquad, inte freestyle (700 °/s). |
| `hoverThrOut` | 0,22 | Förväntad `CTUN.ThO` i hovring. Max drag på bänk ca 1700 g/motor × 4 ≈ 6,8 kg, hovring 0,855 kg är ~12,5 % av maxdrag. Med expo 0,65 motsvarar det ungefär 22 % gas. Målband: 20–35 %. |
| `pwmMin` / `pwmMax` | 1000 / 2000 | Standard PWM-område. |
| `spin_min` / `spin_max` | 0,15 / 0,95 | Standard `MOT_SPIN_MIN/MAX` för Copter, inte racevärden. |
| `slew_max` | 150 | Standard max motor-slew. 0 skulle stänga av begränsningen. |
| `disc_area` | 0,0507 m² | Fyra 5-tumspropellrar: `4 * π * (5*0,0254/2)²`. ArduPilots `freestyle.json` har 0,204, vilket räknar diametern som radie och är för stort. |
| `mdrag_coef` | 0,10 | Momentum-motstånd för öppna propellrar, samma storleksordning som 5-tumsexemplet i ArduPilot. |
| `num_motors` | 4 | Quad. |

## Vad som måste stämma med parametrarna

När ramfilen används ska `sim/params/so1v6_tattu2200.parm` också laddas
(det gör `start_sim.sh` automatiskt). Annars ligger `MOT_BAT_VOLT_MIN/MAX`
kvar på 3S-värden från `copter.parm` (9,6 / 12,8 V), och
spänningskompensationen blir fel vid 6S. `FRAME_TYPE` måste vara 12
(BetaFlightX) så att mixern matchar `--model bfx`.

Efter en uppdatering av ram eller batteriparametrar: starta en gång med
`./sim/start_sim.sh --wipe` så att inte gamla värden sitter kvar i SITL-EEPROM.
