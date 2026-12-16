# Verifikation 0.1.0 – 16.12.2026

- Python 3.14.2, Home Assistant 2026.12.2 in einer isolierten lokalen virtuellen Umgebung.
- `python -m pytest -q`: **22 Tests erfolgreich**. Eine DeprecationWarning stammt aus der HTTP-Serverklasse von Home Assistant.
- `ruff check .`: ohne Befund.
- `compileall` für die Integrationsmodule: erfolgreich.
- `scripts/live_probe.py` gegen die echte MobiData-API: GUI-Suchabfrage (Standort/Betreiber), Standortdetails und EVSE-Abfragen erfolgreich; vier Ladepunkte gefunden, Anschlussleistung und Lizenzdaten normalisiert.
- GUI-Schemata und der Einrichtungs-/Optionsablauf werden mit den echten HA-Klassen getestet. Netzwerk und Dateispeicher sind dabei isoliert. Es wurde kein Test durch Ersetzen der HA-Klassen mit vereinfachten Nachbauten durchgeführt.
- Regressionstests decken OCPI-3.0-Gruppierung, ältere flache Gruppierung, geänderte EVSE-ID bei stabiler ursprünglicher Kennung, Quellenfrische, fehlende Ladepunkte, unbekannte Zustände, HTTP-Fehler, Pagination, fremde Pagination-Hosts, 429/Retry-After sowie Beobachtungszähler bei Ausfall und Neustart ab.

## Produktive GUI-Prüfung

- Über das veröffentlichte GitHub-Repository im HA-Marketplace als benutzerdefinierte Integration installiert.
- Suche mit Mittelpunkt 48.109 / 11.537, Radius 100 m, Betreiber SWM erfolgreich; alle vier Ladepunkte CO_4896 bis CO_4899 eingerichtet, 300 Sekunden Abrufintervall.
- Optionsdialog erfolgreich benutzt und Auswahl erweitert; 5 Geräte und 40 Entitäten vorhanden. Status, Anbieterzeitstempel, numerische Koordinaten und Datenverfügbarkeit live geprüft.
- Vorhandene kompakte Dashboardkarten auf neue Status-, Abruf- und Datenverfügbarkeitsentitäten umgestellt und visuell geprüft. Alte REST-Konfiguration bleibt zunächst als Rückfallmöglichkeit bestehen.
- GitHub-CI-Tests gegen HA 2026.1.0 und 2026.12.2 erfolgreich.

## Noch nicht durchgeführt

- Aufnahme in den HACS-Standardkatalog oder HA Core wurde nicht beantragt. Installation über ein benutzerdefiniertes Repository ist möglich.
- Längere mehrtägige Beobachtung, echte Datenquellenausfälle und Langzeitstatistik über Monatsgrenzen wurden nicht im Produktivsystem erprobt. Die Berechnungs- und Ausfallregeln sind automatisiert getestet.
