"""Glue shared by the workflow entry points."""

from __future__ import annotations

import os
import re
import shutil
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from . import state as gstate
from . import stats
from .engine import Engine
from .game import Comment
from .github import GitHub
from .replies import Links

GAME_LABEL = "new-game"
COMMUNITY_LABEL = "community-game"
MAX_ACTIVE_GAMES = 2
INACTIVE_DAYS = 7
BRANCH = "games"

SKILL_BY_NAME = {name.lower(): n for n, name in gstate.SKILLS.items()}
FORM_FIELD_RE = re.compile(r"^###\s+(?P<field>[^\n]+)\n+(?P<value>[^\n#]*)", re.M)


@dataclass
class Context:
    gh: GitHub
    repo: str
    data: Path
    now: datetime

    @property
    def repo_url(self) -> str:
        return f"https://github.com/{self.repo}"

    def links(self, prefix: str) -> Links:
        return Links(repo_url=self.repo_url,
                     image_base=f"https://raw.githubusercontent.com/{self.repo}/{BRANCH}/{prefix}/")

    def engine(self) -> Engine:
        return Engine()


def context(data: Path) -> Context:
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    gh = GitHub(os.environ.get("GITHUB_TOKEN", ""), repo)
    return Context(gh=gh, repo=repo, data=Path(data), now=gstate.utcnow())


def issue_number() -> int:
    raw = os.environ.get("ISSUE_NUMBER", "")
    if not raw.isdigit():
        raise SystemExit(f"ISSUE_NUMBER must be a number, got {raw!r}")
    return int(raw)


def labels(issue: dict) -> set[str]:
    return {lbl["name"] for lbl in issue.get("labels", [])}


def game_kind(issue: dict) -> str | None:
    names = labels(issue)
    if COMMUNITY_LABEL in names:
        return "community"
    if GAME_LABEL in names:
        return "personal"
    return None


def prefix_for(kind: str, number: int) -> str:
    return "community" if kind == "community" else f"games/{int(number)}"


def parse_form(body: str | None) -> tuple[int, int, int]:
    """Skill and starting map from the new-game issue form. Unknown values fall back to defaults."""
    skill, episode, map_ = 3, 1, 1
    for m in FORM_FIELD_RE.finditer((body or "").replace("\r\n", "\n")):
        field = m.group("field").strip().lower()
        value = m.group("value").strip()
        if field == "skill" and value.lower() in SKILL_BY_NAME:
            skill = SKILL_BY_NAME[value.lower()]
        elif field == "starting map":
            mm = gstate.MAP_RE.match(value.upper())
            if mm:
                episode, map_ = int(mm.group(1)), int(mm.group(2))
    return skill, episode, map_


def to_comments(raw: list[dict]) -> list[Comment]:
    out = []
    for c in raw:
        user = c.get("user") or {}
        out.append(Comment(
            id=int(c["id"]),
            user=user.get("login", ""),
            body=c.get("body") or "",
            created_at=gstate.parse_iso(c["created_at"]),
            is_bot=user.get("type") == "Bot",
        ))
    return out


def stage(data: Path, prefix: str) -> Path:
    """Copy a game directory out of the checkout so a retried push can re-apply it."""
    work = Path(tempfile.mkdtemp(prefix="gitdoom-work-")) / "game"
    src = data / prefix
    if src.exists():
        shutil.copytree(src, work)
    else:
        work.mkdir(parents=True)
    return work


def write_stats(root: Path, st: dict) -> None:
    out = root / "stats"
    out.mkdir(parents=True, exist_ok=True)
    gstate.save(out / "stats.json", st)
    (out / "card.svg").write_text(stats.render_card(st))


def apply_game(prefix: str, work: Path, now: datetime, **delta):
    """Build an idempotent apply() for publish(): our game dir plus a stats delta."""
    def apply(root: Path) -> None:
        dst = root / prefix
        if dst.exists():
            shutil.rmtree(dst)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(work, dst)
        if any(delta.values()):
            current = gstate.load(root / "stats" / "stats.json")
            write_stats(root, stats.apply_delta(current, now, **delta))
    return apply
