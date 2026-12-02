#!/usr/bin/env python3
"""Workflow entry point for a newly opened game issue (personal or community)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from gitdoom import actions, replies, state as gstate  # noqa: E402
from gitdoom.game import Game  # noqa: E402
from gitdoom.publish import publish  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True, help="checkout of the games branch")
    args = ap.parse_args()

    ctx = actions.context(args.data)
    number = actions.issue_number()
    issue = ctx.gh.get_issue(number)

    kind = actions.game_kind(issue)
    if kind is None or issue["state"] != "open":
        print("not an open game issue, nothing to do")
        return 0

    prefix = actions.prefix_for(kind, number)
    if (ctx.data / prefix / "state.json").exists():
        print("game already set up")
        return 0

    links = ctx.links(prefix)
    owner = None

    if kind == "personal":
        owner = issue["user"]["login"]
        # Count only older open games, so a burst of new issues keeps the first ones.
        others = [i for i in ctx.gh.list_issues(actions.GAME_LABEL, "open", creator=owner)
                  if i["number"] < number]
        if len(others) >= actions.MAX_ACTIVE_GAMES:
            ctx.gh.comment(number, replies.too_many_games(links, actions.MAX_ACTIVE_GAMES))
            ctx.gh.close_issue(number, "not_planned")
            print(f"{owner} already has {len(others)} games")
            return 0

    skill, episode, map_ = actions.parse_form(issue.get("body")) if kind == "personal" else (3, 1, 1)
    work = actions.stage(ctx.data, prefix)
    game, welcome = Game.create(kind, number, owner, skill, episode, map_, work, ctx.engine(), links, ctx.now)

    started = 1 if kind == "personal" else 0
    where = gstate.map_name(episode, map_)
    publish(ctx.data, actions.apply_game(prefix, work, ctx.now, started=started, active=started),
            f"Game #{number}: new {kind} game on {where}")
    ctx.gh.comment(number, welcome)
    print(f"started {kind} game #{number} on {where}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
