#!/usr/bin/env python3
"""Concept sketch only — no CAD, no new printables.
SO1V6 kåpa: keep v6 front form, add open-top side walls as battery guides,
intended rear share of GPS mast v4 bottom-plate M3 at (±11, 80.75).
"""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, FancyArrowPatch, Polygon, Arc, Wedge
from matplotlib.lines import Line2D
from matplotlib.collections import LineCollection, PatchCollection

OUT = Path("/workspace/so1v6-assembly/kapa/skiss")

# ---- measured / documented facts (not invented) ----
# Canopy v6 (build_v6_tattu2200.py / kapa_v6_tattu2200_report.json)
ZP, T, YN, Y_CUT = 100.0, 1.6, -75.0, -41.0
YR, HMAX, LY, PY = -24.0, 43.0, 51.5, 1.8
YW, WMAX, LW, PW = -50.0, 19.5, 27.0, 2.5
RF = 4.0
FRONT_SCREWS = [(-14.6, -52.88), (14.6, -52.88)]  # M3x8, kept with unchanged front
# Tattu R-Line V5 2200 envelope (modeled box)
BATT = dict(x0=-17.0, x1=17.0, y0=-39.0, y1=69.0, z0=100.0, z1=150.0)
# GPS mast rear v4 bottenplatta (gps_mast_rear_v4_data.json)
GPS_BASE = dict(x0=-16.0, x1=16.0, y0=73.75, y1=91.0, z0=100.0, z1=105.0)
GPS_M3 = [(-11.0, 80.75), (11.0, 80.75)]  # M3 inserts, into standoff 7/8
STEM_Y = (77.34, 86.65)
STEM_X = 2.5
GPS_PLATE = dict(x0=-17.0, x1=17.0, y0=96.87, y1=130.98, z0=158.26, z1=165.41)
# Top plate
PLATE = dict(x0=-21.25, x1=21.25, y0=-75.364, y1=84.9, z0=98.0, z1=100.0)
# Frame holes under the pack — exist but not usable with pack in place
UNDER_PACK = [(-14.6, -27.88), (14.6, -27.88), (-14.6, 27.88), (14.6, 27.88)]
# Motors (ASSEMBLY_NOTES): (±91.92, ±77.14), 5" prop r=63.5
MOTORS = [(91.92, 77.14), (-91.92, 77.14), (91.92, -77.14), (-91.92, -77.14)]
PROP_R = 63.5

# ---- concept assumptions (not final) ----
SIDE_CLEAR = 2.0          # assumed inside gap to pack, like front Y gap
WALL_T = 1.6              # follow v6 wall
WALL_INNER = 17.0 + SIDE_CLEAR   # 19.0
WALL_OUTER = WALL_INNER + WALL_T  # 20.6
WALL_H = 39.65            # continue height at the v6 cut; pack is 50 mm
EAR_Z = 7.0               # low rear ears at plate/base height (concept)


def h_out(y):
    y = np.asarray(y, float)
    t = np.clip((YR - y) / LY, 0, 1)
    return HMAX * np.clip(1 - t ** PY, 0, 1) ** (1 / PY)


def w_out(y):
    y = np.asarray(y, float)
    t = np.clip((YW - y) / LW, 0, 1)
    return WMAX * np.clip(1 - t ** PW, 0, 1) ** (1 / PW)


def canopy_halfwidth(ys):
    return np.array([w_out(y) for y in ys])


def proposed_outer(y):
    """Blend from v6 cut width to assumed wall outer, then hold."""
    y = np.asarray(y, float)
    y_blend1, y_blend2 = -41.0, -33.0
    w0, w1 = 19.5, WALL_OUTER
    t = np.clip((y - y_blend1) / (y_blend2 - y_blend1), 0, 1)
    # smoothstep
    s = t * t * (3 - 2 * t)
    return w0 + s * (w1 - w0)


