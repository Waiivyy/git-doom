"""Live stats and the SVGs embedded in the README."""

from __future__ import annotations

from datetime import datetime
from xml.sax.saxutils import escape

from .state import further, iso, parse_iso

EMPTY = {
    "active_games": 0,
    "games_started": 0,
    "total_moves": 0,
    "deaths": 0,
    "furthest": None,
    "updated_at": None,
}

FONT = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"


def apply_delta(stats: dict | None, now: datetime, moves: int = 0, deaths: int = 0,
                furthest: str | None = None, started: int = 0, active: int = 0) -> dict:
    out = dict(EMPTY)
    out.update(stats or {})
    out["total_moves"] += moves
    out["deaths"] += deaths
    out["games_started"] += started
    out["active_games"] = max(0, out["active_games"] + active)
    out["furthest"] = further(out["furthest"], furthest)
    out["updated_at"] = iso(now)
    return out


def recompute(states: list[dict], active_games: int, now: datetime) -> dict:
    out = dict(EMPTY)
    for st in states:
        out["total_moves"] += st.get("moves", 0)
        out["deaths"] += st.get("deaths", 0)
        out["furthest"] = further(out["furthest"], st.get("furthest"))
        if st.get("kind") == "personal":
            out["games_started"] += 1
    out["active_games"] = active_games
    out["updated_at"] = iso(now)
    return out


def _clock(ts: str | None) -> str:
    if not ts:
        return "-"
    return parse_iso(ts).strftime("%d %b %H:%M UTC")


def render_card(stats: dict) -> str:
    tiles = [
        ("ACTIVE GAMES", f"{stats['active_games']:,}"),
        ("TOTAL MOVES", f"{stats['total_moves']:,}"),
        ("FURTHEST MAP", stats["furthest"] or "-"),
        ("DEATHS", f"{stats['deaths']:,}"),
    ]
    w, h = 840, 190
    tile_w = 190
    gap = (w - 40 - 4 * tile_w) // 3
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="git doom live stats">',
        f'<title>git doom live stats</title>',
        f'<rect width="{w}" height="{h}" rx="10" fill="#120d0b"/>',
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="9" fill="none" stroke="#3a2a22"/>',
        f'<text x="20" y="36" font-family="{FONT}" font-size="15" fill="#e8d5b5" font-weight="700">'
        f'LIVE STATS</text>',
        f'<text x="{w - 20}" y="36" font-family="{FONT}" font-size="12" fill="#8c7766" '
        f'text-anchor="end">updated {escape(_clock(stats.get("updated_at")))}</text>',
    ]
    for i, (label, value) in enumerate(tiles):
        x = 20 + i * (tile_w + gap)
        parts += [
            f'<rect x="{x}" y="56" width="{tile_w}" height="112" rx="6" fill="#1d1512" stroke="#3a2a22"/>',
            f'<text x="{x + tile_w // 2}" y="122" font-family="{FONT}" font-size="38" font-weight="700" '
            f'fill="#f2552c" text-anchor="middle">{escape(value)}</text>',
            f'<text x="{x + tile_w // 2}" y="152" font-family="{FONT}" font-size="12" '
            f'letter-spacing="1.5" fill="#b9a48f" text-anchor="middle">{label}</text>',
        ]
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def render_feed(state: dict, rows: int = 10) -> str:
    history = list(reversed(state.get("history", [])))[:rows]
    w = 840
    row_h = 30
    top = 56
    h = top + max(len(history), 1) * row_h + 18
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="Recent community moves">',
        f'<title>Recent community moves</title>',
        f'<rect width="{w}" height="{h}" rx="10" fill="#120d0b"/>',
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="9" fill="none" stroke="#3a2a22"/>',
        f'<text x="20" y="36" font-family="{FONT}" font-size="15" fill="#e8d5b5" font-weight="700">'
        f'LAST {rows} MOVES</text>',
        f'<text x="{w - 20}" y="36" font-family="{FONT}" font-size="12" fill="#8c7766" '
        f'text-anchor="end">{state.get("moves", 0):,} moves so far</text>',
    ]
    if not history:
        parts.append(f'<text x="20" y="{top + 20}" font-family="{FONT}" font-size="14" fill="#b9a48f">'
                     f'No moves yet. Be the first.</text>')
    for i, h_ in enumerate(history):
        y = top + i * row_h + 20
        text = h_["text"] if len(h_["text"]) <= 30 else h_["text"][:29] + "…"
        if i % 2 == 0:
            parts.append(f'<rect x="12" y="{y - 20}" width="{w - 24}" height="{row_h}" rx="4" fill="#1a1310"/>')
        parts += [
            f'<text x="24" y="{y}" font-family="{FONT}" font-size="13" fill="#8c7766">#{h_["move"]}</text>',
            f'<text x="110" y="{y}" font-family="{FONT}" font-size="14" fill="#e8d5b5">'
            f'{escape(h_["user"][:24])}</text>',
            f'<text x="370" y="{y}" font-family="{FONT}" font-size="14" fill="#f2552c">'
            f'{escape(text)}</text>',
            f'<text x="640" y="{y}" font-family="{FONT}" font-size="13" fill="#b9a48f">'
            f'{escape(h_.get("map", ""))}</text>',
            f'<text x="{w - 24}" y="{y}" font-family="{FONT}" font-size="13" fill="#8c7766" '
            f'text-anchor="end">{escape(_clock(h_["at"]))}</text>',
        ]
    parts.append("</svg>")
    return "\n".join(parts) + "\n"
