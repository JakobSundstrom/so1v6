# Ändringar på riktiga flygkontrollern

## 2026-11-16 19:10, batteri (Tattu 2200 6S), godkänt av Jakob
Skrivet från Pi via /dev/serial0. Före → efter:
- BATT_CAPACITY 3300 → 2200
- BATT_LOW_VOLT 14.4 → 21.0 (3,5 V/cell, FS_LOW_ACT=2 RTL)
- BATT_CRT_VOLT 14.0 → 19.8 (3,3 V/cell, FS_CRT_ACT=1 Land)
- BATT_ARM_VOLT 14.7 → 21.6
- BATT_AMP_OFFSET 0 → 0.12 (viloström 2,34 A → 0,27 A; grov, kalibrera PERVLT efter flygning)
Oförändrat: BATT_MONITOR 4, BATT_VOLT_MULT 11, BATT_AMP_PERVLT 17.2. Spänning 22,83 V stämmer mot H6 Pro 22,84 V.

## 2026-11-16 21:25, bänktest failsafe (utan propellrar)
- RC-länk (ELRS, 16 kanaler) frisk. Radio av → RC health = false inom sekunder, FC avväpnad, kvar i STABILIZE (korrekt). Radio på → health = true igen. GODKÄNT.
- FS_THR_ENABLE 1 (RTL), FS_THR_VALUE 975, FS_GCS_ENABLE 0, FS_OPTIONS 16.
- FENCE_ENABLE 0 (TYPE 7, ACTION 3, ALT_MAX 120, RADIUS 150). GPS inomhus 0 sats.
- FLTMODE1–6 alla 0 (Stabilize), FLTMODE_CH 5. Måste sättas före flygning.
- Kameratjänsten drone-cam höll /dev/serial0; process stoppad tills nästa omstart (Restart=no).

## 2026-11-16 21:42, flight modes (godkänt av Jakob)
Kanalkarta Radiomaster Pocket: SB=ch6 (3 lägen, röst "armed" i modellen), SC=ch7 (3 lägen), ch8 = okänd 2-lägesswitch (stod hög), ch5 = ELRS arm.
- FLTMODE_CH 5 → 7 (SC)
- FLTMODE1/2 = 0 Stabilize, FLTMODE3/4 = 2 AltHold, FLTMODE5/6 = 5 Loiter (före: alla 0)
Verifierat: SC genom alla lägen gav STABILIZE → ALT_HOLD → LOITER och tillbaka.
Kvar: RTL på egen switch (RC8_OPTION=4) när ch8-switchen är identifierad.

## 2026-11-16 21:46, RTL-nödknapp (Jakobs val: SD)
SD = ch8, växlande knapp (999/2000 per tryck).
- RC8_OPTION 0 → 4 (RTL). Hög = RTL, låg = tillbaka till SC-läget.
Obs: RTL kräver GPS-position; inomhus utan fix vägras lägesbytet.

## 2026-11-16 21:49, arm/disarm på SA (Jakobs val)
SA = ch5 (ELRS arm-kanal). Önskat: SA upp = disarmed, SA ner = armed.
- RC5_OPTION 0 → 153 (ArmDisarm)
- ARMING_RUDDER 2 → 0 (ingen arm/disarm med spak)
SA upp läser 999 (låg = disarm) → ingen reversering behövs.

## 2026-11-16 21:56, fence (godkänt av Jakob)
- FENCE_ACTION 3 (Land) → 1 (RTL)
- FENCE_ENABLE 0 → 1 (TYPE 7, RADIUS 150, ALT_MAX 120, centrerat på home)
Obs: kräver GPS-fix för att arma.

## Kompasskontroll inomhus 2026-11-16 (inga parametrar ändrade)
- Plant på skrivbord: roll 1,2°, pitch 0,0°, kurs 74° stabil. Mobil på drönaren visade 169° (≈95° skillnad, mobilen störd av drönaren).
- Vriden ~90° moturs: kurs ~17° (förväntat ~344°), driftande. Rätt rotationsriktning, men fältstyrka 536→577 mG vid vridning = lokal störning inomhus.
- COMPASS_USE 1, COMPASS_EXTERNAL 1, COMPASS_ORIENT 0, offset 93/309/49.

## Att göra 2026-11-17 (utomhus, via hotspot <phone-hotspot>)
1. Kompasskalibrering via MAVLink från Pi:n (spara bara efter Jakobs ja).
2. Kurskontroll mot mobil 0,5 m bort.
3. GPS 3D-fix, grön LED stadig.
4. Balansladda 4,20 V / 2,2 A före första hovring.
