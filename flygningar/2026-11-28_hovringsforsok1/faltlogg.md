# Hovringsförsök 1, 2026-11-28 (avbrutet, ingen lyftning)

Tid: ca 16:00–17:10 (Europe/Stockholm), mörkt, ca −5 °C. Pi via hotspot "<phone-hotspot>", Tailscale.

## Hälsokoll 16:02 (avväpnad)
- Batteri 24,95 V (Tattu 2200 6S, ej fulladdad till 25,2 V).
- GPS 3D-fix, 13 sat, h_acc ~1,9 m. EKF använder GPS, inga fel.
- Kurs 170° (sann). Vibration i vila låg, clipping 0.
- SC (ch7) stod i Loiter (2000) → Jakob ombedd byta till Stabilize. SD (RTL) av.

## Försök 1: lyfter inte
- Armerad i Stabilize, mycket gas, ingen lyftning. Avläsning: SA armerad, gas ~25 %, motorer 1329/1348/1376/1423, 23,95 V, 2,3 A. Inga felmeddelanden.
- Jakob: luften blåste uppåt. Motorriktning enligt motortest 17/11 (A HF moturs, B HB medurs, C VB moturs, D VF medurs; SERVO_BLH_RVMASK 14 i backup, DShot600).
- Slutsats då: propellrar på fel motorer (A:s framkant låg högt vid moturs rotation). Motorerna vändes INTE (skulle invertera girstyrningen).
  Notering 2026-12-04: "A:s framkant låg högt" var faktiskt korrekt enligt rätt propellerregel. Den tjocka, rundade framkanten ska gå först i rotationsriktningen och ligger högre än den tunna bakkanten. Diagnosen att det var fel propeller byggde på den omvända regeln ("framkant lägst"). Se granskning/2026-12-04_antaganden.md.
- Åtgärd: Jakob bytte propellrar A↔B och C↔D.

## Efter propellerbyte
- Armering nekad: "PreArm: Gyros not calibrated" (drönaren rördes vid uppstart). Omstart stilla.
- Efter omstart: "PreArm: Check mag field (xy diff:101>100)" och "PreArm: GPS glitching" (21 sat). Råd: ≥20 m från metall, vänta 1–2 min.
- Vilospänning sjönk 24,95 → 24,25 V i kylan.
- Vänster bak (C) blåste fortfarande uppåt efter bytet (observation samma kväll).

## Avslut
Avbrutet 17:11 av Jakob. Ingen lyftning, inga skador.

## Uppföljning 2026-12-04
Jakob bekräftade att alla propellrar sitter rätt efter bytet A↔B och C↔D: alla roterar rätt och har rätt blad åt rätt håll (tjock, rundad framkant först i rotationsriktningen). Motortestet 2026-11-30 hade redan visat luft nedåt på alla fyra. Batterihållare v11 och GPS-mast v5 (senaste versionerna i cad/) sitter monterade.

## Nästa steg
1. Hemma utan propellrar: motortest 2 % en motor åt gången (kräver Jakobs ja) och verifiera att C snurrar moturs.
2. Kontrollera att varje propeller matchar sin motor (~~framkant lägst i rotationsriktningen~~ [rättat 2026-12-04: tjocka, rundade framkanten först i rotationsriktningen, den ligger högre än bakkanten; se granskning/2026-12-04_antaganden.md]), text uppåt.
3. Läs live SERVO_BLH_RVMASK (läsning misslyckades 16:13 p.g.a. serieport upptagen).
4. Balansladda till 25,2 V, förvara varmt. Nästa försök i dagsljus, ≥20 m från metall.
