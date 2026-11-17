#!/usr/bin/env python3
"""Skapa HTML- och PDF-rapport för en flygning."""
from __future__ import annotations

import argparse
import shutil
import csv
import html
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

if __name__ == "__main__" and __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline.paths import flight_data_dir

TZ = ZoneInfo("Europe/Stockholm")


def load_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def load_json(path: Path):
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def find_images_csv(data_dir: Path) -> Path:
    for p in (data_dir / "images.csv", data_dir / "efterbehandling" / "images.csv"):
        if p.is_file():
            return p
    raise SystemExit(f"Saknar images.csv i {data_dir}")


def find_map_png(data_dir: Path) -> Path | None:
    for p in (data_dir / "karta.png", data_dir / "efterbehandling" / "karta.png"):
        if p.is_file():
            return p
    return None


def find_detections(data_dir: Path) -> dict | None:
    for p in (data_dir / "detections.json", data_dir / "detektion" / "detections.json"):
        if p.is_file():
            return load_json(p)
    return None


def detections_for(det: dict | None) -> dict[str, list]:
    out: dict[str, list] = {}
    if not det:
        return out
    for item in det.get("bilder", []):
        out[item.get("fil", item.get("filnamn", ""))] = item.get("detektioner", [])
    return out


def write_html(path: Path, flight_id: str, rows: list[dict], manifest: dict | None,
               map_png: Path | None, det: dict | None) -> None:
    by_file = detections_for(det)
    n = len(rows)
    n_keep = sum(1 for r in rows if r.get("behall") == "ja")
    n_blur = sum(1 for r in rows if r.get("suddig") == "ja")
    n_dup = sum(1 for r in rows if str(r.get("dubblett", "")).startswith("ja"))
    n_gps = sum(1 for r in rows if r.get("lat"))
    class_counts: Counter[str] = Counter()
    n_with_det = 0
    for r in rows:
        items = by_file.get(r["filnamn"], [])
        if items:
            n_with_det += 1
        for d in items:
            class_counts[d.get("klass", "?")] += 1
    skapad = datetime.now(TZ).strftime("%Y-%m-%d %H:%M %Z")
    kalla = (manifest or {}).get("kalla", "")
    if map_png is not None:
        local_map = path.parent / "karta.png"
        if map_png.resolve() != local_map.resolve():
            shutil.copy2(map_png, local_map)
        map_block = (
            '<p><img src="karta.png" alt="Karta" '
            'style="max-width:100%;height:auto;border:1px solid #ccc"></p>'
        )
    else:
        map_block = "<p>Ingen karta tillgänglig.</p>"

    det_summary = "Ingen detektion har körts ännu."
    if det is not None:
        modell = det.get("modell", "")
        version = det.get("version", "")
        klasser = ", ".join(f"{k}: {v}" for k, v in class_counts.most_common()) or "inga fynd"
        det_summary = (
            f"Modell {html.escape(str(modell))} {html.escape(str(version))}. "
            f"{n_with_det} bilder med minst ett fynd. {html.escape(klasser)}."
        )
        if det.get("syntetisk"):
            det_summary += " Detta är ett syntetiskt exempel, inte en riktig modellkörning."

    rows_html = []
    for r in rows:
        items = by_file.get(r["filnamn"], [])
        fynd = ", ".join(
            f"{d.get('klass','?')} {float(d.get('conf', 0)):.2f}" for d in items
        ) or "-"
        cls = "keep" if r.get("behall") == "ja" else "drop"
        rows_html.append(
            "<tr class='{cls}'><td>{fil}</td><td>{tid}</td><td>{lat}</td><td>{lon}</td>"
            "<td>{alt}</td><td>{kalla}</td><td>{skarpa}</td><td>{suddig}</td>"
            "<td>{dup}</td><td>{behall}</td><td>{fynd}</td></tr>".format(
                cls=cls,
                fil=html.escape(r.get("filnamn", "")),
                tid=html.escape(r.get("lokal_tid", "")),
                lat=html.escape(str(r.get("lat", ""))),
                lon=html.escape(str(r.get("lon", ""))),
                alt=html.escape(str(r.get("alt_m", ""))),
                kalla=html.escape(str(r.get("geotag_kalla", ""))),
                skarpa=html.escape(str(r.get("skärpa", r.get("skarpa", "")))),
                suddig=html.escape(str(r.get("suddig", ""))),
                dup=html.escape(str(r.get("dubblett", ""))),
                behall=html.escape(str(r.get("behall", ""))),
                fynd=html.escape(fynd),
            )
        )

    body = f"""<!DOCTYPE html>
<html lang="sv">
<head>
<meta charset="utf-8">
<title>Rapport {html.escape(flight_id)}</title>
<style>
  body {{ font-family: sans-serif; margin: 24px; color: #1a1a1a; }}
  table {{ border-collapse: collapse; width: 100%; font-size: 13px; }}
  th, td {{ border: 1px solid #ccc; padding: 4px 6px; text-align: left; }}
  th {{ background: #f0f0f0; }}
  tr.drop {{ color: #666; }}
  .meta {{ margin-bottom: 1.2em; }}
</style>
</head>
<body>
<h1>Rapport {html.escape(flight_id)}</h1>
<p class="meta">Skapad {html.escape(skapad)}. Källa: {html.escape(str(kalla) or '-')}.</p>
<ul>
  <li>Bilder: {n}, behålls: {n_keep}, suddiga: {n_blur}, dubbletter: {n_dup}, med position: {n_gps}</li>
  <li>Detektion: {det_summary}</li>
</ul>
<h2>Karta</h2>
{map_block}
<h2>Bilder</h2>
<table>
<thead>
<tr>
  <th>Fil</th><th>Tid (Europe/Stockholm)</th><th>Lat</th><th>Lon</th><th>Höjd (m)</th>
  <th>Geotagg</th><th>Skärpa</th><th>Suddig</th><th>Dubblett</th><th>Behåll</th><th>Fynd</th>
</tr>
</thead>
<tbody>
{''.join(rows_html)}
</tbody>
</table>
<p style="margin-top:2em;font-size:12px;color:#555">
SO1V6 efterbehandling. AI körs efter flygning, inte ombord. Kurs saknas i kamerans EXIF.
</p>
</body>
</html>
"""
    path.write_text(body, encoding="utf-8")


