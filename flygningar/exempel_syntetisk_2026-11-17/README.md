# exempel_syntetisk_2026-11-17

Syntetisk röktest, inte en riktig flygning. Sex påhittade JPEG (ligger
utanför git) i en fejkad flygmapp `2026-11-17_120000` längs området vid
ledningsgatan norr om Medle. Fem av dem har sidecar-JSON med kurs, flygläge och armed. En bild är suddig, en är en dubblett, en
saknar EXIF och sidecar och geotaggas från en fejkad `drone_cam.log`,
och en saknar EXIF men har sidecar. `detections.json` är en handskriven
stub, inte en modellkörning.

Återskapas med `python3 pipeline/test_lokalt.py`.
