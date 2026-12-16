"""Constants for the independent MobiData charging integration."""

DOMAIN = "mobidata"
NAME = "MobiData Ladepunkte"
VERSION = "0.1.0"
BASE_URL = "https://api.mobidata-bw.de/ocpdb"
DEFAULT_INTERVAL = 300
DEFAULT_RADIUS = 1000
DEFAULT_SOURCE_AGE = 60
PLATFORMS = ["sensor", "binary_sensor"]
STATUSES = [
    "available", "charging", "occupied", "reserved", "blocked", "outoforder",
    "inoperative", "planned", "removed", "unknown", "static",
]
KNOWN_STATUSES = set(STATUSES) - {"unknown", "static", "planned", "removed"}
ATTRIBUTION = "Daten: MobiData BW / NVBW, OCPDB; siehe Quellenlizenz"
