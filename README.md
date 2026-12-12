# Morgen-Cockpit

Jeden Morgen um ca. 6:30 Uhr ein 2-Minuten-Briefing aus Tagesschau und Handelsblatt:
Weltpolitik, Deutschland, Wirtschaft & Märkte, Sport & Gesellschaft. Jede Meldung verlinkt ihre Quelle.

## So funktioniert es

```
GitHub Actions (6:10 Uhr)
  1. fetch.py      Tagesschau-API + Handelsblatt-RSS abrufen   -> reiner Code, 0 Tokens
  2. summarize.py  EIN Aufruf an Claude Haiku mit Kurzzeilen   -> ca. 3.000 Tokens rein, 800 raus
  3. render.py     statische Seite nach docs/ schreiben
  4. git push      GitHub Pages veröffentlicht docs/
```

Die KI nennt Quellen nur als IDs (T3, H7). Die Links setzt das Skript selbst ein,
Meldungen ohne gültige Quelle werden verworfen. So kann kein Link erfunden werden.

## Einrichtung (einmalig, ca. 15 Minuten)

1. **API-Key holen:** Auf https://console.anthropic.com ein Konto anlegen, etwas Guthaben aufladen
   und unter "API Keys" einen Schlüssel erstellen.
2. **Repository anlegen:** Auf GitHub ein neues Repository erstellen (z. B. `morgen-cockpit`)
   und den Inhalt dieses Ordners hochladen.
3. **Key hinterlegen:** Repository > Settings > Secrets and variables > Actions >
   "New repository secret", Name `ANTHROPIC_API_KEY`, Wert = dein Schlüssel.
4. **Seite einschalten:** Settings > Pages > Source "Deploy from a branch",
   Branch `main`, Ordner `/docs`.
5. **Erster Lauf:** Actions > "Morgen-Briefing" > "Run workflow".
   Nach ca. 1 Minute steht das Briefing unter `https://<dein-name>.github.io/morgen-cockpit/`.
6. **Aufs Handy:** Die Adresse in Safari öffnen > Teilen > "Zum Home-Bildschirm".
   Auf dem MacBook als Lesezeichen speichern.

## Lokal testen

```bash
pip install -r requirements.txt
python src/main.py --demo                                # Beispieldaten, ohne Internet und ohne KI
ANTHROPIC_API_KEY=sk-... python src/main.py              # echter Lauf
```

## Anpassen

Alles Wichtige steht in `src/config.py`: Quellen, Rubriken, Anzahl Meldungen, Modell.
Den Stil des Briefings steuerst du über `SYSTEM_PROMPT` in `src/summarize.py`.
Der Token-Verbrauch je Tag wird in `data/usage.csv` protokolliert.

## Hinweise

- Bei einem öffentlichen Repository ist auch die Seite öffentlich (aber nicht in Suchmaschinen).
  Für Nachrichten ist das unkritisch. Für die geplanten To-dos braucht es später einen Login.
- GitHub-Zeitpläne können sich um einige Minuten verzögern.
- Die Feeds sind für die private Nutzung gedacht.

## Nächste Ausbaustufe

To-dos und Gantt-Ansicht: Datenbank mit Login (z. B. Supabase) und Hosting mit Zugangsschutz (z. B. Vercel).
Der Morgen-Job liest dann zusätzlich die Aufgaben des Tages und schreibt sie ins Briefing.