# ---------------------------------------------------------------------------
fig = plt.figure(figsize=(15.4, 10.6), facecolor="#f7f6f2")
fig.suptitle(
    "SO1V6  ·  kåpa med batterihållare  ·  konceptskiss v1  ·  inte CAD, inte för utskrift",
    fontsize=13, fontweight="bold", color="#1a1a1a", y=0.975,
)
#  plan takes left+top, side below plan aligned in Y, iso+notes on the right
gs = fig.add_gridspec(
    2, 2, width_ratios=[1.28, 0.72], height_ratios=[1.15, 0.85],
    left=0.045, right=0.98, top=0.93, bottom=0.06, wspace=0.16, hspace=0.16,
)
ax_plan = fig.add_subplot(gs[:, 0])
ax_side = fig.add_subplot(gs[0, 1])
ax_iso = fig.add_subplot(gs[1, 1])

C_PLATE = "#d9d6cf"
C_KAPA = "#e39a32"
C_KAPA_E = "#a86a12"
C_PROP = "#c9c4b8"
C_BATT = "#c5d6e8"
C_BATT_E = "#3a5a78"
C_WALL = "#2a7a62"
C_WALL_F = "#7fbfa8"
C_GPS = "#c45e28"
C_GPS_E = "#7a3010"
C_NOTE = "#333333"

# ============================ PLAN (top view) ============================
ax = ax_plan
ax.set_aspect("equal")
ax.set_facecolor("#f7f6f2")
# FRAM at top: Y axis inverted
ax.set_xlim(-48, 58)
ax.set_ylim(138, -92)

# Rear prop discs only as clipped hints (do not dominate the plan)
for mx, my in [(91.92, 77.14), (-91.92, 77.14)]:
    ax.add_patch(Circle((mx, my), PROP_R, facecolor="none", edgecolor="#9a958c",
                        lw=0.7, linestyle=":", alpha=0.7, zorder=1))

# Top plate
ax.add_patch(Rectangle((PLATE["x0"], PLATE["y0"]), PLATE["x1"]-PLATE["x0"], PLATE["y1"]-PLATE["y0"],
                       facecolor=C_PLATE, edgecolor="#8a8680", lw=0.8, zorder=3, label="toppplatta"))

# Battery
ax.add_patch(Rectangle((BATT["x0"], BATT["y0"]), BATT["x1"]-BATT["x0"], BATT["y1"]-BATT["y0"],
                       facecolor=C_BATT, edgecolor=C_BATT_E, lw=1.1, zorder=5, alpha=0.95))
ax.text(0, 15, "Tattu 2200\n108×34×50\n(kuvert)", ha="center", va="center",
        fontsize=7, color=C_BATT_E, zorder=6, fontweight="bold")

# Strap (concept band across the pack, mid-length)
strap_y0, strap_y1 = 8, 22
ax.add_patch(Rectangle((-22, strap_y0), 44, strap_y1-strap_y0,
                       facecolor="none", edgecolor="#5a3a8a", lw=1.3, linestyle="--", zorder=8))
ax.text(28, 15, "remmen kvar\n(primär hållning)", fontsize=6.5, color="#5a3a8a", va="center")

# Existing canopy v6 outline
ys = np.linspace(YN, Y_CUT, 80)
w = canopy_halfwidth(ys)
poly_k = np.vstack([np.c_[w, ys], np.c_[-w[::-1], ys[::-1]]])
ax.add_patch(Polygon(poly_k, closed=True, facecolor=C_KAPA, edgecolor=C_KAPA_E,
                     lw=1.2, alpha=0.95, zorder=7))
# front screw bosses
for x, y in FRONT_SCREWS:
    ax.add_patch(Circle((x, y), 4.8, facecolor="#f0c47a", edgecolor=C_KAPA_E, lw=0.7, zorder=8))
    ax.add_patch(Circle((x, y), 1.65, facecolor="white", edgecolor="#333", lw=0.6, zorder=9))
ax.annotate("kåpa v6 oförändrad\n(R4 platt tak, 2× M3×8)\n(±14,6, −52,88)",
            xy=(-14.6, -52.88), xytext=(-46, -78),
            fontsize=7, color=C_KAPA_E, fontweight="bold",
            arrowprops=dict(arrowstyle="->", color=C_KAPA_E, lw=0.8),
            bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor="#e0d4c0", alpha=0.95),
            ha="center")

