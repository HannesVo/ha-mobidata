"""Generate matching English and German HA translation resources."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "mobidata"

LABELS = {
    "de": {
        "name": "Name der Auswahl", "location": "Suchmittelpunkt (Karte)",
        "radius": "Suchradius", "operator": "Betreiber enthält (optional)",
        "min_power": "Mindest-Anschlussleistung", "interval": "Abrufintervall",
        "source_max_age": "Maximales Alter der Quelldaten (0 = Altersprüfung aus)",
        "selected": "Ladepunkte", "new_search": "Suche ändern statt Auswahl speichern",
    },
    "en": {
        "name": "Selection name", "location": "Search centre (map)",
        "radius": "Search radius", "operator": "Operator contains (optional)",
        "min_power": "Minimum connector power", "interval": "Polling interval",
        "source_max_age": "Maximum source data age (0 = disable age check)",
        "selected": "Charge points", "new_search": "Change search instead of saving selection",
    },
}
ENTITIES = {
    "de": {
        "status": "Status", "status_reported": "Status gemeldet",
        "max_power": "Maximale Anschlussleistung", "occupancy": "Belegung",
        "observed_hours": "Beobachtete Zeit", "occupied_hours": "Beobachtete Belegtzeit",
        "free_hours": "Beobachtete Freizeiten", "sessions": "Beobachtete Belegungsbeginne",
        "free_count": "Freie Ladepunkte", "known_count": "Ladepunkte mit bekanntem Status",
        "last_fetch": "Letzter erfolgreicher Abruf", "free": "Verfügbar",
        "data_healthy": "Daten verfügbar",
    },
    "en": {
        "status": "Status", "status_reported": "Status reported",
        "max_power": "Maximum connector power", "occupancy": "Occupancy",
        "observed_hours": "Observed time", "occupied_hours": "Observed occupied time",
        "free_hours": "Observed free time", "sessions": "Observed occupancy starts",
        "free_count": "Available charge points", "known_count": "Charge points with known status",
        "last_fetch": "Last successful fetch", "free": "Available",
        "data_healthy": "Data available",
    },
}
STATES = {
    "de": {"available": "Frei", "charging": "Lädt", "occupied": "Besetzt", "reserved": "Reserviert",
           "blocked": "Blockiert", "outoforder": "Gestört", "inoperative": "Außer Betrieb",
           "planned": "Geplant", "removed": "Entfernt", "unknown": "Unbekannt", "static": "Keine Live-Daten"},
    "en": {"available": "Available", "charging": "Charging", "occupied": "Occupied", "reserved": "Reserved",
           "blocked": "Blocked", "outoforder": "Out of order", "inoperative": "Inoperative",
           "planned": "Planned", "removed": "Removed", "unknown": "Unknown", "static": "No live data"},
}

for lang in ("en", "de"):
    german = lang == "de"
    errors = {
        "cannot_connect": "Die API ist nicht erreichbar oder begrenzt die Abfragen. Später erneut versuchen oder Radius verkleinern." if german else "API unavailable or rate limited. Try later or reduce the radius.",
        "invalid_response": "Die API hat unerwartete Daten geliefert." if german else "The API returned unexpected data.",
        "no_results": "Keine neuen Ladepunkte gefunden. Radius vergrößern oder Filter ändern. Bereits konfigurierte Punkte werden nicht erneut angeboten." if german else "No new charge points found. Increase radius or change filters. Points already configured elsewhere are excluded.",
        "select_one": "Mindestens einen Ladepunkt auswählen." if german else "Select at least one charge point.",
        "too_many_selected": "Maximal 50 Ladepunkte pro Auswahl." if german else "Select at most 50 charge points.",
        "invalid_selection": "Die Auswahl ist ungültig. Bitte neu suchen." if german else "Invalid selection. Please search again.",
    }
    search = {
        "title": "Nahe Ladepunkte suchen" if german else "Find nearby charge points",
        "description": ("Der Suchpunkt ist mit deinem HA-Standort vorbelegt und auf der Karte verschiebbar. "
                        "Koordinaten und Suchfilter werden an MobiData BW übertragen. Kein API-Schlüssel erforderlich. "
                        "Anschlussleistung ist keine gemessene Live-Leistung."
                        if german else "The map defaults to your HA home location. Move the search centre as needed. "
                        "Coordinates and filters are sent to MobiData BW. No API key required. Connector power is not live power."),
        "data": {k: v for k, v in LABELS[lang].items() if k not in {"selected", "new_search"}},
    }
    choose = {
        "title": "Ladepunkte auswählen" if german else "Choose charge points",
        "description": "{count} Ladepunkte gefunden, nach Entfernung sortiert. Bis zu 50 Punkte auswählen. In den Optionen kannst du später erneut suchen und die Auswahl ändern." if german else "Found {count} charge points, sorted by distance. Select up to 50. Search again and change the selection later in Options.",
        "data": {k: LABELS[lang][k] for k in ("selected", "new_search")},
    }
    resources = {
        "title": "MobiData Ladepunkte" if german else "MobiData Charge Points",
        "config": {"step": {"user": search, "select": choose}, "error": errors,
                   "abort": {"already_configured": "Diese Auswahl ist bereits eingerichtet." if german else "This selection is already configured."}},
        "options": {"step": {"init": search, "select": choose}, "error": errors},
        "entity": {"sensor": {k: {"name": v} for k, v in ENTITIES[lang].items() if k not in {"free", "data_healthy"}},
                   "binary_sensor": {k: {"name": ENTITIES[lang][k]} for k in ("free", "data_healthy")}},
    }
    resources["entity"]["sensor"]["status"]["state"] = STATES[lang]
    path = ROOT / "translations" / f"{lang}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(resources, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if lang == "en":
        (ROOT / "strings.json").write_text(json.dumps(resources, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
