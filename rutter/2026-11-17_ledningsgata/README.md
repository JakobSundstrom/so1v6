# Ledningsgata norr om Medle — flygbara rutter 17 november 2026

Tolv korta inspektionsrutter längs 150 kV-ledningen vid koordinaten
64.774781, 20.776114, anpassade till nuvarande SO1V6 (cirka 850 g, Tattu
6S 2200 mAh) och till den fence som redan är satt i flygkontrollen.
Inga FC-parametrar är ändrade.

Kartor: [karta_oversikt.png](karta_oversikt.png) och en bild per rutt,
`karta_rutt-01.png` … `karta_rutt-12.png`.

## Var det är

Punkten ligger på ledningsgatan cirka 14 m från ledaren, norr om Medle i
Skellefteå kommun. OpenStreetMap beskriver ledningen som way
[150607912](https://www.openstreetmap.org/way/150607912): `power=line`,
150 kV, tre linor. Den är nästan rak på den här sträckan, med kurs ungefär
98° (väst → öst, svagt söderut). Terrängen lutar österut, från cirka 74 m
till 42 m över havet enligt Open-Meteo.

Rutterna täcker **3,0 km längs ledningen**, 1,5 km åt vardera hållet från
den angivna punkten.

## Viktiga begränsningar i underlaget

- **Inga stolpar i OSM.** Utdraget från OpenStreetMaps officiella API
  (2026-11-17) innehåller inga `power=tower` eller `power=pole` längs
  sträckan. Ledningens hörnpunkter ligger 1–3 km isär och är
  *inte* stolpplatser. Fotostoppen är därför lagda var 20:e meter längs
  linjen, med 3 sekunders hovring bara i varje segments ändar. De två
  “stolparna” i JSON-filerna är segmentskänor, inte verkliga stolpar.
  När du har riktiga stolppositioner (från fält eller från nätägaren) kan
  rutterna räknas om i ruttplaneraren.
- **Inga byggnader inom 150 m i OSM**, och inte heller inom 1,5 km.
  Närmaste kartlagda byggnad ligger cirka 1,9 km sydöst (vid
  Strandgårdarna). Närmaste tätort är Medle, cirka 3,4 km söderut.
  OSM kan sakna hus, så kontrollera på plats innan du flyger.
- Satellitbilder har inte använts.

## Hur varje rutt är byggd

Samma logik som ruttplaneraren: flyg 25 m norr om ledningen (vänster sida
sett i riktning väst → öst), 30 m relativ höjd, 5 m/s, kamera −30° så att
nosen vinklas och kameran pekar mot linjen, foto var 20:e meter, RTL
tillbaka till starten.

Startpunkten ligger mitt på nordsidan av segmentet, 25 m från ledningen.
Där måste du också arma, så att FC:ns fence på 150 m runt *hem*
täcker hela spåret.

Den befintliga fencen (`FENCE_TYPE 7`, `FENCE_RADIUS 150`,
`FENCE_ALT_MAX 120`, action RTL) är den trånga begränsningen, inte
batteriet. Varje rutt täcker därför 250 m ledning. Längsta avståndet från
hem till en punkt i uppdraget är 127,5 m, med 12,5 m marginal till 140 m
och 22,5 m till fencens 150 m. Geofence-cirkeln i `.plan`-filerna
*beskriver* den befintliga fencen; använd den inte för att ändra
parametrar i FC:n.

## Batteri

Kapacitet 2200 mAh. Planeringsbudgeten är högst 60 % (1320 mAh) per
flygning, med marginal för kyla (cirka −5 °C) och första flygningen.

Den enda loggade förbrukningen vi har är SITL-simuleringen
`simuleringar/2026-11-15_1713_aterkapad-rutt`: 928 mAh på 1164 m och
349 s vid 50 m höjd, alltså ungefär **797 mAh/km** eller **159 mAh/min**.
Det är simulator, inte riktig flygning.

Ruttplaneraren (med SITL-korrektionen 594/539) ger **502 mAh och 2,3 min**
per rutt (500 m flygsträcka, stigning, två 3-sekunders hovringar och
landning). Med 25 % köldpåslag blir det **628 mAh**, alltså 48 % av
budgeten och 29 % av paketet. Failsafe-nivåerna 21,0 V och 19,8 V är
oförändrade. Håll batteriet varmt i en innerficka tills du startar.

Om fencen senare utökas (det är inte gjort nu) räcker batteribudgeten
troligen till ungefär dubbel segmentlängd, alltså färre starter. Mät
först verklig förbrukning utomhus.

## A3 och tillträde

Pilotens tillstånd är A1/A3: flygning inom synhåll, max 120 m över marken,
och i A3 minst 150 m från bostäder, industri, handel, rekreationsområden
och oinvolverade personer.

I OSM, mätt mot den 3 km långa sträckan:

| Objekt | Kortaste avstånd |
|---|---|
| Byggnad | cirka 1 916 m |
| `landuse=residential` | cirka 2 854 m |
| `landuse=industrial` | cirka 3 125 m |
| Park / leisure | cirka 2 767 m |
| Skidspår (Malmstråket, `piste=nordic`) | cirka 1 107 m |
| Väg 95 | cirka 1 056 m |
| Närmaste namngivna plats (Strandgårdarna) | cirka 1 707 m |

Inga A3-konflikter syns alltså i kartan. Det befriar dig inte från att
kolla att ledningsgatan är tom på folk, och att ingen använder
skogsbilvägen, när du flyger. I rutt 10 och 11 korsar en skogsbilväg
ledningen inne i eller strax utanför fencen.

Bästa fordonsinfarten enligt OSM är den skogsbilvägen (way 98545027), som
kommer cirka 44 m från starten på rutt 10 och 91 m från rutt 11. Övriga
starter ligger 160–570 m från närmaste kartlagda väg och nås troligen
bäst till fots längs gatan. Ledningsgatan själv är inte kartlagd som väg.

## Rutter

Alla tolv är likadana i längd, tid och energi. De är numrerade väst → öst.
Den angivna koordinaten ligger på gränsen mellan rutt 06 och rutt 07.
Koordinaterna är WGS84. Höjden vid starten är Open-Meteos markhöjd, avrundad.

| Rutt | Start (lat, lon) | Höjd vid start | Linje | Flygsträcka | Foto­punkter (varav 3 s) | Tid | mAh SITL | mAh med kyla | Max från hem | Närmaste skogsbilväg |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 01 | 64.776644, 20.747442 | 74 m | 250 m | 500 m | 14 (2) | 2,3 min | 502 | 628 | 127,5 m | 181 m |
| 02 | 64.776323, 20.752659 | 72 m | 250 m | 500 m | 14 (2) | 2,3 min | 502 | 628 | 127,5 m | 203 m |
| 03 | 64.776003, 20.757875 | 70 m | 250 m | 500 m | 14 (2) | 2,3 min | 502 | 628 | 127,5 m | 277 m |
| 04 | 64.775683, 20.763091 | 65 m | 250 m | 500 m | 14 (2) | 2,3 min | 502 | 628 | 127,5 m | 360 m |
| 05 | 64.775363, 20.768307 | 70 m | 250 m | 500 m | 14 (2) | 2,3 min | 502 | 628 | 127,5 m | 447 m |
| 06 | 64.775043, 20.773523 | 65 m | 250 m | 500 m | 14 (2) | 2,3 min | 502 | 628 | 127,5 m | 572 m |
| 07 | 64.774723, 20.778739 | 60 m | 250 m | 500 m | 14 (2) | 2,3 min | 502 | 628 | 127,5 m | 500 m |
| 08 | 64.774402, 20.783956 | 56 m | 250 m | 500 m | 14 (2) | 2,3 min | 502 | 628 | 127,5 m | 336 m |
| 09 | 64.774082, 20.789172 | 59 m | 250 m | 500 m | 14 (2) | 2,3 min | 502 | 628 | 127,5 m | 164 m |
| 10 | 64.773762, 20.794388 | 47 m | 250 m | 500 m | 14 (2) | 2,3 min | 502 | 628 | 127,5 m | 44 m |
| 11 | 64.773442, 20.799604 | 45 m | 250 m | 500 m | 14 (2) | 2,3 min | 502 | 628 | 127,5 m | 91 m |
| 12 | 64.773128, 20.804814 | 42 m | 250 m | 500 m | 14 (2) | 2,3 min | 502 | 628 | 127,5 m | 255 m |

Varje `.plan`-fil har 32 uppdragspunkter (start, fart, yaw, 14 vägpunkter
med fotokommando och RTL). Höjden i uppdraget är relativ till starten, så
verklig höjd över marken varierar några meter när terrängen lutar. Inom
ett 250 m-segment är det litet, men mellan rutt 09 och 10 skiljer
markhöjden ungefär 12 m.

## Så använder du filerna

För varje rutt finns:

- `rutt-XX.json` — underlag till ruttplaneraren (läge `ledning`, hem,
  parametrar, två segmentskänor).
- `rutt-XX.plan` — QGroundControl-plan, inklusive en descriptiv
  150 m-cirkel runt hem.
- `rutt-XX.waypoints` — Mission Planner / QGC WPL 110.
- `rutt-XX_compiled.json` — färdigspår och preflight, samma format som
  `POST /api/plan`.

Öppna `.plan` i QGroundControl, eller kopiera `rutt-XX.json` till
`missions/` om du vill se den i ruttplaneraren. Ladda inte upp fencen
från planen som en parameterändring, och flyg inte rutten om du startar
någon annanstans än den markerade starten: då hamnar spåret utanför
FC:ns 150 m-cirkel och den går till RTL.

Inför första kvällen utomhus: kalibrera kompassen, vänta på stadig
3D-fix, jämför kursen mot mobilen, och gör marktesterna utan propellrar
innan någon av de här ruttterna flygs.

## Filer i mappen

| Fil | Innehåll |
|---|---|
| `karta_oversikt.png` | Alla tolv rutter, starter, 150 m-cirklar och skogsbilvägar. |
| `karta_rutt-XX.png` | Detaljkarta för en rutt. |
| `rutt-XX.json/.plan/.waypoints` | Själva uppdraget. |
| `summary.json` | Maskinläsbar sammanfattning av antaganden och siffror. |
| `osm_underlag.geojson` | Ledning, vägar och skidspår från OSM 2026-11-17. |
| `build_rutter.py` | Scriptet som byggde rutterna och kartorna. |

Kartbakgrunden är OpenStreetMap-plattor, © OpenStreetMap-bidragsgivare.
