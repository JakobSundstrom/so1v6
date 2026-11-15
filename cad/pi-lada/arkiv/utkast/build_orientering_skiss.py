#!/usr/bin/env python3
"""Approval sketch only. Does not modify CAD, STL, or existing viewers."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, FancyArrowPatch
from matplotlib import patheffects as pe

OUT = Path('/workspace/so1v6-assembly/pi-usb-access/skiss')

OX0, OX1 = -43.995, 44.005
OY0, OY1 = -22.02, 21.98
R_CORNER = 3.0
EAR_Y0, EAR_Y1 = 21.98, 31.98
EAR_L = (-38.31, -28.68)
EAR_R = (28.71, 38.32)
WIN_Y0, WIN_Y1 = -6.02, 5.98
LUCKA_Y = OY0
LUCKA_X0, LUCKA_X1 = -36.12, -30.87
BOSSES = [(29.0, -11.5), (29.0, 11.5), (-29.0, -11.5), (-29.0, 11.5)]
BOSS_R = 3.5
SD_X, CSI_X = -32.5, 32.5
HDMI_X = -32.5 + 12.4
OTG_X = -32.5 + 41.4
PWR_X = -32.5 + 54.0
PORT_Y = -15.0
BOARD = (-32.5, -15.0, 65.0, 30.0)

# Inside-lid view: bosses toward viewer, +X right, +Y downward (ears at bottom).
def X(x):
    return x
def Y(y):
    return -y

def halo(w=3.0):
    return [pe.withStroke(linewidth=w, foreground='white')]

def main():
    fig = plt.figure(figsize=(17.2, 11.4), facecolor='white')
    ax = fig.add_axes([0.025, 0.07, 0.62, 0.80])
    axb = fig.add_axes([0.66, 0.58, 0.32, 0.30])  # explanation
    axs = fig.add_axes([0.67, 0.08, 0.30, 0.44])  # side concept
    axb.axis('off')
    ax.set_aspect('equal')
    ax.set_facecolor('#f7f4ec')
    ax.axis('off')
    axs.set_aspect('equal')
    axs.set_facecolor('#f7f4ec')
    axs.axis('off')

    # ----- enclosure -----
    ax.add_patch(FancyBboxPatch(
        (X(OX0), Y(OY1)), OX1 - OX0, Y(OY0) - Y(OY1),
        boxstyle=f'round,pad=0,rounding_size={R_CORNER}',
        facecolor='#dceee0', edgecolor='#1f5c32', linewidth=2.0, zorder=1))

    for (x0, x1) in (EAR_L, EAR_R):
        ax.add_patch(FancyBboxPatch(
            (X(x0), Y(EAR_Y1)), x1 - x0, Y(EAR_Y0) - Y(EAR_Y1),
            boxstyle='round,pad=0,rounding_size=4.0',
            facecolor='#b9d6c0', edgecolor='#1f5c32', linewidth=1.6, zorder=2))
        cx, cy = (x0 + x1) / 2, (EAR_Y0 + EAR_Y1) / 2
        ax.add_patch(Circle((X(cx), Y(cy)), 2.2, facecolor='white',
                            edgecolor='#1f5c32', linewidth=1.1, zorder=3))

    ax.text(X(0), Y(29.5), 'Öron / pelare som sticker ut  (befintliga, orörda)',
            ha='center', va='center', fontsize=8.5, color='#1f5c32',
            fontweight='bold', zorder=6, path_effects=halo())
    ax.text(X((EAR_L[0]+EAR_L[1])/2), Y(25.2), 'vänster',
            ha='center', va='center', fontsize=7, color='#1f5c32', zorder=6)
    ax.text(X((EAR_R[0]+EAR_R[1])/2), Y(25.2), 'höger',
            ha='center', va='center', fontsize=7, color='#1f5c32', zorder=6)

    # large short-side opening
    ax.add_patch(Rectangle((X(OX1) - 0.4, Y(WIN_Y1)), 2.8, Y(WIN_Y0) - Y(WIN_Y1),
                           facecolor='#f6e27a', edgecolor='#7a5f00', linewidth=1.8,
                           zorder=4, clip_on=False))
    ax.annotate('BEFINTLIG stor öppning\npå kortsidan  (~12 mm)\nCSI-kabeln hit',
                xy=(X(OX1) + 1.0, Y(0)), xytext=(X(56), Y(0)),
                fontsize=8.2, ha='center', va='center', color='#5c4700',
                fontweight='bold', zorder=9,
                arrowprops=dict(arrowstyle='->', color='#7a5f00', lw=1.4),
                bbox=dict(boxstyle='round,pad=0.38', facecolor='#fff4bf',
                          edgecolor='#7a5f00', lw=1.0))

    # small long-side lucka
    ax.add_patch(Rectangle((X(LUCKA_X0), Y(LUCKA_Y) - 2.2),
                           LUCKA_X1 - LUCKA_X0, 3.4,
                           facecolor='#f6e27a', edgecolor='#7a5f00', linewidth=1.5,
                           zorder=4, clip_on=False))
    ax.annotate('BEFINTLIG mindre lucka\npå långsidan\n(inte CSI-öppningen)',
                xy=(X((LUCKA_X0 + LUCKA_X1) / 2), Y(OY0) - 0.5),
                xytext=(X(-48), Y(OY0) - 11),
                fontsize=7.4, ha='center', va='top', color='#5c4700',
                zorder=9,
                arrowprops=dict(arrowstyle='->', color='#7a5f00', lw=1.1),
                bbox=dict(boxstyle='round,pad=0.30', facecolor='#fff4bf',
                          edgecolor='#7a5f00', lw=0.8))

    # board
    ax.add_patch(Rectangle((X(BOARD[0]), Y(BOARD[1] + BOARD[3])),
                           BOARD[2], Y(BOARD[1]) - Y(BOARD[1] + BOARD[3]),
                           facecolor='#eef6ee', edgecolor='#163d22',
                           linewidth=1.35, linestyle=(0, (5, 2.2)), zorder=5, alpha=0.95))
    ax.text(X(0), Y(3.5),
            'Raspberry Pi Zero 2 W\nsett från microSD-sidan (mot dig)\nUSB/HDMI sitter på andra sidan, mot locket',
            ha='center', va='center', fontsize=7.3, color='#163d22', zorder=6,
            path_effects=halo(3.4))

    ax.plot([X(SD_X), X(SD_X)], [Y(-8), Y(8)], color='#333', lw=3.4,
            solid_capstyle='butt', zorder=6)
    ax.plot([X(CSI_X), X(CSI_X)], [Y(-8), Y(8)], color='#0b6e4f', lw=3.4,
            solid_capstyle='butt', zorder=6)
    ax.text(X(SD_X) - 2.8, Y(0), 'microSD-\nände', ha='right', va='center',
            fontsize=8.2, color='#222', fontweight='bold', zorder=7, path_effects=halo())
    ax.text(X(CSI_X) - 2.6, Y(0), 'CSI-\nände', ha='right', va='center',
            fontsize=8.2, color='#0b6e4f', fontweight='bold', zorder=7, path_effects=halo())

    # official ports
    for x, col, lab, dy in (
        (HDMI_X, '#1f6fad', 'mini-HDMI\n(närmast microSD)', -5.8),
        (OTG_X, '#6c3483', 'USB OTG', -5.8),
        (PWR_X, '#c0392b', 'USB PWR IN\n(närmast CSI, officiellt)', -5.8),
    ):
        ax.add_patch(Rectangle((X(x) - 3.5, Y(PORT_Y) - 1.7), 7.0, 3.4,
                               facecolor=col, edgecolor='#111', linewidth=0.7,
                               zorder=7, alpha=0.93))
        ax.text(X(x), Y(PORT_Y) + dy, lab, ha='center', va='top', fontsize=7.0,
                color=col, fontweight='bold', zorder=8, path_effects=halo())

    # proposed box-only slot near PWR, on -Y wall (top of this view)
    slot_x0, slot_x1 = PWR_X - 7.0, PWR_X + 6.0
    ax.add_patch(FancyBboxPatch(
        (X(slot_x0), Y(OY0) - 2.4), slot_x1 - slot_x0, 4.6,
        boxstyle='round,pad=0,rounding_size=1.3',
        facecolor='none', edgecolor='#c0392b', linewidth=2.2,
        linestyle='--', zorder=8, clip_on=False))
    ax.annotate('FÖRESLAGET uttag\nENDAST i lådan\n(ungefär vid PWR,\nmått senare)\nLocket skärs inte',
                xy=(X(PWR_X + 2), Y(OY0) - 1.0),
                xytext=(X(48), Y(-38)),
                fontsize=7.8, ha='center', va='top', color='#8b1a14',
                fontweight='bold', zorder=9,
                arrowprops=dict(arrowstyle='->', color='#c0392b', lw=1.4,
                                connectionstyle='arc3,rad=0.08'),
                bbox=dict(boxstyle='round,pad=0.35', facecolor='#fdecea',
                          edgecolor='#c0392b', lw=1.1))

    # previous v9/v10 locus on the ear wall (bottom), near the LEFT ear
    ax.add_patch(FancyBboxPatch(
        (X(-25.8), Y(22.0) - 0.6), 11.6, 3.4,
        boxstyle='round,pad=0,rounding_size=1.0',
        facecolor='none', edgecolor='#666', linewidth=1.15,
        linestyle=':', zorder=6))
    ax.annotate('Tidigare skiss (v9/v10): uttag på öronsidan,\nnärmare vänstra örat — stämmer inte med CSI mot stora öppningen',
                xy=(X(-20), Y(23.2)),
                xytext=(X(6), Y(38)),
                fontsize=6.7, ha='center', va='center', color='#444', zorder=9,
                arrowprops=dict(arrowstyle='->', color='#666', lw=0.9),
                bbox=dict(boxstyle='round,pad=0.28', facecolor='white',
                          edgecolor='#888', lw=0.7))

    # bosses
    for bx, by in BOSSES:
        ax.add_patch(Circle((X(bx), Y(by)), BOSS_R, facecolor='#f3f3f3',
                            edgecolor='#222', linewidth=1.25, zorder=7))
        ax.add_patch(Circle((X(bx), Y(by)), 1.15, facecolor='white',
                            edgecolor='#222', linewidth=0.8, linestyle='--', zorder=8))
    ax.annotate('Bossarna lämnas kvar.\nInga inserts. Hål för självskärande\nskruv — diameter och typ senare.\n(M2,5-insertskruvar är inte\nautomatiskt självskärande.)',
                xy=(X(-29), Y(-11.5)),
                xytext=(X(-48), Y(8)),
                fontsize=7.0, ha='center', va='center', color='#222', zorder=9,
                arrowprops=dict(arrowstyle='->', color='#333', lw=1.0),
                bbox=dict(boxstyle='round,pad=0.32', facecolor='white',
                          edgecolor='#555', lw=0.8))

    # PWR closer to the right pillar — simple note at mid-right
    ax.plot([X(PWR_X), X((EAR_R[0]+EAR_R[1])/2)],
            [Y(PORT_Y + 2.2), Y(EAR_Y0 - 1)],
            color='#c0392b', lw=0.9, ls=':', zorder=5)
    ax.text(X(39), Y(-20), 'PWR närmare\nhögra pelaren',
            fontsize=7.0, color='#c0392b', ha='left', va='center',
            fontweight='bold', path_effects=halo(), zorder=8)

    # view badge — lower left, clear of lucka callout
    ax.text(X(-43), Y(42),
            'VY: lockets insida, bossarna pekar mot dig.\n'
            'Stor kortsidesöppning till HÖGER.\n'
            'Öron/pelare NEDÅT på pappret.\n'
            'Långsidan mittemot öronen UPPÅT\n'
            '(där USB-uttaget föreslås).',
            fontsize=8.0, ha='left', va='bottom', color='#111', zorder=10,
            bbox=dict(boxstyle='round,pad=0.45', facecolor='white',
                      edgecolor='#222', lw=1.15))

    ax.text(X(44), Y(42),
            'Om du i stället tittar på lockets utsida\n'
            'hamnar öronen uppåt; den stora öppningen\n'
            'är fortfarande till höger.',
            fontsize=6.7, ha='right', va='bottom', color='#333', zorder=10,
            bbox=dict(boxstyle='round,pad=0.32', facecolor='#f4f4f4',
                      edgecolor='#ccc', lw=0.6))

    ax.set_xlim(X(-64), X(72))
    ax.set_ylim(Y(46), Y(-52))

    # ----- explanation column (no overlap with side view) -----
    axb.set_xlim(0, 1)
    axb.set_ylim(0, 1)
    axb.text(0.0, 1.0, 'Så här är skissen tänkt', fontsize=12.5,
             fontweight='bold', color='#111', va='top')
    axb.text(0.0, 0.86,
             '• CSI-kabeln mot den stora öppningen\n'
             '  på kortsidan (höger), inte mot den\n'
             '  mindre luckan på långsidan.\n'
             '• USB PWR IN är officiellt närmast CSI,\n'
             '  alltså också mot den sidan — närmare\n'
             '  den högra pelaren som sticker ut.\n'
             '• Portarna på långsidan mittemot öronen.\n'
             '  Det är den enda vridningen som stämmer\n'
             '  med både CSI-öppningen och att kortets\n'
             '  komponentsida ligger mot locket.\n'
             '• Uttag bara i lådan. Locket skärs inte.\n'
             '• Bossarna på locket får vara kvar, utan\n'
             '  inserts, för självskärande skruv.\n'
             '  Ingen håldiameter i den här skissen.',
             fontsize=8.7, color='#222', va='top', linespacing=1.38)

    # ----- side concept -----
    axs.set_title('Snitt vid föreslaget USB-uttag\n(lådan skuren, locket orört)',
                  fontsize=10, pad=8, color='#111')
    # box wall y=-22.02 .. -19.98, z=0..17
    axs.add_patch(Rectangle((-22.02, 0), 2.04, 17.0,
                            facecolor='#c5e0cb', edgecolor='#1f5c32', lw=1.3, zorder=2))
    # open notch in box, top-open under the lid
    axs.add_patch(Rectangle((-22.02, 10.0), 2.04, 7.0,
                            facecolor='#fbfaf6', edgecolor='#c0392b',
                            lw=1.6, linestyle='--', zorder=3))
    axs.text(-23.0, 13.2, 'öppning\nbara i\nlådan', fontsize=7.4,
             color='#c0392b', ha='right', va='center', fontweight='bold')
    # lid cap z=17-19 over the wall and inward
    axs.add_patch(Rectangle((-22.02, 17.0), 8.5, 2.0,
                            facecolor='#e8a23a', edgecolor='#8a5a10', lw=1.25, zorder=4))
    axs.text(-12.9, 18.0, 'originallock\n(keps, orört)', fontsize=7.4,
             color='#8a5a10', ha='left', va='center', fontweight='bold')
    # -Y lip: y=-19.805 .. -18.405, z=16-17
    axs.add_patch(Rectangle((-19.805, 16.0), 1.4, 1.0,
                            facecolor='#c47a18', edgecolor='#7a4a08', lw=1.0, zorder=5))
    axs.text(-12.9, 16.3, 'läpp z=16–17 (orörd)', fontsize=7.0,
             color='#7a4a08', ha='left', va='center')
    # board edge + 4 mm derived housing (schematic, not a measured height)
    axs.add_patch(Rectangle((-16.2, 11.8), 2.0, 1.2,
                            facecolor='#3d6b4a', edgecolor='#111', lw=0.5, zorder=5))
    axs.add_patch(Rectangle((-16.2, 13.0), 2.0, 4.0,
                            facecolor='#dc1e1e', edgecolor='#111',
                            lw=0.6, alpha=0.85, zorder=5))
    axs.annotate('USB mot locket', xy=(-15.2, 16.8), xytext=(-15.2, 9.3),
                 fontsize=6.8, ha='center', color='#222',
                 arrowprops=dict(arrowstyle='->', color='#333', lw=0.8))
    axs.set_xlim(-31, -10)
    axs.set_ylim(7.2, 21.6)
    axs.text(-20.5, 7.35,
             'Obs: läpp + keps kan fortfarande\n'
             'krocka med en vanlig USB-plugg.\n'
             'Det är inte löst i den här skissen.',
             fontsize=7.5, ha='center', va='bottom', color='#6a1c14',
             fontweight='bold', zorder=6,
             bbox=dict(boxstyle='round,pad=0.35', facecolor='#fdecea',
                       edgecolor='#c0392b', lw=1.05))

    fig.text(0.025, 0.975,
             'Skiss för godkännande  ·  ingen CAD är ritad än',
             fontsize=17, fontweight='bold', color='#111', va='top')
    fig.text(0.025, 0.935,
             'Föreslagen placering utifrån fasta landmärken i 7 nov-lådan och officiell Pi Zero 2 W-layout. Inte verifierad mot isärtagen Pi.',
             fontsize=9.3, color='#333', va='top')
    fig.text(0.025, 0.012,
             'Konturer från den orörda 7 nov-lådan/locket. Officiell ritning ger bara X/Y för portarna (PWR 54 mm från microSD-änden, närmast CSI). '
             'USB-höljets höjd är inte officiellt uppdelad. Inga befintliga filer har ändrats.',
             fontsize=7.1, color='#444', va='bottom')

    png = OUT / 'SO1V6_pi_usb_orientering_skiss.png'
    svg = OUT / 'SO1V6_pi_usb_orientering_skiss.svg'
    fig.savefig(png, dpi=170)
    fig.savefig(svg)
    plt.close()
    print('wrote', png, png.stat().st_size)
    print('wrote', svg, svg.stat().st_size)

if __name__ == '__main__':
    main()
