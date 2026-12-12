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
    HANDELSBLATT_FEEDS,
    LOOKBACK_HOURS,
    TAGESSCHAU_ENDPOINTS,
    TEASER_CHARS,
    USER_AGENT,
)


@dataclass
class Item:
    id: str
    source: str  # "Tagesschau" oder "Handelsblatt"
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


def fetch_handelsblatt(session: requests.Session, now: datetime) -> list[Item]:
    items: list[Item] = []
    for channel, url, limit in HANDELSBLATT_FEEDS:
        try:
            raw = session.get(url, timeout=20).content
            feed = feedparser.parse(raw)
        except Exception as exc:
            print(f"[warn] Handelsblatt {channel}: {exc}")
            continue
        for e in feed.entries[:limit]:
            if not e.get("link") or not e.get("title"):
                continue
            dt = _parse_date(e.get("published"))
            if not _recent(dt, now):
                continue
            items.append(
                Item(
                    id="",
                    source="Handelsblatt",
                    channel=channel,
                    title=_clean(e.get("title")),
                    teaser=_clean(e.get("summary")),
                    url=e["link"],
                    published=dt.isoformat() if dt else "",
                )
            )
    return items


def fetch_all(now: datetime | None = None) -> list[Item]:
    now = now or datetime.now(timezone.utc)
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    ts = fetch_tagesschau(session, now)
    hb = fetch_handelsblatt(session, now)
    for i, it in enumerate(ts, 1):
        it.id = f"T{i}"
    for i, it in enumerate(hb, 1):
        it.id = f"H{i}"
    print(f"[info] {len(ts)} Tagesschau- und {len(hb)} Handelsblatt-Meldungen")
    return ts + hb
