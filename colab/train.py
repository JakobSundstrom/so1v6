#!/usr/bin/env python3
"""Träna YOLO på TTPLA (och senare egna granskade bilder), utvärdera och exportera.

Befordra en ny version till modeller/aktuell.json bara om den är bättre än den
föregående på mAP50-95. Vikterna lagras under $SO1V6_DATA/modeller/, inte i git.
Måttfilen checkas in under modeller/<version>/metrics.json.

Inte kört på Colab-GPU i den här versionen. Starta inte en session förrän
träningen är tänkt att förbruka compute units.

  python3 colab/train.py --data $SO1V6_DATA/dataset/ttpla/yolo/ttpla.yaml --epochs 50

  colab run --gpu T4 --timeout 0 colab/train.py --data ... --epochs 50
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Stockholm")

# Lägg repo-roten på sökvägen.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pipeline.paths import modeller_data_dir, modeller_repo_dir


def naesta_version(repo_dir: Path) -> str:
    existing = []
    for p in repo_dir.iterdir() if repo_dir.is_dir() else []:
        if p.is_dir() and p.name.startswith("v") and p.name[1:].isdigit():
            existing.append(int(p.name[1:]))
    n = max(existing, default=0) + 1
    return f"v{n:04d}"


def las_aktuell(path: Path) -> dict:
    if not path.is_file():
        return {"version": None, "map50_95": None}
    return json.loads(path.read_text(encoding="utf-8"))


def better(new_map: float | None, old_map: float | None) -> bool:
    if new_map is None:
        return False
    if old_map is None:
        return True
    return new_map > old_map


def main() -> int:
    ap = argparse.ArgumentParser(description="Träna YOLO och spara en versionsrad med mått.")
    ap.add_argument("--data", type=Path, help="Sökväg till YOLO-yaml (ttpla.yaml)")
    ap.add_argument("--model", default="yolov8n.pt", help="yolov8n.pt eller yolo11n.pt")
    ap.add_argument("--epochs", type=int, default=50)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--device", default="auto")
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--promote", action="store_true", help="Befordra om mAP50-95 är bättre")
    ap.add_argument("--dry-run", action="store_true", help="Skriv bara vad som skulle göras")
    args = ap.parse_args()

    if args.data is None:
        print("Ange --data till en ttpla.yaml (skapa den med colab/convert_ttpla.py).", file=sys.stderr)
        return 2
    if not args.data.is_file() and not args.dry_run:
        print(f"Yaml saknas: {args.data}", file=sys.stderr)
        return 2

    if args.dry_run:
        print(
            f"Skulle träna {args.model} i {args.epochs} epoker på {args.data} "
            f"(imgsz={args.imgsz}, batch={args.batch}, device={args.device})."
        )
        return 0

    try:
        from ultralytics import YOLO
    except ImportError:
        print("ultralytics saknas. Installera i träningsmiljön: pip install ultralytics", file=sys.stderr)
        return 2

    device = args.device
    if device == "auto":
        try:
            import torch

            device = "0" if torch.cuda.is_available() else "cpu"
        except Exception:
            device = "cpu"

    version = naesta_version(modeller_repo_dir())
    work = modeller_data_dir() / version
    work.mkdir(parents=True, exist_ok=True)

    model = YOLO(args.model)
    results = model.train(
        data=str(args.data),
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        device=device,
        project=str(work),
        name="train",
        exist_ok=True,
    )

    map50 = map50_95 = None
    try:
        metrics = model.val(data=str(args.data), imgsz=args.imgsz, device=device)
        map50 = float(getattr(metrics, "box", metrics).map50)
        map50_95 = float(getattr(metrics, "box", metrics).map)
    except Exception as exc:
        print(f"Utvärdering misslyckades: {exc}", file=sys.stderr)
        # Försök läsa från train-resultat.
        try:
            map50 = float(results.results_dict.get("metrics/mAP50(B)"))
            map50_95 = float(results.results_dict.get("metrics/mAP50-95(B)"))
        except Exception:
            pass

    weights_src = work / "train" / "weights" / "best.pt"
    weights_dst = work / "best.pt"
    if weights_src.is_file():
        shutil.copy2(weights_src, weights_dst)
        try:
            export_model = YOLO(str(weights_dst))
            export_model.export(format="onnx")
        except Exception as exc:
            print(f"ONNX-export misslyckades (fortsätter): {exc}", flush=True)

    metrics_obj = {
        "version": version,
        "skapad": datetime.now(TZ).isoformat(timespec="seconds"),
        "basmodell": args.model,
        "data": str(args.data),
        "epochs": args.epochs,
        "imgsz": args.imgsz,
        "device": device,
        "map50": map50,
        "map50_95": map50_95,
        "vikter": str(weights_dst) if weights_dst.is_file() else None,
        "befordrad": False,
    }
    repo_v = modeller_repo_dir() / version
    repo_v.mkdir(parents=True, exist_ok=True)
    for dest in (work / "metrics.json", repo_v / "metrics.json"):
        dest.write_text(json.dumps(metrics_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(metrics_obj, indent=2, ensure_ascii=False))

    aktuell_path = modeller_repo_dir() / "aktuell.json"
    if args.promote:
        old = las_aktuell(aktuell_path)
        if better(map50_95, old.get("map50_95")):
            payload = {
                "version": version,
                "modell": str(weights_dst),
                "map50": map50,
                "map50_95": map50_95,
                "metrics_fil": f"modeller/{version}/metrics.json",
                "kommentar": "Befordrad automatiskt eftersom mAP50-95 var högre.",
            }
            aktuell_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            metrics_obj["befordrad"] = True
            (repo_v / "metrics.json").write_text(
                json.dumps(metrics_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
            print(f"Befordrade {version} till aktuell.", flush=True)
        else:
            print(
                f"Befordrades inte. Ny mAP50-95={map50_95} är inte bättre än {old.get('map50_95')}.",
                flush=True,
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
