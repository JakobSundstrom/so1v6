# Efterbehandling och träning (SO1V6)

AI körs inte ombord på Pi Zero. Kameran tar geotaggade stillbilder under
flygningen. Efter landning hämtas bilderna till boxen, efterbehandlas,
detekteras (lokal CPU eller Colab) och blir en rapport. Egna rättelser
blir ny träningsdata. Ingen riktig flygning har gjorts ännu. Första
försöket kan komma under helgen 21-22 november 2026.

## Kedjan

1. **Flyg.** `drone_cam.py` på Pi:n tar en JPEG var femte meter (standard,
   styrs med `--distance` eller `SO1V6_PHOTO_DISTANCE_M`) när farkosten är
   armed och GPS-fix är minst 3. Bilderna hamnar i
   `~/bilder/<YYYY-MM-DD_HHMMSS UTC>/` med GPS i EXIF och en sidecar.
2. **Hämta.** `pipeline/hamta.py` läser hem den senaste flygmappen och
   loggar från Pi:n via `ssh jakobpi-ts` (rsync, endast läsning) till
   `/home/box/so1v6-data/flygningar/<datum>_<rutt>/`. `--flat-only` hämtar
   äldre platta filer i `~/bilder`. Ett manifest checkas in under
   `flygningar/` i git.
3. **Efterbehandla.** `pipeline/efterbehandla.py` sätter position på varje
   bild, räknar skärpa (Laplacian-varians), markerar dubbletter och skriver
   `images.csv`, `images.geojson`, `karta.html` och `karta.png`.
4. **Detektera.** `colab/detect.py` kör Ultralytics YOLO och skriver
   `detections.json`. Standard är lokal CPU. Colab med T4 är valfritt och
   förbrukar compute units.
5. **Granska.** Inte byggt ännu. Tanken är en enkel webbsida där du
   godkänner eller rättar varje fynd. Specifikation: `pipeline/granska.md`.
6. **Träna.** `colab/train.py` tränar på TTPLA plus senare egna bilder,
   utvärderar, exporterar och sparar en version under `modeller/`. En ny
   modell befordras bara om mAP50-95 är bättre än den nuvarande.
7. **Rapport.** `pipeline/rapport.py` skriver HTML och PDF per flygning.

Kör steg 2-4 och 7 i ett svep med `pipeline/run_flight.sh <flight_id>`.
Steg 5 och 6 är en träningsloop över flera flygningar, inte något som
måste köras efter varje landning.

## Bitarna

### Vad kameran faktiskt skriver

Gäller `pi/drone_cam.py` som den ser ut i repot:

- Katalog på Pi:n: `~/bilder` (alltså `/home/jakobpi/bilder`). Inte `~/photos`.
  Nya bilder skrivs i `~/bilder/<YYYY-MM-DD_HHMMSS>/` (UTC-tid vid arm)
  tillsammans med `flight.json` (start, end, count, mode). Mappen stängs
  vid disarm. Äldre platta filer i `~/bilder`-roten lämnas orörda.
- Filnamn: `insp_YYYYMMDD_HHMMSS_NNNN.jpg`. Tiden är UTC. NNNN är ett
  löpnummer som nollställs när en ny flygmapp öppnas.
- EXIF via piexif, efter `rpicam-still`: latitud, longitud och höjd
  (GPSAltitude i meter, från `GPS_RAW_INT.alt`, typiskt höjd över
  ellipsoid/geoid enligt mottagaren). EXIF innehåller inte kurs.
- Sidecar: samma stam som JPEG, `insp_....json` i flygmappen. Version 2
  med lat, lon, alt, utc, fix, sats, eph, kurs_deg, roll/pitch/yaw,
  ev. SoC-temperatur, armed, flight_mode, alt_rel_m och groundspeed_m_s.
  `kurs_deg` är farkostens kurs (0 = norr, medurs), inte kamerans
  sidoriktning (cirka 30° åt sidan). Prioritet för kurs:
  `GLOBAL_POSITION_INT.hdg`, sedan `VFR_HUD.heading`, sedan
  `ATTITUDE.yaw`.
- Auto-foto tas bara när farkosten är armed och GPS-fix är minst 3.
  `--bench` eller `SO1V6_BENCH` tillåter olarmad bänk (fortfarande fix>=3
  om inte `--allow-no-gps` / `SO1V6_ALLOW_NO_GPS`). Se `pi/README.md`.
