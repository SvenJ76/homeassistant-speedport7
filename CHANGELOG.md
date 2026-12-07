# Changelog

## 0.2.1 - 2026-12-07

- Schnellerer Start: Nach dem Laden ist der Verbindungsstatus sofort da,
  Leitungs- und Gerätedaten folgen im Hintergrund.

## 0.2.0 - 2026-12-07

### Behoben

- Einrichtung per IP-Adresse: Cookies des Routers werden jetzt auch dann
  angenommen. Vorher stürzte `getTDGContent` auf dem Router ab.
- Ein fehlerhafter Endpunkt legt nicht mehr die ganze Integration lahm.
- WLAN-Status: Der Router liefert einen Boolean statt Text.

### Hinzugefügt

- Neue Endpunkte: PPPoE, DSL-Leitung, Netzwerk, Telefonie, Firmware-Update.
- DSL-Sync, Bandbreite, CRC-/FEC-Fehler, LAN-Ports 1–4, Rufnummern und mehr.
- Adresse nachträglich änderbar, Diagnose-Download ohne persönliche Daten,
  englische Übersetzung.

### Entfernt

- „Ausfallschutz (LTE aktiv)“, „Uptime“ und „Letzter erfolgreicher Abruf“.

## 0.1.3 - 2026-09-04

- Sensoren für die Anzahl der WLAN-Geräte.

## 0.1.2 - 2026-09-04

- Fix: Zeitzone beim letzten Neustart.

## 0.1.1 - 2026-09-04

- Fix: Binärsensoren in eigene Plattform ausgelagert.

## 0.1.0 - 2026-09-04

- Erste öffentliche Version.
