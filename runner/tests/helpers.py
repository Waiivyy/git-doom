"""Shared test helpers: path setup and a fake engine."""

from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

RUNNER = Path(__file__).resolve().parents[1]
if str(RUNNER) not in sys.path:
    sys.path.insert(0, str(RUNNER))

from gitdoom.game import Comment  # noqa: E402
from gitdoom.replies import Links  # noqa: E402

T0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
LINKS = Links(repo_url="https://github.com/o/r", image_base="https://img.test/games/1/")


def comment(id_: int, body: str, user: str = "alice", seconds: int | None = None, bot: bool = False) -> Comment:
    at = T0 + timedelta(seconds=60 * id_ if seconds is None else seconds)
    return Comment(id=id_, user=user, body=body, created_at=at, is_bot=bot)


class FakeEngine:
    """Records runs and returns a status computed by a hook.

    hook(config, log) may return a dict of fields to override.
    """

    def __init__(self, hook=None):
        self.hook = hook
        self.runs = []

    def run(self, config, log, png, gif=None, window=0, exit_at=None):
        self.runs.append({"config": dict(config), "log": log, "window": window})
        Path(png).write_bytes(b"\x89PNG fake")
        if gif is not None and window > 0:
            Path(gif).write_bytes(b"GIF89a fake")
        status = {
            "tics": len(log), "gamestate": "level",
            "episode": config["episode"], "map": config["map"],
            "map_name": f"E{config['episode']}M{config['map']}",
            "health": 100, "armor": 0, "weapon": "pistol", "ammo": 50,
            "ammo_all": {"bullets": 50, "shells": 0, "cells": 0, "rockets": 0},
            "kills": 0, "level_kills": 0, "level_monsters": 10, "level_items": 0, "level_secrets": 0,
            "dead": False, "death_tic": -1, "episode_complete": False,
            "levels_completed": 0, "completions": [], "frame_hash": "0" * 16,
        }
        if self.hook:
            status.update(self.hook(config, log) or {})
        return status
