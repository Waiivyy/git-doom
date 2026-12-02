#!/usr/bin/env python3
"""Play a game locally, no GitHub involved.

    python3 runner/play_local.py --moves "w3 a f"
    python3 runner/play_local.py --moves "d2 w5"          # continues the same game
    python3 runner/play_local.py --new --map E1M2 --moves "w3"
    python3 runner/play_local.py --script moves.txt       # one move per line

Each move writes frames/<n>.png and .gif in the game directory and prints
the reply the bot would post.
"""

from __future__ import annotations

import argparse
import random
import shutil
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from gitdoom import replies, state as gstate  # noqa: E402
from gitdoom.engine import Engine  # noqa: E402
from gitdoom.game import Comment, Game  # noqa: E402

DEFAULT_DIR = Path(tempfile.gettempdir()) / "git-doom-local"
PLAYER = "local-player"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", type=Path, default=DEFAULT_DIR, help=f"game directory (default {DEFAULT_DIR})")
    ap.add_argument("--new", action="store_true", help="start a new game, wiping the directory")
    ap.add_argument("--moves", action="append", default=[], help="a move, as you would comment it")
    ap.add_argument("--script", type=Path, help="file with one move per line")
    ap.add_argument("--skill", type=int, default=3, choices=range(1, 6))
    ap.add_argument("--map", default="E1M1")
    ap.add_argument("--seed", type=int, help="RNG seed for a new game (0-255)")
    ap.add_argument("--community", action="store_true", help="play as the community game")
    ap.add_argument("--quiet", action="store_true", help="only print status lines")
    args = ap.parse_args()

    m = gstate.MAP_RE.match(args.map.upper())
    if not m:
        ap.error("--map must look like E1M1")

    engine = Engine()
    links = replies.Links(repo_url="https://github.com/example/git-doom",
                          image_base=args.dir.resolve().as_uri() + "/")
    now = gstate.utcnow()

    st = None if args.new else gstate.load(args.dir / "state.json")
    if st is None:
        if args.dir.exists():
            shutil.rmtree(args.dir)
        args.dir.mkdir(parents=True)
        rng = random.Random(args.seed) if args.seed is not None else random.Random()
        game, reply = Game.create("community" if args.community else "personal", 1,
                                  None if args.community else PLAYER, args.skill,
                                  int(m.group(1)), int(m.group(2)), args.dir, engine, links, now, rng)
        print(f"New game in {args.dir}")
        if not args.quiet:
            print(reply, "\n")
    else:
        game = Game(st, args.dir, engine, links)

    moves = list(args.moves)
    if args.script:
        moves += [ln.strip() for ln in args.script.read_text().splitlines()
                  if ln.strip() and not ln.startswith("#")]

    next_id = game.state["last_comment_id"] + 1
    if game.state["last_comment_at"]:
        now = max(now, gstate.parse_iso(game.state["last_comment_at"]) + timedelta(seconds=60))
    for i, text in enumerate(moves):
        # Space the fake comments out so the cooldown never kicks in.
        at = now + timedelta(seconds=60 * i)
        res = game.process([Comment(id=next_id, user=PLAYER, body=text, created_at=at)], at)
        next_id += 1
        for r in res.replies:
            if args.quiet:
                line = next((ln for ln in r.splitlines() if ln.startswith("Health")), r.splitlines()[0])
                print(f"{text!r:24} {line}")
            else:
                print(f"> {text}\n\n{r}\n")

    seq = game.state["seq"]
    print(f"Latest frame: {args.dir / 'frames' / f'{seq:05d}.png'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
