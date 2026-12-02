"""Applying comments to a game.

This is the part shared by the Actions entry points and the local
simulator. It reads and writes only inside one game directory:

    <game_dir>/state.json
    <game_dir>/frames/<seq>.png and <seq>.gif
    <game_dir>/latest.png, feed.svg      (community game only)
"""

from __future__ import annotations

import random
import shutil
import sys
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from . import commands, replies, stats
from .engine import Engine, EngineError
from .state import (further, iso, map_name, new_config, new_state, parse_iso, save)

COOLDOWN_SECONDS = 10
KEEP_FRAMES = 30
HISTORY_LEN = 20
LAST_EPISODE = 4


@dataclass
class Comment:
    id: int
    user: str
    body: str
    created_at: datetime
    is_bot: bool = False


@dataclass
class Result:
    replies: list[str] = field(default_factory=list)
    moves: int = 0
    deaths: int = 0
    furthest: str | None = None
    finished: bool = False
    changed: bool = False


def frame_names(seq: int) -> tuple[str, str]:
    return f"frames/{seq:05d}.png", f"frames/{seq:05d}.gif"


class Game:
    def __init__(self, state: dict, game_dir: Path, engine: Engine, links: replies.Links,
                 rng: random.Random | None = None):
        self.state = state
        self.dir = Path(game_dir)
        self.engine = engine
        self.links = links
        self.rng = rng or random.Random()

    # construction

    @classmethod
    def create(cls, kind: str, issue: int, owner: str | None, skill: int, episode: int,
               map_: int, game_dir: Path, engine: Engine, links: replies.Links, now: datetime,
               rng: random.Random | None = None) -> tuple["Game", str]:
        rng = rng or random.Random()
        config = new_config(skill, episode, map_, seed=rng.randrange(256))
        game = cls(new_state(kind, issue, owner, config, now), game_dir, engine, links, rng)
        png = game._render_start()
        reply = replies.welcome(links, game.state, png)
        if game.community:
            # The README embeds the feed, so it should exist before the first move.
            (game.dir / "feed.svg").write_text(stats.render_feed(game.state))
        game.save()
        return game, reply

    @property
    def community(self) -> bool:
        return self.state["kind"] == "community"

    def save(self) -> None:
        save(self.dir / "state.json", self.state)

    # helpers

    def _paths(self, seq: int) -> tuple[str, str]:
        png, gif = frame_names(seq)
        (self.dir / "frames").mkdir(parents=True, exist_ok=True)
        return png, gif

    def _render_start(self) -> str:
        """Render the first frame of the current run as a new frame number."""
        self.state["seq"] += 1
        png, _ = self._paths(self.state["seq"])
        self.state["status"] = self.engine.run(self.state["config"], self.state["log"], self.dir / png)
        self._update_latest(png)
        return png

    def _new_run(self, episode: int, map_: int) -> None:
        old = self.state["config"]
        self.state["config"] = new_config(old["skill"], episode, map_, seed=self.rng.randrange(256),
                                          tics_per_command=old["tics_per_command"], turn=old["turn"])
        self.state["log"] = ""
        self.state["run"] += 1
        self.state["run_moves"] = 0
        self.state["status"] = None

    def _update_latest(self, png: str) -> None:
        if self.community:
            shutil.copyfile(self.dir / png, self.dir / "latest.png")

    def _cooling_down(self, user: str, at: datetime) -> bool:
        last = self.state["last_move_by"].get(user)
        return last is not None and at - parse_iso(last) < timedelta(seconds=COOLDOWN_SECONDS)

    # main entry

    def process(self, comments: list[Comment], now: datetime) -> Result:
        """Apply every comment newer than the last processed one, in order."""
        st = self.state
        res = Result()

        for c in sorted(comments, key=lambda c: c.id):
            if c.id <= st["last_comment_id"]:
                continue
            st["last_comment_id"] = c.id
            st["last_comment_at"] = iso(c.created_at)
            res.changed = True

            if c.is_bot:
                continue

            if not self.community and c.user.lower() != (st["owner"] or "").lower():
                if c.user not in st["noted"]:
                    st["noted"].append(c.user)
                    res.replies.append(replies.not_your_game(self.links, st["owner"]))
                continue

            mv = commands.parse(c.body)
            if not mv.ok:
                res.replies.append(replies.help_text(self.links, mv.error))
                continue

            if st["finished"]:
                res.replies.append(replies.game_over(self.links))
                continue

            if mv.restart:
                if self.community:
                    res.replies.append(replies.restart_community())
                    continue
                self._new_run(st["start"]["episode"], st["start"]["map"])
                png = self._render_start()
                cfg = st["config"]
                res.replies.append(replies.restarted(self.links, map_name(cfg["episode"], cfg["map"]), png))
                continue

            if self._cooling_down(c.user, c.created_at):
                res.replies.append(replies.cooldown(COOLDOWN_SECONDS))
                continue

            if st["status"] and st["status"]["dead"]:
                res.replies.append(replies.still_dead())
                continue

            reply = self._play(c, mv, res)
            if reply:
                res.replies.append(reply)
            if res.finished:
                break

        if res.changed:
            st["updated_at"] = iso(now)
            prune(self.dir, KEEP_FRAMES)
            if self.community:
                (self.dir / "feed.svg").write_text(stats.render_feed(st))
            self.save()
        return res

    def _play(self, c: Comment, mv: commands.Move, res: Result) -> str | None:
        st = self.state
        cfg = st["config"]
        tics = commands.to_tics(mv.commands, cfg["tics_per_command"])
        prev = st["status"] or {}

        st["seq"] += 1
        png, gif = self._paths(st["seq"])
        try:
            status = self.engine.run(cfg, st["log"] + tics, self.dir / png, self.dir / gif,
                                     window=len(tics))
        except EngineError as exc:
            print(f"engine error on comment {c.id}: {exc}", file=sys.stderr)
            return "Something went wrong running that move. Please try it again."

        st["log"] += tics
        st["status"] = status
        st["moves"] += 1
        st["run_moves"] += 1
        st["last_move_by"][c.user] = iso(c.created_at)
        self._forget_old_cooldowns(c.created_at)
        res.moves += 1

        st["furthest"] = further(st["furthest"], status["map_name"])
        res.furthest = further(res.furthest, status["map_name"])
        self._update_latest(png)

        header: list[str] = []
        footer: str | None = None

        if self.community:
            header.append(replies.credit(c.user, st["moves"], mv.text()))
            st["history"].append({"move": st["moves"], "user": c.user, "text": mv.text(),
                                  "at": iso(c.created_at), "map": status["map_name"]})
            st["history"] = st["history"][-HISTORY_LEN:]

        new_levels = status["levels_completed"] - prev.get("levels_completed", 0)
        if new_levels > 0:
            st["levels_completed"] += new_levels
            done = [x["map_name"] for x in status["completions"][-new_levels:]]
            header.append(replies.level_complete(done, status["map_name"]))

        if status["dead"]:
            st["deaths"] += 1
            res.deaths += 1
            if self.community:
                start = map_name(st["start"]["episode"], st["start"]["map"])
                footer = replies.died_community(status["map_name"], start)
                self._new_run(st["start"]["episode"], st["start"]["map"])
            else:
                footer = replies.died_personal()

        elif status["episode_complete"]:
            episode = status["episode"]
            if episode < LAST_EPISODE:
                footer = replies.episode_complete(episode, map_name(episode + 1, 1))
                self._new_run(episode + 1, 1)
            elif self.community:
                footer = replies.episode_complete(episode, map_name(1, 1))
                self._new_run(1, 1)
            else:
                st["finished"] = True
                res.finished = True
                footer = replies.game_won()

        return replies.move(self.links, st, status, png, gif, header, footer)

    def _forget_old_cooldowns(self, now: datetime) -> None:
        cutoff = now - timedelta(hours=1)
        last = self.state["last_move_by"]
        for user in [u for u, t in last.items() if parse_iso(t) < cutoff]:
            del last[user]

    def close(self) -> None:
        """Mark the game closed and keep only its final frame."""
        self.state["closed"] = True
        prune(self.dir, keep=1, keep_gifs=False)
        self.save()


def prune(game_dir: Path, keep: int, keep_gifs: bool = True) -> list[Path]:
    """Delete frames older than the newest `keep` frame numbers."""
    frames = Path(game_dir) / "frames"
    if not frames.is_dir():
        return []
    seqs = sorted({int(p.stem) for p in frames.iterdir() if p.stem.isdigit()})
    keep_set = set(seqs[-keep:]) if keep > 0 else set()
    removed = []
    for p in sorted(frames.iterdir()):
        if not p.stem.isdigit():
            continue
        seq = int(p.stem)
        if seq not in keep_set or (not keep_gifs and p.suffix == ".gif"):
            p.unlink()
            removed.append(p)
    return removed
