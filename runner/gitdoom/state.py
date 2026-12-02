"""Game state: config plus the full per-tic input log.

The engine is deterministic, so a game is fully described by its config
and log. Everything else in here is bookkeeping for replies and stats.
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from . import commands

VERSION = 1
DEFAULT_TURN = 390  # angle units per tic; 7 tics is about 15 degrees

SKILLS = {
    1: "I'm too young to die",
    2: "Hey, not too rough",
    3: "Hurt me plenty",
    4: "Ultra-Violence",
    5: "Nightmare!",
}

MAP_RE = re.compile(r"\AE([1-4])M([1-9])\Z")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def map_name(episode: int, map_: int) -> str:
    return f"E{episode}M{map_}"


def map_key(name: str | None) -> tuple[int, int]:
    m = MAP_RE.match(name or "")
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


def further(a: str | None, b: str | None) -> str | None:
    """The further of two map names, by episode then map."""
    if not a:
        return b
    if not b:
        return a
    return a if map_key(a) >= map_key(b) else b


def new_config(skill: int, episode: int, map_: int, seed: int,
               tics_per_command: int = commands.DEFAULT_TICS_PER_COMMAND,
               turn: int = DEFAULT_TURN) -> dict:
    if skill not in SKILLS:
        raise ValueError(f"bad skill {skill}")
    if not (1 <= episode <= 4 and 1 <= map_ <= 9):
        raise ValueError(f"bad map E{episode}M{map_}")
    return {
        "skill": skill,
        "episode": episode,
        "map": map_,
        "seed": seed & 0xFF,
        "tics_per_command": tics_per_command,
        "turn": turn,
    }


def new_state(kind: str, issue: int, owner: str | None, config: dict, now: datetime) -> dict:
    if kind not in ("personal", "community"):
        raise ValueError(kind)
    return {
        "version": VERSION,
        "kind": kind,
        "issue": issue,
        "owner": owner,
        "created_at": iso(now),
        "updated_at": iso(now),
        "start": {"episode": config["episode"], "map": config["map"]},
        "config": config,
        "log": "",
        "run": 1,
        "run_moves": 0,
        "moves": 0,
        "seq": 0,
        "deaths": 0,
        "levels_completed": 0,
        "furthest": None,  # deepest map a move was played on
        "status": None,
        "last_comment_id": 0,
        "last_comment_at": None,
        "last_move_by": {},
        "noted": [],
        "history": [],
        "closed": False,
        "finished": False,
    }


def load(path: Path) -> dict | None:
    try:
        return json.loads(Path(path).read_text())
    except FileNotFoundError:
        return None


def save(path: Path, state: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=1, sort_keys=True) + "\n")
    os.replace(tmp, path)
