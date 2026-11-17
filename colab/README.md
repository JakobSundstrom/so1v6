# colab

Detektion och träning med Ultralytics YOLO. Körs efter flygning, inte
ombord. Huvuddokument: [docs/PIPELINE.md](../docs/PIPELINE.md).

| Fil | Roll |
|---|---|
| `detect.py` | YOLO på en bildmapp, skriver `detections.json` |
| `train.py` | Träna, utvärdera, exportera, ev. befordra om måtten är bättre |
| `convert_ttpla.py` | LabelMe (TTPLA) till YOLO |
| `kor_detektion.sh` | Skiss för Colab T4. Spärrat, inte testat, startar ingen session |

Lokal detektion:

```
python3 colab/detect.py \
  --images /home/box/so1v6-data/flygningar/<id>/bilder \
  --out    /home/box/so1v6-data/flygningar/<id>/detektion/detections.json \
  --model  /home/box/so1v6-data/modeller/v0001/best.pt \
  --device cpu
```

Colab CLI på boxen är `colab` 0.8.0. Starta inte `colab run --gpu` eller
`colab new --gpu` förrän en körning medvetet ska förbruka compute units.
