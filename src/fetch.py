"""Schritt 1: Nachrichten abrufen. Reiner Code, keine KI, keine Tokens."""

from __future__ import annotations

import html
import re
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

import feedparser
import requests

from config import (
    LOOKBACK_HOURS,
    RSS_FEEDS,
    TAGESSCHAU_ENDPOINTS,
    TEASER_CHARS,
    USER_AGENT,
)


@dataclass
class Item:
    id: str
    source: str  # z. B. "Tagesschau", "Handelsblatt", "deutsche-startups.de"
    channel: str  # z. B. "ausland", "Top-Themen"
    title: str
    teaser: str
    url: str
    published: str  # ISO-Zeitstempel

    def to_dict(self) -> dict:
        return asdict(self)


def _clean(text: str | None) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    text = re.sub(r"\s+", " ", text).strip()
    return text[:TEASER_CHARS]


def _parse_date(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        pass
    try:
        return parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None


def _recent(dt: datetime | None, now: datetime) -> bool:
    # Ohne Datum lieber behalten; die Feeds sind ohnehin aktuell.
    if dt is None:
        return True
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return now - dt <= timedelta(hours=LOOKBACK_HOURS)


def fetch_tagesschau(session: requests.Session, now: datetime) -> list[Item]:
    items: list[Item] = []
    seen: set[str] = set()
    for channel, url, limit in TAGESSCHAU_ENDPOINTS:
        try:
            data = session.get(url, timeout=20).json()
        except Exception as exc:  # Quelle fällt aus -> Briefing trotzdem bauen
            print(f"[warn] Tagesschau {channel}: {exc}")
            continue
        count = 0
        for n in data.get("news", []):
            link = n.get("shareURL") or n.get("detailsweb")
            title = n.get("title")
            if not link or not title or link in seen:
                continue
            if n.get("type") == "video":
                continue
            dt = _parse_date(n.get("date"))
            if not _recent(dt, now):
                continue
            seen.add(link)
            topline = n.get("topline") or ""
            items.append(
                Item(
                    id="",
                    source="Tagesschau",
                    channel=n.get("ressort") or channel,
                    title=f"{topline}: {title}" if topline else title,
                    teaser=_clean(n.get("firstSentence")),
                    url=link,
                    published=dt.isoformat() if dt else "",
                )
            )
            count += 1
            if count >= limit:
                break
    return items


def fetch_rss(session: requests.Session, now: datetime) -> list[Item]:
    items: list[Item] = []
    counters: dict[str, int] = {}
    for source, channel, url, limit, prefix in RSS_FEEDS:
        try:
            resp = session.get(url, timeout=20)
            resp.raise_for_status()
            feed = feedparser.parse(resp.content)
        except Exception as exc:  # eine Quelle fällt aus -> Rest läuft weiter
            print(f"[warn] {source}: {exc}")
            continue
        n = 0
        for e in feed.entries[:limit]:
            if not e.get("link") or not e.get("title"):
                continue
            dt = _parse_date(e.get("published") or e.get("updated"))
            if not _recent(dt, now):
                continue
            counters[prefix] = counters.get(prefix, 0) + 1
            n += 1
            items.append(
                Item(
                    id=f"{prefix}{counters[prefix]}",
                    source=source,
                    channel=channel,
                    title=_clean(e.get("title")),
                    teaser=_clean(e.get("summary")),
                    url=e["link"],
                    published=dt.isoformat() if dt else "",
                )
            )
        print(f"[info] {source}: {n} Meldungen")
    return items


def fetch_all(now: datetime | None = None) -> list[Item]:
    now = now or datetime.now(timezone.utc)
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    ts = fetch_tagesschau(session, now)
    rss = fetch_rss(session, now)
    for i, it in enumerate(ts, 1):
        it.id = f"T{i}"
    print(f"[info] Tagesschau: {len(ts)} Meldungen")
    return ts + rss
