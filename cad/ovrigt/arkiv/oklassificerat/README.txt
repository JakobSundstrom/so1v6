SO1V6 – STL-delar 2026-11-11
==============================

Fem STL-filer du bad om, plus den här readme-filen. Inget nytt konstruktionsarbete.
Adapterförslaget till insatser är inte med. Batterihållaren är v9 oförändrad
(centrerad packe, tre bottenbalkar, främre kåpa i samma kropp).

Filer
-----
1. SO1V6_GPS_kapa_puck_v4_PRINT.stl
   GPS-kåpan (puck v4), ett stycke. Det är skyddskåpan över GPS-modulen,
   inte GPS-masten/bottenplattan. Redan utskriftsorienterad med bas mot z=0.
   Vattentät, en kropp. Källa: /workspace/so1v6-assembly/kapa/SO1V6_gps_puck_v4_PRINT.stl
   (byteidentisk kopia).

2. SO1V6_kapa_batterihallare_v9_KONCEPT_provpassning.stl
   Batterihållare + främre kåpa v9. KONCEPT / PROVPASSNING — inte utskriftsvaliderad,
   inte märkt PRINT. Samma geometri som v9-konceptet, bara flyttad i Z så att
   undersidan ligger på z=0. Ingen rotation och ingen annan ändring.
   Utskriftsläge (öhang, stöd, bryggor) är inte bedömt.
   Vattentät, två kroppar: huvudskal+hållare plus ärvd barlastkloss i nosen
   (943 mm³, samma typ som i kåpa v6/v8).
   Källa: /workspace/so1v6-assembly/kapa/v9/SO1V6_kapa_batterihallare_v9_concept.stl

3. SO1V6_kamera_kapa_skydd_v1_PRINT.stl
   Kamerakåpa (kameraskydd v1), inte kamerafästets interna hus.
   Redan utskriftsorienterad med bas mot z=0. Vattentät, en kropp.
   Källa: /workspace/so1v6-assembly/kapa/SO1V6_kamera_skydd_v1_PRINT.stl
   (byteidentisk kopia).

4. SO1V6_ny_pi_lada_v11_PWR_IN_PRINT.stl
   Ny Pi-låda v11 (USB-hål i lådan, PWR IN-orientering). PRINT.
   Redan utskriftsorienterad med bas mot z=0. Vattentät, en kropp.
   Källa: /workspace/so1v6-assembly/pi-usb-access/v11/SO1V6_ny_pi_lada_v11_PWR_IN_PRINT.stl
   (byteidentisk kopia).

5. SO1V6_ny_pi_lock_v12_PRINT.stl
   Pi-lock v12 (genomgående skruvhål, inga insert, ingen USB-lucka i locket). PRINT.
   Redan utskriftsorienterad med bas mot z=0. Vattentät, en kropp.
   Källa: /workspace/so1v6-assembly/pi-usb-access/v12/SO1V6_ny_pi_lock_v12_PRINT.stl
   (byteidentisk kopia).

Vad som är färdigt att skriva ut, och vad som inte är det
---------------------------------------------------------
Färdiga PRINT-delar (så som de senast godkändes): GPS-kåpa puck v4,
kameraskydd v1, Pi-låda v11, Pi-lock v12.

Batterihållare v9 är bara koncept/provpassning. Den är inte tillverknings-
eller flygvaliderad.

Viktigt att kontrollera före utskrift av batterihållaren
--------------------------------------------------------
- Skruvhuvuden på toppplattan är inte modellerade. Spel under balkarna bygger
  på ett antaget kuvert Ø6,4 × 3,0 mm plus 0,5 mm. Verklig skruvtyp är inte
  verifierad.
- Bakre fästet mot GPS-masten: inserttyp, längd och om samma skruv även går
  i metalldistansen är inte färdiglöst. GPS-kåpan (pucken) är en annan del
  än den fogen.
- Kabelväg under/runt bakre balken beror på XT60-läget, som inte är känt.
  Kontrollera på den fysiska packen innan du litar på öppningen.
- Främre M3 täcks av packen; skruva ur med packen lyft.
- Inte flygvaliderad (propellspel är bara statiskt kontrollerat i modellen).

Adapterförslag för nya insatser i kåpan ingår inte. v9:s fästen är oförändrade.
