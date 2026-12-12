"""Schritt 3: Briefing als statische Web-Seite schreiben (für Handy und MacBook).

Layout im Dashboard-Stil: dunkle Seitenleiste, helle Fläche, je Rubrik eine
Spalte mit Karten. Die erste Karte jeder Rubrik ist farbig hervorgehoben.
"""

from __future__ import annotations

import html
import re
from datetime import datetime
from zoneinfo import ZoneInfo

from config import TIMEZONE

WEEKDAYS = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
MONTHS = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August",
          "September", "Oktober", "November", "Dezember"]

# Farbe der hervorgehobenen Karte je Rubrik (hell, dunkel)
TINTS = {
    "Weltpolitik": ("#dcf0f7", "#163440"),
    "Deutschland": ("#fbe1e1", "#3d1f22"),
    "Wirtschaft & Märkte": ("#fcebd4", "#3b2c17"),
    "Startup-Szene": ("#e9e3fb", "#2a2444"),
    "Sport & Gesellschaft": ("#dff2e4", "#1a3324"),
}
ICONS = {  # schlichte Linien-Icons für die Seitenleiste
    "Weltpolitik": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>',
    "Deutschland": '<path d="M4 20V9l8-5 8 5v11M9 20v-6h6v6"/>',
    "Wirtschaft & Märkte": '<path d="M4 19h16M6 15l4-4 3 3 5-6"/>',
    "Startup-Szene": '<path d="M12 3c3 2 5 5 5 9l-2 3H9l-2-3c0-4 2-7 5-9zM10 18l2 3 2-3"/>',
    "Sport & Gesellschaft": '<circle cx="12" cy="12" r="9"/><path d="M12 7l4 3-1.5 5h-5L8 10z"/>',
}
CHANNELS = {
    "ausland": "Ausland", "inland": "Inland", "wirtschaft": "Wirtschaft", "sport": "Sport",
    "wissen": "Wissen", "investigativ": "Investigativ", "Startseite": "Top-Thema",
    "Top-Themen": "Wirtschaft", "Startups": "Startups",
}

STYLE = """
:root{color-scheme:light dark;--bg:light-dark(#f3f4f6,#0e1013);--card:light-dark(#fff,#181b20);--col:light-dark(#f9fafb,#13161a);--ink:light-dark(#15171a,#eceef1);--mute:light-dark(#6b7280,#9aa1ab);--line:light-dark(#e7e9ed,#262a31);--chip:light-dark(#eef0f3,#23272e);--side:#1b1c1f;--link:light-dark(#2563a8,#8db8e8)}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 "Plus Jakarta Sans",system-ui,sans-serif;overflow-x:clip}
a{color:inherit}
.app{display:grid;grid-template-columns:240px minmax(0,1fr);min-height:100vh}
aside{background:var(--side);color:#e8e8ea;padding:28px 16px;position:sticky;top:0;height:100vh;display:flex;flex-direction:column;gap:28px}
.brand{font:600 22px/1.1 "Source Serif 4",Georgia,serif;padding:0 10px;color:#fff}
.brand small{display:block;font:500 12px/1.4 "Plus Jakarta Sans",sans-serif;color:#9a9ba1;margin-top:6px}
nav{display:flex;flex-direction:column;gap:4px}
nav a{display:flex;align-items:center;gap:12px;padding:10px 12px;border-radius:10px;text-decoration:none;color:#c9cad0;font-size:14px}
nav a:hover,nav a:focus-visible{background:#2b2c31;color:#fff;outline:none}
nav a.first{background:#2b2c31;color:#fff}
nav svg{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round;flex:none}
nav b{margin-left:auto;font-weight:500;color:#8e8f95;font-size:12px}
.foot{margin-top:auto;background:#26272c;border-radius:14px;padding:14px;font-size:13px;color:#b9bac0}
.foot a{color:#fff;font-weight:600;text-decoration:none}
main{padding:22px clamp(14px,3vw,32px) 48px}
.top{display:flex;flex-wrap:wrap;align-items:center;gap:14px;justify-content:space-between;margin-bottom:20px}
.hello small{display:block;color:var(--mute);font-size:13px}
.hello strong{font-size:clamp(20px,3vw,26px);font-weight:700;letter-spacing:-.01em}
.pills{display:flex;gap:8px;flex-wrap:wrap}
.pill{background:var(--card);border:1px solid var(--line);border-radius:999px;padding:8px 14px;font-size:13px;color:var(--mute)}
.pill.dark{background:#111;color:#fff;border-color:#111;text-decoration:none;font-weight:600}
.lead{background:var(--side);color:#f2f2f4;border-radius:18px;padding:20px 22px;margin-bottom:22px;font-size:16px}
.lead span{display:block;font-size:12px;color:#a3a4aa;font-weight:600;margin-bottom:6px}
.board{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:16px;align-items:start}
.col{background:var(--col);border:1px solid var(--line);border-radius:18px;padding:12px;scroll-margin-top:16px}
.col h2{font-size:15px;font-weight:700;text-align:center;margin:4px 0 12px}
.col h2 em{font-style:normal;color:var(--mute);font-weight:500}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px;margin-top:10px}
.card:first-of-type{margin-top:0}
.card.hi{border-color:transparent}
.row{display:flex;align-items:center;justify-content:space-between;gap:8px;font-size:12px;color:var(--mute)}
.chip{background:var(--chip);border-radius:999px;padding:3px 10px;font-weight:600;color:var(--ink);opacity:.8}
.card.hi .chip{background:rgba(255,255,255,.55)}
.card h3{font-size:16.5px;line-height:1.3;margin:10px 0 6px;font-weight:700;letter-spacing:-.005em}
.card p{margin:0;color:var(--mute);font-size:14px}
.card.hi p{color:var(--ink);opacity:.78}
.src{display:flex;flex-wrap:wrap;gap:6px;margin-top:12px;padding-top:10px;border-top:1px solid var(--line)}
.card.hi .src{border-color:rgba(0,0,0,.08)}
.src a{font-size:12.5px;font-weight:600;color:var(--link);text-decoration:none;padding:4px 0}
.src a:hover,.src a:focus-visible{text-decoration:underline}
.mtop{display:none}
@media (max-width:900px){
 .app{display:block}aside{display:none}
 .mtop{display:block;background:var(--side);color:#fff;padding:18px 16px 12px;position:sticky;top:0;z-index:2}
 .mtop .brand{padding:0;font-size:20px}
 .mtop nav{flex-direction:row;overflow-x:auto;gap:6px;margin:12px -16px 0;padding:0 16px;scrollbar-width:none}
 .mtop nav a{flex:none;padding:7px 12px;background:#2b2c31;font-size:13px}
 .mtop nav svg{display:none}
 .board{grid-template-columns:minmax(0,1fr)}
 .col{scroll-margin-top:120px}
}
"""


