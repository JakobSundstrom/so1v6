# Aktivt på drönaren

Vilken CAD-version som är den gällande designen, och vad som faktiskt sitter
på SO1V6 just nu. Tabellen uppdateras när Jakob bekräftar montering.

**Statusord:** `aktiv – klar` = design färdig och Jakob har sagt att delen är
klar; `provpassning` = testpassningskoncept, inte färdig produktion;
`ersatt` = bakåtversion, ligger i `arkiv/`; `okänt – bekräfta med Jakob` =
aktuell designfil, men monteringsstatus är inte bekräftad. Gissa inte.

Material är avsett material där det är känt, inte ett kvitto på vad som
faktiskt är printat.

| Del | Version | Fil (aktiv, i `cad/<del>/`) | Material | Status |
|---|---|---|---|---|
| Pi-låda | v11 | `pi-lada/SO1V6_ny_pi_lada_v11_PWR_IN_PRINT.stl` (även `.FCStd` / `.step`) | PETG (avsett) | aktiv – klar |
| Pi-lock | v12 | `pi-lock/SO1V6_ny_pi_lock_v12_PRINT.stl` (även `.FCStd` / seated `.step`) | PETG (avsett) | aktiv – klar |
| Batterihållare | v11 | `batterihallare/SO1V6_kapa_batterihallare_v11_KONCEPT_provpassning.stl` | PETG (avsett) | aktiv – monterad (bekräftat av Jakob 2026-12-04: senaste versionen sitter på). Tattu 2200 mAh 6S finns och användes 2026-11-28; om det är just R-Line V5 är inte bekräftat. Filnamnet säger fortfarande provpassning. Lastbärande del: grind 3 hos Rättaren (inklusive dragprov) krävs innan hovringsförsök 2. |
| Kåpa | v6 | `kapa/SO1V6_kapa_v6_tattu2200_PRINT.stl` | PETG (avsett) | okänt – bekräfta med Jakob |
| ELRS front clip | v10 | `elrs-front-clip/ELRS_front_clip_v10_print.stl` | PETG (avsett) | okänt – bekräfta med Jakob |
| GPS-puck | v4 | `gps-puck/SO1V6_gps_puck_v4_PRINT.stl` | PETG (avsett) | okänt – bekräfta med Jakob |
| GPS-mast bak | v5 | `gps-mast/v5/SO1V6_GPS_mast_rear_v5_print.stl` (utskriftsorienterad, liggande; även `.FCStd` / `.step` / `_mounted.stl`), slicad: `gps-mast/v5/slice/out/SO1V6_GPS_mast_rear_v5_P2S_PETG_styrka.3mf` | PETG | aktiv – printad och monterad (bekräftat av Jakob via Drönarbotten 2026-11-28, och igen 2026-12-04: senaste versionen sitter på; v5 är senaste i cad/). Kompasskalibreringen 2026-11-24 gjordes med v5. Grind 3 JA av Rättaren 2026-11-28, kontrollera insertfästen och stamrot före flygning (`/workspace/rattaren/so1v6/grind3_gps_mast_v5.md`). v4 ligger kvar i `gps-mast/` som underlag för v5-skriptet, sitter inte på drönaren |
| GPS/ELRS-kombo | senaste (osignerad) | `gps-elrs-combo/SO1V6_GPS_ELRS_combo_full.stl` + `gps_elrs.FCStd` | PETG (avsett) | okänt om själva kombinatet sitter kvar. Den senare uppdelade linjen är GPS-puck (design v4, vilken som sitter är inte bekräftat) + mast v5 (monterad, bekräftat av Jakob 2026-12-04) + ELRS front clip (design v10, vilken som sitter är inte bekräftat). |
| Kamerafäste | 22° v6 | `kamera-faste/camera_mount_22deg_v6_PRINT.stl` | PETG (avsett) | okänt – bekräfta med Jakob |
| Kameraskydd | v1 | `kamera-skydd/SO1V6_kamera_skydd_v1_PRINT.stl` | PETG (avsett) | okänt – bekräfta med Jakob |
| Landningsben | DroneLeg v3 | `landningsben/DroneLeg_v3_PRINT.stl` (även `.FCStd`) | PETG (avsett) | okänt – bekräfta med Jakob |
| Y-antennfäste | (en version) | `antenn-y/antennfaste_Y_print.stl` | PETG (avsett) | okänt – bekräfta med Jakob |
| Främre antennfäste | v2 | `antenn-front/front_antenna_mount_v2_PRINT.stl` | PETG (avsett) | okänt – bekräfta med Jakob |
| TPU-kabelspiral | (en version) | `tpu-kabelspiral/TPU_kabelspiral.stl` (smal variant finns) | TPU (avsett) | okänt – bekräfta med Jakob |
| ELRS-ficka | v14 (senaste fickan) | `elrs-pocket/SO1V6_ELRS_pocket_v14.stl` | PETG (avsett) | ersatt som designlinje av ELRS front clip v10; om en äldre ficka sitter kvar: okänt – bekräfta med Jakob |
| Pi-bricka / tray | v7 (senaste brickan) | `pi-bricka/tray_v7_PRINT.stl` | PETG (avsett) | ersatt som designlinje av Pi-låda v11; om en bricka sitter kvar: okänt – bekräfta med Jakob |

Sammansatt visning av aktuell låda + lock + batterihållare v11 finns i
`montage/SO1V6_3D_montage_holder_v11_lid_v12.html` (Tattu 2200 i hållarens
sittläge; kåpa v6 är utelämnad där eftersom den överlappar hållarens främre
ringar). Det gemensamma FreeCAD-dokumentet för låda och lock är
`montage/SO1V6_ny_pi_lada_v11_och_lock_v12.FCStd`. Den tidigare visaren med
kåpa v6, utan hållare, ligger i `montage/arkiv/`.

Femdelsleveransen `leveranser/SO1V6_STL_delar_2026-11-11.zip` (2026-11-11)
innehåller GPS-puck v4, kameraskydd v1, **batterihållare v9** (föråldrad –
aktiv konceptfil är v11), Pi-låda v11 och Pi-lock v12. Den zippade
`SO1V6_pi_lada_lock_v11_CAD_STL.zip` har lock v11, som är ersatt av v12.

Äldre versioner av varje del ligger i `cad/<del>/arkiv/`.
