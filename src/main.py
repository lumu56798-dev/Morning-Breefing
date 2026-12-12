"""Erstellt das Morgen-Briefing.

  python src/main.py          # echter Lauf (braucht ANTHROPIC_API_KEY)
  python src/main.py --demo   # Testlauf mit Beispieldaten, ohne Internet und ohne KI
  python src/main.py --only-at 6   # bricht ab, wenn es in Berlin nicht 6 Uhr ist
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from config import MODEL, TIMEZONE
from render import render, render_archive_index

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "docs"  # GitHub Pages veröffentlicht diesen Ordner
DATA = ROOT / "data"


def load_demo():
    from fetch import Item
    from summarize import attach_sources

    fx = json.loads((ROOT / "tests" / "fixtures.json").read_text(encoding="utf-8"))
    items = [Item(**i) for i in fx["items"]]
    return attach_sources(fx["model_answer"], items), {"input_tokens": 0, "output_tokens": 0}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--only-at", type=int, default=None)
    args = ap.parse_args()

    now = datetime.now(ZoneInfo(TIMEZONE))
    if args.only_at is not None and now.hour != args.only_at:
        print(f"[info] In Berlin ist es {now:%H:%M}, kein Lauf.")
        return 0

    if args.demo:
        briefing, usage = load_demo()
    else:
        from fetch import fetch_all
        from summarize import summarize

        items = fetch_all()
        if not items:
            print("[error] Keine Meldungen abrufbar.")
            return 1
        briefing, usage = summarize(items)

    ref_day = now - timedelta(days=1)
    page = render(briefing, now, ref_day)

    (SITE / "archiv").mkdir(parents=True, exist_ok=True)
    (SITE / "index.html").write_text(page, encoding="utf-8")
    (SITE / "archiv" / f"{now:%Y-%m-%d}.html").write_text(
        page.replace('href="archiv/"', 'href="./"'), encoding="utf-8"
    )
    dates = [p.stem for p in (SITE / "archiv").glob("????-??-??.html")]
    (SITE / "archiv" / "index.html").write_text(render_archive_index(dates), encoding="utf-8")
    (SITE / "briefing.json").write_text(
        json.dumps({"date": f"{now:%Y-%m-%d}", **briefing}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # Token-Verbrauch protokollieren, damit du die Kosten im Blick hast.
    DATA.mkdir(exist_ok=True)
    log = DATA / "usage.csv"
    new = not log.exists()
    with log.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["datum", "modell", "input_tokens", "output_tokens"])
        w.writerow([f"{now:%Y-%m-%d}", "demo" if args.demo else MODEL,
                    usage["input_tokens"], usage["output_tokens"]])

    n = sum(len(s["items"]) for s in briefing["sections"])
    print(f"[ok] Briefing mit {n} Meldungen geschrieben. Tokens: {usage}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