def _e(s: str) -> str:
    return html.escape(s or "", quote=True)


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower().replace("ä", "ae").replace("ü", "ue")).strip("-")


def _time(iso: str) -> str:
    try:
        return datetime.fromisoformat(iso).astimezone(ZoneInfo(TIMEZONE)).strftime("%H:%M")
    except (ValueError, TypeError):
        return ""


def _card(it: dict, tint: tuple[str, str] | None) -> str:
    style = f' style="background:light-dark({tint[0]},{tint[1]})"' if tint else ""
    cls = "card hi" if tint else "card"
    chip = CHANNELS.get(it.get("channel", ""), it.get("channel", "") or "Meldung")
    links = "".join(
        f'<a href="{_e(s["url"])}" target="_blank" rel="noopener">{_e(s["name"])} ↗</a>'
        for s in it["sources"]
    )
    t = _time(it.get("published", ""))
    return (
        f'<article class="{cls}"{style}><div class="row"><span class="chip">{_e(chip)}</span>'
        f'<span>{_e(t + " Uhr" if t else "")}</span></div>'
        f"<h3>{_e(it['title'])}</h3><p>{_e(it['text'])}</p>"
        f'<div class="src">{links}</div></article>'
    )


def render(briefing: dict, built_at: datetime, ref_day: datetime) -> str:
    day = f"{WEEKDAYS[ref_day.weekday()]}, {ref_day.day}. {MONTHS[ref_day.month - 1]}"
    secs = briefing["sections"]

    nav = "".join(
        f'<a href="#{_slug(s["name"])}"{" class=first" if i == 0 else ""}>'
        f'<svg viewBox="0 0 24 24">{ICONS.get(s["name"], "")}</svg>{_e(s["name"])}'
        f'<b>{len(s["items"])}</b></a>'
        for i, s in enumerate(secs)
    )
    cols = "".join(
        f'<section class="col" id="{_slug(s["name"])}"><h2>{_e(s["name"])} <em>({len(s["items"])})</em></h2>'
        + "".join(_card(it, TINTS.get(s["name"], TINTS["Weltpolitik"]) if j == 0 else None)
                  for j, it in enumerate(s["items"]))
        + "</section>"
        for s in secs
    )
    lead = (f'<div class="lead"><span>Das Wichtigste in Kürze</span>{_e(briefing["lead"])}</div>'
            if briefing.get("lead") else "")
    n = sum(len(s["items"]) for s in secs)

    return f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Briefing">
<meta name="theme-color" content="#1b1c1f">
<meta name="robots" content="noindex">
<title>Morgen-Briefing</title>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&family=Source+Serif+4:opsz,wght@8..60,600&display=swap" rel="stylesheet">
<style>{STYLE}</style>
</head>
<body>
<div class="mtop"><div class="brand">Morgen-Briefing</div><nav>{nav}</nav></div>
<div class="app">
<aside>
<div class="brand">Morgen-Briefing<small>Tagesschau · Handelsblatt · Startup-Presse</small></div>
<nav>{nav}</nav>
<div class="foot">Erstellt {built_at:%d.%m.%Y}, {built_at:%H:%M} Uhr<br><a href="archiv/">Zum Archiv →</a></div>
</aside>
<main>
<div class="top">
<div class="hello"><small>Guten Morgen. Das war</small><strong>{day}</strong></div>
<div class="pills"><span class="pill">{n} Meldungen · ca. 2 Min.</span><a class="pill dark" href="archiv/">Archiv</a></div>
</div>
{lead}
<div class="board">{cols}</div>
</main>
</div>
</body>
</html>
"""


def render_archive_index(dates: list[str]) -> str:
    rows = "".join(
        f'<article class="card"><h3><a href="{d}.html">{d}</a></h3></article>'
        for d in sorted(dates, reverse=True)
    )
    return f"""<!DOCTYPE html><html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">
<title>Briefing-Archiv</title>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700&display=swap" rel="stylesheet">
<style>{STYLE}</style></head>
<body><main style="max-width:640px;margin:0 auto"><div class="top"><div class="hello"><small>Morgen-Briefing</small><strong>Archiv</strong></div>
<a class="pill dark" href="../">Aktuelles Briefing</a></div><div class="col">{rows}</div></main></body></html>
"""
