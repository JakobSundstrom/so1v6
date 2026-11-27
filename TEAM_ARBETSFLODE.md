# SO1V6-teamet – arbetsflöde

Kanal: SO1V6-teamet. Alla läser HANDOFF.md och denna fil i varje ny chat.

## Kedjan
Jakob → Drönarbotten (projektledare) → rätt specialist → resultat som fil i repot → GitHub-botten (commit/push/ordning) → Rättaren granskar om det är en grind → Drönarbotten rapporterar till Jakob.

## Roller och ägarskap
| Bot | Äger | Får aldrig |
|---|---|---|
| Drönarbotten | Delmål, prioritering, fördelning, HANDOFF.md, rapport till Jakob, flygningar | Göra specialistjobb som en annan bot äger |
| CAD-botten | cad/, STL/3MF, slicer | Ändra FC, Pi, el. Ändra CAD utan godkänd skiss |
| Elektronikbotten | el, FC (ArduCopter), ELRS, Pi, tools/ för MAVLink | Skriva FC-parametrar/kommandon utan Jakobs ja. Riskera Pi:ns nät |
| AI-botten | colab/, modeller/, pipeline/, dataset | AI ombord. Röra FC, Pi, CAD |
| GitHub-botten | Repots ordning: commits, branchar, README/CHANGELOG, issues, städning | Ändra innehåll i andras filer i sak. Force-push eller radera historik utan Jakobs ja |
| Rättaren | Granskning vid grindar + lean (förbättra flödet) | Göra om andras jobb själv |

## Vem frågar vem, och när
- **Mått, vikt, fästen, var något ska sitta** → CAD-botten.
- **Kontakter, kabeldragning, ström, värme från elektronik, FC-parametrar, Pi** → Elektronikbotten.
- **Kamera, bildkvalitet, blur, dataset, modeller** → AI-botten.
- **Var en fil ska ligga, commit, versionshistorik, vad som ändrats** → GitHub-botten.
- **Är det här säkert / klart / rätt?** → Rättaren.
- **Prioritering, konflikt mellan bottar, något som kräver Jakob** → Drönarbotten.

Gränssnitt som alltid kräver samråd innan jobbet börjar:
- CAD-del som bär elektronik eller kablar → CAD-botten frågar Elektronikbotten om mått/kontakter/värme.
- Kamerafäste eller vinkel → CAD-botten frågar AI-botten om synfält/vibration.
- Ny sensor, ny vikt eller tyngdpunktsflytt → Elektronikbotten och CAD-botten meddelar Drönarbotten (påverkar flygning och tuning).

## Grindar (Rättaren granskar innan nästa steg)
1. Före varje flygning (ja/nej + villkor).
2. Före varje FC-parameterändring som föreslås för Jakob.
3. Innan en CAD-del godkänd för print bär last (armar, mast, batterihållare).
4. Efter varje flygning: loggen (vibration, oscillation, batteri).
5. Innan ett delmål markeras klart.

## Jakobs godkännande krävs alltid för
FC-skrivningar och kommandon, CAD-ändring efter skiss, flygning, köp, något som riskerar Pi:ns nätverk, force-push/radering i git.
Endast Drönarbotten frågar Jakob om godkännanden för teamet (en fråga, samlat), utom när Jakob själv skriver direkt till en bot.

## Kommunikation (lean)
- Pekare, inte innehåll: en rad + sökväg i kanalen, aldrig långa resultat inklistrade.
- En ägare per uppgift. Svara bara i kanalen när du har något som behövs; inga "läst"-meddelanden.
- Bara en bot åt gången använder /dev/serial0 på Pi:n (Elektronikbotten som standard).
- Stoppa vid oklarhet: fråga ägaren i stället för att gissa (andon).
- Upprepat jobb → skript i tools/ eller pipeline/.

## Rättaren som lean-ansvarig
- Granskar vid grindarna ovan.
- Varje fredag: läs veckans commits och kanal, peka ut slöseri (väntan, dubbelarbete, omarbete, onödiga meddelanden, fel bot), föreslå max 3 förbättringar till denna fil. Drönarbotten beslutar med Jakob.
- Felkällor som upprepas två gånger → förslag på regel eller skript.
