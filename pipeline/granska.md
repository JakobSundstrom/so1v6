# Granskning (steg 5), ännu inte byggt

Målet är att du snabbt ska kunna godkänna eller rätta detektionerna från
en flygning, så att rättelserna blir ny träningsdata.

## Tänkt flöde

1. Öppna en enkel sida, antingen i ruttplaneraren eller en fristående
   sida under samma Tailscale-värd.
2. En bild i taget, med ritade rutor från `detections.json`.
3. För varje ruta: godkänn, ta bort, ändra klass, eller justera rutan.
4. Möjlighet att lägga till en ruta som modellen missade.
5. Spara till `$SO1V6_DATA/flygningar/<id>/granskning/labels/` i
   YOLO-format, plus en kopia av beslutet som JSON.
6. En knapp "lägg till i träningsset" kopierar godkända bilder till
   datasetet som `colab/train.py` läser.

## Öppna val

- Bygga in det i ruttplaneraren, eller hålla det som en egen liten sida.
- Label Studio är ett tyngre alternativ om den enkla sidan inte räcker.
- Vilka klasser utöver TTPLA som ska finnas (till exempel isolator eller
  synlig skada) bestäms när vi sett de första egna bilderna.

Inget gränssnitt är skrivet i den här versionen.
