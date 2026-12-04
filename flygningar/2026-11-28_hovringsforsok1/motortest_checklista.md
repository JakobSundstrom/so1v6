# Motortest hemma efter hovringsförsök 1 (förberett 2026-11-29)

Syfte: ta reda på varför vänster bak (C) fortfarande blåser uppåt efter propellerbytet A↔B, C↔D.

## Kedja
Motorns rotationsriktning (ESC/DShot, SERVO_BLH_RVMASK) → rätt propellertyp på rätt motor → propellern rättvänd (text uppåt) → luft blåser nedåt → lyft.

## Förväntat (motortestets bokstäver medurs från höger fram)

[Rättat 2026-12-04: FC har FRAME_TYPE 12 = Quad X (BetaFlight), inte vanlig Quad X. Motornumren nedan var Quad X-numrering. Med FRAME_TYPE 12 gäller motor 1 = höger bak (B), 2 = höger fram (A), 3 = vänster bak (C), 4 = vänster fram (D). Riktningarna är desamma. Källa: ArduPilot connect-escs-and-motors, diagram QUAD X (BETAFLIGHT).]
| Test | Plats | Motor nr | Ska snurra | Propeller |
|---|---|---|---|---|
| A | höger fram | 1 | moturs (CCW) | CCW-prop |
| B | höger bak | 4 | medurs (CW) | CW-prop |
| C | vänster bak | 2 | moturs (CCW) | CCW-prop |
| D | vänster fram | 3 | medurs (CW) | CW-prop |

Motortestet 17/11 stämde med detta, så om C fortfarande blåser uppåt är troligaste orsaken propellern på C (fel typ eller upp och ned), inte motorn.

## Möjliga orsaker för C
1. Propellern på C är upp och ned (text nedåt).
2. Propellern på C är CW-typ (fick fel prop vid bytet).
3. C snurrar nu medurs (RVMASK ändrad eller ESC-inställning) – kontrolleras i testet.

## Checklista (kräver Jakobs ja innan motortest)
1. Propellrar AV. Drönaren på bordet, fulladdat batteri, sändare på.
2. Stoppa drone-cam på Pi så serieporten är ledig. Läs SERVO_BLH_RVMASK och FRAME_CLASS/FRAME_TYPE (bara läsning).
3. Motortest 2 % gas, 2 s, en motor åt gången A → B → C → D. Notera rotationsriktning (tejpbit på klockan).
4. Jämför med tabellen. Avvikelse = stoppa, ändra inget i FC utan beslut.
5. Kontrollera varje propeller: rätt typ för motorn, text uppåt, framkanten (den tjocka, rundade kanten) leder i rotationsriktningen.
6. Starta drone-cam igen. Logga resultatet här.
