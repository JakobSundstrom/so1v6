# SO1V6 – överlämning (2026-12-04)

Läs denna fil först i en ny chat och fortsätt därifrån. Svara Jakob på svenska, utan tankstreck i löptext.

## Teamet
Jakob pratar bara med Drönarbotten (projektledare). Drönarbotten delegerar specifika uppgifter till specialistbottarna när det passar och rapporterar tillbaka. Bottarna vänder sig inte direkt till Jakob; allt som behöver Jakobs svar eller godkännande går via Drönarbotten.

Kanal SO1V6-teamet (max 6 medlemmar): Drönarbotten, CAD-botten, Elektronikbotten, AI-botten, GitHub-botten, Rättaren. Roller, grindar och vem som frågar vem står i TEAM_ARBETSFLODE.md.

Pilotbotten (agent-id a73b6f15-30e8-4e5b-b3d6-ba65d2c65c7e) äger uppdragsplanering, waypoints, autonom flygstyrning och SITL-simuleringar under pilot/. Den sitter inte i kanalen utan nås via Drönarbotten. Den skickar aldrig flygpåverkande MAVLink-kommandon (arm, lägesbyte, takeoff, waypoints, RC override, motortest) och skriver aldrig FC-parametrar utan Jakobs uttryckliga ja via Drönarbotten plus Rättarens godkännande. Den frågar Elektronikbotten innan /dev/serial0 används, simulerar i SITL och låter Rättaren granska uppdragsfilen innan något körs på riktig drönare, och planerar bara inom A3.

## Fasta regler
- Allt vi gör och skapar läggs i detta repo; boten ansvarar för ordningen. Alla simuleringar pushas hit.
- CAD: skissa först, vänta på Jakobs godkännande. Diskutera innan bygge.
- Skriv ALDRIG FC-parametrar eller skicka kommandon till FC utan Jakobs uttryckliga ja. Läsning är ok.
- Riskera aldrig Pi:ns nätverk (Jakob vill inte öppna lådan för HDMI igen).
- Driv aldrig Pi:n från micro-USB och flygbatteri samtidigt.
- Installera inget på Jakobs Mac. Ingen AI ombord; träning på Colab.
- Förklaringar: kedja → delar → undantag → checklista.
- Certifikat A1/A3: utomhus bara i A3 (~850 g AUW, ≥150 m från bebyggelse, inga oinblandade).
- Ingen flygning efter civil skymning utan grön blinkande lampa (UAS.OPEN.060(2)(g)). I Skellefteå slutar civil skymning ca 15:00 i december.

## Åtkomst
- Pi Zero 2 W `jakobpi`, Tailscale <pi-tailscale-ip>, `ssh jakobpi-ts` från boxen (nyckel ~/.ssh/<pi-ssh-key>).
- Box-tailscaled måste startas manuellt efter omstart:
  `cd /home/box/tailscale && nohup ./tailscaled --tun=userspace-networking --state=/home/box/tailscale/tailscaled.state --socket=/home/box/tailscale/tailscaled.sock --statedir=/home/box/tailscale >> tailscaled.log 2>&1 &`
- scp: `-o "ProxyCommand=/home/box/tailscale/tailscale --socket=/home/box/tailscale/tailscaled.sock nc %h %p" -i ~/.ssh/<pi-ssh-key>`
- Wifi: <home-ssid> (prio 10), hotspot "<phone-hotspot>" (prio 0, 2,4 GHz) – verifierat att Pi byter automatiskt ute.
- MAVLink: /dev/serial0 115200. Stoppa kameran först: `export XDG_RUNTIME_DIR=/run/user/$(id -u); systemctl --user stop drone-cam` (starta igen efteråt).
- /tmp på Pi töms vid omstart: kopiera `tools/fc_kurs.py` → /tmp/hdg.py, `tools/fc_halsokoll.py` → /tmp/chk.py. Använd inte `pkill -f <namn>` inne i ssh-kommandot (dödar egna skalet).