- Logg: stdout till `/home/jakobpi/logs/drone_cam.log`. Vid varje bild
  skrivs `Bild N: insp_....jpg lat=... lon=...`. Ungefär en gång per
  sekund skrivs `POS fix=... sats=... lat=... lon=... alt=...m eph=...`.
- Upplösning: 4056 x 3040. Avståndsstandard: 5 m, ändras med `--distance`
  eller `SO1V6_PHOTO_DISTANCE_M` (dokumenterat i `drone-cam.service`).
- `MAV_DATA_STREAM_EXTRA1` begärs och används nu för attityd/kurs i
  sidecarn.

Efterbehandlingen läser position i ordningen sidecar-JSON, EXIF,
bildraden i `drone_cam.log`, därefter valfri FC-logg (`.tlog` eller
`.BIN`) om någon har lagts i flygningsmappen. FC-loggen som reserv är
skriven men inte testad mot en riktig logg.

Ny `drone_cam.py` är inte installerad på Pi:n ännu (Pi:n var avstängd när
ändringen skrevs). Publicering: `pi/deploy_drone_cam.sh --ja`, se
`pi/README.md`. Kör inte skriptet när Pi:n är avstängd.

Flygkontrollens dataflash ligger på FC:n, inte på Pi:n, om den inte
kopieras dit för hand.

### Mappar

| Plats | Vad |
|---|---|
| `pipeline/` | Hämta, efterbehandla, rapport, körskript, lokal test |
| `colab/` | Detektion, träning, TTPLA-konvertering |
| `flygningar/` | Manifest och resultat i git (inte JPEG eller vikter) |
| `modeller/` | Klasslista, `aktuell.json` och mått per version |
| `/home/box/so1v6-data/` | Bilder, loggar, dataset och vikter. Styrs med `SO1V6_DATA` |

### TTPLA (steg 6)

