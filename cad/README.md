# cad – 3D-modeller för SO1V6

Alla versioner av CAD-filerna från boxen, inte bara den senaste. Aktiv
version ligger överst i `cad/<del>/`. Äldre versioner ligger i
`cad/<del>/arkiv/`.

Vad som sitter (eller ska sitta) på drönaren just nu finns i
[AKTIVT_PA_DRONAREN.md](AKTIVT_PA_DRONAREN.md).

## Mappar

| Mapp | Aktiv design | Anteckning |
|---|---|---|
| `pi-lada/` | v11 | Pi Zero 2 W-låda med USB/PWR-in. Referensritning i `referens/`. |
| `pi-lock/` | v12 | Lock till v11-lådan. |
| `batterihallare/` | v11 | Senaste hållaren, monterad enligt Jakob 2026-12-04. Tattu 2200. Filnamnet säger fortfarande provpassning. Grind 3 hos Rättaren krävs innan hovringsförsök 2. |
| `kapa/` | v6 (Tattu 2200) | Ingen separat FCStd; genereras från Python. Äldre v3–v5, rundad, stealth m.m. i arkiv. |
| `elrs-front-clip/` | v10 | Gällande ELRS-fäste framtill. |
| `elrs-pocket/` | v14 (senaste fickan) | Tidigare fick-linje, ersatt av front clip. |
| `gps-puck/` | v4 | |
| `gps-mast/` | v5 | Bakre mast, senaste versionen, monterad enligt Jakob 2026-12-04. v4 ligger kvar i mappen som underlag för v5-skriptet, sitter inte på drönaren. M9N-modulreferens i `referens-m9n/`. |
| `gps-elrs-combo/` | senaste osignerade | Tidigare kombinat GPS+ELRS; se aktiv-tabellen. |
| `kamera-faste/` | 22° v6 | Kilfäste. |
| `kamera-skydd/` | v1 | |
| `landningsben/` | DroneLeg v3 | |
| `antenn-y/` | aktuell | Y-antennfäste. |
| `antenn-front/` | v2 | Främre antennfäste, skilt från Y-fästet. |
| `tpu-kabelspiral/` | aktuell | TPU, normal och smal. |
| `ram-plattor/` | export från montage | Topp-/mitt-/stagplattor, cam-plates, standoffs, armar. |
| `pi-bricka/` | v7 (senaste brickan) | Äldre tray-linje, ersatt av Pi-lådan. |
| `bottenplatta/` | tidig platta | |
| `montage/` | hållare v11 + lock v12-visare + låda/lock-FCStd | Fullständiga assembly-STL/HTML/GLB; äldre (bl.a. kåpa v6 utan hållare) i `arkiv/`. |
| `leveranser/` | zip-paket som de skickades | Se not om v9 vs v11 i aktiv-tabellen. |
| `ovrigt/` | – | Okategoriserade mesh-dumpar (`arkiv/kallmesh/`), förhandsvisningar och skript. |
| `_manifest/` | – | Listor över kopierade filer och det som hoppades över. |

## Vad som hoppades över

Endast exakta dubbletter (samma SHA-256) och olämpliga typer / för stora
filer. Git LFS används inte: ingen enskild fil är över 50 MB.

- **Exakta dubbletter:** 118 kopior. Den kanoniska källan (oftast
  `so1v6-assembly/`) behölls. Lista: `_manifest/oversprungna_dubbletter.tsv`.
- **Över 50 MB:** 11 filer, alla `.pkl`-meshcache från assembly-byggen
  (störst `tattu_2200_world.pkl` 113,5 MB). Lista:
  `_manifest/oversprungna_over_50mb.tsv`.
- **Övrig typ:** 46 `.pkl` totalt (även de under 50 MB – det är
  binära arbetscache, inte käll-CAD), 2 `.log`, 121 internfiler från
  uppackad FCStd (`userpi/x`), plus FreeCAD `.brp`-guts och ett par `.xml`.
  Lista: `_manifest/oversprungna_typ.tsv`.

Källträd som genomsöktes: `so1v6-assembly/`, `elrs-mount/`, `gps-mount/`,
`pi-zero-case/`, `pi-lid/`, `antenna-y/`, `drone-landing-feet/`,
`drone-bottom-plate/`, `cam/`, `stl-preview/`, `kamera_skiss/`,
`kapa_skiss/`, femdelsmappen och löst liggande `SO1V6_*` i `/workspace`.
ArduPilot, det här repot och Downloads-dubbletter togs inte med.

Unikt innehåll som lades in: 1388 filer, cirka 1,3 GB.