## Hårdvara
- FC Sequre H743 V2, ArduCopter 4.7.2. Kompass i GPS-puck Matek M9N-5883.
- Batteri Tattu 2200 mAh 6S. Laddare H6 Pro. Sändare Radiomaster Pocket (ELRS, bär ej video).
- Kamera IMX477 på Pi, tjänst drone-cam (`~/bin/drone_cam.py --auto-photo`, sparar ~/bilder).

## Status delmål 1 (flygbar och säker)
- Klart: batteriparametrar, failsafe, flyglägen, FENCE+RTL, ESC/firmware omflashad.
- Kompass KLAR 2026-11-24, se `loggbok/2026-11-24_kompass.md` (fitness 7,0, OFS −21/358/18, scale 0,80; 4 riktningar inom 15° mot sann nord, norr +11°).
- Propellrar monterade och verifierade. Jakob bekräftade 2026-12-04 att alla sitter rätt efter bytet A↔B och C↔D: alla roterar rätt och har rätt blad åt rätt håll (tjock, rundad framkant först i rotationsriktningen). Inspektera sprickor och muttrar före nästa försök, och dra åt en sista gång på plats.
- Batterihållare v11 och GPS-mast v5 (senaste versionerna i cad/) sitter monterade (bekräftat av Jakob 2026-12-04). Vilken GPS-puck och vilket ELRS front clip som sitter är inte bekräftat.
- Kvar före hovringsförsök 2: Rättarens grind 3 på batterihållare v11 (inklusive dragprov); ny parameterbackup och failsafe-genomgång (senaste backupen är från 17/11, kompassen kalibrerades 24/11; MOT_BAT_VOLT_MIN/MAX är 0, BATT_FS på rå spänning, FS_THR_ENABLE); propellerinspektion; vägning och tyngdpunkt; A3-plats (LFV drönarkarta + markägare) i dagsljus före civil skymning; fulladdat varmt batteri (25,2 V); sändare på → RC, GPS 3D-fix, PreArm grön, snabb kurskontroll (sann nord); kort hovring 1–2 m i 1–2 min, loggad.

## Öppna punkter
- GPS-mast v5 (`cad/gps-mast/v5/`, senaste versionen i cad/) printad och monterad på drönaren (bekräftat av Jakob 2026-11-28 och igen 2026-12-04). Kompasskalibreringen 2026-11-24 gjordes med v5.
- Batterihållare v11 (senaste versionen i cad/) sitter monterad (bekräftat av Jakob 2026-12-04). Vilken GPS-puck och vilket ELRS front clip som sitter är inte bekräftat.
- 2026-11-28: hovringsförsök 1 avbrutet utan lyftning. Se `flygningar/2026-11-28_hovringsforsok1/faltlogg.md`. Motortest 2026-11-30: alla fyra motorer rätt riktning och luft nedåt (se motortest_2026-11-30.md). Jakob bekräftade 2026-12-04 att propellrarna sitter rätt efter bytet A↔B och C↔D: alla roterar rätt och har rätt blad åt rätt håll. Regel: den tjocka, rundade framkanten först i rotationsriktningen.
- Kamerabilder mörka/röda/suddiga – kolla om något täcker linsen.
- Radiotest (sändare på, batteri, utan props) när Jakob vill.
- Skiss för videoström från Pi via hotspot/Tailscale erbjuden, inget svar.
- Webhook från Pi (Jakob sa ja 2026-12-01): skissa nästa gång Pi:n är igång. Pi gör utgående HTTPS POST till en webhook-rutin bara vid tillståndsändring (uppstart/online med status, disarm efter flygning så loggar/bilder kan analyseras, larm som överhettning/fullt SD/kraschad drone-cam). Ingen tät heartbeat. Rör inte wifi/Tailscale, och webhooken får aldrig skicka FC-kommandon eller skriva parametrar.
- Senare: batteri till storage efter flygning, BATT_AMP_PERVLT-kalibrering, orsak firmwarekrasch, TTPLA + Colab-träning, blur-tröskel, USB-backfeed-diod, rött LED-test, städa ~/fcflash på Mac, FreeCAD på Lars Mac, Skellefteå Kraft RFI.
- Rutin: veckocheck måndagar 09:00 om delmål.
