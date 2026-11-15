#!/usr/bin/env python3
"""Concept sketch v2 only — no CAD, no STL/FCStd/STEP writes."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon, Ellipse, FancyBboxPatch, Arc
from matplotlib.lines import Line2D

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

# proposal
SIDE_CLEAR, WALL_T, WALL_H = 2.0, 2.0, 28.0
WALL_INNER, WALL_OUTER = 17.0 + SIDE_CLEAR, 17.0 + SIDE_CLEAR + WALL_T  # 19.0 / 21.0
RAIL_H = 3.0  # tall seat on the plate; NOT 4 mm outward (plate ends ±21.25)
EAR_T = 3.0
M3_CLEAR = 3.3
XT60_OVAL = (20.0, 12.0)
XT60_Y, XT60_Z = -30.0, 112.0
STRAP_Y0, STRAP_Y1 = 8.0, 22.0
GUSSET_T = 2.0


def h_out(y):
    y = np.asarray(y, float)
    t = np.clip((YR - y) / LY, 0, 1)
    return HMAX * np.clip(1 - t ** PY, 0, 1) ** (1 / PY)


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


# rough added volume (proposal, not CAD). Foot is 3 mm of the same 2 mm wall, not extra 4 mm outboard.
Lwall = 69.0 - (-41.0)
vol_walls = 2 * Lwall * WALL_H * WALL_T - (XT60_OVAL[0] * XT60_OVAL[1] * WALL_T)
vol_ears = 2 * (16.0 * 12.0 * EAR_T)  # modest pads, notched for slits/stem
vol_gusset = 2 * (12.0 * 10.0 * GUSSET_T / 2)
vol_mm3 = vol_walls + vol_ears + vol_gusset
rho = 1.27
mass_100 = vol_mm3 / 1000.0 * rho

C_PLATE, C_KAPA, C_KAPA_E = "#d9d6cf", "#e39a32", "#a86a12"
C_BATT, C_BATT_E = "#c5d6e8", "#3a5a78"
C_WALL, C_WALL_F = "#1e6b56", "#7fbfa8"
C_GPS, C_GPS_E = "#c45e28", "#7a3010"

fig = plt.figure(figsize=(16.6, 11.4), facecolor="#f7f6f2")
fig.suptitle(
    "SO1V6  ·  kåpa med batterihållare  ·  konceptskiss v2  ·  inte CAD, inte för utskrift",
    fontsize=13.4, fontweight="bold", color="#1a1a1a", y=0.978,
)
gs = fig.add_gridspec(
    2, 2, width_ratios=[1.12, 1.0], height_ratios=[1.02, 1.08],
    left=0.038, right=0.988, top=0.932, bottom=0.118, wspace=0.13, hspace=0.16,
)
ax_plan = fig.add_subplot(gs[:, 0])
ax_side = fig.add_subplot(gs[0, 1])
gs_r = gs[1, 1].subgridspec(1, 2, width_ratios=[1.22, 0.78], wspace=0.10)
ax_joint = fig.add_subplot(gs_r[0, 0])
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
ax.text(0, 15, "Tattu 2200\n108×34×50", ha="center", va="center",
        fontsize=7.2, color=C_BATT_E, zorder=6, fontweight="bold")

ax.add_patch(Rectangle((-23.5, STRAP_Y0), 47, STRAP_Y1-STRAP_Y0,
                       facecolor="none", edgecolor="#5a3a8a", lw=1.35, linestyle="--", zorder=9))
ax.text(27.5, 15, "rem kvar\n(primär hållning)\navrundad sadel\ni väggens överkant\n(ingen sluten slits\nmidt på väggen)",
        fontsize=6.2, color="#5a3a8a", va="center")

ys = np.linspace(YN, Y_CUT, 80)
w = np.array([w_out(y) for y in ys])
ax.add_patch(Polygon(np.vstack([np.c_[w, ys], np.c_[-w[::-1], ys[::-1]]]),
                     closed=True, facecolor=C_KAPA, edgecolor=C_KAPA_E, lw=1.2, zorder=7))
for x, y in FRONT_SCREWS:
    ax.add_patch(Circle((x, y), 4.8, facecolor="#f0c47a", edgecolor=C_KAPA_E, lw=0.7, zorder=8))
    ax.add_patch(Circle((x, y), 1.65, facecolor="white", edgecolor="#333", lw=0.6, zorder=9))
ax.annotate("kåpa v6 oförändrad\nR4 platt tak\nklarhål Ø3,3 + försänk Ø6,4\nM3×8 i (±14,6, −52,88)\n(inga insert i kåpan)",
            xy=(-14.6, -52.88), xytext=(-47, -80),
            fontsize=6.5, color=C_KAPA_E, fontweight="bold", ha="center",
            arrowprops=dict(arrowstyle="->", color=C_KAPA_E, lw=0.8),
            bbox=dict(boxstyle="round,pad=0.28", facecolor="white", edgecolor="#e0d4c0", alpha=0.96))

ys_w = np.linspace(Y_CUT, 69.0, 50)
wo = proposed_outer(ys_w)
wi = wo - WALL_T
for sign in (1, -1):
    wall = np.vstack([np.c_[sign * wo, ys_w], np.c_[sign * wi[::-1], ys_w[::-1]]])
    ax.add_patch(Polygon(wall, closed=True, facecolor=C_WALL_F, edgecolor=C_WALL,
                         lw=1.2, alpha=0.88, zorder=7, linestyle="--", joinstyle="round"))

# side-gap / wall-t dimension at mid pack
ax.annotate("", xy=(-17, 42), xytext=(-19, 42),
            arrowprops=dict(arrowstyle="<->", color=C_WALL, lw=0.8))
ax.annotate("", xy=(-19, 46), xytext=(-21, 46),
            arrowprops=dict(arrowstyle="<->", color=C_WALL, lw=0.8))
ax.text(-25.5, 44, "spel 2 mm\nvägg 2 mm", fontsize=5.9, color=C_WALL, ha="right", va="center",
        fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor="#cfe8dc", alpha=0.95))

# XT60 hole on left wall (−X)
ax.add_patch(Ellipse((-20.0, XT60_Y), 3.2, XT60_OVAL[0],
                     facecolor="white", edgecolor="#8b1e1e", lw=1.55, zorder=11))
ax.annotate("XT60-HÅL i vänster vägg\n(−X, vänster i flygriktning)\noval 20×12 mm, rundat\nför kontakt-hus (inte bara kabel)\nAmass-ref. 16,0×8,1 mm + spel\npreliminär plats Y≈−30, justeras\n(packens kontaktsida ej känd)",
            xy=(-21.0, XT60_Y), xytext=(-48, -6),
            fontsize=6.3, color="#8b1e1e", fontweight="bold", ha="center",
            arrowprops=dict(arrowstyle="->", color="#8b1e1e", lw=0.9),
            bbox=dict(boxstyle="round,pad=0.28", facecolor="#fff8f6", edgecolor="#e8b0a8", alpha=0.96))

ax.annotate("VÄNSTER  (−X)\ni flygriktning", xy=(-47, 28), ha="center", va="center",
            fontsize=8, fontweight="bold", color="#1a1a1a",
            bbox=dict(boxstyle="round,pad=0.28", facecolor="#fff", edgecolor="#333"))
ax.annotate("HÖGER  (+X)", xy=(50, 28), ha="center", va="center",
            fontsize=8, fontweight="bold", color="#1a1a1a",
            bbox=dict(boxstyle="round,pad=0.28", facecolor="#fff", edgecolor="#333"))

# rear low bridge + modest ear pads (notched away from zip slots and stem)
for sx in (-1, 1):
    hx, hy = sx * 11.0, 80.75
    ax.plot([sx * WALL_OUTER, sx * WALL_OUTER, sx * 16],
            [69.0, 73.75, 73.75], color=C_WALL, lw=1.5, ls="--", zorder=8)
    # rounded pad ~8 x 12, kept away from slot at ±5.5 and stem at ±2.5
    pad = FancyBboxPatch((hx - 4.0, hy - 6.0), 8.0, 12.0,
                         boxstyle="round,pad=0.4,rounding_size=2.0",
                         facecolor=C_WALL_F, edgecolor=C_WALL,
                         lw=1.15, linestyle="--", alpha=0.92, zorder=8)
    ax.add_patch(pad)
    # gusset hint, filleted conceptually
    ax.plot([sx * WALL_OUTER, sx * 14], [66, 74], color=C_WALL, lw=1.15, ls="--", zorder=8, alpha=0.85)

# GPS base + stem + slots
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
ax.annotate("buntbandsslitsar\nx=±5,5 lämnas fria\n(örat skärs ur)",
            xy=(5.5, 80.28), xytext=(28, 68),
            fontsize=6.1, color="#5a3a1a",
            arrowprops=dict(arrowstyle="->", color="#5a3a1a", lw=0.7),
            bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor="#d8c8a8", alpha=0.95))
for x, y in GPS_M3:
    ax.add_patch(Circle((x, y), 1.65, facecolor="white", edgecolor=C_GPS_E, lw=1.05, zorder=10))
ax.annotate("GPS-bottenplatta v4\n5 mm, Y=73,75–91\ninsert-ficka Ø4,0×4,0 uppifrån\n+ Ø3,3 genom 1 mm golv\nM3 i (±11,0, 80,75) = distans 7/8",
            xy=(11, 80.75), xytext=(26, 116),
            fontsize=6.4, color=C_GPS_E, fontweight="bold",
            arrowprops=dict(arrowstyle="->", color=C_GPS_E, lw=0.8),
            bbox=dict(boxstyle="round,pad=0.28", facecolor="white", edgecolor="#e8c8b0", alpha=0.96))

ax.annotate("", xy=(0, 73.75), xytext=(0, 69.0),
            arrowprops=dict(arrowstyle="<->", color="#8b1e1e", lw=1.0))
ax.text(3.2, 71.4, "4,75 mm", fontsize=6.5, color="#8b1e1e", ha="left", va="center", fontweight="bold")
ax.text(-31, 67.5, "öppen bakkant\n(ingen hög vägg mot LiPo)", fontsize=6.1, color="#8b1e1e",
        ha="right", va="center")

# prop clearance note
ax.text(32, 92, "bakre propell-\nmarginal preliminärt\n~8–9 mm — måste\nkollas, inte OK-satt",
        fontsize=6.1, color="#666", ha="left",
        bbox=dict(boxstyle="round,pad=0.22", facecolor="#fff", edgecolor="#ddd", alpha=0.95))

for x, y in UNDER_PACK:
    ax.plot(x, y, "x", color="#999", ms=5, mew=1.0, zorder=8)
ax.text(30, -27.88, "ramhål under packen\n(±14,6, −27,88 / +27,88)\nanvänds inte",
        fontsize=5.9, color="#777", va="center")

# plate-edge warning
ax.annotate("vägg ytter ±21,0\nplatta ±21,25\n(0,25 mm marginal)",
            xy=(21.0, 50), xytext=(32, 48),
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
    Rectangle((0, 0), 1, 1, facecolor=C_KAPA, edgecolor=C_KAPA_E, label="kåpa v6 (oförändrad)"),
    Rectangle((0, 0), 1, 1, facecolor=C_WALL_F, edgecolor=C_WALL, linestyle="--", label="koncept: sidovägg 2,0 × 28 mm, öppet tak"),
    Rectangle((0, 0), 1, 1, facecolor=C_BATT, edgecolor=C_BATT_E, label="Tattu 2200-kuvert"),
    Rectangle((0, 0), 1, 1, facecolor="#e8a070", edgecolor=C_GPS_E, label="GPS-bottenplatta v4 (befintlig)"),
    Line2D([0], [0], color="#5a3a8a", ls="--", lw=1.3, label="batterirem (kvar, primär)"),
    Line2D([0], [0], color="#8b1e1e", lw=1.6, label="XT60-hål, vänster vägg"),
]
ax.legend(handles=handles, loc="lower left", fontsize=6.15, framealpha=0.95)

# ============================ SIDE ============================
ax = ax_side
ax.set_aspect("equal")
ax.set_facecolor("#f7f6f2")
ax.set_xlim(-84, 154)
ax.set_ylim(90, 180)
ax.add_patch(Rectangle((PLATE["y0"], PLATE["z0"]), PLATE["y1"]-PLATE["y0"], PLATE["z1"]-PLATE["z0"],
                       facecolor=C_PLATE, edgecolor="#8a8680", lw=0.7, zorder=3))
ax.add_patch(Rectangle((BATT["y0"], BATT["z0"]), BATT["y1"]-BATT["y0"], BATT["z1"]-BATT["z0"],
                       facecolor=C_BATT, edgecolor=C_BATT_E, lw=1.0, alpha=0.95, zorder=4))
ax.text(15, 141, "batteri 50 mm", ha="center", fontsize=6.4, color=C_BATT_E)

ys = np.linspace(YN, Y_CUT, 120)
hs = h_out(ys)
ax.fill_between(ys, ZP, ZP + hs, color=C_KAPA, alpha=0.95, zorder=5, linewidth=0)
ax.plot(ys, ZP + hs, color=C_KAPA_E, lw=1.15, zorder=6)
ax.text(-58, 148, "kåpa v6, R4 behålls", fontsize=6.5, color=C_KAPA_E, fontweight="bold", ha="center")

# wall with saddle dip in top edge (strap)
y_wall = np.linspace(Y_CUT, 69.0, 200)
z_top = np.full_like(y_wall, ZP + WALL_H)
saddle = (y_wall >= STRAP_Y0) & (y_wall <= STRAP_Y1)
# smooth dip ~4 mm
t = np.zeros_like(y_wall)
t[saddle] = (y_wall[saddle] - STRAP_Y0) / (STRAP_Y1 - STRAP_Y0)
z_top[saddle] = ZP + WALL_H - 4.0 * np.sin(np.pi * t[saddle]) ** 1.0
ax.fill_between(y_wall, ZP, z_top, color=C_WALL_F, alpha=0.55, zorder=5, linewidth=0)
ax.plot(y_wall, z_top, color=C_WALL, lw=1.15, linestyle="--", zorder=6)
# 3 mm foot along the plate (same outer, not a 4 mm shelf)
ax.add_patch(Rectangle((Y_CUT, ZP), 69.0 - Y_CUT, RAIL_H,
                       facecolor="#4a9078", edgecolor=C_WALL, lw=0.7, linestyle="--",
                       alpha=0.85, zorder=6))

# height dims: labels in the blue pack above the wall, high zorder so they stay visible
ax.annotate("", xy=(58.0, ZP), xytext=(58.0, ZP + WALL_H),
            arrowprops=dict(arrowstyle="<->", color=C_WALL, lw=1.15), zorder=12)
ax.annotate("28 mm vägg", xy=(58.0, ZP + WALL_H), xytext=(62.0, 143),
            fontsize=7.2, color=C_WALL, fontweight="bold", ha="center", va="center",
            arrowprops=dict(arrowstyle="-", color=C_WALL, lw=0.6),
            bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="#cfe8dc", alpha=0.97),
            zorder=12)
ax.annotate("fot 3 mm", xy=(32.0, ZP + RAIL_H), xytext=(32.0, 143),
            fontsize=6.4, color="#2d5c4c", fontweight="bold", ha="center", va="center",
            arrowprops=dict(arrowstyle="->", color="#2d5c4c", lw=0.7),
            bbox=dict(boxstyle="round,pad=0.16", facecolor="white", edgecolor="#cfe8dc", alpha=0.97),
            zorder=12)

ax.annotate(
    "Vägg 28 mm (förslag). v1 visade ~40 mm = kåpans bakkant;\n"
    "sänkt för lättare långvägg och kortare hävarm mot GPS-fästet.\n"
    "Packen sticker upp ~22 mm så remmen går över. Nosformen R4 orörd.",
    xy=(20, ZP + WALL_H), xytext=(-82, 170),
    fontsize=6.15, color=C_WALL,
    arrowprops=dict(arrowstyle="->", color=C_WALL, lw=0.7),
    bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor="#cfe8dc", alpha=0.95),
)

# strap over pack
ax.plot([STRAP_Y0, STRAP_Y0, STRAP_Y1, STRAP_Y1], [ZP + WALL_H - 5, 153, 153, ZP + WALL_H - 5],
        color="#5a3a8a", lw=1.3, ls="--", zorder=8)
ax.text(24, 157.5, "rem + sadel", fontsize=6.3, color="#5a3a8a", fontweight="bold")

# XT60 hole
ax.add_patch(Ellipse((XT60_Y, XT60_Z), XT60_OVAL[0], XT60_OVAL[1],
                     facecolor="white", edgecolor="#8b1e1e", lw=1.35, zorder=8))
ax.annotate("XT60-hål\n20×12 mm", xy=(XT60_Y, XT60_Z + 6.2), xytext=(XT60_Y, 132),
            fontsize=6.3, color="#8b1e1e", ha="center", fontweight="bold",
            arrowprops=dict(arrowstyle="->", color="#8b1e1e", lw=0.7),
            bbox=dict(boxstyle="round,pad=0.15", facecolor="#fff8f6", edgecolor="#e8b0a8", alpha=0.95))

# low bridge + flange + modest gusset
ax.add_patch(Rectangle((69.0, ZP), 73.75 - 69.0, RAIL_H + 2,
                       facecolor=C_WALL_F, edgecolor=C_WALL, lw=1.1, linestyle="--", alpha=0.75, zorder=6))
ax.add_patch(Rectangle((73.75, 105.0), 91.0 - 73.75, EAR_T,
                       facecolor=C_WALL_F, edgecolor=C_WALL, lw=1.1, linestyle="--", alpha=0.9, zorder=8))
# small gusset, not a huge triangle
ax.add_patch(Polygon([[62, ZP + 10], [62, 105 + EAR_T], [76, 105 + EAR_T], [76, 105]],
                     closed=True, facecolor="#5fa88e", edgecolor=C_WALL, lw=0.8, linestyle="--",
                     alpha=0.5, zorder=6))
ax.annotate("öra 3 mm på GPS-plattan\nklarhål Ø3,3, längre M3 uppifrån",
            xy=(80.75, 108), xytext=(98, 126),
            fontsize=6.2, color=C_WALL, fontweight="bold",
            arrowprops=dict(arrowstyle="->", color=C_WALL, lw=0.75),
            bbox=dict(boxstyle="round,pad=0.2", facecolor="white", edgecolor="#cfe8dc", alpha=0.95))

ax.add_patch(Rectangle((GPS_BASE["y0"], GPS_BASE["z0"]),
                       GPS_BASE["y1"]-GPS_BASE["y0"], GPS_BASE["z1"]-GPS_BASE["z0"],
                       facecolor="#e8a070", edgecolor=C_GPS_E, lw=0.9, zorder=5))
ax.add_patch(Polygon([[STEM_Y[0], 105], [STEM_Y[1], 105], [114, 158], [114, 165], [100, 165], [86, 105]],
                     closed=True, facecolor="#c45e28", edgecolor=C_GPS_E, lw=0.7, alpha=0.85, zorder=4))
ax.add_patch(Rectangle((GPS_PLATE["y0"], GPS_PLATE["z0"]),
                       GPS_PLATE["y1"]-GPS_PLATE["y0"], GPS_PLATE["z1"]-GPS_PLATE["z0"],
                       facecolor="#d4845a", edgecolor=C_GPS_E, lw=0.7, zorder=5))
ax.text(108, 172, "GPS-mast v4", fontsize=6.4, color=C_GPS_E, fontweight="bold")
ax.annotate("", xy=(73.75, 95), xytext=(69.0, 95),
            arrowprops=dict(arrowstyle="<->", color="#8b1e1e", lw=1.0))
ax.text(71.4, 92.0, "4,75 mm", fontsize=6, color="#8b1e1e", ha="center")
ax.axhline(100, color="#888", ls=":", lw=0.5)
ax.set_xlabel("Y (mm)   ·   FRAM ←        → BAK", fontsize=8)
ax.set_ylabel("Z (mm)", fontsize=8)
ax.set_title("Sida  ·  vägghöjd och bakre fläns", fontsize=10, fontweight="bold", loc="left")
ax.grid(True, alpha=0.25, lw=0.5)

# ============================ JOINT SECTION (true cut like GPS v4) ============================
ax = ax_joint
ax.set_facecolor("#f7f6f2")


def ymap(y, shift):
    return (y - 70.0) + shift


def draw_true_stack(ax, shift, flange=False):
    """YZ cut through the M3 hole at X=11, matching GPS v4 section_insert."""
    y_c = 80.75
    # standoff tube Ø5, M3 bore ~2.5 → walls in section
    od, id_ = 2.5, 1.25
    for side in (-1, 1):
        y1 = ymap(y_c + side * id_, shift)
        y2 = ymap(y_c + side * od, shift)
        ax.add_patch(Rectangle((min(y1, y2), 76), abs(y2 - y1), 22,
                               facecolor="#c8c8c8", edgecolor="#666", lw=0.55, zorder=2))
    # carbon plate 98-100, with Ø3.3 gap
    r33 = 1.65
    # left and right plate pieces (base spans, plate to y=84.9)
    ax.add_patch(Rectangle((ymap(70.0, shift), 98), ymap(y_c - r33, shift) - ymap(70.0, shift), 2,
                           facecolor="#4a4a4a", edgecolor="#222", lw=0.5, zorder=3))
    ax.add_patch(Rectangle((ymap(y_c + r33, shift), 98), ymap(84.9, shift) - ymap(y_c + r33, shift), 2,
                           facecolor="#4a4a4a", edgecolor="#222", lw=0.5, zorder=3))
    # GPS base 73.75-91, z=100-105, pocket Ø4 from 101-105, Ø3.3 in 1 mm floor, 0.4 chamfer
    r40 = 2.0
    # floor z=100-101 (Ø3.3)
    ax.add_patch(Rectangle((ymap(73.75, shift), 100), ymap(y_c - r33, shift) - ymap(73.75, shift), 1,
                           facecolor="#e39a32", edgecolor="#7a3010", lw=0.45, zorder=4))
    ax.add_patch(Rectangle((ymap(y_c + r33, shift), 100), ymap(91.0, shift) - ymap(y_c + r33, shift), 1,
                           facecolor="#e39a32", edgecolor="#7a3010", lw=0.45, zorder=4))
    # pocket walls z=101-105 (Ø4), with small chamfer at top (drawn as taper by polygon)
    # left wall
    yl0, yl1 = ymap(73.75, shift), ymap(y_c - r40, shift)
    yr0, yr1 = ymap(y_c + r40, shift), ymap(91.0, shift)
    ax.add_patch(Rectangle((yl0, 101), yl1 - yl0, 3.6,
                           facecolor="#e39a32", edgecolor="#7a3010", lw=0.45, zorder=4))
    ax.add_patch(Rectangle((yr0, 101), yr1 - yr0, 3.6,
                           facecolor="#e39a32", edgecolor="#7a3010", lw=0.45, zorder=4))
    # chamfer 0.4 at z=104.6-105
    ax.add_patch(Polygon([
        (ymap(y_c - r40, shift), 104.6),
        (ymap(y_c - r40 - 0.4, shift), 105.0),
        (ymap(73.75, shift), 105.0),
        (ymap(73.75, shift), 104.6),
    ], closed=True, facecolor="#e39a32", edgecolor="#7a3010", lw=0.35, zorder=5))
    ax.add_patch(Polygon([
        (ymap(y_c + r40, shift), 104.6),
        (ymap(y_c + r40 + 0.4, shift), 105.0),
        (ymap(91.0, shift), 105.0),
        (ymap(91.0, shift), 104.6),
    ], closed=True, facecolor="#e39a32", edgecolor="#7a3010", lw=0.35, zorder=5))

    if flange:
        # 3 mm ear, Ø3.3 clearance only
        ax.add_patch(Rectangle((ymap(y_c - 7.0, shift), 105), ymap(y_c - r33, shift) - ymap(y_c - 7.0, shift), EAR_T,
                               facecolor=C_WALL_F, edgecolor=C_WALL, lw=0.7, linestyle="--", zorder=6))
        ax.add_patch(Rectangle((ymap(y_c + r33, shift), 105), ymap(y_c + 7.0, shift) - ymap(y_c + r33, shift), EAR_T,
                               facecolor=C_WALL_F, edgecolor=C_WALL, lw=0.7, linestyle="--", zorder=6))
        z_head, z_tip, label = 108.0, 108.0 - 16.0, "M3×16* uppifrån\ngenom flänsens klarhål"
    else:
        z_head, z_tip, label = 105.0, 105.0 - 12.0, "M3×12 uppifrån\n(befintlig)"

    xc = ymap(y_c, shift)
    ax.plot([xc, xc], [z_head + 0.15, z_tip], color="#222", lw=1.2, zorder=8, solid_capstyle="butt")
    # simple button head
    ax.add_patch(Polygon([
        (xc - 2.4, z_head + 0.15), (xc + 2.4, z_head + 0.15),
        (xc + 2.4, z_head + 1.5), (xc - 2.4, z_head + 1.5),
    ], closed=True, facecolor="#333", edgecolor="#111", lw=0.4, zorder=9))
    ax.text(ymap(y_c + 3.3, shift), z_head + 3.4 if flange else z_head + 4.6,
            label, fontsize=5.7, color="#222", va="bottom")


# layout: existing left (shift=2), proposed right (shift=26)
draw_true_stack(ax, shift=2.0, flange=False)
draw_true_stack(ax, shift=26.0, flange=True)
ax.text(2.0, 116.6, "Befintligt fäste", fontsize=8.2, fontweight="bold", color="#333")
ax.text(27.5, 116.6, "Förslag: fläns ovanpå", fontsize=8.2, fontweight="bold", color=C_WALL)

ax.annotate("ficka Ø4,0×4,0", xy=(14.8, 103.0), xytext=(17.2, 109.0),
            fontsize=5.45, color="#7a3010", ha="left",
            arrowprops=dict(arrowstyle="->", color="#7a3010", lw=0.55),
            bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor="#e8c8b0", alpha=0.95),
            zorder=12)
ax.text(2.0, 98.15, "kolfiber 2 mm", fontsize=5.3, color="#eee",
        bbox=dict(boxstyle="square,pad=0.05", facecolor="#4a4a4a", edgecolor="none", alpha=0.92))
ax.text(8.8, 86.5, "distans 22 mm", fontsize=5.4, color="#555", ha="center")
ax.annotate("samma ficka, ingen ny insert",
            xy=(32.5, 103.0), xytext=(24.2, 94.0),
            fontsize=5.4, color="#7a3010",
            arrowprops=dict(arrowstyle="->", color="#7a3010", lw=0.6),
            bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor="#e8c8b0", alpha=0.95))
ax.annotate("klarhål Ø3,3 i flänsen",
            xy=(32.0, 107.2), xytext=(24.2, 112.6),
            fontsize=5.5, color=C_WALL, fontweight="bold",
            arrowprops=dict(arrowstyle="->", color=C_WALL, lw=0.6),
            bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor="#cfe8dc", alpha=0.95))

ax.set_xlim(0, 50)
ax.set_ylim(74, 119)
ax.set_aspect("equal")
ax.set_xlabel("snitt vid X=11  ·  Y förskjuten, samma Z  ·  samma typ som GPS v4 section_insert", fontsize=5.9)
ax.set_ylabel("Z (mm)", fontsize=7)
ax.set_title("Fäste i GPS-bottenplattan  ·  befintligt vs förslag", fontsize=9, fontweight="bold", loc="left")
ax.grid(True, alpha=0.2, lw=0.4)

ax.text(0.0, -0.15,
        "Skruven går redan uppifrån genom insert-fickan → 1 mm golv Ø3,3 → kolfiber → distans 7/8.\n"
        "Ny fläns (3 mm) får bara klarhål Ø3,3; ingen andra insert i kåpan. Längre skruv (koncept M3×16*).\n"
        "Trovärdigt om inserten är genomgående (CAD visar öppen bana). En sluten insert skulle\n"
        "stoppa skruven — då krävs genomgående insert eller ändrad GPS-fog (endast koncept).\n"
        "Insertartikel ej känd; bara fickan Ø4,0×4,0 är verifierad. Övre platta är M2, inte M3.",
        transform=ax.transAxes, fontsize=5.55, color="#222", va="top", ha="left")

# ============================ NOTES ============================
ax = ax_notes
ax.set_xlim(0, 10)
ax.set_ylim(0, 10)
ax.axis("off")
ax.set_title("Mått och fäste  ·  förslag", fontsize=9, fontweight="bold", loc="left")

txt = (
    "Sidovägg  2,0 mm tjock, 28 mm hög\n"
    "  (inte 40 mm: lägre vikt, kortare hävarm)\n"
    "Sidospel mot pack  ~2,0 mm (inner ±19)\n"
    "Ytter  ±21,0  ·  toppplatta ±21,25\n"
    "  (0,25 mm till platkant — bevakas i CAD)\n"
    "Fot  3 mm hög, vilar på plattan.\n"
    "  Inte 4 mm utåt — det ryms inte.\n"
    "  Ev. tunn utkragning till ±21,25,\n"
    "  innermått mot pack avrundat R≥2\n"
    "Filé  skarv kåpa–vägg R≥4\n"
    "  kjol/gusset ~2 mm mot bakre öra\n"
    "Öra/fläns  3,0 mm på GPS-plattan\n"
    "  urtag för buntbandsslitsar och stolpe\n"
    "Klarhål  Ø3,3 (samma som idag)\n"
    "Fram  oförändrat: klarhål Ø3,3 +\n"
    "  försänk Ø6,4, M3×8 i distans 2/5\n"
    "Bak  inga nya insert i kåpan.\n"
    "  Befintlig ficka Ø4,0×4,0 uppifrån\n"
    "  (ur GPS-CAD; typ/artikel ej angiven).\n"
    "  Förslag M3×16* uppifrån genom fläns.\n"
    "  *längd koncept, inte provad.\n"
    "\n"
    "XT60  ovalt HÅL 20×12 i vänster vägg\n"
    "  (−X). För kontakt-hus, inte bara tråd.\n"
    "  Ref. Amass 16,0×8,1 mm + spel;\n"
    "  villkorat mot faktiskt hus (varianter\n"
    "  finns). Plats Y≈−30 preliminär.\n"
    "\n"
    f"Tilläggsvolym grovt ~{vol_mm3/1000:.0f} cm³\n"
    f"  ≈ {mass_100:.0f} g PETG vid 100 %\n"
    "  (densitet 1,27 som mast v4).\n"
    "  Kåpa v6 idag 11,4 g vid 100 %\n"
    "  (verifierat ur v6-rapport). Ej CAD-\n"
    "  körd hållare, ingen FEA.\n"
    "\n"
    "Kvar att mäta: XT60 på packen,\n"
    "  propellmarginal bak, kantavstånd på\n"
    "  toppplattan, skruvlängd i distansen,\n"
    "  om GPS-inserten är genomgående."
)
ax.text(0.02, 9.85, txt, fontsize=5.85, va="top", ha="left", family="DejaVu Sans",
        color="#1a1a1a",
        bbox=dict(boxstyle="round,pad=0.32", facecolor="white", edgecolor="#ccc", alpha=0.97),
        linespacing=1.25)

fig.text(0.038, 0.006,
         "Källor: GPS-mast v4 build + section_insert (ficka Ø4,0×4,0 + Ø3,3 genom 1 mm golv)  ·  kåpa v6 (Ø3,3/Ø6,4, R4, 11,4 g)  ·  "
         "XT60 Amass-ref. 16,0×8,1 via offentlig ritning  ·  skiss endast, inga CAD-filer ändrade",
         fontsize=5.9, color="#555")

out = OUT / "SO1V6_kapa_batterihallare_konceptskiss_v2.png"
fig.savefig(out, dpi=155)
plt.close()
print("wrote", out, "bytes", out.stat().st_size)
print("rough volume_mm3", round(vol_mm3, 0), "mass_100_g", round(mass_100, 1))
