#!/usr/bin/env python3
"""Scheduled cleanup.

- closes personal games with no activity for a week
- trims closed games down to their final frame
- recomputes stats from every game's state
- once a day, squashes the games branch history so old frames really go away
"""

from __future__ import annotations

import argparse
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from gitdoom import actions, replies, stats, state as gstate  # noqa: E402
from gitdoom.game import Game  # noqa: E402
from gitdoom.publish import git, publish, squash, sync_to_tip  # noqa: E402

SQUASH_HOUR_UTC = 3


def is_sparse(repo: Path) -> bool:
    return git(repo, "config", "--bool", "core.sparseCheckout", check=False).stdout.strip() == "true"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True, help="checkout of the games branch")
    ap.add_argument("--squash", action="store_true", help="squash the games branch now")
    args = ap.parse_args()

    ctx = actions.context(args.data)
    now = ctx.now

    open_games = ctx.gh.list_issues(actions.GAME_LABEL, "open")
    cutoff = now - timedelta(days=actions.INACTIVE_DAYS)
    stale = [i for i in open_games if gstate.parse_iso(i["updated_at"]) < cutoff]

    for issue in stale:
        ctx.gh.comment(issue["number"], replies.inactive(actions.INACTIVE_DAYS))
        ctx.gh.close_issue(issue["number"], "not_planned")
        print(f"closed inactive game #{issue['number']}")

    recently_closed = ctx.gh.list_issues(actions.GAME_LABEL, "closed", since=gstate.iso(now - timedelta(days=3)))
    to_close = sorted({i["number"] for i in recently_closed} | {i["number"] for i in stale})
    active = len(open_games) - len(stale)

    def apply(root: Path) -> None:
        for number in to_close:
            game_dir = root / "games" / str(number)
            st = gstate.load(game_dir / "state.json")
            if st is None or st.get("closed"):
                continue
            if is_sparse(root):
                git(root, "sparse-checkout", "add", f"/games/{number}/")
            Game(st, game_dir, engine=None, links=None).close()
            print(f"trimmed closed game #{number}")

        states = [s for s in (gstate.load(p) for p in sorted(root.glob("games/*/state.json"))) if s]
        community = gstate.load(root / "community" / "state.json")
        if community:
            states.append(community)
        actions.write_stats(root, stats.recompute(states, active, now))

    publish(ctx.data, apply, "Housekeeping")

    if args.squash or now.hour == SQUASH_HOUR_UTC:
        for _ in range(3):
            if squash(ctx.data, "Game data"):
                print("squashed games branch history")
                break
            sync_to_tip(ctx.data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
