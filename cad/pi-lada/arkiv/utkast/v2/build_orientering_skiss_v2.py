#!/usr/bin/env python3
"""Approval sketch v2, face-corrected. No CAD/STL/source edits. Does not overwrite v1."""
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
LUCKA_X0, LUCKA_X1 = -36.12, -30.87
BOSSES = [(29.0, -11.5), (29.0, 11.5), (-29.0, -11.5), (-29.0, 11.5)]
BOSS_R = 3.5
SD_X, CSI_X = -32.5, 32.5
HDMI_X = -32.5 + 12.4
OTG_X = -32.5 + 41.4
PWR_X = -32.5 + 54.0
PORT_Y = 15.0  # ear side / bottom of this view; CSI remains at +X (right)
BOARD = (-32.5, -15.0, 65.0, 30.0)

# Plan view: from the roof/cavity toward the lid. +X right, +Y down (ears at bottom).
# Viewer sees the microSD/back side (faces the roof). USB is on the far face, toward the lid.
def X(x):
    return x
def Y(y):
    return -y

def halo(w=3.0):
    return [pe.withStroke(linewidth=w, foreground='white')]

def main():
    fig = plt.figure(figsize=(17.2, 11.4), facecolor='white')
    ax = fig.add_axes([0.025, 0.07, 0.62, 0.80])
    axb = fig.add_axes([0.66, 0.58, 0.32, 0.30])
    axs = fig.add_axes([0.67, 0.08, 0.30, 0.44])
    axb.axis('off')
    ax.set_aspect('equal')
    ax.set_facecolor('#f7f4ec')
    ax.axis('off')
    axs.set_aspect('equal')
    axs.set_facecolor('#f7f4ec')
    axs.axis('off')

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
    ax.text(X((EAR_L[0] + EAR_L[1]) / 2), Y(25.2), 'vänster',
            ha='center', va='center', fontsize=7, color='#1f5c32', zorder=6)
    ax.text(X((EAR_R[0] + EAR_R[1]) / 2), Y(25.2), 'höger',
            ha='center', va='center', fontsize=7, color='#1f5c32', zorder=6)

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

    ax.add_patch(Rectangle((X(LUCKA_X0), Y(OY0) - 2.2),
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

    ax.add_patch(Rectangle((X(BOARD[0]), Y(BOARD[1] + BOARD[3])),
                           BOARD[2], Y(BOARD[1]) - Y(BOARD[1] + BOARD[3]),
                           facecolor='#e8f0e8', edgecolor='#163d22',
                           linewidth=1.35, linestyle=(0, (5, 2.2)), zorder=5, alpha=0.95))

    # Correct face: viewer at the roof looks toward the lid and sees the microSD side.
    ax.text(X(0), Y(-2.0),
            'Sett från lådans tak mot locket: microSD-sidan mot dig (mot taket).\n'
            'USB/HDMI sitter på andra sidan, mot locket och bossarna (streckade).',
            ha='center', va='center', fontsize=7.4, color='#163d22', zorder=7,
            fontweight='bold', path_effects=halo(3.4),
            bbox=dict(boxstyle='round,pad=0.35', facecolor='#f4faf4',
                      edgecolor='#163d22', lw=0.8, alpha=0.94))

    ax.plot([X(SD_X), X(SD_X)], [Y(-8), Y(8)], color='#333', lw=3.4,
            solid_capstyle='butt', zorder=6)
    ax.plot([X(CSI_X), X(CSI_X)], [Y(-8), Y(8)], color='#0b6e4f', lw=3.4,
            solid_capstyle='butt', zorder=6)
    ax.text(X(SD_X) - 2.8, Y(0), 'microSD-\nände', ha='right', va='center',
            fontsize=8.2, color='#222', fontweight='bold', zorder=7, path_effects=halo())
    ax.text(X(CSI_X) - 2.6, Y(0), 'CSI-\nände', ha='right', va='center',
            fontsize=8.2, color='#0b6e4f', fontweight='bold', zorder=7, path_effects=halo())

    # Ports on the far (lid) face — dashed, ear side, official order
    for x, col, lab in (
        (HDMI_X, '#1f6fad', 'mini-HDMI\n(närmast microSD)\nstreckad: mot locket'),
        (OTG_X, '#6c3483', 'USB OTG\nstreckad: mot locket'),
        (PWR_X, '#c0392b', 'USB PWR IN\n(närmast CSI, officiellt)\nstreckad: mot locket'),
    ):
        ax.add_patch(Rectangle((X(x) - 3.5, Y(PORT_Y) - 1.7), 7.0, 3.4,
                               facecolor=col, edgecolor='#111', linewidth=1.15,
                               linestyle=(0, (2.2, 1.4)), zorder=7, alpha=0.38))
        ax.add_patch(Rectangle((X(x) - 3.5, Y(PORT_Y) - 1.7), 7.0, 3.4,
                               facecolor='none', edgecolor=col, linewidth=1.5,
                               linestyle=(0, (2.4, 1.3)), zorder=8))
        ax.text(X(x), Y(PORT_Y) + 6.6, lab, ha='center', va='top', fontsize=6.5,
                color=col, fontweight='bold', zorder=8, path_effects=halo())

    # proposed box-only hole on the ear wall, near PWR (bottom right)
    slot_x0, slot_x1 = PWR_X - 7.0, PWR_X + 6.0
    ax.add_patch(FancyBboxPatch(
        (X(slot_x0), Y(OY1) - 2.2), slot_x1 - slot_x0, 4.6,
        boxstyle='round,pad=0,rounding_size=1.3',
        facecolor='none', edgecolor='#c0392b', linewidth=2.2,
        linestyle='--', zorder=8, clip_on=False))
    ax.annotate('FÖRESLAGET uttag\nENDAST i lådan\n(öronsidan, ungefär vid PWR,\nmått senare)\nLocket skärs inte',
                xy=(X(PWR_X), Y(OY1) + 0.5),
                xytext=(X(48), Y(44)),
                fontsize=7.8, ha='center', va='bottom', color='#8b1a14',
                fontweight='bold', zorder=9,
                arrowprops=dict(arrowstyle='->', color='#c0392b', lw=1.4,
                                connectionstyle='arc3,rad=-0.12'),
                bbox=dict(boxstyle='round,pad=0.35', facecolor='#fdecea',
                          edgecolor='#c0392b', lw=1.1))

    # previous sketch hole on the opposite long side
    ax.add_patch(FancyBboxPatch(
        (X(PWR_X - 7.0), Y(OY0) - 2.0), 13.0, 4.0,
        boxstyle='round,pad=0,rounding_size=1.0',
        facecolor='none', edgecolor='#666', linewidth=1.15,
        linestyle=':', zorder=6, clip_on=False))
    ax.annotate('Förra skissen: uttag på\nlångsidan mittemot öronen.\nRätt CSI-ände, fel sida\nför uttagen — ersätts här.',
                xy=(X(PWR_X), Y(OY0)),
                xytext=(X(48), Y(-38)),
                fontsize=6.8, ha='center', va='top', color='#444', zorder=9,
                arrowprops=dict(arrowstyle='->', color='#666', lw=0.9),
                bbox=dict(boxstyle='round,pad=0.28', facecolor='white',
                          edgecolor='#888', lw=0.7))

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

    ax.plot([X(PWR_X), X((EAR_R[0] + EAR_R[1]) / 2)],
            [Y(PORT_Y + 2.0), Y(EAR_Y0 - 1)],
            color='#c0392b', lw=0.9, ls=':', zorder=5)
    ax.text(X(39), Y(18), 'PWR närmare\nhögra pelaren',
            fontsize=7.0, color='#c0392b', ha='left', va='center',
            fontweight='bold', path_effects=halo(), zorder=8)

    ax.text(X(-43), Y(-44),
            'VY: från lådans tak in mot locket.\n'
            'Bossarna pekar mot dig. Du ser\n'
            'microSD-sidan (mot taket).\n'
            'Stor kortsidesöppning till HÖGER.\n'
            'Öron NEDÅT. USB-uttaget NEDÅT\n'
            'på öronsidan, streckat mot locket.',
            fontsize=7.8, ha='left', va='bottom', color='#111', zorder=10,
            bbox=dict(boxstyle='round,pad=0.45', facecolor='white',
                      edgecolor='#222', lw=1.15))

    ax.text(X(18), Y(-44),
            'Om du i stället tittar på lockets utsida\n'
            'hamnar öronen uppåt; den stora öppningen\n'
            'är fortfarande till höger.',
            fontsize=6.7, ha='left', va='bottom', color='#333', zorder=10,
            bbox=dict(boxstyle='round,pad=0.32', facecolor='#f4f4f4',
                      edgecolor='#ccc', lw=0.6))

    ax.set_xlim(X(-64), X(72))
    ax.set_ylim(Y(50), Y(-54))

    axb.set_xlim(0, 1)
    axb.set_ylim(0, 1)
    axb.text(0.0, 1.0, 'Vad som gäller i v2', fontsize=12.5,
             fontweight='bold', color='#111', va='top')
    axb.text(0.0, 0.86,
             '• CSI till höger mot stora kortsides-\n'
             '  öppningen, microSD till vänster.\n'
             '• USB-raden och hålet på öronsidan\n'
             '  (nedåt på pappret): PWR höger,\n'
             '  OTG i mitten, HDMI vänster.\n'
             '• microSD-sidan uppåt, mot lådans tak.\n'
             '  USB/komponentsidan nedåt, mot locket\n'
             '  och bossarna.\n'
             '• I planvyn ser du microSD-sidan;\n'
             '  uttagen är streckade på andra sidan.\n'
             '• Uttag bara i lådan. Locket skärs inte.\n'
             '  Bossar kvar, utan inserts, självskärande.\n'
             '  Ingen håldiameter i den här skissen.',
             fontsize=8.5, color='#222', va='top', linespacing=1.36)

    # Side view AS MOUNTED: roof/tak UP, lid DOWN. No locked contact height.
    axs.set_title('Sidovy som monterad  ·  tak uppåt, lock nedåt\n'
                  '(lådan skuren på öronsidan, locket orört)',
                  fontsize=9.6, pad=8, color='#111')

    # Vertical "up" = toward the carbon plate / enclosure roof (local z decreasing).
    # Use a schematic stack, not measured millimetres.
    # x in this inset: left = inward/cavity, right = ear wall / outside
    # y in this inset: up = roof, down = lid
    # Roof bar
    axs.add_patch(Rectangle((8.0, 18.6), 16.0, 1.5,
                            facecolor='#cfd4d0', edgecolor='#444', lw=1.1, zorder=3))
    axs.text(16.0, 19.35, 'lådans tak  (mot kolfiberplattan, uppåt)',
             fontsize=7.0, ha='center', va='center', color='#222', fontweight='bold', zorder=4)

    # Board — schematic, no claimed thickness/height
    axs.add_patch(Rectangle((11.5, 12.6), 7.5, 2.2,
                            facecolor='#3d6b4a', edgecolor='#111', lw=0.7, zorder=4))
    axs.text(15.25, 13.7, 'kort', fontsize=7.0, ha='center', va='center',
             color='white', fontweight='bold', zorder=5)

    axs.annotate('microSD-sida\nuppåt, mot taket',
                 xy=(15.25, 15.0), xytext=(9.6, 16.4),
                 fontsize=7.0, ha='right', va='bottom', color='#163d22',
                 fontweight='bold',
                 arrowprops=dict(arrowstyle='->', color='#163d22', lw=1.15))
    axs.annotate('USB/komponentsida\nnedåt, mot locket',
                 xy=(15.25, 12.5), xytext=(9.6, 10.4),
                 fontsize=7.0, ha='right', va='top', color='#c0392b',
                 fontweight='bold',
                 arrowprops=dict(arrowstyle='->', color='#c0392b', lw=1.15))

    # bosses + lid BELOW the board
    for bx in (11.6, 17.4):
        axs.add_patch(Circle((bx, 8.55), 0.85, facecolor='#f3f3f3',
                             edgecolor='#222', lw=0.9, zorder=5))
    axs.text(9.8, 8.55, 'bossar', fontsize=6.6, ha='right', va='center', color='#222')

    axs.add_patch(Rectangle((8.0, 5.7), 16.0, 1.7,
                            facecolor='#e8a23a', edgecolor='#8a5a10', lw=1.2, zorder=4))
    axs.text(16.0, 6.55, 'originallock  (orört, nedåt mot marken)',
             fontsize=7.0, ha='center', va='center', color='#8a5a10', fontweight='bold', zorder=5)

    # box ear wall with proposed opening only (right side)
    axs.add_patch(Rectangle((22.2, 5.7), 1.7, 14.4,
                            facecolor='#c5e0cb', edgecolor='#1f5c32', lw=1.2, zorder=2))
    axs.add_patch(Rectangle((22.2, 8.4), 1.7, 6.4,
                            facecolor='#fbfaf6', edgecolor='#c0392b',
                            lw=1.5, linestyle='--', zorder=3))
    axs.text(25.0, 11.6, 'öppning\nbara i lådan\n(öronsidan)',
             fontsize=7.0, color='#c0392b', ha='left', va='center', fontweight='bold')

    axs.set_xlim(6.5, 30.5)
    axs.set_ylim(3.35, 20.8)
    axs.axis('off')
    axs.text(16.5, 3.50,
             'Kontakt- och monteringshöjd är inte fastställd än.\n'
             'USB pekar mot locket, så läpp/keps kan bli relevant,\n'
             'men inget gammalt kollisionsmått förs över här.',
             fontsize=7.1, ha='center', va='bottom', color='#333', zorder=6,
             bbox=dict(boxstyle='round,pad=0.32', facecolor='#fff6e8',
                       edgecolor='#a67c3a', lw=1.0))

    fig.text(0.025, 0.975,
             'Skiss v2 för godkännande  ·  ingen CAD är ritad än',
             fontsize=17, fontweight='bold', color='#111', va='top')
    fig.text(0.025, 0.935,
             'CSI-änden till höger mot stora kortsidesöppningen. USB-raden och hålet på öronsidan. microSD mot lådans tak, USB mot locket. Inte verifierad mot isärtagen Pi.',
             fontsize=9.2, color='#333', va='top')
    fig.text(0.025, 0.012,
             'Konturer från den orörda 7 nov-lådan/locket. Officiell ritning ger bara X/Y för portarna (PWR 54 mm från microSD-änden, närmast CSI). '
             'Ingen kontaktz eller håldiameter är låst. v1-skissen och alla källfiler är oförändrade.',
             fontsize=7.1, color='#444', va='bottom')

    png = OUT / 'SO1V6_pi_usb_orientering_skiss_v2.png'
    svg = OUT / 'SO1V6_pi_usb_orientering_skiss_v2.svg'
    fig.savefig(png, dpi=170)
    fig.savefig(svg)
    plt.close()
    print('wrote', png, png.stat().st_size)
    print('wrote', svg, svg.stat().st_size)

if __name__ == '__main__':
    main()