# Proposed walls (open top — only the two side walls in plan)
ys_w = np.linspace(Y_CUT, 69.0, 50)
wo = proposed_outer(ys_w)
wi = wo - WALL_T
# left and right wall polygons
for sign in (1, -1):
    wall = np.vstack([
        np.c_[sign * wo, ys_w],
        np.c_[sign * wi[::-1], ys_w[::-1]],
    ])
    ax.add_patch(Polygon(wall, closed=True, facecolor=C_WALL_F, edgecolor=C_WALL,
                         lw=1.15, alpha=0.85, zorder=7, linestyle="--", joinstyle="round"))

# Rear low U / ears to GPS base — not a tall wall in the 4.75 mm gap
# Side walls drop to ears that run beside the gap then onto the base to the M3 holes
# Ear outline (concept): from wall end at Y=69, X=±19–20.6, go back along sides
# then inward at base level toward holes (±11, 80.75)
ear_w = 6.0  # pad around hole, concept
for sx in (-1, 1):
    # corridor along the 4.75 mm gap at the side (outside pack, not behind it)
    # then a pad on the GPS base around the M3
    hx, hy = sx * 11.0, 80.75
    # side rail continuation Y=69 to 73.75 at wall x
    ax.plot([sx*WALL_OUTER, sx*WALL_OUTER, sx*16, hx + sx*3],
            [69.0, 73.75, 73.75, hy],
            color=C_WALL, lw=1.4, ls="--", zorder=8)
    ax.add_patch(Circle((hx, hy), ear_w/2 + 0.4, facecolor=C_WALL_F, edgecolor=C_WALL,
                        lw=1.1, linestyle="--", alpha=0.9, zorder=8))

# GPS mast base (existing)
ax.add_patch(Rectangle((GPS_BASE["x0"], GPS_BASE["y0"]),
                       GPS_BASE["x1"]-GPS_BASE["x0"], GPS_BASE["y1"]-GPS_BASE["y0"],
                       facecolor="#e8a070", edgecolor=C_GPS_E, lw=1.0, alpha=0.85, zorder=6))
# stem footprint
ax.add_patch(Rectangle((-STEM_X, STEM_Y[0]), 2*STEM_X, STEM_Y[1]-STEM_Y[0],
                       facecolor="#7a3010", edgecolor="#4a1c08", lw=0.6, zorder=7, alpha=0.85))
# GPS top plate (further aft, for context)
ax.add_patch(Rectangle((GPS_PLATE["x0"], GPS_PLATE["y0"]),
                       GPS_PLATE["x1"]-GPS_PLATE["x0"], GPS_PLATE["y1"]-GPS_PLATE["y0"],
                       facecolor="#d4845a", edgecolor=C_GPS_E, lw=0.7, alpha=0.45, zorder=5))
for x, y in GPS_M3:
    ax.add_patch(Circle((x, y), 2.0, facecolor="white", edgecolor=C_GPS_E, lw=1.0, zorder=10))
    ax.add_patch(Circle((x, y), 1.15, facecolor="none", edgecolor="#333", lw=0.5, zorder=11, linestyle=":"))
ax.annotate("GPS-mast v4 bottenplatta\n5 mm, Y=73,75–91\nM3 i (±11,0, 80,75)\n= distans 7/8",
            xy=(11, 80.75), xytext=(28, 112),
            fontsize=7, color=C_GPS_E, fontweight="bold",
            arrowprops=dict(arrowstyle="->", color=C_GPS_E, lw=0.8),
            bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor="#e8c8b0", alpha=0.95))

# 4.75 mm gap callout
ax.annotate("", xy=(0, 73.75), xytext=(0, 69.0),
            arrowprops=dict(arrowstyle="<->", color="#8b1e1e", lw=1.0))
ax.text(-8, 71.4, "4,75 mm", fontsize=6.5, color="#8b1e1e", ha="right", va="center", fontweight="bold")