def write_pdf(pdf_path: Path, flight_id: str, rows: list[dict], map_png: Path | None, det_summary: str) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    from matplotlib.image import imread

    skapad = datetime.now(TZ).strftime("%Y-%m-%d %H:%M %Z")
    n = len(rows)
    n_keep = sum(1 for r in rows if r.get("behall") == "ja")
    with PdfPages(pdf_path) as pdf:
        fig = plt.figure(figsize=(11.69, 8.27))
        fig.suptitle(f"Rapport {flight_id}", fontsize=16, y=0.98)
        if map_png is not None:
            ax = fig.add_axes([0.08, 0.28, 0.84, 0.64])
            ax.imshow(imread(map_png))
            ax.axis("off")
        else:
            ax = fig.add_axes([0.08, 0.28, 0.84, 0.64])
            ax.text(0.5, 0.5, "Ingen karta", ha="center")
            ax.axis("off")
        fig.text(
            0.08,
            0.16,
            f"Skapad {skapad}. Bilder: {n}, behålls: {n_keep}.\n{det_summary}",
            fontsize=10,
            va="top",
        )
        pdf.savefig(fig)
        plt.close(fig)

        # Tabellsida(or)
        cols = ["filnamn", "lokal_tid", "lat", "lon", "skärpa", "behall"]
        table_rows = []
        for r in rows:
            table_rows.append(
                [
                    r.get("filnamn", ""),
                    r.get("lokal_tid", ""),
                    r.get("lat", ""),
                    r.get("lon", ""),
                    r.get("skärpa", r.get("skarpa", "")),
                    r.get("behall", ""),
                ]
            )
        chunk = 22
        for i in range(0, max(len(table_rows), 1), chunk):
            part = table_rows[i : i + chunk] or [["", "", "", "", "", ""]]
            fig, ax = plt.subplots(figsize=(11.69, 8.27))
            ax.axis("off")
            ax.set_title("Bilder")
            table = ax.table(cellText=part, colLabels=cols, loc="center", cellLoc="left")
            table.auto_set_font_size(False)
            table.set_fontsize(7)
            table.scale(1, 1.3)
            pdf.savefig(fig)
            plt.close(fig)


def main() -> int:
    ap = argparse.ArgumentParser(description="Skapa HTML- och PDF-rapport för en flygning.")
    ap.add_argument("flight_id")
    ap.add_argument("--data-dir", type=Path)
    ap.add_argument("--publicera", action="store_true")
    args = ap.parse_args()

    data_dir = args.data_dir or flight_data_dir(args.flight_id)
    rows = load_csv(find_images_csv(data_dir))
    manifest = load_json(data_dir / "manifest.json")
    map_png = find_map_png(data_dir)
    det = find_detections(data_dir)
    out_dir = data_dir / "rapport"
    out_dir.mkdir(parents=True, exist_ok=True)
    html_path = out_dir / "rapport.html"
    pdf_path = out_dir / "rapport.pdf"
    write_html(html_path, args.flight_id, rows, manifest, map_png, det)
    by_file = detections_for(det)
    class_counts: Counter[str] = Counter()
    n_with_det = 0
    for r in rows:
        items = by_file.get(r["filnamn"], [])
        if items:
            n_with_det += 1
        for d in items:
            class_counts[d.get("klass", "?")] += 1
    if det is None:
        det_summary = "Ingen detektion har körts ännu."
    else:
        klasser = ", ".join(f"{k}: {v}" for k, v in class_counts.most_common()) or "inga fynd"
        det_summary = f"Modell {det.get('modell','')} {det.get('version','')}. {n_with_det} bilder med fynd. {klasser}."
        if det.get("syntetisk"):
            det_summary += " Syntetiskt exempel, inte en riktig modellkörning."
    write_pdf(pdf_path, args.flight_id, rows, map_png, det_summary)
    # Spegla i roten
    for src in (html_path, pdf_path):
        (data_dir / src.name).write_bytes(src.read_bytes())
    print(f"Skrev {html_path} och {pdf_path}", flush=True)
    if args.publicera:
        from pipeline.publicera import publicera_flygning

        publicera_flygning(args.flight_id, data_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
