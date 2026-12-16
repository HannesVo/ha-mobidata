# Verifikation 0.1.0 – 16.12.2026

- Python 3.14.2, Home Assistant 2026.12.2 in einer isolierten lokalen virtuellen Umgebung.
- `python -m pytest -q`: **22 Tests erfolgreich**. Eine DeprecationWarning stammt aus der HTTP-Serverklasse von Home Assistant.
- `ruff check .`: ohne Befund.
- `compileall` für die Integrationsmodule: erfolgreich.
- `scripts/live_probe.py` gegen die echte MobiData-API: GUI-Suchabfrage (Standort/Betreiber), Standortdetails und EVSE-Abfragen erfolgreich; vier Ladepunkte gefunden, Anschlussleistung und Lizenzdaten normalisiert.
- GUI-Schemata und der Einrichtungs-/Optionsablauf werden mit den echten HA-Klassen getestet. Netzwerk und Dateispeicher sind dabei isoliert. Es wurde kein Test durch Ersetzen der HA-Klassen mit vereinfachten Nachbauten durchgeführt.
- Regressionstests decken OCPI-3.0-Gruppierung, ältere flache Gruppierung, geänderte EVSE-ID bei stabiler ursprünglicher Kennung, Quellenfrische, fehlende Ladepunkte, unbekannte Zustände, HTTP-Fehler, Pagination, fremde Pagination-Hosts, 429/Retry-After sowie Beobachtungszähler bei Ausfall und Neustart ab.

## Noch nicht durchgeführt

- Die Integration ist noch nicht in der laufenden Home-Assistant-Installation installiert. Die bestehenden REST-Sensoren und das Dashboard wurden nicht verändert.
- Die GUI wurde als HA-Konfigurationsablauf getestet, aber noch nicht visuell im Browser einer laufenden HA-Installation durchgeklickt.
- Der CI-Job für die minimale Version HA 2026.1.0 ist vorbereitet, lokal wurde nur HA 2026.12.2 ausgeführt. Der Kompatibilitätspfad für `voluptuous` vor der Umstellung auf `probatio` ist vorhanden.
- Veröffentlichung in einem GitHub-Repository und Aufnahme in HACS/Core sind nicht erfolgt. Das Repository-Layout ist für eine benutzerdefinierte HACS-Integration vorbereitet.
- Längere mehrtägige Beobachtung, echte Datenquellenausfälle und Langzeitstatistik über Monatsgrenzen wurden nicht im Produktivsystem erprobt. Die Berechnungs- und Ausfallregeln sind automatisiert getestet.