# Under-pack frame holes (exist, not used)
for x, y in UNDER_PACK:
    ax.plot(x, y, "x", color="#999", ms=5, mew=1.0, zorder=8)
ax.text(32, -27.88, "ramhål (±14,6, −27,88 / +27,88)\nligger under packen — används inte",
        fontsize=6, color="#777", va="center")

# Cable opening (unknown end) — mark both ends as unresolved
ax.annotate("kabel/XT60-öppning\n(läge ej låst)", xy=(-17, -39), xytext=(-46, -18),
            fontsize=6.5, color="#8b1e1e",
            arrowprops=dict(arrowstyle="->", color="#8b1e1e", lw=0.7),
            ha="center")
ax.plot([-6, 6], [69, 69], color="#8b1e1e", lw=1.2, ls=":")
ax.text(-30, 66.5, "öppen bakkant\n(ingen hög vägg mot LiPo)", fontsize=6, color="#8b1e1e", ha="right", va="center")

# FRAM / BAK
ax.annotate("FRAM  (−Y)", xy=(0, -90), xytext=(0, -90),
            ha="center", va="center", fontsize=11, fontweight="bold", color="#1a1a1a",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="#fff", edgecolor="#333"))
ax.annotate("BAK  (+Y)", xy=(0, 138), xytext=(0, 138),
            ha="center", va="center", fontsize=11, fontweight="bold", color="#1a1a1a",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="#fff", edgecolor="#333"))

ax.set_xlabel("X (mm)", fontsize=8)
ax.set_ylabel("Y (mm)   ·   FRAM uppåt i vyn", fontsize=8)
ax.set_title("Plan  ·  ovanifrån", fontsize=10, fontweight="bold", loc="left")
ax.grid(True, alpha=0.25, lw=0.5)
# compact scale
ax.plot([-44, -24], [128, 128], color="k", lw=1.4)
ax.plot([-44, -44], [126.5, 129.5], color="k", lw=1.0)
ax.plot([-24, -24], [126.5, 129.5], color="k", lw=1.0)
ax.text(-34, 124, "20 mm", ha="center", fontsize=6.5)

# legend
handles = [
    Rectangle((0, 0), 1, 1, facecolor=C_KAPA, edgecolor=C_KAPA_E, label="kåpa v6 (befintlig, oförändrad)"),
    Rectangle((0, 0), 1, 1, facecolor=C_WALL_F, edgecolor=C_WALL, linestyle="--", label="koncept: sidoväggar, öppet tak"),
    Rectangle((0, 0), 1, 1, facecolor=C_BATT, edgecolor=C_BATT_E, label="Tattu 2200 (modellerat kuvert)"),
    Rectangle((0, 0), 1, 1, facecolor="#e8a070", edgecolor=C_GPS_E, label="GPS-mast v4 bottenplatta (befintlig)"),
    Line2D([0], [0], color="#5a3a8a", ls="--", lw=1.3, label="batterirem (kvar)"),
]
ax.legend(handles=handles, loc="lower left", fontsize=6.4, framealpha=0.95)

# ============================ SIDE VIEW ============================
ax = ax_side
ax.set_aspect("equal")
ax.set_facecolor("#f7f6f2")
# Y horizontal (FRAM left), Z up — align conceptually with plan's left=FRAM? 
# Plan has FRAM at top (small Y). Side: FRAM left = small Y, consistent if we flip?
# User readability: FRAM left, BAK right is standard side view.
ax.set_xlim(-82, 155)
ax.set_ylim(91, 178)

# top plate
ax.add_patch(Rectangle((PLATE["y0"], PLATE["z0"]), PLATE["y1"]-PLATE["y0"], PLATE["z1"]-PLATE["z0"],
                       facecolor=C_PLATE, edgecolor="#8a8680", lw=0.7, zorder=3))

# battery
ax.add_patch(Rectangle((BATT["y0"], BATT["z0"]), BATT["y1"]-BATT["y0"], BATT["z1"]-BATT["z0"],
                       facecolor=C_BATT, edgecolor=C_BATT_E, lw=1.0, alpha=0.95, zorder=4))
