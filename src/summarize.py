"""Schritt 2: Ein einziger KI-Aufruf fasst die Meldungen zusammen.

Die KI bekommt nur Kurzzeilen (ID | Quelle | Ressort | Titel | Teaser) und
antwortet mit JSON. Sie nennt Quellen ausschließlich über die IDs. Die echten
Links setzt danach das Skript ein, so kann die KI keine Links erfinden.
"""

from __future__ import annotations

import json
import re

from config import MAX_OUTPUT_TOKENS, MODEL, SECTIONS
from fetch import Item

SYSTEM_PROMPT = """Du bist Redakteur eines persönlichen Morgen-Briefings.
Regeln:
- Nutze ausschließlich die gelieferten Meldungen. Erfinde nichts, ergänze kein Vorwissen.
- Jede Meldung im Briefing nennt mindestens eine Quell-ID aus der Liste (z. B. "T3", "H7").
- Fasse Meldungen zum selben Ereignis aus beiden Quellen zusammen und nenne beide IDs.
- Wähle die wichtigsten Ereignisse; Boulevard und Service-Themen weglassen.
- Weltpolitik und Deutschland: nur die zwei bedeutendsten politischen Ereignisse.
- Startup-Szene: nur Neuigkeiten über deutsche Startups (Finanzierungsrunden, Gründungen,
  Übernahmen, Exits, Insolvenzen, neue Produkte). Keine Ratgeber, Kolumnen oder Stellenanzeigen.
- Sport & Gesellschaft: Sport, Wissenschaft, Kultur und Gesellschaft. Keine Kriege, Anschläge,
  Kriminalität oder Politik; diese gehören in Weltpolitik bzw. Deutschland oder entfallen.
- Jede Meldung erscheint nur in einer Rubrik.
- Sachlich und neutral, deutsch, je Meldung: Titel (max. 8 Wörter) und 1–2 kurze Sätze.
- Das gesamte Briefing soll in 2 Minuten lesbar sein (ca. 300–350 Wörter).
- Gib das Ergebnis ausschließlich über das Werkzeug briefing_speichern zurück."""


BRIEFING_TOOL = {
    "name": "briefing_speichern",
    "description": "Speichert das fertige Morgen-Briefing.",
    "input_schema": {
        "type": "object",
        "properties": {
            "lead": {"type": "string", "description": "1–2 Sätze: das Wichtigste des Tages"},
            "sections": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string", "enum": [name for name, _ in SECTIONS]},
                        "items": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "title": {"type": "string"},
                                    "text": {"type": "string"},
                                    "sources": {"type": "array", "items": {"type": "string"}},
                                },
                                "required": ["title", "text", "sources"],
                            },
                        },
                    },
                    "required": ["name", "items"],
                },
            },
        },
        "required": ["lead", "sections"],
    },
}


def build_prompt(items: list[Item]) -> str:
    sections = "\n".join(f'- "{name}": höchstens {n} Meldungen' for name, n in SECTIONS)
    lines = "\n".join(
        f"{it.id} | {it.source} | {it.channel} | {it.title} | {it.teaser}" for it in items
    )
    return f"""Rubriken:
{sections}

Meldungen (ID | Quelle | Ressort | Titel | Teaser):
{lines}"""


def _extract_json(text: str) -> dict:
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        raise ValueError("Keine JSON-Antwort erhalten")
    return json.loads(match.group(0))


def attach_sources(raw: dict, items: list[Item]) -> dict:
    """Ersetzt Quell-IDs durch echte Links. Meldungen ohne gültige Quelle fliegen raus."""
    by_id = {it.id: it for it in items}
    allowed = {name: n for name, n in SECTIONS}
    sections = []
    for sec in raw.get("sections", []):
        name = sec.get("name")
        if name not in allowed:
            continue
        out = []
        for entry in sec.get("items", []):
            srcs = [by_id[s] for s in entry.get("sources", []) if s in by_id]
            if not srcs or not entry.get("title"):
                continue  # Regel: keine Meldung ohne Quelle
            out.append(
                {
                    "title": entry["title"].strip(),
                    "text": (entry.get("text") or "").strip(),
                    "sources": [{"name": s.source, "url": s.url} for s in srcs],
                    "channel": srcs[0].channel,
                    "published": srcs[0].published,
                }
            )
        if out:
            sections.append({"name": name, "items": out[: allowed[name]]})
    order = [name for name, _ in SECTIONS]
    sections.sort(key=lambda s: order.index(s["name"]))
    return {"lead": (raw.get("lead") or "").strip(), "sections": sections}


def summarize(items: list[Item]) -> tuple[dict, dict]:
    """Gibt (briefing, usage) zurück."""
    import anthropic  # erst hier importieren, damit der Demo-Modus ohne Key läuft

    client = anthropic.Anthropic()
    prompt = build_prompt(items)
    last_error = None
    usage = {"input_tokens": 0, "output_tokens": 0}
    for _ in range(2):  # ein Wiederholungsversuch bei Problemen
        # Tool-Aufruf mit festem Schema: Die API liefert garantiert gültiges JSON.
        msg = client.messages.create(
            model=MODEL,
            max_tokens=MAX_OUTPUT_TOKENS,
            system=SYSTEM_PROMPT,
            tools=[BRIEFING_TOOL],
            tool_choice={"type": "tool", "name": BRIEFING_TOOL["name"]},
            messages=[{"role": "user", "content": prompt}],
        )
        usage["input_tokens"] += msg.usage.input_tokens
        usage["output_tokens"] += msg.usage.output_tokens
        try:
            block = next(b for b in msg.content if b.type == "tool_use")
            raw = block.input
            if isinstance(raw, str):
                raw = _extract_json(raw)
            briefing = attach_sources(raw, items)
            if not briefing["sections"]:
                raise ValueError("Antwort enthielt keine Meldungen mit gültiger Quelle")
            return briefing, usage
        except (StopIteration, ValueError, json.JSONDecodeError) as exc:
            last_error = exc
            print(f"[warn] Versuch fehlgeschlagen: {exc}; stop_reason={msg.stop_reason}; "
                  f"usage={msg.usage.input_tokens}/{msg.usage.output_tokens}; "
                  f"blocks={[b.type for b in msg.content]}")
            for b in msg.content:
                print("[debug]", str(getattr(b, "input", getattr(b, "text", "")))[:600])
    raise RuntimeError(f"Zusammenfassung fehlgeschlagen: {last_error}")
