# pipeline

Skript för att hämta, efterbehandla och rapportera en flygning. De körs
på boxen, inte på Pi:n.

Huvuddokument: [docs/PIPELINE.md](../docs/PIPELINE.md).

| Fil | Steg |
|---|---|
| `hamta.py` | 2, rsync från `jakobpi-ts:bilder/` och `logs/`, eller `--kalla-dir` |
| `efterbehandla.py` | 3, geotagg, skärpa, dubbletter, karta |
| `rapport.py` | 7, HTML och PDF |
| `run_flight.sh` | 2-4 och 7 i följd |
| `publicera.py` | Kopiera manifest och resultat till `flygningar/` i git |
| `skapa_testdata.py` / `test_lokalt.py` | Syntetisk röktest |
| `granska.md` | Specifikation för steg 5 |

Beroenden som redan finns på boxen: Python 3, OpenCV, Pillow, NumPy,
Matplotlib. `piexif` behövs inte för läsning. Ultralytics installeras
först i den miljö som ska detektera eller träna.
