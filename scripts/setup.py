#!/usr/bin/env python3
"""One-time repository setup. Run it once after the first push:

    python3 scripts/setup.py

It needs the GitHub CLI (gh), logged in with admin rights on the repo, and
is safe to run again. It:

- creates the new-game and community-game labels
- creates the orphan games branch that holds all game data
- sets the repo description and topics
- opens and pins the Community game issue
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runner"))

from gitdoom import stats, state as gstate  # noqa: E402

LABELS = [
    ("new-game", "b60205", "A personal game: only the author can move"),
    ("community-game", "5319e7", "The shared game everyone plays"),
]
DESCRIPTION = "Play Doom inside GitHub Issues. Every move runs in GitHub Actions."
TOPICS = ["doom", "github-actions", "game", "retro", "freedoom", "doomgeneric", "issue-game", "headless"]

GAMES_README = """# Game data

This branch is written by the workflows in `main`: one directory per game
with its state and recent frames, the community game, and the stats card.
History is squashed daily, so do not base anything on these commits.
"""

COMMUNITY_BODY = """Everyone controls the same marine here.

Comment a move like `w3 a f` and it joins the run. The latest frame and the
last ten moves, with who made them, are on the README. Commands are
separated by spaces, add a number to repeat one (`w3` is `w w w`), up to 20
per comment. One move every 10 seconds per person.

When the marine dies, the next move starts a fresh run on E1M1.
"""


def gh(*args: str, input_: str | None = None, check: bool = True) -> str:
    proc = subprocess.run(["gh", *args], input=input_, capture_output=True, text=True)
    if check and proc.returncode != 0:
        sys.exit(f"gh {' '.join(args)} failed:\n{proc.stderr.strip()}")
    return proc.stdout


def api(method: str, path: str, body: dict | None = None, check: bool = True) -> dict | None:
    args = ["api", "-X", method, path]
    if body is not None:
        args += ["--input", "-"]
    out = gh(*args, input_=json.dumps(body) if body is not None else None, check=check)
    return json.loads(out) if out.strip() else None


def create_games_branch(repo: str) -> None:
    exists = subprocess.run(["gh", "api", f"repos/{repo}/branches/games"], capture_output=True).returncode == 0
    if exists:
        print("games branch: already there")
        return
    now = gstate.utcnow()
    st = stats.apply_delta(None, now)
    files = {
        "README.md": GAMES_README,
        "stats/stats.json": json.dumps(st, indent=1, sort_keys=True) + "\n",
        "stats/card.svg": stats.render_card(st),
    }
    tree = api("POST", f"repos/{repo}/git/trees", {
        "tree": [{"path": p, "mode": "100644", "type": "blob", "content": c} for p, c in files.items()],
    })
    commit = api("POST", f"repos/{repo}/git/commits", {"message": "Game data", "tree": tree["sha"], "parents": []})
    api("POST", f"repos/{repo}/git/refs", {"ref": "refs/heads/games", "sha": commit["sha"]})
    print("games branch: created")


def community_issue(repo: str) -> int:
    found = json.loads(gh("issue", "list", "--repo", repo, "--label", "community-game", "--state", "open",
                          "--json", "number", "--limit", "1"))
    if found:
        number = found[0]["number"]
        print(f"community game: already open as #{number}")
    else:
        url = gh("issue", "create", "--repo", repo, "--title", "Community game", "--label", "community-game",
                 "--body", COMMUNITY_BODY).strip()
        number = int(url.rstrip("/").rsplit("/", 1)[1])
        print(f"community game: opened #{number}")
    gh("issue", "pin", str(number), "--repo", repo, check=False)
    return number


def main() -> int:
    repo = json.loads(gh("repo", "view", "--json", "nameWithOwner"))["nameWithOwner"]
    print(f"Setting up {repo}")

    for name, color, desc in LABELS:
        gh("label", "create", name, "--repo", repo, "--color", color, "--description", desc, "--force")
    print("labels: ok")

    create_games_branch(repo)

    topic_args = [a for t in TOPICS for a in ("--add-topic", t)]
    gh("repo", "edit", repo, "--description", DESCRIPTION, *topic_args)
    print("description and topics: ok")

    number = community_issue(repo)
    print(f"\nDone. Community game: https://github.com/{repo}/issues/{number}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