Officiell källa: [R3ab/ttpla_dataset](https://github.com/R3ab/ttpla_dataset),
Apache 2.0, artikeln Abdelfattah, Wang och Wang, ACCV 2020. Cirka 1 234
flygbilder med pixelannotering. Formatet i zip-filen är JPEG plus en
LabelMe-JSON per bild (`shapes` med polygoner). Färdiga delmängder finns
i repot som `splitting_dataset_txt/train.txt`, `val.txt` och `test.txt`.

Klasser som vi använder, i låst ordning: `cable`, `tower_lattice`,
`tower_wooden`, `tower_tucohy`. Etiketten `void` hoppas över.

Nedladdning (ofta manuell, Drive kan kräva en bekräftelse i webbläsaren):

1. Öppna den officiella filen:
   [Google Drive, id 1Yz59yXCiPKS0_X4K3x9mW22NLnxjvrr0](https://drive.google.com/uc?export=download&id=1Yz59yXCiPKS0_X4K3x9mW22NLnxjvrr0).
2. Packa upp till `$SO1V6_DATA/dataset/ttpla/raw/`.
3. Hämta delmängdsfilerna från GitHub, till exempel
   `https://raw.githubusercontent.com/R3ab/ttpla_dataset/master/splitting_dataset_txt/`.
4. Kör `python3 colab/convert_ttpla.py --src .../raw --dst .../yolo --splits .../splitting_dataset_txt`.

Konverteringen är testad på en minisynth, inte på hela datasetet.
Själva träningen är inte körd.

### Colab CLI

Installerat på boxen: `~/.local/bin/colab` (0.8.0), inloggat på Jakobs
Google-konto. Gratisnivån hade 0 köpta compute units vid inloggningen.
Användbara kommandon: `colab run --gpu T4 fil.py`, `colab new`,
`colab upload`, `colab exec`, `colab download`, `colab stop`.
`colab run` startar en tom VM, så bilderna måste laddas upp eller ligga
på Drive. Ett skissat skript finns i `colab/kor_detektion.sh` men det är
spärrat så att det inte startar en session av misstag.

### Compute units per flygning

Kort svar: **detektion per flygning tar i praktiken nästan inga units,
ofta noll.** Träning är en separat kostnad och ska inte köras efter
varje landning.

Google publicerar ingen fast taxa. Användare mätte under 2026 att en T4
drar ungefär 1,2 compute units per timme (värden kring 1,1-1,3 har
förekommit; kontrollera den aktuella takten i Colab eller med
`colab usage`). 100 units kostar typiskt cirka 10 USD (Colab Pro eller
Pay As You Go) och går ut efter 90 dagar.

- **Detektion, en flygning.** En 250 m-rutt med bild var 5:e meter ger i
  storleksordningen 50-150 JPEG. YOLO-nano på 640 px tar sekunder till
  någon minut. Att starta och stänga en Colab-VM tar oftast längre än
  själva analysen, typiskt några minuter totalt. Det blir ungefär
  **0,1-0,3 units per flygning** om vi ändå använder T4, ofta närmare
  0,1. **Rekommendation: kör `colab/detect.py` på boxens CPU.** Då går
  det åt 0 units. En liten modell på några hundra bilder är rimlig på
  CPU.
- **Första träningen på TTPLA.** yolov8n, 50-100 epoker, cirka 1 200
  bilder: typiskt 30-90 minuter på T4, alltså ungefär **0,6-2 units**.
  Det är en engångskostnad (plus senare omskolningar).
- **Omskolning efter granskade egna bilder.** Kort finjustering, till
  exempel 20-50 epoker, kan ligga kring **0,4-1 unit** per körning.
  Gör det när det finns ett vettigt antal rättade bilder, inte efter
  varje kort rutt.
- **Gratisnivån.** T4 kan finnas med tidsgräns och utan garanti. Räcker
  den för en träning behöver inga units köpas. Köp först om en körning
  blir avbruten.

## Undantag och kända luckor

- Ingen riktig flygning är hämtad ännu. Steg 2 mot Pi:n är inte testat
  över SSH, bara mot en lokal fejk-källa.
- Skärpegränsen (standard 40 i Laplacian-varians) är satt efter de
  syntetiska testbilderna. Riktiga 4056 x 3040-bilder från IMX477 får
  andra värden och gränsen måste kalibreras.
- Sidecar v2, flygmappar, arm+fix-grind och inställbart avstånd finns i `drone_cam.py`, men är inte deployat ännu.
  Kartan visar kurs och flygläge när sidecar finns. Kamerans sidoriktning justeras inte.
- POS-raderna i `drone_cam.log` saknar tidsstämpel, så de används inte
  för interpolering. Bildraden och EXIF räcker i normalfallet.
- FC-logg som reserv för geotagg och kurs är implementerad men **inte
  testad** mot en riktig `.tlog` eller `.BIN`.
- Detektion och träning med Ultralytics är inte körda. `ultralytics`
  (och PyTorch) är inte installerat på boxen i den här versionen.
- Ingen Colab-GPU-session har startats från pipelinen (medvetet, för att
  inte förbruka compute units). Bara `colab --help` är kontrollerat.
- Steg 5 (granskning) är bara en specifikation.
- TTPLA är fotograferat i USA. Modellen blir bättre när egna bilder från
  Medle-sträckan läggs till efter granskning.
- `pipeline/hamta.py` skriver aldrig till Pi:n och får inte användas till
  att ändra tjänster, GPIO eller FC-parametrar.

## Checklista

Första gången (redan gjort i repot, kvar för nästa miljö):

- [x] Kataloger `pipeline/`, `colab/`, `flygningar/`, `modeller/`
- [x] Lokal röktest med syntetiska bilder (steg 2 lokalt, 3 och 7)
- [ ] Ladda ner TTPLA och konvertera hela setet
- [ ] Första träningen (Colab T4 eller lokal GPU), spara mått, ev. befordra
- [ ] Kalibrera skärpegränsen mot en riktig IMX477-serie
- [ ] När Pi:n är på: `pi/deploy_drone_cam.sh --ja` (se pi/README.md), sedan en stillbildstest

Efter en riktig flygning:

- [ ] Ladda batteriet och följ den vanliga flygchecklistan (inte den här filen)
- [ ] Notera ungefärlig start- och sluttid (Europe/Stockholm)
- [ ] Efter landning: `pipeline/run_flight.sh --since <start> --until <slut> <id>`
- [ ] Titta på `karta.html` och `rapport.html`
- [ ] När granskningen finns: rätta fynden och spara som träningsdata
- [ ] Committa manifest och resultat i `flygningar/`, inte JPEG-filerna

Lokal återkörning av röktesten:

```
python3 pipeline/test_lokalt.py
```