ax.text(15, 125, "batteri\n50 mm högt", ha="center", va="center", fontsize=6.5, color=C_BATT_E)

# canopy side profile (outer)
ys = np.linspace(YN, Y_CUT, 120)
hs = h_out(ys)
# outer outline: along plate z=100, up the front, along roof (with R4 suggested as flat+round at nose is already in h_out)
ax.fill_between(ys, ZP, ZP + hs, color=C_KAPA, alpha=0.95, zorder=5, linewidth=0)
ax.plot(ys, ZP + hs, color=C_KAPA_E, lw=1.2, zorder=6)
ax.plot([YN, Y_CUT], [ZP, ZP], color=C_KAPA_E, lw=0.6, zorder=6)
ax.plot([Y_CUT, Y_CUT], [ZP, ZP + h_out(Y_CUT)], color=C_KAPA_E, lw=1.0, zorder=6)
ax.text(-58, 148, "kåpa v6, formen behålls", fontsize=6.4, color=C_KAPA_E, fontweight="bold", ha="center")

# proposed side wall (open top) — height continues ~39.7 mm, pack sticks up for strap
ax.add_patch(Rectangle((Y_CUT, ZP), 69.0 - Y_CUT, WALL_H,
                       facecolor=C_WALL_F, edgecolor=C_WALL, lw=1.15, linestyle="--",
                       alpha=0.55, zorder=5))
ax.annotate("öppet tak  ·  ~10 mm pack över väggen för remmen",
            xy=(15, ZP + WALL_H), xytext=(-8, 168),
            fontsize=6.3, color=C_WALL,
            arrowprops=dict(arrowstyle="->", color=C_WALL, lw=0.8))

# strap over the pack
ax.plot([8, 8, 22, 22], [ZP + WALL_H - 1, 152, 152, ZP + WALL_H - 1],
        color="#5a3a8a", lw=1.4, ls="--", zorder=8)
ax.text(24, 157, "rem", fontsize=6.5, color="#5a3a8a")

# low ear into the 4.75 mm gap — stays low, does not wall off the pack rear
ax.add_patch(Rectangle((69.0, ZP), 73.75 - 69.0, EAR_Z,
                       facecolor=C_WALL_F, edgecolor=C_WALL, lw=1.15, linestyle="--",
                       alpha=0.7, zorder=6))
ax.add_patch(Rectangle((73.75, 105.0), 91.0 - 73.75, 2.5,
                       facecolor=C_WALL_F, edgecolor=C_WALL, lw=1.0, linestyle="--",
                       alpha=0.75, zorder=7))  # intended flange on top of GPS base
ax.annotate("låg fläns på GPS-bottenplattan (tänkt delat M3)",
            xy=(80.75, 107.5), xytext=(28, 160),
            fontsize=6.2, color=C_WALL, fontweight="bold",
            arrowprops=dict(arrowstyle="->", color=C_WALL, lw=0.8))

# GPS mast
ax.add_patch(Rectangle((GPS_BASE["y0"], GPS_BASE["z0"]),
                       GPS_BASE["y1"]-GPS_BASE["y0"], GPS_BASE["z1"]-GPS_BASE["z0"],
                       facecolor="#e8a070", edgecolor=C_GPS_E, lw=0.9, zorder=5))
# stem simplified
ax.add_patch(Polygon([[STEM_Y[0], 105], [STEM_Y[1], 105], [114, 158], [114, 165], [100, 165], [86, 105]],
                     closed=True, facecolor="#c45e28", edgecolor=C_GPS_E, lw=0.7, alpha=0.85, zorder=4))
ax.add_patch(Rectangle((GPS_PLATE["y0"], GPS_PLATE["z0"]),
                       GPS_PLATE["y1"]-GPS_PLATE["y0"], GPS_PLATE["z1"]-GPS_PLATE["z0"],
                       facecolor="#d4845a", edgecolor=C_GPS_E, lw=0.7, zorder=5))
