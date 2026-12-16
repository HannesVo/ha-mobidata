# MobiData Ladepunkte für Home Assistant

[![In HACS öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=HannesVo&repository=ha-mobidata&category=integration)
[![Integration einrichten](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=mobidata)

Zuerst über **HACS** installieren, danach mit **Integration einrichten** den GUI-Dialog öffnen. Falls HA einen Neustart verlangt, diesen vorher durchführen.

[![HACS](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=HannesVo&repository=ha-mobidata&category=integration)
[![Tests](https://github.com/HannesVo/ha-mobidata/actions/workflows/tests.yml/badge.svg)](https://github.com/HannesVo/ha-mobidata/actions/workflows/tests.yml)
[![Validation](https://github.com/HannesVo/ha-mobidata/actions/workflows/validate.yml/badge.svg)](https://github.com/HannesVo/ha-mobidata/actions/workflows/validate.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**English:** Independent Home Assistant custom integration for public charging stations using the open MobiData BW / OCPDB API. Discover nearby charge points with a map-based GUI, choose which EVSEs to monitor, show status on HA maps and record observed occupancy statistics. No API key. [English quick start](README.en.md) · [Data/API licences](DATA_LICENSES.md).

Unabhängige Custom Integration für öffentliche Ladepunkte aus MobiData BW / Open ChargePoint DataBase (OCPDB). Ohne API-Schlüssel. Einrichtung und spätere Änderungen erfolgen vollständig über die Home-Assistant-Oberfläche. Nicht mit MobiData BW oder den Ladepunktbetreibern verbunden.

## Einrichtung mit Suche und Karte

**HACS (empfohlen):** Unter HACS → Benutzerdefinierte Repositories `https://github.com/HannesVo/ha-mobidata` als **Integration** hinzufügen, herunterladen und Home Assistant neu starten. Anschließend den Einrichtungsdialog unten öffnen. Alternativ manuell installieren:

1. `custom_components/mobidata` nach `/config/custom_components/mobidata` kopieren. Home Assistant neu starten.
2. **Einstellungen → Geräte & Dienste → Integration hinzufügen → MobiData Ladepunkte**.
3. Der Suchmittelpunkt ist auf der Karte mit dem HA-Standort vorbelegt. Punkt verschieben bzw. Koordinaten einstellen, Radius wählen (100 m bis 20 km). Optional nach Betreiber und Mindest-Anschlussleistung filtern. Standard: 1 km und Abruf alle 300 Sekunden.
4. Die Trefferliste ist nach Entfernung sortiert und zeigt Adresse, Betreiber, Kennung, Anschlussleistung und Status. Gewünschte Ladepunkte auswählen (maximal 50 je Auswahl).
5. Unter **Optionen** erneut suchen, Radius und Filter verändern und Punkte hinzufügen oder abwählen. Bisher ausgewählte Punkte bleiben auch außerhalb eines neuen Suchradius auswählbar. Bereits in anderen Integrationseinträgen verwendete Punkte werden nicht erneut angeboten.

Der Suchpunkt und Suchfilter werden an MobiData BW übertragen. Es werden weder Fahrzeugdaten noch Nutzerkonten benötigt. Die Kartendarstellung stammt aus dem HA-Standortselektor und kann dessen Kartendienste verwenden. Bei Verwendung der integrierten Adresssuche sendet der HA-Standortselektor die Suchanfrage direkt an OpenStreetMap; dessen Datenschutzhinweis wird im Dialog angezeigt.

**Schöttlstraße zum Ausprobieren:** Mittelpunkt 48.109 / 11.537, Radius 100 m, Betreiber `SWM`. Die vier ursprünglichen Kennungen sind `CO_4896` bis `CO_4899`. Treffer aus dem Bundesnetzagentur-Register ohne Live-Status werden nicht angeboten.

## Entitäten

Je ausgewähltem Ladepunkt wird ein Gerät mit folgenden Entitäten angelegt:

| Entität | Verwendung |
| --- | --- |
| Status | Frei, lädt, besetzt, reserviert, blockiert, gestört usw.; interne Zustände sind englische OCPI-Werte |
| Verfügbar | Binärsensor: nur bei bekanntem `AVAILABLE` eingeschaltet |
| Status gemeldet | Zeitstempel `status_last_updated` des Anbieters |
| Maximale Anschlussleistung | kW des leistungsstärksten Anschlusses; keine momentane Ladeleistung |
| Belegung | 0 % frei / 100 % lädt oder besetzt; unbekannte oder gestörte Zustände liefern keine Zahl |
| Beobachtete Zeit | Kumulierte gültige Beobachtungszeit in Stunden |
| Beobachtete Belegtzeit | Kumulierte beobachtete belegte Zeit in Stunden |
| Beobachtete Freizeiten | Kumulierte beobachtete freie Zeit in Stunden |
| Beobachtete Belegungsbeginne | Erkannte Übergänge von frei nach lädt/besetzt |

Je Auswahl zusätzlich: freie Ladepunkte, Ladepunkte mit bekanntem Status, letzter erfolgreicher API-Abruf und Datenverfügbarkeit. Freie Ladepunkte wird bei unvollständigen Daten **nicht verfügbar**, statt ein irreführendes Null-Ergebnis auszugeben. Der Diagnose-Binärsensor bleibt als aus erkennbar, wenn die API ausfällt.

Die eindeutige Entitätskennung besteht aus Quelle und `original_uid`; Formatänderungen der öffentlichen EVSE-ID verändern sie nicht. Geräte- und Entity-Namen können in HA umbenannt werden. Bestehende ausgewählte Punkte behalten ihre Entitätskennung beim Ändern der Optionen.

## Auf der normalen HA-Karte anzeigen

Die Statussensoren enthalten numerische `latitude`- und `longitude`-Attribute. Sie lassen sich direkt in die eingebaute **Kartenkarte** aufnehmen. Beispiel, mit den tatsächlich vergebenen Entity-IDs ersetzen:

```yaml
type: map
auto_fit: true
cluster: false
entities:
  - entity: sensor.DEIN_LADEPUNKT_status
    label_mode: state
```

Ein Tipp auf einen Marker öffnet die Entitätsinformationen samt Zustand und Verlauf. Ladepunkte desselben Standorts können identische Koordinaten besitzen und sich deshalb überdecken; die Integration erfindet keine abweichenden GPS-Positionen. Für die Übersicht bieten sich ergänzend die kompakten Statuskarten oder ein Standort-Zähler an.

## Statistik und Aufbewahrung

Die Zustände werden vom HA-Recorder aufgezeichnet, sofern die Entitäten nicht ausgeschlossen sind. Die numerische Belegung besitzt `state_class: measurement`; ihre Langzeitstatistik ist ein Mittelwert der HA-Messwerte, keine exakte zeitgewichtete Ladequote. Die kumulierten Beobachtungszähler besitzen `total_increasing` und eignen sich für langfristige Summen. Sie werden bei jedem erfolgreichen Poll in HA `.storage/mobidata.<entry_id>.totals` gespeichert und nach Neustarts fortgesetzt.

Für Tages-/Monatswerte können unter **Helfer → Verbrauchszähler (Utility Meter)** Zähler für beobachtete Zeit, Belegtzeit und Freizeiten eingerichtet werden. Für eine belastbare Tagesquote gilt:

`Belegungsquote = tägliche beobachtete Belegtzeit / tägliche beobachtete Zeit × 100`

Die beobachtete Zeit als Nenner verhindert, dass Datenlücken zu vermeintlich freien Stunden werden. Ein Tag mit wenigen gültigen Beobachtungen ist entsprechend nur schwach abgedeckt. Alternativ kann **History Stats** belegte Zeit aus den Statussensoren berechnen; dessen Fenster ist durch die Recorder-Aufbewahrung begrenzt. Bereits vergangene Daten vor Einrichtung werden nicht aus OCPDB nachgeladen.

### Grenzen der Messung

- Ein Abruf alle fünf Minuten kann kurze Statuswechsel übersehen. Ein erkannter Wechsel wird beim Abruf wirksam; das davorliegende Beobachtungsintervall zählt zum zuvor beobachteten Zustand.
- Bei unbekannten Daten, Quellenfehlern, API-Ausfällen, Neustarts und Abständen über zwei Abrufintervalle wird die Beobachtung unterbrochen. Es wird keine Ausfallzeit nachgetragen. Der erste Zustand nach einer Lücke zählt nicht als neuer Belegungsbeginn.
- Statuszeitstempel sind Meldungen des Anbieters und kein garantierter Lade-/Parkbeginn. Ein alter unveränderter Statuszeitstempel allein macht einen Ladepunkt nicht ungültig. Die Quellenfrische wird über `realtime_data_updated_at` der Quelle geprüft (Standard maximal 60 Minuten, konfigurierbar; 0 deaktiviert nur die Altersprüfung).
- Aus dem technischen Status lassen sich weder zugeparkte Plätze ohne Anschluss noch aktuelle kW, Ladefortschritt oder ein baldiges Ladeende sicher ableiten.

## API-Nutzung und Lizenzen

Die Integration verwendet die empfohlenen **OCPI-3.0-Endpunkte**. Standort-/Anschlussdaten werden beim Laden und täglich aktualisiert; im Normalbetrieb werden nur EVSE-Daten der ausgewählten Standorte sowie Quellenstatus abgefragt. Pagination erfolgt nacheinander, Abfragen sind zeitlich begrenzt, und bei HTTP 429 wird `Retry-After` mit einer Wartezeit von mindestens 60 Sekunden berücksichtigt. Der `User-Agent` identifiziert die Integration. Kein Download des gesamten Deutschlandbestands.

Die Software steht unter MIT. Die **Daten** haben eigene, quellenabhängige Lizenzen. Die Integration übernimmt Lizenzcode, Lizenzlink, Bereitsteller und Quelllink aus `/api/public/v1/sources` in die Statusattribute. Für die e-clearing.net-Daten der Schöttlstraße meldet MobiData CC0. Andere Quellen verwenden beispielsweise CC BY 4.0; fehlende Lizenzmetadaten sind keine pauschale CC0-Freigabe. Bei Weiterveröffentlichungen die konkreten Quellenhinweise beachten.

Quellenvermerk: Daten von MobiData BW / NVBW, Open ChargePoint DataBase, https://api.mobidata-bw.de/. Quellspezifische Hinweise siehe Statusattribute. Auswertungen und deutsche Statusdarstellung sind durch diese Integration bearbeitet.

- [MobiData API und Nutzungsinformationen](https://api.mobidata-bw.de/)
- [API-Dokumentation](https://api.mobidata-bw.de/ocpdb/documentation/public.html)
- [Quellen und Lizenzen](https://api.mobidata-bw.de/ocpdb/api/public/v1/sources)
- [Empfohlene Abfragestrategien](https://github.com/binary-butterfly/ocpdb/blob/main/docs/access_strategies.md)
- [HA-Kartenkarte](https://www.home-assistant.io/dashboards/map/)
- [History Stats](https://www.home-assistant.io/integrations/history_stats/)

## HACS und Migration

Das Repository unterstützt HACS als benutzerdefiniertes Repository (`hacs.json`, Domain `mobidata`). Es ist nicht automatisch im HACS-Standardkatalog und nicht als HA-Core-Integration veröffentlicht. Updates erfolgen über HACS; alternativ den Integrationsordner manuell ersetzen und Home Assistant neu starten. Nur eine Integrationsdomain wird ausgeliefert.

Die bisherige Schöttlstraße-REST-Konfiguration und das vorhandene Dashboard werden nicht automatisch verändert. Nach erfolgreicher Einrichtung können beide eine Zeit parallel geprüft werden; dann alte REST-Sensoren entfernen und Dashboard-Referenzen auf die neuen Statussensoren umstellen. Alte Recorder-Historie wird nicht automatisch in neue Entitätskennungen umgeschrieben.

**Entfernen:** Den Integrationseintrag unter Geräte & Dienste löschen. Dabei werden dessen lokale Beobachtungszähler entfernt. Anschließend bei Bedarf die Integration in HACS deinstallieren und HA neu starten. Recorder-Aufbewahrung wird unabhängig von HA verwaltet. [Fehler melden](https://github.com/HannesVo/ha-mobidata/issues) · [Mitwirken](CONTRIBUTING.md) · [Sicherheit](SECURITY.md) · [API-/Datenlizenzen](DATA_LICENSES.md).

## Entwicklung

Tests gegen die unter `tests/fixtures` gespeicherten öffentlichen Originaldaten vom 16.12.2026:

```sh
python scripts/build_translations.py
python -m pytest -q
ruff check .
```

Die GUI- und Entitätstests benötigen eine passende Home-Assistant-Python-Umgebung; reine Modelltests laufen mit `python -m unittest discover -s tests -p test_models.py -v` ohne HA-Installation. `scripts/live_probe.py` prüft die Suche, Detail- und Status-Endpunkte live, ohne eine HA-Installation zu verändern.
