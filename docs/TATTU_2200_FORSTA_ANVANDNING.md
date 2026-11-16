# Tattu R-Line V5 2200 mAh 6S – checklista för första användning

Kedja: **mottagning → laddning → passning → FC-parametrar → bänktest (utan
propellrar) → första hovring → kalibrering från logg**. Gå vidare först när
föregående steg är grönt. Det gamla CNHL 1500-paketet (9,9 V, djupurladdat)
används inte och laddas inte.

## 1. Mottagning (innan laddaren kopplas in)
- [ ] Inga bulor, svullnad, skavd folie eller skadade XT60/balanskablar.
- [ ] Mät packspänning och varje cell på H6 Pro (balansport). Ett nytt paket
      bör ligga runt lagringsnivå, ca 3,8 V/cell (ca 22,8 V).
- [ ] Cellerna inom ca 0,03 V från varandra. Större skillnad eller någon cell
      under 3,0 V: ladda inte, kontakta säljaren.

## 2. Första laddningen (H6 Pro)
- [ ] LiPo, 6S, **balansladdning**, 2,2 A (1C). Inte snabbare första gången.
- [ ] Ladda på brandsäkert underlag/LiPo-väska, under uppsikt (lägenhet).
- [ ] Efter laddning: 25,2 V, alla celler ca 4,20 V och jämna.
- [ ] Flygs det inte inom ett par dagar: lagringsladda till 3,80–3,85 V/cell.

## 3. Passning i batterihållaren (kåpa v11, provpassning)
- [ ] Paketet glider in med ca 1 mm spel per sida, centrerat på ramen.
- [ ] Remmen tar lasten, paketet rör sig inte vid ryck.
- [ ] XT60 kommer ut bakåt utan skarp böj; balanskabeln kläms inte.
- [ ] Ingen kontakt med propellerbanor eller ramskruvar.
- [ ] Väg drönaren komplett. Uppskattat AUW är ca 855 g; skriv in verkligt
      värde i `docs/STATUS.md`.

## 4. Parametrar på den riktiga flygkontrollern
Samma värden som SITL-filen `sim/params/so1v6_tattu2200.parm`, men de sätts
**manuellt** i QGC/Mission Planner. Inget verktyg här skriver till FC:n.

| Parameter | Värde | Varför |
|---|---|---|
| `BATT_CAPACITY` | 2200 | mAh-räkning |
| `BATT_LOW_MAH` | 550 | 25 % reserv, RTL |
| `BATT_CRT_MAH` | 330 | 15 %, Land |
| `BATT_LOW_VOLT` | 21.0 | 3,50 V/cell under last |
| `BATT_CRT_VOLT` | 20.4 | 3,40 V/cell under last |
| `BATT_FS_LOW_ACT` | 2 | RTL |
| `BATT_FS_CRT_ACT` | 1 | Land |
| `MOT_BAT_VOLT_MIN` / `MAX` | 19.8 / 25.2 | 6S-kompensation |
| `BATT_ARM_VOLT` | 22.8 (förslag) | vägra arma på halvtomt paket |

- [ ] Kontrollera att FC:ns spänning matchar multimetern/H6 Pro inom ca 0,1 V.
      Annars justera `BATT_VOLT_MULT`.
- [ ] Ström (`BATT_AMP_PERVLT`) kalibreras i steg 7.
- [ ] RTL-switch på Radiomaster ger RTL i QGC.
- [ ] `FENCE_ENABLE=1` med typ, radie och tak ≤120 m innan första utomhusstart.

## 5. Bänktest, **propellrar av**
- [ ] Arma, se att spänning och ström visas rimligt i QGC.
- [ ] Sänk `BATT_LOW_VOLT` tillfälligt över aktuell spänning: failsafe ska
      trigga (RTL-läge visas). Återställ värdet efteråt.
- [ ] Pi:n startar, status-LED (GPIO17) går till fast när MAVLink+GPS är klart.
- [ ] Ingen 5 V-backfeed mellan Pi och FC via USB.

## 6. Första hovring (utomhus, VLOS)
- [ ] Kort hovring, 2–3 min, låg höjd, i Loiter/AltHold.
- [ ] Notera förbrukade mAh i QGC och vad laddaren lägger tillbaka.

## 7. Kalibrering från logg
- [ ] Jämför mAh enligt FC mot mAh som H6 Pro laddar tillbaka. Justera
      `BATT_AMP_PERVLT` så att de stämmer inom ca 5 %.
- [ ] Hämta `.bin`-loggen och uppdatera `sim/frames/so1v6.json`
      (hovringsgas, ström) så SITL motsvarar den riktiga drönaren.
- [ ] Spara loggen och resultatet i repot.