ax.text(100, 172, "GPS-mast v4", fontsize=6.5, color=C_GPS_E, fontweight="bold")

# gap
ax.annotate("", xy=(73.75, 96), xytext=(69.0, 96),
            arrowprops=dict(arrowstyle="<->", color="#8b1e1e", lw=1.0))
ax.text(71.4, 93, "4,75 mm", fontsize=6, color="#8b1e1e", ha="center")

ax.axhline(100, color="#888", ls=":", lw=0.5)
ax.text(-86, 100.8, "z=100  toppplatta", fontsize=6, color="#555")
ax.set_xlabel("Y (mm)   ·   FRAM ←        → BAK", fontsize=8)
ax.set_ylabel("Z (mm)", fontsize=8)
ax.set_title("Sida  ·  höger", fontsize=10, fontweight="bold", loc="left")
ax.grid(True, alpha=0.25, lw=0.5)

# ============================ ISO + notes ============================
ax = ax_iso
ax.set_xlim(0, 100)
ax.set_ylim(0, 100)
ax.axis("off")
ax.set_title("Iso-koncept  ·  tänkt form", fontsize=10, fontweight="bold", loc="left", pad=2)

def iso(x, y, z, o=(18, 22), s=0.42):
    # look from front-right, slightly above: +X right, +Y back, +Z up
    u = (x * 0.85 + y * 0.55) * s + o[0]
    v = (z * 0.95 - y * 0.42 + x * 0.12) * s + o[1]
    return np.array([u, v])


def poly(ax, pts, fc, ec, lw=0.8, alpha=1, ls="-", z=3):
    P = np.array([iso(*p) for p in pts])
    ax.add_patch(Polygon(P, closed=True, facecolor=fc, edgecolor=ec, lw=lw,
                         alpha=alpha, linestyle=ls, zorder=z, joinstyle="round"))


# ground / plate
poly(ax, [(-21, -75, 100), (21, -75, 100), (21, 85, 100), (-21, 85, 100)],
     C_PLATE, "#8a8680", 0.5, 0.95, z=1)

# battery box
bx0, bx1, by0, by1, bz0, bz1 = -17, 17, -39, 69, 100, 150
# top
poly(ax, [(bx0, by0, bz1), (bx1, by0, bz1), (bx1, by1, bz1), (bx0, by1, bz1)],
     "#b7cbe0", C_BATT_E, 0.6, 0.9, z=4)
# front
poly(ax, [(bx0, by0, bz0), (bx1, by0, bz0), (bx1, by0, bz1), (bx0, by0, bz1)],
     C_BATT, C_BATT_E, 0.6, 0.9, z=5)
# right
poly(ax, [(bx1, by0, bz0), (bx1, by1, bz0), (bx1, by1, bz1), (bx1, by0, bz1)],
     "#9db6cc", C_BATT_E, 0.6, 0.9, z=4)

# existing canopy (simplified loft: a few sections)
ys_c = np.linspace(YN, Y_CUT, 8)
for i in range(len(ys_c) - 1):
    y1, y2 = ys_c[i], ys_c[i + 1]
    w1, w2 = float(w_out(y1)), float(w_out(y2))
    h1, h2 = float(h_out(y1)), float(h_out(y2))
    # right side panel
    poly(ax, [(w1, y1, 100), (w2, y2, 100), (w2, y2, 100+h2), (w1, y1, 100+h1)],
         C_KAPA, C_KAPA_E, 0.5, 0.95, z=6)
    # roof sliver
    poly(ax, [(-w1, y1, 100+h1), (w1, y1, 100+h1), (w2, y2, 100+h2), (-w2, y2, 100+h2)],
         "#f0b45a", C_KAPA_E, 0.5, 0.95, z=7)
# left side visible near the nose only
w0, h0 = float(w_out(YN)), float(h_out(YN))
poly(ax, [(-w0, YN, 100), (w0, YN, 100), (w0, YN, 100+h0), (-w0, YN, 100+h0)],
     "#d88928", C_KAPA_E, 0.5, 0.95, z=8)

