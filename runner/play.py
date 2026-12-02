#!/usr/bin/env python3
"""Workflow entry point for new comments on a game issue.

Processes every comment the game has not seen yet, in order. A run may
pick up several comments: GitHub keeps only one pending run per
concurrency group, so a run can never assume it was started by exactly
one comment.
"""

from __future__ import annotations

import argparse
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from gitdoom import actions, state as gstate  # noqa: E402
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
    if kind is None or issue["state"] != "open" or issue.get("locked"):
        print("not an open game issue, nothing to do")
        return 0

    prefix = actions.prefix_for(kind, number)
    work = actions.stage(ctx.data, prefix)
    links = ctx.links(prefix)
    engine = ctx.engine()
    first: list[str] = []
    started = 0

    st = gstate.load(work / "state.json")
    if st is None:
        # The new-game run never finished; set the game up here instead.
        owner = None if kind == "community" else issue["user"]["login"]
        skill, episode, map_ = actions.parse_form(issue.get("body"))
        game, welcome = Game.create(kind, number, owner, skill, episode, map_, work, engine, links, ctx.now)
        first.append(welcome)
        started = 1 if kind == "personal" else 0
    else:
        game = Game(st, work, engine, links)

    since = None
    if game.state["last_comment_at"]:
        since = gstate.iso(gstate.parse_iso(game.state["last_comment_at"]) - timedelta(minutes=1))
    comments = actions.to_comments(ctx.gh.comments(number, since=since))

    res = game.process(comments, ctx.now)
    if not res.changed and not first:
        print("no new comments")
        return 0

    message = f"Game #{number}: {res.moves} move{'s' if res.moves != 1 else ''}"
    publish(ctx.data, actions.apply_game(prefix, work, ctx.now, moves=res.moves, deaths=res.deaths,
                                         furthest=res.furthest, started=started, active=started),
            message)

    for body in first + res.replies:
        ctx.gh.comment(number, body)

    if res.finished:
        ctx.gh.close_issue(number, "completed")

    print(f"processed {len(comments)} comments, {res.moves} moves, {len(res.replies)} replies")
    return 0


if __name__ == "__main__":
    sys.exit(main())
