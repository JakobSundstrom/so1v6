"""All-or-nothing-batterikalkyl för SO1V6.

Regel: remaining − kostnad − 25 % reserv ≥ 0.
Strömmar från SITL-ramen: 10 A hovring, 12 A cruising, 15 A stigning.
Kapacitet 2200 mAh (Tattu R-Line V5 6S).

Appen lägger på en korrektion på +10,2 % (594 mot 539 mAh) som lärdes
från den första simulerade ledningsinspektionen. inspect_line.py använder
korrektion 1,0 som standard så äldre kalkyler förblir jämförbara.
"""
from __future__ import annotations

from dataclasses import dataclass

HOVER_CURRENT_A = 10.0
CRUISE_CURRENT_A = 12.0
CLIMB_CURRENT_A = 15.0
CAPACITY_MAH = 2200.0
RESERVE_FRAC = 0.25
CLIMB_RATE_MS = 2.5
DESCENT_RATE_MS = 1.5

# 594 mAh verklig förbrukning / 539 mAh kalkyl i första SITL-inspektionen.
SITL_INSPECT_CORRECTION = 594.0 / 539.0


@dataclass
class BatteryEstimate:
    takeoff_mah: float
    to_start_mah: float
    survey_cruise_mah: float
    hover_mah: float
    rtl_mah: float
    descent_mah: float
    raw_total_mah: float
    correction: float
    total_mah: float
    reserve_mah: float
    remaining_after_mah: float
    remaining_mah: float
    ok: bool
    reason: str
    time_s: float


def mah(current_a: float, seconds: float) -> float:
    return current_a * seconds / 3600.0 * 1000.0


def estimate_battery(
    *,
    alt_m: float,
    speed_m_s: float,
    dist_home_to_start_m: float,
    survey_length_m: float,
    hover_s: float,
    dist_end_to_home_m: float,
    remaining_mah: float = CAPACITY_MAH,
    correction: float = 1.0,
) -> BatteryEstimate:
    speed = max(float(speed_m_s), 0.1)
    climb_s = max(float(alt_m), 0.0) / CLIMB_RATE_MS
    descent_s = max(float(alt_m), 0.0) / DESCENT_RATE_MS
    to_start_s = max(float(dist_home_to_start_m), 0.0) / speed
    survey_s = max(float(survey_length_m), 0.0) / speed
    rtl_s = max(float(dist_end_to_home_m), 0.0) / speed
    hover = max(float(hover_s), 0.0)

    takeoff = mah(CLIMB_CURRENT_A, climb_s)
    to_start = mah(CRUISE_CURRENT_A, to_start_s)
    survey = mah(CRUISE_CURRENT_A, survey_s)
    hover_mah = mah(HOVER_CURRENT_A, hover)
    rtl = mah(CRUISE_CURRENT_A, rtl_s)
    descent = mah(HOVER_CURRENT_A, descent_s)
    raw = takeoff + to_start + survey + hover_mah + rtl + descent
    corr = float(correction)
    total = raw * corr
    reserve = CAPACITY_MAH * RESERVE_FRAC
    leftover = remaining_mah - total - reserve
    ok = leftover >= 0
    time_s = climb_s + to_start_s + survey_s + hover + rtl_s + descent_s
    corr_txt = (
        f" (kalkyl {raw:.0f} mAh × {corr:.3f} = {total:.0f} mAh, "
        "korrektion från SITL-inspektion 594/539)"
        if abs(corr - 1.0) > 1e-6
        else ""
    )
    if ok:
        reason = (
            f"OK: beräknad förbrukning {total:.0f} mAh{corr_txt}, "
            f"25 % reserv {reserve:.0f} mAh, kvar efter uppdrag "
            f"{leftover:.0f} mAh av {remaining_mah:.0f} mAh."
        )
    else:
        reason = (
            f"NEJ: remaining ({remaining_mah:.0f}) − kostnad ({total:.0f}) − "
            f"reserv ({reserve:.0f}) = {leftover:.0f} mAh < 0. "
            f"Uppdraget flygs inte.{corr_txt}"
        )
    return BatteryEstimate(
        takeoff_mah=takeoff * corr,
        to_start_mah=to_start * corr,
        survey_cruise_mah=survey * corr,
        hover_mah=hover_mah * corr,
        rtl_mah=rtl * corr,
        descent_mah=descent * corr,
        raw_total_mah=raw,
        correction=corr,
        total_mah=total,
        reserve_mah=reserve,
        remaining_after_mah=leftover,
        remaining_mah=remaining_mah,
        ok=ok,
        reason=reason,
        time_s=time_s,
    )
