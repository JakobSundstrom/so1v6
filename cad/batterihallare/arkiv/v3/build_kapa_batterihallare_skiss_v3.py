#!/usr/bin/env python3
"""Concept sketch v3 only — no CAD, no STL/FCStd/STEP writes."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import (Rectangle, Circle, Polygon, FancyBboxPatch,
                                FancyArrowPatch, PathPatch)
from matplotlib.path import Path as MPath
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch as FBP

OUT = Path("/workspace/so1v6-assembly/kapa/skiss")

ZP, YN, Y_CUT = 100.0, -75.0, -41.0
YR, HMAX, LY, PY = -24.0, 43.0, 51.5, 1.8
YW, WMAX, LW, PW = -50.0, 19.5, 27.0, 2.5
FRONT_SCREWS = [(-14.6, -52.88), (14.6, -52.88)]
BATT = dict(x0=-17.0, x1=17.0, y0=-39.0, y1=69.0, z0=100.0, z1=150.0)
GPS_BASE = dict(x0=-16.0, x1=16.0, y0=73.75, y1=91.0, z0=100.0, z1=105.0)
GPS_M3 = [(-11.0, 80.75), (11.0, 80.75)]
STEM_Y, STEM_X = (77.34, 86.65), 2.5
GPS_PLATE = dict(x0=-17.0, x1=17.0, y0=96.87, y1=130.98, z0=158.26, z1=165.41)
PLATE = dict(x0=-21.25, x1=21.25, y0=-75.364, y1=84.9, z0=98.0, z1=100.0)
UNDER_PACK = [(-14.6, -27.88), (14.6, -27.88), (-14.6, 27.88), (14.6, 27.88)]
SLOT_X, SLOT_Y, SLOT_W, SLOT_L = 5.5, 80.28, 1.6, 4.6

# proposal (same wall balance as v2)
SIDE_CLEAR, WALL_T, WALL_H = 2.0, 2.0, 28.0
WALL_INNER, WALL_OUTER = 19.0, 21.0
RAIL_H = 3.0
EAR_T = 3.0
# rear beam: behind pack, modest, sits above GPS-base top, forward of stem
BEAM_Y0, BEAM_Y1 = 70.5, 75.5   # 5 mm in Y
BEAM_Z0, BEAM_Z1 = 123.0, 128.0  # 5 mm in Z, top flush with walls
BEAM_R = 1.5
# roof clip starts where current v6 roof reaches 28 mm (mesh: Y=-60.49)
Y_ROOF_CLIP = -60.48

STRAP_Y0, STRAP_Y1 = 8.0, 22.0


def h_out(y):
    y = np.asarray(y, float)
    t = np.clip((YR - y) / LY, 0, 1)
    return HMAX * np.clip(1 - t ** PY, 0, 1) ** (1 / PY)


def h_new(y):
    return np.minimum(h_out(y), WALL_H)


def w_out(y):
    y = np.asarray(y, float)
    t = np.clip((YW - y) / LW, 0, 1)
    return WMAX * np.clip(1 - t ** PW, 0, 1) ** (1 / PW)


def proposed_outer(y):
    y = np.asarray(y, float)
    y1, y2, w0, w1 = -41.0, -33.0, 19.5, WALL_OUTER
    t = np.clip((y - y1) / (y2 - y1), 0, 1)
    s = t * t * (3 - 2 * t)
    return w0 + s * (w1 - w0)


# rough volume vs v2: +beam ~38*5*5, -lowered roof strip (order of 0.4 cm3)
vol_beam = 38.0 * 5.0 * 5.0  # mm3
vol_v2 = 13232.0
vol_roof_cut_est = 400.0
vol_mm3 = vol_v2 + vol_beam - vol_roof_cut_est
rho = 1.27
mass_100 = vol_mm3 / 1000.0 * rho

C_PLATE, C_KAPA, C_KAPA_E = "#d9d6cf", "#e39a32", "#a86a12"
C_BATT, C_BATT_E = "#c5d6e8", "#3a5a78"
C_WALL, C_WALL_F = "#1e6b56", "#7fbfa8"
C_GPS, C_GPS_E = "#c45e28", "#7a3010"
C_BEAM, C_BEAM_E = "#2c4a8c", "#1a2f5c"
C_OLD = "#c47a3a"

fig = plt.figure(figsize=(16.8, 11.5), facecolor="#f7f6f2")
fig.suptitle(
    "SO1V6  ·  kåpa med batterihållare  ·  konceptskiss v3  ·  inte CAD, inte för utskrift",
    fontsize=13.3, fontweight="bold", color="#1a1a1a", y=0.978,
)
gs = fig.add_gridspec(
    2, 2, width_ratios=[1.10, 1.02], height_ratios=[1.05, 1.05],
    left=0.036, right=0.988, top=0.932, bottom=0.105, wspace=0.12, hspace=0.16,
)
ax_plan = fig.add_subplot(gs[:, 0])
ax_side = fig.add_subplot(gs[0, 1])
gs_r = gs[1, 1].subgridspec(1, 2, width_ratios=[1.12, 0.88], wspace=0.12)
ax_end = fig.add_subplot(gs_r[0, 0])
ax_notes = fig.add_subplot(gs_r[0, 1])

# ============================ PLAN ============================
ax = ax_plan
ax.set_aspect("equal")
ax.set_facecolor("#f7f6f2")
ax.set_xlim(-52, 58)
ax.set_ylim(140, -94)

for mx, my in [(91.92, 77.14), (-91.92, 77.14)]:
    ax.add_patch(Circle((mx, my), 63.5, facecolor="none", edgecolor="#9a958c",
                        lw=0.7, linestyle=":", alpha=0.7, zorder=1))

ax.add_patch(Rectangle((PLATE["x0"], PLATE["y0"]), PLATE["x1"]-PLATE["x0"], PLATE["y1"]-PLATE["y0"],
                       facecolor=C_PLATE, edgecolor="#8a8680", lw=0.8, zorder=3))
ax.add_patch(Rectangle((BATT["x0"], BATT["y0"]), BATT["x1"]-BATT["x0"], BATT["y1"]-BATT["y0"],
                       facecolor=C_BATT, edgecolor=C_BATT_E, lw=1.15, zorder=5, alpha=0.95))
ax.text(0, 15, "Tattu 2200\n108×34×50\nlyfts rakt upp", ha="center", va="center",
        fontsize=7.0, color=C_BATT_E, zorder=6, fontweight="bold")

ax.add_patch(Rectangle((-23.5, STRAP_Y0), 47, STRAP_Y1-STRAP_Y0,
                       facecolor="none", edgecolor="#5a3a8a", lw=1.35, linestyle="--", zorder=9))
ax.text(27.5, 15, "rem kvar\n(primär hållning)\navrundad sadel\ni väggens överkant",
        fontsize=6.2, color="#5a3a8a", va="center")

# existing/proposed front canopy planform (unchanged in XY)
ys = np.linspace(YN, Y_CUT, 80)
w = np.array([w_out(y) for y in ys])
ax.add_patch(Polygon(np.vstack([np.c_[w, ys], np.c_[-w[::-1], ys[::-1]]]),
                     closed=True, facecolor=C_KAPA, edgecolor=C_KAPA_E, lw=1.2, zorder=7))
# shade the plan region where roof is lowered (Y clip to cut) — light hatch overlay
ax.add_patch(Rectangle((-19.5, Y_ROOF_CLIP), 39.0, Y_CUT - Y_ROOF_CLIP,
                       facecolor="none", edgecolor=C_OLD, lw=0.9, linestyle=":", zorder=8, alpha=0.9))
ax.annotate("sänkt tak här\n(z=128, i linje\nmed väggarna)",
            xy=(0, -50), xytext=(-47, -58),
            fontsize=6.2, color=C_OLD, ha="center", fontweight="bold",
            arrowprops=dict(arrowstyle="->", color=C_OLD, lw=0.75),
            bbox=dict(boxstyle="round,pad=0.25", facecolor="#fff8f0", edgecolor="#e0c8a8", alpha=0.96))

for x, y in FRONT_SCREWS:
    ax.add_patch(Circle((x, y), 4.8, facecolor="#f0c47a", edgecolor=C_KAPA_E, lw=0.7, zorder=8))
    ax.add_patch(Circle((x, y), 1.65, facecolor="white", edgecolor="#333", lw=0.6, zorder=9))
ax.annotate("kåpa, R4 behålls\ntak sänkt till 28 mm\nklarhål Ø3,3 + försänk Ø6,4\nM3×8 i (±14,6, −52,88)\nåtkomst genom nya taket",
            xy=(-14.6, -52.88), xytext=(-47, -82),
            fontsize=6.3, color=C_KAPA_E, fontweight="bold", ha="center",
            arrowprops=dict(arrowstyle="->", color=C_KAPA_E, lw=0.8),
            bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor="#e0d4c0", alpha=0.96))

ys_w = np.linspace(Y_CUT, 69.0, 50)
wo = proposed_outer(ys_w)
wi = wo - WALL_T
for sign in (1, -1):
    wall = np.vstack([np.c_[sign * wo, ys_w], np.c_[sign * wi[::-1], ys_w[::-1]]])
    ax.add_patch(Polygon(wall, closed=True, facecolor=C_WALL_F, edgecolor=C_WALL,
                         lw=1.2, alpha=0.88, zorder=7, linestyle="--", joinstyle="round"))

ax.annotate("", xy=(-17, 42), xytext=(-19, 42),
            arrowprops=dict(arrowstyle="<->", color=C_WALL, lw=0.8))
ax.annotate("", xy=(-19, 46), xytext=(-21, 46),
            arrowprops=dict(arrowstyle="<->", color=C_WALL, lw=0.8))
ax.text(-25.5, 44, "spel 2 mm\nvägg 2 mm", fontsize=5.9, color=C_WALL, ha="right", va="center",
        fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor="#cfe8dc", alpha=0.95))

ax.annotate("VÄNSTER  (−X)\ni flygriktning", xy=(-47, 28), ha="center", va="center",
            fontsize=8, fontweight="bold", color="#1a1a1a",
            bbox=dict(boxstyle="round,pad=0.28", facecolor="#fff", edgecolor="#333"))
ax.annotate("HÖGER  (+X)", xy=(50, 28), ha="center", va="center",
            fontsize=8, fontweight="bold", color="#1a1a1a",
            bbox=dict(boxstyle="round,pad=0.28", facecolor="#fff", edgecolor="#333"))

# rear low traces + ear pads
for sx in (-1, 1):
    hx, hy = sx * 11.0, 80.75
    ax.plot([sx * WALL_OUTER, sx * WALL_OUTER, sx * 16],
            [69.0, 73.75, 73.75], color=C_WALL, lw=1.5, ls="--", zorder=8)
    pad = FancyBboxPatch((hx - 4.0, hy - 6.0), 8.0, 12.0,
                         boxstyle="round,pad=0.4,rounding_size=2.0",
                         facecolor=C_WALL_F, edgecolor=C_WALL,
                         lw=1.15, linestyle="--", alpha=0.92, zorder=8)
    ax.add_patch(pad)
    ax.plot([sx * WALL_OUTER, sx * 14], [66, 74], color=C_WALL, lw=1.15, ls="--", zorder=8, alpha=0.85)

# REAR BEAM behind pack (not over it)
ax.add_patch(FancyBboxPatch((-WALL_INNER, BEAM_Y0), 2*WALL_INNER, BEAM_Y1-BEAM_Y0,
                            boxstyle="round,pad=0.2,rounding_size=1.2",
                            facecolor="#8aa4d4", edgecolor=C_BEAM_E,
                            lw=1.5, alpha=0.95, zorder=10))
ax.annotate("tvärbalk bakom packen\n5×5 mm, rundad\nY=70,5–75,5\n(inte över packen,\nlyft rakt upp behålls)",
            xy=(0, 73.0), xytext=(-47, 98),
            fontsize=6.3, color=C_BEAM_E, fontweight="bold", ha="center",
            arrowprops=dict(arrowstyle="->", color=C_BEAM, lw=0.85),
            bbox=dict(boxstyle="round,pad=0.25", facecolor="#eef2fa", edgecolor="#9ab0d0", alpha=0.96))

# open rear / cable candidate
ax.annotate("", xy=(0, 73.75), xytext=(0, 69.0),
            arrowprops=dict(arrowstyle="<->", color="#8b1e1e", lw=1.0))
ax.text(18.5, 71.35, "4,75 mm spalt", fontsize=6.1, color="#8b1e1e",
        ha="left", va="center", fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor="#e8b0a8", alpha=0.95),
        zorder=12)
ax.text(-31, 64.8, "öppen bakkant\nXT60-hål borttaget\nkabelkandidat under\nbalken — ej verifierad väg",
        fontsize=6.1, color="#8b1e1e", ha="right", va="center",
        bbox=dict(boxstyle="round,pad=0.2", facecolor="#fff8f6", edgecolor="#e8b0a8", alpha=0.95))

# GPS
ax.add_patch(Rectangle((GPS_BASE["x0"], GPS_BASE["y0"]),
                       GPS_BASE["x1"]-GPS_BASE["x0"], GPS_BASE["y1"]-GPS_BASE["y0"],
                       facecolor="#e8a070", edgecolor=C_GPS_E, lw=1.0, alpha=0.85, zorder=6))
ax.add_patch(Rectangle((-STEM_X, STEM_Y[0]), 2*STEM_X, STEM_Y[1]-STEM_Y[0],
                       facecolor="#7a3010", edgecolor="#4a1c08", lw=0.6, zorder=7, alpha=0.85))
ax.add_patch(Rectangle((GPS_PLATE["x0"], GPS_PLATE["y0"]),
                       GPS_PLATE["x1"]-GPS_PLATE["x0"], GPS_PLATE["y1"]-GPS_PLATE["y0"],
                       facecolor="#d4845a", edgecolor=C_GPS_E, lw=0.6, alpha=0.4, zorder=5))
for sx in (-1, 1):
    ax.add_patch(Rectangle((sx*SLOT_X - SLOT_W/2, SLOT_Y - SLOT_L/2), SLOT_W, SLOT_L,
                           facecolor="white", edgecolor="#5a3a1a", lw=0.7, zorder=9))
ax.annotate("buntbandsslitsar\nx=±5,5 lämnas fria",
            xy=(5.5, 80.28), xytext=(30, 66),
            fontsize=6.0, color="#5a3a1a",
            arrowprops=dict(arrowstyle="->", color="#5a3a1a", lw=0.7),
            bbox=dict(boxstyle="round,pad=0.2", facecolor="white", edgecolor="#d8c8a8", alpha=0.95))
for x, y in GPS_M3:
    ax.add_patch(Circle((x, y), 1.65, facecolor="white", edgecolor=C_GPS_E, lw=1.05, zorder=10))
ax.annotate("GPS-bottenplatta v4\nM3 i (±11,0, 80,75)\nsamma fog som v2:\nfläns 3 mm, klarhål Ø3,3\ningen ny insert",
            xy=(11, 80.75), xytext=(26, 116),
            fontsize=6.2, color=C_GPS_E, fontweight="bold",
            arrowprops=dict(arrowstyle="->", color=C_GPS_E, lw=0.8),
            bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor="#e8c8b0", alpha=0.96))

# stem clearance callout
ax.annotate("", xy=(0, STEM_Y[0]), xytext=(0, BEAM_Y1),
            arrowprops=dict(arrowstyle="<->", color=C_BEAM, lw=0.8))
ax.text(-10.5, 76.55, "1,8 mm till stolpe", fontsize=5.8, color=C_BEAM, va="center", ha="right",
        bbox=dict(boxstyle="round,pad=0.1", facecolor="white", edgecolor="#9ab0d0", alpha=0.95),
        zorder=12)

ax.text(32, 92, "bakre propell-\nmarginal preliminärt\n~8–9 mm — måste\nkollas, inte OK-satt",
        fontsize=6.0, color="#666", ha="left",
        bbox=dict(boxstyle="round,pad=0.22", facecolor="#fff", edgecolor="#ddd", alpha=0.95))

for x, y in UNDER_PACK:
    ax.plot(x, y, "x", color="#999", ms=5, mew=1.0, zorder=8)
ax.text(30, -27.88, "ramhål under packen\nanvänds inte",
        fontsize=5.9, color="#777", va="center")

ax.annotate("vägg ytter ±21,0\nplatta ±21,25\n(0,25 mm marginal)",
            xy=(21.0, 50), xytext=(32, 46),
            fontsize=6.0, color="#555",
            arrowprops=dict(arrowstyle="->", color="#888", lw=0.6))

ax.annotate("FRAM  (−Y)", xy=(0, -90), ha="center", va="center", fontsize=11, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="#fff", edgecolor="#333"))
ax.annotate("BAK  (+Y)", xy=(0, 136), ha="center", va="center", fontsize=11, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="#fff", edgecolor="#333"))

ax.set_xlabel("X (mm)", fontsize=8)
ax.set_ylabel("Y (mm)   ·   FRAM uppåt i vyn", fontsize=8)
ax.set_title("Plan  ·  ovanifrån", fontsize=10, fontweight="bold", loc="left")
ax.grid(True, alpha=0.25, lw=0.5)
ax.plot([-48, -28], [128, 128], color="k", lw=1.4)
ax.plot([-48, -48], [126.5, 129.5], color="k", lw=1.0)
ax.plot([-28, -28], [126.5, 129.5], color="k", lw=1.0)
ax.text(-38, 124.5, "20 mm", ha="center", fontsize=6.5)

handles = [
    Rectangle((0, 0), 1, 1, facecolor=C_KAPA, edgecolor=C_KAPA_E, label="kåpa, R4, sänkt tak"),
    Rectangle((0, 0), 1, 1, facecolor=C_WALL_F, edgecolor=C_WALL, linestyle="--", label="sidovägg 2,0 × 28 mm, öppet tak"),
    Rectangle((0, 0), 1, 1, facecolor="#8aa4d4", edgecolor=C_BEAM_E, label="tvärbalk bakom packen 5×5 mm"),
    Rectangle((0, 0), 1, 1, facecolor=C_BATT, edgecolor=C_BATT_E, label="Tattu 2200-kuvert"),
    Rectangle((0, 0), 1, 1, facecolor="#e8a070", edgecolor=C_GPS_E, label="GPS-bottenplatta v4"),
    Line2D([0], [0], color="#5a3a8a", ls="--", lw=1.3, label="batterirem (kvar, primär)"),
]
ax.legend(handles=handles, loc="lower left", fontsize=6.05, framealpha=0.95)

# ============================ SIDE ============================
ax = ax_side
ax.set_aspect("equal")
ax.set_facecolor("#f7f6f2")
ax.set_xlim(-86, 154)
ax.set_ylim(90, 182)
ax.add_patch(Rectangle((PLATE["y0"], PLATE["z0"]), PLATE["y1"]-PLATE["y0"], PLATE["z1"]-PLATE["z0"],
                       facecolor=C_PLATE, edgecolor="#8a8680", lw=0.7, zorder=3))
ax.add_patch(Rectangle((BATT["y0"], BATT["z0"]), BATT["y1"]-BATT["y0"], BATT["z1"]-BATT["z0"],
                       facecolor=C_BATT, edgecolor=C_BATT_E, lw=1.0, alpha=0.95, zorder=4))
ax.text(18, 154.8, "batteri 50 mm", ha="center", fontsize=6.3, color=C_BATT_E, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor="#c5d6e8", alpha=0.9),
        zorder=12)

# OLD roof (dashed) + hatch of removed cap
ys = np.linspace(YN, Y_CUT, 160)
hs_old = h_out(ys)
hs_new = h_new(ys)
ax.fill_between(ys, ZP + hs_new, ZP + hs_old, where=(hs_old > hs_new + 0.05),
                color="#f0c49a", alpha=0.85, zorder=6, linewidth=0, interpolate=True)
ax.plot(ys, ZP + hs_old, color=C_OLD, lw=1.15, ls="--", zorder=7)
# NEW canopy body
ax.fill_between(ys, ZP, ZP + hs_new, color=C_KAPA, alpha=0.95, zorder=5, linewidth=0)
ax.plot(ys, ZP + hs_new, color=C_KAPA_E, lw=1.25, zorder=7)
ax.annotate("gammalt tak v6, streckat\n(z=139,7 vid bakkant)",
            xy=(-45, ZP + h_out(-45)), xytext=(-84, 158),
            fontsize=6.0, color=C_OLD,
            arrowprops=dict(arrowstyle="->", color=C_OLD, lw=0.7),
            bbox=dict(boxstyle="round,pad=0.18", facecolor="#fff8f0", edgecolor="#e0c8a8", alpha=0.95),
            zorder=12)
ax.text(-58, 118, "kåpa, R4\nbehålls i nosen", fontsize=6.3, color=C_KAPA_E,
        fontweight="bold", ha="center")

# wall + saddle
y_wall = np.linspace(Y_CUT, 69.0, 200)
z_top = np.full_like(y_wall, ZP + WALL_H)
saddle = (y_wall >= STRAP_Y0) & (y_wall <= STRAP_Y1)
t = np.zeros_like(y_wall)
t[saddle] = (y_wall[saddle] - STRAP_Y0) / (STRAP_Y1 - STRAP_Y0)
z_top[saddle] = ZP + WALL_H - 4.0 * np.sin(np.pi * t[saddle])
ax.fill_between(y_wall, ZP, z_top, color=C_WALL_F, alpha=0.55, zorder=5, linewidth=0)
ax.plot(y_wall, z_top, color=C_WALL, lw=1.15, linestyle="--", zorder=6)
ax.add_patch(Rectangle((Y_CUT, ZP), 69.0 - Y_CUT, RAIL_H,
                       facecolor="#4a9078", edgecolor=C_WALL, lw=0.7, linestyle="--",
                       alpha=0.85, zorder=6))
# continuous wall-top line across canopy+walls at z=128
ax.plot([Y_ROOF_CLIP, 69.0], [ZP+WALL_H, ZP+WALL_H], color=C_WALL, lw=1.0, ls=":", zorder=8, alpha=0.8)

ax.annotate("28 mm vägg\n= nytt tak", xy=(58.0, ZP + WALL_H), xytext=(48.0, 143),
            fontsize=7.0, color=C_WALL, fontweight="bold", ha="center", va="center",
            arrowprops=dict(arrowstyle="-", color=C_WALL, lw=0.6),
            bbox=dict(boxstyle="round,pad=0.16", facecolor="white", edgecolor="#cfe8dc", alpha=0.97),
            zorder=12)
ax.annotate("", xy=(58.0, ZP), xytext=(58.0, ZP + WALL_H),
            arrowprops=dict(arrowstyle="<->", color=C_WALL, lw=1.1), zorder=12)
ax.annotate("fot 3 mm", xy=(32.0, ZP + RAIL_H), xytext=(32.0, 143),
            fontsize=6.3, color="#2d5c4c", fontweight="bold", ha="center", va="center",
            arrowprops=dict(arrowstyle="->", color="#2d5c4c", lw=0.7),
            bbox=dict(boxstyle="round,pad=0.14", facecolor="white", edgecolor="#cfe8dc", alpha=0.97),
            zorder=12)

ax.annotate(
    "Kåpans tak sänks så det ligger i linje med väggarna (z=128).\n"
    "Nosen under 28 mm är orörd (R4). Taket kapas från Y≈−60,5 bakåt\n"
    "(v6-mesh: z>128 just där). Skrafferat = borttaget.",
    xy=(Y_ROOF_CLIP, ZP + WALL_H), xytext=(-84, 172),
    fontsize=6.05, color=C_WALL,
    arrowprops=dict(arrowstyle="->", color=C_WALL, lw=0.7),
    bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor="#cfe8dc", alpha=0.95),
    zorder=13,
)

# strap
ax.plot([STRAP_Y0, STRAP_Y0, STRAP_Y1, STRAP_Y1], [ZP + WALL_H - 5, 153, 153, ZP + WALL_H - 5],
        color="#5a3a8a", lw=1.3, ls="--", zorder=8)
ax.text(24, 157.8, "rem + sadel", fontsize=6.3, color="#5a3a8a", fontweight="bold")

# front screw access through new roof
sx_y = -52.88
ax.plot([sx_y, sx_y], [102.5, 128], color="#333", lw=1.0, ls=":", zorder=9)
ax.add_patch(Rectangle((sx_y-3.2, 102.5), 6.4, 3.0,
                       facecolor="#555", edgecolor="#222", lw=0.5, zorder=9, alpha=0.85))
ax.annotate("M3-huvud\nåtkomst genom\nsänkt tak",
            xy=(sx_y, 108), xytext=(-84, 136),
            fontsize=6.0, color="#222",
            arrowprops=dict(arrowstyle="->", color="#333", lw=0.7),
            bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="#ccc", alpha=0.95),
            zorder=12)

# ballast cavity (low, in floor)
ax.add_patch(Rectangle((-65.5, ZP), 11.0, 6.4,
                       facecolor="#d8c48a", edgecolor="#8a7040", lw=0.7, zorder=8, alpha=0.9))
ax.annotate("barlastficka\n(z≤106,4)\ninte ELRS",
            xy=(-60, 106.4), xytext=(-84, 108),
            fontsize=5.8, color="#6a5430",
            arrowprops=dict(arrowstyle="->", color="#8a7040", lw=0.6),
            bbox=dict(boxstyle="round,pad=0.15", facecolor="#fff8e8", edgecolor="#d8c48a", alpha=0.95),
            zorder=12)

# low ear + flange + modest gusset
ax.add_patch(Rectangle((69.0, ZP), 73.75 - 69.0, RAIL_H + 2,
                       facecolor=C_WALL_F, edgecolor=C_WALL, lw=1.0, linestyle="--", alpha=0.75, zorder=6))
ax.add_patch(Rectangle((73.75, 105.0), 91.0 - 73.75, EAR_T,
                       facecolor=C_WALL_F, edgecolor=C_WALL, lw=1.0, linestyle="--", alpha=0.9, zorder=8))
ax.add_patch(Polygon([[62, ZP + 10], [62, 105 + EAR_T], [76, 105 + EAR_T], [76, 105]],
                     closed=True, facecolor="#5fa88e", edgecolor=C_WALL, lw=0.8, linestyle="--",
                     alpha=0.45, zorder=6))

# BEAM in side view
ax.add_patch(FancyBboxPatch((BEAM_Y0, BEAM_Z0), BEAM_Y1-BEAM_Y0, BEAM_Z1-BEAM_Z0,
                            boxstyle="round,pad=0.15,rounding_size=1.2",
                            facecolor="#8aa4d4", edgecolor=C_BEAM_E, lw=1.3, zorder=10))
ax.annotate("tvärbalk 5×5\nbakom packen\n(z=123–128)",
            xy=(73.0, 128), xytext=(98, 140),
            fontsize=6.3, color=C_BEAM_E, fontweight="bold",
            arrowprops=dict(arrowstyle="->", color=C_BEAM, lw=0.75),
            bbox=dict(boxstyle="round,pad=0.2", facecolor="#eef2fa", edgecolor="#9ab0d0", alpha=0.96),
            zorder=12)

# candidate opening under beam
ax.annotate("", xy=(72.0, 100), xytext=(72.0, 123),
            arrowprops=dict(arrowstyle="<->", color="#8b1e1e", lw=0.9), zorder=11)
ax.text(73.4, 111.5, "öppning\n≈23 mm\nunder balk\n(kandidat)", fontsize=5.7, color="#8b1e1e",
        fontweight="bold", va="center",
        bbox=dict(boxstyle="round,pad=0.12", facecolor="#fff8f6", edgecolor="#e8b0a8", alpha=0.95),
        zorder=12)

# cable honesty arrow is in the annotate above (placed later; add a short mark here too)
ax.annotate("om kabeln lämnar nära packens topp\n(z=150) går den 22 mm ovanför balken\n— över eller runt, inte under.\nUnder-väg endast tänkbar om kabeln\nkommer lägre. Läget är inte känt.",
            xy=(69.0, 150), xytext=(42, 168),
            fontsize=5.85, color="#8b1e1e", ha="left",
            arrowprops=dict(arrowstyle="->", color="#8b1e1e", lw=0.75),
            bbox=dict(boxstyle="round,pad=0.2", facecolor="#fff8f6", edgecolor="#e8b0a8", alpha=0.96),
            zorder=13)

# GPS
ax.add_patch(Rectangle((GPS_BASE["y0"], GPS_BASE["z0"]),
                       GPS_BASE["y1"]-GPS_BASE["y0"], GPS_BASE["z1"]-GPS_BASE["z0"],
                       facecolor="#e8a070", edgecolor=C_GPS_E, lw=0.9, zorder=5))
ax.add_patch(Polygon([[STEM_Y[0], 105], [STEM_Y[1], 105], [114, 158], [114, 165], [100, 165], [86, 105]],
                     closed=True, facecolor="#c45e28", edgecolor=C_GPS_E, lw=0.7, alpha=0.85, zorder=4))
ax.add_patch(Rectangle((GPS_PLATE["y0"], GPS_PLATE["z0"]),
                       GPS_PLATE["y1"]-GPS_PLATE["y0"], GPS_PLATE["z1"]-GPS_PLATE["z0"],
                       facecolor="#d4845a", edgecolor=C_GPS_E, lw=0.7, zorder=5))
ax.text(108, 172, "GPS-mast v4", fontsize=6.3, color=C_GPS_E, fontweight="bold")
ax.annotate("öra 3 mm, samma\nM3-fog som v2",
            xy=(80.75, 108), xytext=(100, 118),
            fontsize=6.0, color=C_WALL, fontweight="bold",
            arrowprops=dict(arrowstyle="->", color=C_WALL, lw=0.7),
            bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor="#cfe8dc", alpha=0.95),
            zorder=12)
ax.annotate("", xy=(73.75, 95), xytext=(69.0, 95),
            arrowprops=dict(arrowstyle="<->", color="#8b1e1e", lw=1.0))
ax.text(71.4, 92.0, "4,75 mm", fontsize=6, color="#8b1e1e", ha="center")
ax.axhline(100, color="#888", ls=":", lw=0.5)
ax.axhline(128, color=C_WALL, ls=":", lw=0.5, alpha=0.6)
ax.set_xlabel("Y (mm)   ·   FRAM ←        → BAK", fontsize=8)
ax.set_ylabel("Z (mm)", fontsize=8)
ax.set_title("Sida  ·  sänkt tak i linje med väggarna, tvärbalk bak", fontsize=9.5, fontweight="bold", loc="left")
ax.grid(True, alpha=0.25, lw=0.5)

# ============================ END VIEW (section Y≈72, looking forward) ============================
ax = ax_end
ax.set_aspect("equal")
ax.set_facecolor("#f7f6f2")
ax.set_xlim(-32, 48)
ax.set_ylim(94, 158)

# plate
ax.add_patch(Rectangle((PLATE["x0"], 98), PLATE["x1"]-PLATE["x0"], 2,
                       facecolor="#555", edgecolor="#222", lw=0.5, zorder=3))
# pack rear face (seen through / above the opening)
ax.add_patch(Rectangle((BATT["x0"], 100), 34, 50,
                       facecolor=C_BATT, edgecolor=C_BATT_E, lw=1.0, alpha=0.55, zorder=2))
ax.text(0, 146, "packens bakyta\n(50 mm hög)", ha="center", fontsize=6.2, color=C_BATT_E, fontweight="bold")

# walls
for sx in (-1, 1):
    ax.add_patch(Rectangle((sx*WALL_INNER if sx > 0 else -WALL_OUTER, 100),
                           WALL_T, WALL_H,
                           facecolor=C_WALL_F, edgecolor=C_WALL, lw=1.15, linestyle="--", zorder=5))
# beam spanning inner walls, rounded
ax.add_patch(FancyBboxPatch((-WALL_INNER, BEAM_Z0), 2*WALL_INNER, BEAM_Z1-BEAM_Z0,
                            boxstyle="round,pad=0.1,rounding_size=1.4",
                            facecolor="#8aa4d4", edgecolor=C_BEAM_E, lw=1.35, zorder=8))
ax.text(0, 125.5, "tvärbalk 5 mm hög", ha="center", va="center", fontsize=6.0,
        color=C_BEAM_E, fontweight="bold", zorder=9)

# opening under beam
ax.add_patch(Rectangle((-WALL_INNER, 100), 38, 23,
                       facecolor="#fff8f6", edgecolor="#8b1e1e", lw=1.2, linestyle="--",
                       alpha=0.35, zorder=4))
# width dim
ax.annotate("", xy=(-WALL_INNER, 96.5), xytext=(WALL_INNER, 96.5),
            arrowprops=dict(arrowstyle="<->", color="#8b1e1e", lw=0.9))
ax.text(0, 94.8, "38 mm fri bredd", ha="center", fontsize=6.3, color="#8b1e1e", fontweight="bold")
# height dim
ax.annotate("", xy=(24, 100), xytext=(24, 123),
            arrowprops=dict(arrowstyle="<->", color="#8b1e1e", lw=0.9))
ax.text(26, 111.5, "≈23 mm\nunder balk", fontsize=6.1, color="#8b1e1e", fontweight="bold", va="center")

# wall height dim
ax.annotate("", xy=(-26, 100), xytext=(-26, 128),
            arrowprops=dict(arrowstyle="<->", color=C_WALL, lw=0.85))
ax.text(-28, 114, "28", fontsize=6.2, color=C_WALL, fontweight="bold", ha="right", va="center")

ax.text(0, 134.5, "öppet ovan balken\n(packen sticker upp 22 mm)",
        ha="center", fontsize=5.9, color="#555")

ax.set_xlabel("X (mm)   ·   snitt Y≈72, sett mot nosen", fontsize=6.5)
ax.set_ylabel("Z (mm)", fontsize=7)
ax.set_title("Bakifrån  ·  öppning under tvärbalken", fontsize=9, fontweight="bold", loc="left")
ax.grid(True, alpha=0.22, lw=0.4)

# caption under end view
ax.text(0.0, -0.16,
        "Kandidatöppning under balken i spalten pack–GPS-platta: 38 × ≈23 mm (z=100–123).\n"
        "Över GPS-plattans framkant (balken går 1,75 mm in över Y=73,75) blir höjden ≈18 mm (z=105–123).\n"
        "Det är tillgänglig area, inte en verifierad kabelväg eller böj. Kontakthus (XT60 ~16×8 mm)\n"
        "rör sig inte fritt i Y-djupet (~3,25 mm i rena spalten). Inget faktiskt kabelläge är känt.",
        transform=ax.transAxes, fontsize=5.5, color="#222", va="top", ha="left")

# ============================ NOTES ============================
ax = ax_notes
ax.set_xlim(0, 10)
ax.set_ylim(0, 10)
ax.axis("off")
ax.set_title("Mått och villkor  ·  v3", fontsize=9, fontweight="bold", loc="left")

txt = (
    "Sidovägg  2,0 mm, 28 mm hög  (som v2)\n"
    "Sidospel  ~2,0 mm (inner ±19, ytter ±21,0)\n"
    "Fot  3 mm på plattan, inte 4 mm utåt\n"
    "Filé  kåpa–vägg R≥4, mot pack R≥2\n"
    "Kjol/gusset  ~2 mm bak\n"
    "Öra  3 mm på GPS-plattan, klarhål Ø3,3\n"
    "  samma fog som v2: M3×16* uppifrån\n"
    "  genom befintlig ficka Ø4,0×4,0.\n"
    "  Insertartikel ej känd. Ingen ny insert.\n"
    "\n"
    "Tvärbalk  5 × 5 mm, rundad R≈1,5\n"
    "  Y=70,5–75,5  (1,5 mm bakom pack Y=69,\n"
    "  1,8 mm framför stolpe Y=77,34).\n"
    "  Ovansida z=128, undersida z=123.\n"
    "  Går 1,75 mm in över GPS-platta men\n"
    "  18 mm ovanför den (platta z=105).\n"
    "  Inte över packen — lyft rakt upp.\n"
    "\n"
    "XT60-hål  borttaget. Kabel via öppen bak.\n"
    "  Öppning under balk 38 × ≈23 mm är\n"
    "  ett förslag, inte provad böj/passning.\n"
    "\n"
    "Sänkt tak  i linje med vägg z=128.\n"
    "  v6-tak z>128 från Y≈−60,5 till −41\n"
    "  (mesh zmax 139,6). Nos under 28 mm orörd.\n"
    "  M3-försänk går redan genom taket\n"
    "  (z=102,5–135,7); sänkt tak behåller åtkomst.\n"
    "\n"
    "Inuti kåpan: barlastficka 0,84 cm³\n"
    "  X=±6, Y=−65,5…−54,5, z≤106,4.\n"
    "  ELRS-clip v10 sitter under plattan\n"
    "  (z=72–98), 2 mm under kåpan — inte inne.\n"
    "  Kamera under/bakom plattan, z≤74.\n"
    "  Sänkt tak (z=128) når inte dessa.\n"
    "\n"
    f"Grov volym  ~{vol_mm3/1000:.0f} cm³, ≈{mass_100:.0f} g PETG\n"
    "  vid 100 % (v2 ~13 cm³ / 17 g, plus balk\n"
    "  ~1 cm³, minus sänkt tak litet). Ej CAD.\n"
    "\n"
    "Kvar: kabelläge på packen, böj bak,\n"
    "  propellmarginal, plattkant, insert typ."
)
ax.text(0.02, 9.88, txt, fontsize=5.55, va="top", ha="left", family="DejaVu Sans",
        color="#1a1a1a",
        bbox=dict(boxstyle="round,pad=0.30", facecolor="white", edgecolor="#ccc", alpha=0.97),
        linespacing=1.22)

fig.text(0.036, 0.008,
         "Källor: kåpa v6 mesh + rapport (tak zmax 139,6, försänk z=102,5–135,7, barlastficka, ELRS-clip v10 z≤98)  ·  GPS-mast v4 (stolpe Y=77,34, platta z=100–105)  ·  "
         "skiss endast, inga CAD-filer ändrade",
         fontsize=5.85, color="#555")

out = OUT / "SO1V6_kapa_batterihallare_konceptskiss_v3.png"
fig.savefig(out, dpi=155)
plt.close()
print("wrote", out, "bytes", out.stat().st_size)
print("rough volume_mm3", round(vol_mm3, 0), "mass_100_g", round(mass_100, 1))
