"""Committing to the games branch when several runs push at once.

Every workflow run owns one directory on the branch (its game), and
shares stats/. A push that loses the race fetches the new tip, resets to
it and applies its changes again on top, so shared files are always
rebuilt from the latest version instead of being merged.
"""

from __future__ import annotations

import random
import subprocess
import time
from pathlib import Path
from typing import Callable

BRANCH = "games"
BOT_NAME = "github-actions[bot]"
BOT_EMAIL = "41898213+github-actions[bot]@users.noreply.github.com"


class PublishError(RuntimeError):
    pass


def git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if check and proc.returncode != 0:
        raise PublishError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc


def sync_to_tip(repo: Path, branch: str = BRANCH) -> None:
    git(repo, "fetch", "--quiet", "--depth=1", "origin", branch)
    git(repo, "reset", "--quiet", "--hard", "FETCH_HEAD")


def commit(repo: Path, message: str) -> bool:
    """Stage everything and commit. Returns False when there was nothing to commit."""
    # Paths outside a sparse checkout are left alone, so this never stages
    # other games as deleted.
    git(repo, "add", "-A")
    if not git(repo, "status", "--porcelain").stdout.strip():
        return False
    git(repo, "-c", f"user.name={BOT_NAME}", "-c", f"user.email={BOT_EMAIL}",
        "commit", "--quiet", "-m", message)
    return True


def publish(repo: Path, apply: Callable[[Path], None], message: str,
            retries: int = 3, branch: str = BRANCH) -> bool:
    """Apply changes, commit and push, retrying on a lost race.

    apply() must be idempotent: on a retry it runs again on a fresh checkout
    of the branch tip.
    """
    for attempt in range(retries + 1):
        if attempt:
            time.sleep(random.uniform(1.0, 3.0) * attempt)
            sync_to_tip(repo, branch)
        apply(repo)
        if not commit(repo, message):
            return False
        push = git(repo, "push", "--quiet", "origin", f"HEAD:{branch}", check=False)
        if push.returncode == 0:
            return True
        print(f"push rejected (attempt {attempt + 1}): {push.stderr.strip()}")
    raise PublishError(f"could not push to {branch} after {retries + 1} attempts")


def squash(repo: Path, message: str, branch: str = BRANCH) -> bool:
    """Replace the branch history with a single commit of the current tree.

    Frames are pruned from the tree, but old blobs stay in history until the
    history itself is dropped. Uses a lease so a concurrent push is never lost.
    """
    head = git(repo, "rev-parse", "HEAD").stdout.strip()
    tree = git(repo, "rev-parse", "HEAD^{tree}").stdout.strip()
    new = subprocess.run(
        ["git", "-C", str(repo), "-c", f"user.name={BOT_NAME}", "-c", f"user.email={BOT_EMAIL}",
         "commit-tree", tree, "-m", message],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    push = git(repo, "push", "--quiet", f"--force-with-lease={branch}:{head}", "origin",
               f"{new}:refs/heads/{branch}", check=False)
    if push.returncode != 0:
        print(f"squash push rejected: {push.stderr.strip()}")
        return False
    git(repo, "reset", "--quiet", "--hard", new)
    return True
