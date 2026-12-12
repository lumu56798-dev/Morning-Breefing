"""Schritt 3: Briefing als statische Web-Seite schreiben (für Handy und MacBook)."""

from __future__ import annotations

import html
from datetime import datetime

WEEKDAYS = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
MONTHS = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August",
          "September", "Oktober", "November", "Dezember"]

STYLE = """
:root{color-scheme:light dark;--bg:light-dark(#fff,#10191e);--ink:light-dark(#121212,#eef2f4);--mute:light-dark(#5b6670,#9fb0ba);--red:#e3120b;--slate:light-dark(#2e6f8e,#7fb6cf);--panel:light-dark(#e3ecf0,#172630);--rule:light-dark(#d5dde2,#2a3a44)}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,sans-serif;overflow-x:clip;padding:env(safe-area-inset-top) 0 env(safe-area-inset-bottom)}
h1,h2{font-family:"Source Serif 4",Georgia,serif;font-weight:600;line-height:1.05;margin:0}
a{color:var(--slate)}
.wrap{max-width:760px;margin:0 auto;padding:0 18px}
header{border-bottom:1px solid var(--rule);padding-bottom:22px}
.tab{display:inline-block;background:var(--red);color:#fff;font-weight:600;font-size:14px;padding:6px 12px}
h1{font-size:clamp(34px,7vw,50px);margin:18px 0 10px}
.meta{display:flex;flex-wrap:wrap;gap:6px 16px;color:var(--mute);font-size:14px}
.lead{font-size:17px;margin:16px 0 0}
section{padding:26px 0;border-bottom:1px solid var(--rule)}
h2{font-size:clamp(24px,4.5vw,30px);margin-bottom:12px}
ul{margin:0;padding:0;list-style:none}
li{padding:10px 0;border-top:1px solid var(--rule)}
li:first-child{border-top:0}
li b{display:block}
li small{color:var(--mute);font-size:13px;white-space:nowrap}
footer{color:var(--mute);font-size:13px;padding:24px 18px 40px}
"""


def _e(s: str) -> str:
    return html.escape(s or "", quote=True)


def render(briefing: dict, built_at: datetime, ref_day: datetime) -> str:
    day = f"{WEEKDAYS[ref_day.weekday()]}, der {ref_day.day}. {MONTHS[ref_day.month - 1]}"
    sections = []
    for sec in briefing["sections"]:
        lis = []
        for it in sec["items"]:
            links = " · ".join(
                f'<a href="{_e(s["url"])}">{_e(s["name"])}</a>' for s in it["sources"]
            )
            lis.append(f"<li><b>{_e(it['title'])}</b>{_e(it['text'])} <small>{links}</small></li>")
        sections.append(f"<section><h2>{_e(sec['name'])}</h2><ul>{''.join(lis)}</ul></section>")

    lead = f'<p class="lead"><strong>Das Wichtigste:</strong> {_e(briefing["lead"])}</p>' if briefing.get("lead") else ""
    return f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Briefing">
<meta name="robots" content="noindex">
<title>Morgen-Briefing</title>
<link href="https://fonts.googleapis.com/css2?family=Source+Serif+4:opsz,wght@8..60,600&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<style>{STYLE}</style>
</head>
<body>
<header><div class="wrap">
<span class="tab">Morgen-Briefing</span>
<h1>Guten Morgen. Das war {day}.</h1>
<div class="meta"><span>Erstellt {built_at:%d.%m.%Y, %H:%M} Uhr</span><span>Lesezeit ca. 2 Min.</span><span>Quellen: Tagesschau, Handelsblatt</span></div>
{lead}
</div></header>
<main class="wrap">{''.join(sections)}</main>
<footer class="wrap">Automatisch zusammengefasst aus Tagesschau und Handelsblatt. Jede Meldung verlinkt ihre Quelle. <a href="archiv/">Archiv</a></footer>
</body>
</html>
"""


def render_archive_index(dates: list[str]) -> str:
    rows = "".join(f'<li><a href="{d}.html">{d}</a></li>' for d in sorted(dates, reverse=True))
    return f"""<!DOCTYPE html><html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">
<title>Briefing-Archiv</title><style>{STYLE}</style></head>
<body><main class="wrap"><h1>Archiv</h1><ul>{rows}</ul><p><a href="../">Zum aktuellen Briefing</a></p></main></body></html>
"""
