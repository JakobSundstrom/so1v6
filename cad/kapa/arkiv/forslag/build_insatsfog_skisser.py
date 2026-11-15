#!/usr/bin/env python3
"""Annotated joint sketches: existing vs invalid vs proposed canopy inserts.
Does not modify v9 or any accepted parts. Concept sketches only.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle, Circle, Polygon, FancyArrow
from matplotlib.lines import Line2D
import matplotlib.patches as mpatches

OUT = Path("/workspace/so1v6-assembly/kapa/insats-forslag")

# colours
PLATE = "#4A4A4A"
STANDOFF = "#9AA0A6"
PLASTIC = "#2F7FA3"       # canopy / holder (v9 blue family)
GPS = "#C56A28"           # GPS mast orange
INSERT = "#C9A227"        # proposed brass insert
SCREW = "#2B2B2B"
HEAD = "#6A6A6A"
CARBON = "#3D3D3D"
BAD = "#C0392B"
GOOD = "#1E8449"
NOTE = "#333333"
BG = "#F7F5F0"
SOFT = "#E8EEF0"


def style_ax(ax, title, xlabel, ylabel):
    ax.set_facecolor(BG)
    ax.set_title(title, fontsize=9.5, pad=10, loc="center", fontweight="bold")
    ax.set_xlabel(xlabel, fontsize=8)
    ax.set_ylabel(ylabel, fontsize=8)
    ax.tick_params(labelsize=7)
    ax.grid(True, color="#DDD8CE", linewidth=0.4, zorder=0)
    for s in ax.spines.values():
        s.set_color("#C8C3B8")


def rect(ax, x0, x1, z0, z1, color, lw=0.6, ec="k", alpha=1, zorder=3, hatch=None, label=None):
    ax.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0,
                           facecolor=color, edgecolor=ec, linewidth=lw,
                           alpha=alpha, zorder=zorder, hatch=hatch, label=label))


def screw_down(ax, x, z_head_bot, z_tip, head_d=6.4, head_h=3.0, shank_d=3.0, zorder=6):
    """Simple cap-head screw, pointing down, z_head_bot is underside of head."""
    rect(ax, x - head_d / 2, x + head_d / 2, z_head_bot, z_head_bot + head_h, HEAD, lw=0.5, zorder=zorder)
    rect(ax, x - shank_d / 2, x + shank_d / 2, z_tip, z_head_bot, SCREW, lw=0.4, zorder=zorder)
    # tip
    ax.add_patch(Polygon([[x - shank_d / 2, z_tip], [x + shank_d / 2, z_tip], [x, z_tip - 0.8]],
                         closed=True, facecolor=SCREW, edgecolor="k", linewidth=0.3, zorder=zorder))


def thread_marks(ax, x, z0, z1, r=1.7, color="#111", n=6):
    """Suggest thread on the shank in [z0,z1]."""
    zs = [z0 + (z1 - z0) * (i + 0.5) / n for i in range(n)]
    for z in zs:
        ax.plot([x - r, x + r], [z, z], color=color, lw=0.5, zorder=8)


def label_box(ax, text, xy, color, ha="left", va="top", fs=7.5):
    ax.annotate(text, xy=xy, xytext=xy, ha=ha, va=va, fontsize=fs, color=color,
                zorder=10, linespacing=1.25)


def banner(ax, text, color, y=1.02):
    """Status is in the subplot title; keep this as a no-op so labels stay clear."""
    return


def draw_front_existing(ax):
    """Valid current front joint: clearance in pad+carbon, thread ONLY in metal standoff."""
    style_ax(ax, "A. Befintlig främre fog (v9)\nKÄLLA / FAKTUM", "Y (mm), snitt genom x = +14,6", "Z (mm)")
    ax.set_xlim(-60.5, -46.5)
    ax.set_ylim(64, 112)
    ax.set_aspect("equal")
    # standoff 30 mm, z=68-98, drawn Ø5
    rect(ax, -52.88 - 2.5, -52.88 + 2.5, 68, 98, STANDOFF, label="30 mm metalldistans (gängad M3)")
    # internal thread hint
    thread_marks(ax, -52.88, 70, 97, r=1.1, color="#555")
    # carbon
    rect(ax, -60.5, -46.5, 98, 100, CARBON, label="topplatta 2 mm")
    # hole in carbon
    rect(ax, -52.88 - 1.65, -52.88 + 1.65, 98, 100, BG, ec="#222", lw=0.4)
    # v9 pad
    rect(ax, -56.0, -48.88, 100, 101.5, PLASTIC, label="kåpans dyna v9 (1,5 mm)")
    rect(ax, -52.88 - 1.65, -52.88 + 1.65, 100, 101.5, BG, ec="#222", lw=0.4)
    # screw M3x8 conceptual: head on pad, through pad+plate, into standoff
    screw_down(ax, -52.88, 101.5, 98 - 4.0, head_h=3.0)
    thread_marks(ax, -52.88, 94, 101.2, r=1.5, color="#111")
    # bed line
    ax.axhline(105.5, color="#888", ls="--", lw=0.7, zorder=2)
    ax.text(-47.0, 105.7, "bädd z=105,5", fontsize=7, color="#555", va="bottom", ha="right")
    # pack ghost
    rect(ax, -54.0, -46.5, 105.5, 111.5, "#A9C8D8", alpha=0.35, ec="#6A8", lw=0.5, zorder=2)
    ax.text(-47.2, 110.5, "pack\n(lyfts för åtkomst)", fontsize=7, color="#356", ha="right")
    # callouts
    ax.annotate("KLARHÅL Ø3,3\ni dynan och i kolfibern\n(ingen gänga i plasten)",
                xy=(-52.88, 99.5), xytext=(-59.8, 107.5),
                fontsize=7.2, color=GOOD, ha="left",
                arrowprops=dict(arrowstyle="->", color=GOOD, lw=0.8),
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=GOOD, lw=0.8))
    ax.annotate("Enda gängan:\nM3 i metalldistansen\n(30 mm, distans 2/5)",
                xy=(-52.88, 90), xytext=(-59.8, 78),
                fontsize=7.2, color=GOOD, ha="left",
                arrowprops=dict(arrowstyle="->", color=GOOD, lw=0.8),
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=GOOD, lw=0.8))
    ax.annotate("M3×8 ovanifrån\n(kåpa v6-spec, samma hål)",
                xy=(-52.88, 103.8), xytext=(-47.2, 101.8),
                fontsize=7, color=NOTE, ha="right",
                arrowprops=dict(arrowstyle="->", color=NOTE, lw=0.7))
    banner(ax, "Giltig fog: en skruv, en gänga (i distansen). Inga insert i kåpan.", GOOD)
    ax.set_xlim(-60.5, -46.5)
    ax.set_ylim(64, 112)


def draw_front_invalid(ax):
    style_ax(ax, "B. Ogiltigt\nsamma skruv i insats OCH distans", "Y (mm), samma snitt x = +14,6", "Z (mm)")
    ax.set_xlim(-60.5, -46.5)
    ax.set_ylim(64, 112)
    ax.set_aspect("equal")
    rect(ax, -52.88 - 2.5, -52.88 + 2.5, 68, 98, STANDOFF)
    thread_marks(ax, -52.88, 70, 97, r=1.1, color="#555")
    rect(ax, -60.5, -46.5, 98, 100, CARBON)
    rect(ax, -52.88 - 1.65, -52.88 + 1.65, 98, 100, BG, ec="#222", lw=0.4)
    # thicker boss with insert
    rect(ax, -57.0, -48.5, 100, 105.0, PLASTIC)
    # insert pocket
    rect(ax, -52.88 - 2.5, -52.88 + 2.5, 101.0, 105.0, INSERT, ec="#8A7010")
    rect(ax, -52.88 - 1.5, -52.88 + 1.5, 101.0, 105.0, SCREW, ec="none", alpha=0.15)
    rect(ax, -52.88 - 1.65, -52.88 + 1.65, 100, 101.0, BG, ec="#222", lw=0.4)
    screw_down(ax, -52.88, 105.0, 94.0, head_h=3.0)
    thread_marks(ax, -52.88, 94, 104.5, r=1.5)
    ax.axhline(105.5, color="#888", ls="--", lw=0.7, zorder=2)
    # red crosses on both thread zones
    for zy in (103.0, 88.0):
        ax.plot([-52.88 - 3.2, -52.88 + 3.2], [zy - 2.2, zy + 2.2], color=BAD, lw=2.0, zorder=9)
        ax.plot([-52.88 - 3.2, -52.88 + 3.2], [zy + 2.2, zy - 2.2], color=BAD, lw=2.0, zorder=9)
    ax.annotate("GÄNGA 1\nförslagen insats i kåpan",
                xy=(-52.88, 103), xytext=(-59.8, 108.5),
                fontsize=7.2, color=BAD, ha="left",
                arrowprops=dict(arrowstyle="->", color=BAD, lw=0.8),
                bbox=dict(boxstyle="round,pad=0.25", fc="#FDEDEC", ec=BAD, lw=0.8))
    ax.annotate("GÄNGA 2\nsamma skruv i metalldistansen",
                xy=(-52.88, 88), xytext=(-59.8, 76),
                fontsize=7.2, color=BAD, ha="left",
                arrowprops=dict(arrowstyle="->", color=BAD, lw=0.8),
                bbox=dict(boxstyle="round,pad=0.25", fc="#FDEDEC", ec=BAD, lw=0.8))
    banner(ax, "Går inte: en skruv kan inte gängas i två fasta gängor efter varandra.", BAD)


def draw_front_proposed(ax):
    style_ax(ax, "C. Förslag fram (KONCEPT)\ntvå skruvar, var sin gänga",
             "Y (mm), snitt x ≈ +14,6  ·  insatsen förskjuten in i nosen", "Z (mm)")
    ax.set_xlim(-66, -46)
    ax.set_ylim(88, 118)
    ax.set_aspect("equal")
    # plate
    rect(ax, -66, -46, 98, 100, CARBON)
    # standoff top
    rect(ax, -52.88 - 2.5, -52.88 + 2.5, 90, 98, STANDOFF)
    thread_marks(ax, -52.88, 91, 97.5, r=1.1, color="#555")
    # adapter foot: from standoff under pack, extending into the nose
    rect(ax, -64.0, -50.0, 100, 102.0, "#5B8C7A", label="adapterfot")
    # standoff hole through adapter
    rect(ax, -52.88 - 1.65, -52.88 + 1.65, 100, 102.0, BG, ec="#222", lw=0.4)
    rect(ax, -52.88 - 1.65, -52.88 + 1.65, 98, 100, BG, ec="#222", lw=0.4)
    # short standoff bolt, head on adapter, under pack
    screw_down(ax, -52.88, 102.0, 95.0, head_h=2.5)
    thread_marks(ax, -52.88, 95.2, 100.5, r=1.4)
    # pack
    rect(ax, -54.0, -46, 105.5, 117.5, "#A9C8D8", alpha=0.35, ec="#6A8", lw=0.5, zorder=2)
    ax.axhline(105.5, color="#888", ls="--", lw=0.7, zorder=2)
    ax.text(-46.4, 105.7, "bädd 105,5", fontsize=7, color="#555", va="bottom", ha="right")
    # canopy nose
    rect(ax, -66, -56.0, 100, 116, PLASTIC, alpha=0.18, ec="none", zorder=1)  # ghost shell
    # nose floor / boss around insert, recessed over adapter
    rect(ax, -64.0, -57.5, 102.0, 108.5, PLASTIC, zorder=4)
    # clearance in canopy down to insert in ADAPTER (or insert in canopy - I'll put insert in adapter, screw from above in the nose)
    # Adapter insert boss at Y=-60.5, in the nose, height 100-106
    rect(ax, -62.2, -58.8, 100, 106.0, "#5B8C7A", zorder=4)
    # brass insert M3x4x5 in adapter, pocket from top of boss
    rect(ax, -61.6, -59.4, 102.0, 106.0, INSERT, ec="#8A7010", zorder=5)
    # canopy clearance through nose floor + counterbore
    rect(ax, -61.25, -59.75, 106.0, 108.5, BG, ec="#222", lw=0.4, zorder=5)
    # canopy screw from above in the NOSE (accessible with pack on)
    screw_down(ax, -60.5, 108.5, 102.3, head_h=3.0, head_d=6.0)
    thread_marks(ax, -60.5, 102.4, 105.8, r=1.4)
    # labels
    ax.annotate("Skruv 1  (under packen)\nKLARHÅL i adapter + kolfiber\nGÄNGA bara i distansen\nÅtkomst: lyft packen",
                xy=(-52.88, 96.5), xytext=(-48.6, 91.2),
                fontsize=7, color=GOOD, ha="right",
                arrowprops=dict(arrowstyle="->", color=GOOD, lw=0.8),
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=GOOD, lw=0.8))
    ax.annotate("Skruv 2  (i nosen, packen kan sitta kvar)\nKLARHÅL i kåpan\nGÄNGA bara i insatsen\n(föreslagen M3×4×5, OD 5)",
                xy=(-60.5, 104.5), xytext=(-65.6, 112.4),
                fontsize=7, color=GOOD, ha="left",
                arrowprops=dict(arrowstyle="->", color=GOOD, lw=0.8),
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=GOOD, lw=0.8))
    ax.annotate("kåpans nos\nY=−75…−56",
                xy=(-65.2, 114), xytext=(-65.2, 114), fontsize=7, color=PLASTIC, ha="left")
    ax.annotate("adapter\n(förslag)",
                xy=(-63.5, 101.0), xytext=(-65.7, 103.6), fontsize=7, color="#2E5E4E",
                arrowprops=dict(arrowstyle="->", color="#2E5E4E", lw=0.6))
    ax.plot([-54, -54], [98, 117], color="#356", ls=":", lw=0.7)
    ax.text(-54.2, 116.6, "packfront Y=−54", fontsize=6.5, color="#356", ha="right")
    banner(ax, "Förslag: distansskruven och kåpaskruven är två skilda fogar. Ingen ny hålbild i kolfibern.", GOOD)


def draw_rear_existing(ax):
    style_ax(ax, "D. Bak befintligt + v9-öra\nKÄLLA / OLÖST",
             "Y (mm), snitt x = +11,0", "Z (mm)")
    ax.set_xlim(70, 92)
    ax.set_ylim(82, 118)
    ax.set_aspect("equal")
    # standoff 22 mm z=76-98
    rect(ax, 80.75 - 2.5, 80.75 + 2.5, 88, 98, STANDOFF)
    thread_marks(ax, 80.75, 89, 97.5, r=1.1, color="#555")
    # carbon
    rect(ax, 70, 92, 98, 100, CARBON)
    rect(ax, 80.75 - 1.65, 80.75 + 1.65, 98, 100, BG, ec="#222", lw=0.4)
    # GPS base 5 mm, pocket D4.0x4.0 from top, 1 mm floor, D3.3 through
    # GPS body
    rect(ax, 73.75, 91.0, 100, 105, GPS)
    # pocket (empty) z=101-105, D4
    rect(ax, 80.75 - 2.0, 80.75 + 2.0, 101, 105, BG, ec="#8A4B12", lw=0.7)
    # floor with D3.3 z=100-101
    rect(ax, 80.75 - 1.65, 80.75 + 1.65, 100, 101, BG, ec="#222", lw=0.4)
    # v9 ear 3 mm on top
    rect(ax, 74.85, 86.70, 105, 108, PLASTIC, alpha=0.95)
    rect(ax, 80.75 - 1.65, 80.75 + 1.65, 105, 108, BG, ec="#222", lw=0.4)
    # long concept screw
    screw_down(ax, 80.75, 108, 93.5, head_h=3.0)
    thread_marks(ax, 80.75, 93.7, 107, r=1.5)
    # question marks on pocket and standoff
    ax.annotate("GPS-ficka Ø4,0×4,0\nuppifrån + Ø3,3 genom\n1 mm golv  ·  KÄLLA\n(v4 section_insert)",
                xy=(80.75, 103), xytext=(70.4, 110.8),
                fontsize=7, color="#7A3E0C", ha="left",
                arrowprops=dict(arrowstyle="->", color="#7A3E0C", lw=0.8),
                bbox=dict(boxstyle="round,pad=0.25", fc="#FDEBD0", ec="#7A3E0C", lw=0.8))
    ax.annotate("Samma skruv ska enligt v4-rapporten\ngå M3×12 (eller koncept M3×16* med örat)\nner i distans 7/8.\n\nOm en gängad insats sitter i fickan\nblir det TVÅ gängor. Insatsens artikel\när inte känd. Fickan Ø4,0 passar inte\nprojektets M3×4×5 (OD 5 / ficka Ø5,2).",
                xy=(80.75, 94), xytext=(70.4, 88.6),
                fontsize=7, color=BAD, ha="left", va="top",
                arrowprops=dict(arrowstyle="->", color=BAD, lw=0.8),
                bbox=dict(boxstyle="round,pad=0.25", fc="#FDEDEC", ec=BAD, lw=0.8))
    ax.annotate("v9-öra 3 mm\nbara klarhål Ø3,3\ningen insats i kåpan",
                xy=(86.2, 106.5), xytext=(88.6, 112.5),
                fontsize=7, color=PLASTIC, ha="left",
                arrowprops=dict(arrowstyle="->", color=PLASTIC, lw=0.7))
    banner(ax, "Inte en färdig, giltig kåpfog. GPS-inserten är inte verifierad. Inte handviftad som OK.", BAD)


def draw_rear_proposed(ax):
    style_ax(ax, "E. Förslag bak (KONCEPT)\negen insatsfog för kåpan",
             "Y (mm), snitt x = +11,0  ·  insatsen är förskjuten, inte i distanshålet", "Z (mm)")
    ax.set_xlim(70, 96)
    ax.set_ylim(88, 122)
    ax.set_aspect("equal")
    rect(ax, 80.75 - 2.5, 80.75 + 2.5, 88, 98, STANDOFF)
    thread_marks(ax, 80.75, 89, 97.5, r=1.1, color="#555")
    rect(ax, 70, 96, 98, 100, CARBON)
    rect(ax, 80.75 - 1.65, 80.75 + 1.65, 98, 100, BG, ec="#222", lw=0.4)
    # GPS base — pocket used as CLEARANCE only (no insert installed)
    rect(ax, 73.75, 91.0, 100, 105, GPS)
    rect(ax, 80.75 - 1.65, 80.75 + 1.65, 100, 105, BG, ec="#222", lw=0.5)
    # adapter / canopy ear plate on GPS, thicker local boss for insert OFFSET at Y=86.5
    rect(ax, 74.8, 91.0, 105, 107.5, "#5B8C7A")
    rect(ax, 80.75 - 1.65, 80.75 + 1.65, 105, 107.5, BG, ec="#222", lw=0.4)
    # standoff screw (shorter than the invalid long one that also tried to use an insert): head on adapter
    screw_down(ax, 80.75, 107.5, 94.0, head_h=3.0)
    thread_marks(ax, 80.75, 94.2, 100.5, r=1.4)
    # offset insert boss at Y=86.8 (clear of stem/slots; toward rear of GPS base)
    rect(ax, 84.6, 91.0, 105, 113.0, PLASTIC)  # canopy rear tab
    # insert in CANOPY tab, screw from above? That's insert in canopy, screw from above only holds if... 
    # Correct: insert in ADAPTER, canopy tab has clearance, screw from above through canopy into adapter insert.
    # Adapter boss rises at Y=86.8, z=105-111 (6mm, enough for 4mm insert + floor)
    rect(ax, 85.0, 90.2, 105, 111.0, "#5B8C7A")
    rect(ax, 85.7, 89.5, 107.0, 111.0, INSERT, ec="#8A7010")  # M3x4x5
    # canopy tab over it, clearance + counterbore
    # already plastic tab
    rect(ax, 86.15, 89.05, 111.0, 113.0, BG, ec="#222", lw=0.4)
    screw_down(ax, 87.6, 113.0, 107.2, head_h=3.0, head_d=6.0)
    thread_marks(ax, 87.6, 107.3, 110.7, r=1.4)
    ax.annotate("Skruv 1  (GPS + distans)\nKLARHÅL i adapter och i GPS-fickan\nGÄNGA bara i distans 7/8\nIngen insats i GPS-fickan Ø4,0",
                xy=(80.75, 96), xytext=(70.3, 90.2),
                fontsize=7, color=GOOD, ha="left", va="top",
                arrowprops=dict(arrowstyle="->", color=GOOD, lw=0.8),
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=GOOD, lw=0.8))
    ax.annotate("Skruv 2  (kåpan)\nKLARHÅL i kåpans öra\nGÄNGA bara i insatsen i adaptern\nförslagen M3×4×5 (OD 5, ficka Ø5,2×4)\n— samma typ som ELRS/kamera/ben,\ninte räknad lagerbehållning",
                xy=(87.6, 110), xytext=(88.6, 116.5),
                fontsize=7, color=GOOD, ha="left",
                arrowprops=dict(arrowstyle="->", color=GOOD, lw=0.8),
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=GOOD, lw=0.8))
    ax.annotate("GPS-mast v4\norörd i läge\n(±11, 80,75)",
                xy=(73.9, 102.5), xytext=(70.3, 107.8),
                fontsize=7, color="#7A3E0C",
                arrowprops=dict(arrowstyle="->", color="#7A3E0C", lw=0.6))
    banner(ax, "Förslag: kåpan skruvas i en insats som inte delar gänga med distansen. GPS flyttas inte. Ingen ny kolfiberhålbild.", GOOD)


def draw_plan(ax):
    style_ax(ax, "F. Plan  —  var fogarna sitter  (FRAM = −Y, uppåt på ritningen är bak)",
             "X (mm)", "Y (mm)")
    ax.set_xlim(-24, 24)
    ax.set_ylim(-80, 96)
    ax.set_aspect("equal")
    # top plate outline
    ax.add_patch(Rectangle((-21.25, -75.36), 42.5, 75.36 + 84.9,
                           facecolor="#D9D6CF", edgecolor="#555", lw=0.7, zorder=1))
    # pack
    ax.add_patch(Rectangle((-17, -54), 34, 108,
                           facecolor="#A9C8D8", edgecolor="#4A7", lw=0.8, alpha=0.45, zorder=2))
    ax.text(0, 0, "geom. centrum\nX=Y=0", ha="center", va="center", fontsize=7, color="#1A4", zorder=5)
    # canopy nose
    ax.add_patch(Rectangle((-20, -75), 40, 19,
                           facecolor=PLASTIC, edgecolor="#1A4A66", lw=0.7, alpha=0.35, zorder=2))
    ax.text(0, -65, "kåpans nos\nY=−75…−56", ha="center", va="center", fontsize=7, color="#1A4A66")
    # walls
    ax.add_patch(Rectangle((-20, -56), 2, 56 + 75.5, facecolor=PLASTIC, edgecolor="none", alpha=0.4, zorder=3))
    ax.add_patch(Rectangle((18, -56), 2, 56 + 75.5, facecolor=PLASTIC, edgecolor="none", alpha=0.4, zorder=3))
    # GPS base
    ax.add_patch(Rectangle((-16, 73.75), 32, 91 - 73.75,
                           facecolor=GPS, edgecolor="#7A3E0C", lw=0.7, alpha=0.45, zorder=3))
    ax.text(0, 82.4, "GPS-botten v4", ha="center", va="center", fontsize=7, color="#7A3E0C", zorder=5)
    # existing standoff anchors
    for x, y, lab in [(14.6, -52.88, "F+"), (-14.6, -52.88, "F−"),
                      (11.0, 80.75, "B+"), (-11.0, 80.75, "B−")]:
        ax.add_patch(Circle((x, y), 2.5, facecolor=STANDOFF, edgecolor="#333", lw=0.6, zorder=6))
        ax.add_patch(Circle((x, y), 1.15, facecolor="white", edgecolor="#111", lw=0.4, zorder=7))
        ax.text(x, y - 4.6, lab, ha="center", va="top", fontsize=6.5, color="#333", zorder=8)
    # mid plate screws (not canopy anchors)
    for x, y in [(14.6, -27.88), (-14.6, -27.88), (14.6, 27.88), (-14.6, 27.88)]:
        ax.add_patch(Circle((x, y), 1.4, facecolor="#BBB", edgecolor="#666", lw=0.4, zorder=5))
    ax.text(20.8, -27.88, "platt-M3\n(inte kåpa)", fontsize=6, color="#666", va="center")
    # proposed insert locations (offset)
    for x, y in [(14.6, -60.5), (-14.6, -60.5)]:
        ax.add_patch(Circle((x, y), 2.5, facecolor=INSERT, edgecolor="#8A7010", lw=0.8, zorder=6))
        ax.annotate("", xy=(x, -52.88), xytext=(x, y),
                    arrowprops=dict(arrowstyle="-", color="#8A7010", lw=0.8, ls="--"))
    ax.text(0, -60.5, "föreslagen\nkåpinsats\n(i nosen)", ha="center", va="center", fontsize=6.5, color="#6A5A10", zorder=8)
    for x, y, ox in [(11.0, 86.8, 6), (-11.0, 86.8, -6)]:
        ax.add_patch(Circle((x + (6 if x > 0 else -6) * 0, y), 2.5, facecolor=INSERT, edgecolor="#8A7010", lw=0.8, zorder=6))
        # actually offset in Y already to 86.8, x stays 11? I used Y offset in the section at x-shifted 87.6
        # For plan, offset toward +Y (rear) at x=±11+ something? In section E insert is at Y=87.6, same side.
        ax.annotate("", xy=(x, 80.75), xytext=(x, y),
                    arrowprops=dict(arrowstyle="-", color="#8A7010", lw=0.8, ls="--"))
    ax.text(0, 90.8, "föreslagen kåpinsats (förskjuten bakom distanshålet)",
            ha="center", va="bottom", fontsize=6.5, color="#6A5A10", zorder=8)
    # beams
    for y in (-40, 0, 40):
        ax.add_patch(Rectangle((-18, y - 4), 36, 8, facecolor="none", edgecolor="#1A4A66", lw=0.6, ls=":", zorder=4))
    ax.text(21.5, 40, "balkar\nv9", fontsize=6.5, color="#1A4A66", va="center")
    banner(ax, "Grå cirklar = befintliga M3-distanshål (orörda). Gult = föreslagna, förskjutna kåpinsatser. Inte nya hål i kolfibern.", NOTE, y=1.01)


def legend_elements():
    return [
        mpatches.Patch(facecolor=CARBON, edgecolor="k", label="kolfibertopplatta"),
        mpatches.Patch(facecolor=STANDOFF, edgecolor="k", label="metalldistans (gängad M3)"),
        mpatches.Patch(facecolor=PLASTIC, edgecolor="k", label="kåpa / hållare v9"),
        mpatches.Patch(facecolor=GPS, edgecolor="k", label="GPS-mast v4 bottenplatta"),
        mpatches.Patch(facecolor="#5B8C7A", edgecolor="k", label="föreslagen adapter (koncept)"),
        mpatches.Patch(facecolor=INSERT, edgecolor="#8A7010", label="föreslagen M3×4×5-insats"),
        mpatches.Patch(facecolor="#A9C8D8", edgecolor="#4A7", label="batterikuvert"),
    ]


def save_fig(fig, name):
    path = OUT / name
    fig.savefig(path, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", path, path.stat().st_size)
    return path


def main():
    fig, axs = plt.subplots(1, 3, figsize=(17.0, 6.8), gridspec_kw={"wspace": 0.28})
    fig.patch.set_facecolor("white")
    fig.suptitle("SO1V6 kåpa — främre fog vid (±14,6, −52,88)   ·   distans 2/5 (30 mm)   ·   skiss, inte utskriftsfil",
                 fontsize=13, fontweight="bold", y=1.02)
    draw_front_existing(axs[0])
    draw_front_invalid(axs[1])
    draw_front_proposed(axs[2])
    fig.legend(handles=legend_elements(), loc="lower center", ncol=7, frameon=False, fontsize=7.5,
               bbox_to_anchor=(0.5, -0.04))
    fig.text(0.5, -0.08,
             "Faktum: främre skruven gängar idag bara i metalldistansen (klarhål i kåpan). "
             "En insats i samma skruvväg är ogiltig. Förslaget använder två skruvar och ingen ny hålbild i kolfibern.",
             ha="center", fontsize=8, color="#333")
    p1 = save_fig(fig, "SO1V6_kapa_insatsfog_fram.png")

    fig, axs = plt.subplots(1, 2, figsize=(14.8, 7.0), gridspec_kw={"wspace": 0.25})
    fig.patch.set_facecolor("white")
    fig.suptitle("SO1V6 kåpa — bakre fog vid (±11,0, 80,75)   ·   GPS-mast v4 + distans 7/8 (22 mm)   ·   skiss, inte utskriftsfil",
                 fontsize=13, fontweight="bold", y=1.02)
    draw_rear_existing(axs[0])
    draw_rear_proposed(axs[1])
    fig.legend(handles=legend_elements(), loc="lower center", ncol=7, frameon=False, fontsize=7.5,
               bbox_to_anchor=(0.5, -0.05))
    fig.text(0.5, -0.09,
             "Faktum: GPS v4 har en M3-ficka Ø4,0×4,0 och rapporten beskriver M3×12 genom ner i distansen. "
             "Insertartikel är okänd, och Ø4,0 matchar inte projektets kända M3×4×5 (OD 5 / ficka Ø5,2). "
             "v9-örat på samma skruv är inte en verifierad insatsfog. Förslaget skiljer distansskruv och kåpinsats.",
             ha="center", fontsize=8, color="#333")
    p2 = save_fig(fig, "SO1V6_kapa_insatsfog_bak.png")

    fig, ax = plt.subplots(figsize=(8.2, 11.2))
    fig.patch.set_facecolor("white")
    fig.suptitle("SO1V6 kåpa — ankare i plan   ·   befintliga distanshål orörda, föreslagna insatser förskjutna",
                 fontsize=12, fontweight="bold")
    draw_plan(ax)
    fig.legend(handles=legend_elements(), loc="lower center", ncol=4, frameon=False, fontsize=7.5,
               bbox_to_anchor=(0.5, -0.02))
    p3 = save_fig(fig, "SO1V6_kapa_insatsfog_plan.png")
    print("done", p1, p2, p3)


if __name__ == "__main__":
    main()