# proposed right wall (open top)
wo, wi, zh = WALL_OUTER, WALL_INNER, ZP + WALL_H
poly(ax, [(wo, Y_CUT, ZP), (wo, 69, ZP), (wo, 69, zh), (wo, Y_CUT, zh)],
     C_WALL_F, C_WALL, 0.9, 0.7, ls="--", z=6)
poly(ax, [(wi, Y_CUT, zh), (wo, Y_CUT, zh), (wo, 69, zh), (wi, 69, zh)],
     "#5fa88e", C_WALL, 0.9, 0.65, ls="--", z=7)
# left wall top edge only (open trough)
poly(ax, [(-wo, Y_CUT, zh), (-wi, Y_CUT, zh), (-wi, 69, zh), (-wo, 69, zh)],
     "#5fa88e", C_WALL, 0.9, 0.5, ls="--", z=5)

# GPS base
poly(ax, [(-16, 73.75, 100), (16, 73.75, 100), (16, 91, 100), (-16, 91, 100)],
     "#e8a070", C_GPS_E, 0.5, 0.9, z=3)
poly(ax, [(-16, 73.75, 100), (16, 73.75, 100), (16, 73.75, 105), (-16, 73.75, 105)],
     "#c45e28", C_GPS_E, 0.5, 0.9, z=4)
# stem + plate simplified
poly(ax, [(-2.5, 80, 105), (2.5, 80, 105), (8, 114, 165), (-8, 114, 165)],
     "#c45e28", C_GPS_E, 0.5, 0.85, z=3)

# labels on iso
p = iso(0, -62, 130)
ax.text(p[0]-1, p[1]+3, "befintlig nos", fontsize=6, color=C_KAPA_E, ha="center")
p = iso(21, 20, 140)
ax.text(p[0]+1, p[1], "sidovägg\nöppet tak", fontsize=6, color=C_WALL, ha="left")
p = iso(12, 81, 108)
ax.text(p[0]+2, p[1]-2, "öra mot\nGPS-M3", fontsize=6, color=C_WALL, ha="left")

# notes — compact, bottom of this panel
note = (
    "Koncept, inte färdig måttsättning.\n"
    "• Sidoväggar följer kåpans form, öppet tak (pack och rem tas ur uppifrån).\n"
    "• Antaget sidospel ~2 mm, vägg 1,6 mm, höjd ~40 mm (samma som kåpans bakkant).\n"
    "  Avrundade innerkanter — inte skarpa mot LiPo. Remmen är fortfarande primär hållning.\n"
    "• Ingen hög bakvägg i luckan 4,75 mm pack–mast. Låga öron bakåt.\n"
    "• Tänkt delat fäste i GPS-bottenplattans befintliga M3 (±11,0, 80,75),\n"
    "  samma som distans 7/8. Inte visat som färdig konstruktion: fläns, pelare,\n"
    "  buntbandsslitsar och skruvlängd måste lösas i CAD.\n"
    "• XT60/kabelöppning och propellmarginal bak (grovt ~8–9 mm till vägg\n"
    "  vid X≈±20, Y≈74; 5″, r=63,5) måste kontrolleras före CAD-godkännande.\n"
    "• Kåpa v6, låda v11 och lock v12 lämnas orörda i den här skissen."
)
ax.text(2, 2.0, note, fontsize=6.15, color="#222", va="bottom", ha="left",
        family="DejaVu Sans",
        bbox=dict(boxstyle="round,pad=0.4", facecolor="white", edgecolor="#ccc", alpha=0.96))

fig.text(0.045, 0.015,
         "Källor: kåpa v6 build_v6_tattu2200.py  ·  GPS-mast v4 gps_mast_rear_v4_data.json  ·  Tattu-kuvert tattu_2200_report.json  ·  motorer ASSEMBLY_NOTES  ·  skiss endast",
         fontsize=6, color="#666")

out = OUT / "SO1V6_kapa_batterihallare_konceptskiss_v1.png"
fig.savefig(out, dpi=150)
plt.close()
print("wrote", out, "size", out.stat().st_size)
