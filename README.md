# Speedport 7 für Home Assistant

Inoffizielle Home-Assistant-Integration für den Telekom Speedport 7
(Arcadyan `DT-HGW01A-ARC`). Liest die lokale Status-API des Routers aus: ohne
Login, ohne Cloud, rein lesend.

Fork von [Eibelucas/homeassistant-speedport7](https://github.com/Eibelucas/homeassistant-speedport7),
ab Version 0.2.0 weitgehend neu geschrieben. Getestet mit Antworten der
Firmware 004.215.100.

## Installation

1. Im Marketplace (HACS) `https://github.com/SvenJ76/homeassistant-speedport7`
   als benutzerdefiniertes Repository der Kategorie **Integration** hinzufügen.
2. **Speedport 7** installieren und Home Assistant neu starten.
3. **Einstellungen > Geräte & Dienste > Integration hinzufügen > Speedport 7**
   und die Adresse des Routers eintragen, zum Beispiel `192.168.2.1`.

## Entitäten

| Gruppe | Abruf | Werte |
|---|---|---|
| Verbindung | 60 s (einstellbar) | Internet, DSL/Faser, PPPoE-Einwahl, letzter PPPoE-Fehler, letzte Einwahländerung, Telefonie, WLAN, WAN-IP |
| Leitung und LAN | 5 min | DSL-Sync, Bandbreite, CRC- und FEC-Fehler, LAN-Ports 1–4 mit Tempo, WLAN-Geräte |
| Gerät | 15 min | Firmware, Firmware-Update, letzter Neustart, Rufnummern (nur Anzahl) |

Standardmäßig deaktiviert: LAN gesamt, WAN-IPv6, IPv6-Präfix, Gateway, DNS,
SSID, WLAN-Kanäle, Einwahlknoten sowie Dämpfung und Pegel. Bei Dämpfung und
Pegel nennt der Router keine Einheit.

## Grenzen

- Keine Steuerung, keine Geräteliste, kein Datendurchsatz, keine Anrufliste.
- Ein Firmware-Update der Telekom kann die API jederzeit ändern. Fällt ein
  Endpunkt aus, werden nur dessen Entitäten nicht verfügbar.

## Technischer Hintergrund

Die Integration fragt `http://<router>/api/<Endpunkt>` nacheinander ab. Der
Endpunkt `getTDGContent` stürzt auf dem Router ab, wenn die Anfrage kein Cookie
enthält, und antwortet dann mit HTML und Status 200. aiohttp verwirft Cookies
von IP-Adressen; die Integration nutzt deshalb `CookieJar(unsafe=True)`.

## Tests

```shell
pip install pytest-homeassistant-custom-component
python -m pytest
```

## Haftungsausschluss

Weder von der Telekom noch von Arcadyan entwickelt oder unterstützt. Der Code
wurde mithilfe von KI erstellt. Nutzung auf eigene Gefahr.
