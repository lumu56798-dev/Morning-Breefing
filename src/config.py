"""Zentrale Einstellungen. Alles, was du anpassen willst, steht hier."""

TIMEZONE = "Europe/Berlin"

# Sprachmodell: klein und günstig reicht für eine Zusammenfassung völlig.
MODEL = "claude-haiku-5-5"
MAX_OUTPUT_TOKENS = 1500

# Nur Meldungen der letzten X Stunden berücksichtigen ("Vortag").
LOOKBACK_HOURS = 26

# Quellen. Jede Meldung bekommt eine ID (z. B. T3, H7); die KI darf nur
# diese IDs als Quelle nennen, die Links setzt das Skript selbst ein.
TAGESSCHAU_ENDPOINTS = [
    # (Name, URL, max. Meldungen)
    ("Startseite", "https://www.tagesschau.de/api2u/homepage/", 30),
    ("Sport", "https://www.tagesschau.de/api2u/news/?ressort=sport", 8),
]

HANDELSBLATT_FEEDS = [
    ("Top-Themen", "https://www.handelsblatt.com/contentexport/feed/top-themen/", 25),
]

# Rubriken in der Reihenfolge, in der sie im Briefing erscheinen,
# mit der maximalen Anzahl Meldungen je Rubrik.
SECTIONS = [
    ("Weltpolitik", 4),
    ("Deutschland", 4),
    ("Wirtschaft & Märkte", 4),
    ("Sport & Gesellschaft", 3),
]

# Teaser werden gekürzt, damit die KI wenig lesen muss (= wenig Tokens).
TEASER_CHARS = 220

USER_AGENT = "MorgenCockpit/1.0 (private Nutzung)"
