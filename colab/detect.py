#!/usr/bin/env python3
"""Detektera stolpar och ledningar i bilder från en flygning (Ultralytics YOLO).

Körs efter flygning, inte ombord. Lokal CPU är standard:

  python3 colab/detect.py --images $SO1V6_DATA/flygningar/<id>/bilder \\
      --out $SO1V6_DATA/flygningar/<id>/detektion/detections.json

Colab (startar en GPU-session, gör inte det förrän det är meningen att förbruka enheter):

  colab run --gpu T4 colab/detect.py --images ... --out ...

Observera att `colab run` startar en tom VM. Bilderna måste då ligga på Drive
eller laddas upp först. Se colab/kor_detektion.sh och docs/PIPELINE.md.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def load_model(weights: str):
    try:
        from ultralytics import YOLO
    except ImportError:
        print(
            "ultralytics saknas. Installera i den miljö som ska köra detektionen, "
            "till exempel: pip install ultralytics",
            file=sys.stderr,
        )
        raise SystemExit(2)
    return YOLO(weights)


def main() -> int:
    ap = argparse.ArgumentParser(description="YOLO-detektion på en mapp med JPEG-bilder.")
    ap.add_argument("--images", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True, help="Sökväg till detections.json")
    ap.add_argument("--model", default="yolov8n.pt", help="Viktfil eller modellnamn")
    ap.add_argument("--conf", type=float, default=0.25)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--device", default="cpu", help="cpu, 0 (första GPU) eller auto")
    args = ap.parse_args()

    if not args.images.is_dir():
        print(f"Bildmapp saknas: {args.images}", file=sys.stderr)
        return 2

    photos = sorted(
        p for p in args.images.iterdir() if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg"}
    )
    if not photos:
        print(f"Inga JPEG i {args.images}", file=sys.stderr)
        return 2

    model = load_model(args.model)
    device = args.device
    if device == "auto":
        try:
            import torch

            device = "0" if torch.cuda.is_available() else "cpu"
        except Exception:
            device = "cpu"

    names = model.names if hasattr(model, "names") else {}
    resultat = []
    for path in photos:
        pred = model.predict(source=str(path), conf=args.conf, imgsz=args.imgsz, device=device, verbose=False)
        detektioner = []
        if pred:
            r = pred[0]
            boxes = getattr(r, "boxes", None)
            if boxes is not None:
                for i in range(len(boxes)):
                    cls_id = int(boxes.cls[i].item())
                    conf = float(boxes.conf[i].item())
                    xyxy = [float(x) for x in boxes.xyxy[i].tolist()]
                    detektioner.append(
                        {
                            "klass": names.get(cls_id, str(cls_id)),
                            "cls_id": cls_id,
                            "conf": round(conf, 4),
                            "xyxy": [round(v, 1) for v in xyxy],
                        }
                    )
        resultat.append({"fil": path.name, "detektioner": detektioner})

    payload = {
        "modell": args.model,
        "version": None,
        "conf": args.conf,
        "imgsz": args.imgsz,
        "device": device,
        "syntetisk": False,
        "bilder": resultat,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    n_fynd = sum(len(b["detektioner"]) for b in resultat)
    print(f"Skrev {args.out}: {len(resultat)} bilder, {n_fynd} fynd.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
