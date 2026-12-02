"""Push races on the games branch, against a local bare repository."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.helpers import T0
from gitdoom import actions, state as gstate
from gitdoom.publish import git, publish, squash


def run(*args, cwd=None):
    subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True)


def write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


class PublishTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.remote = root / "remote.git"
        run("git", "init", "--quiet", "--bare", str(self.remote))
        run("git", "-C", str(self.remote), "config", "uploadpack.allowFilter", "true")

        seed = root / "seed"
        run("git", "init", "--quiet", "-b", "games", str(seed))
        write(seed / "games/1/state.json", '{"n": 1}\n')
        write(seed / "games/2/state.json", '{"n": 2}\n')
        write(seed / "games/3/state.json", '{"n": 3}\n')
        gstate.save(seed / "stats/stats.json", {"total_moves": 10})
        run("git", "-C", str(seed), "add", "-A")
        run("git", "-C", str(seed), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "seed")
        run("git", "-C", str(seed), "push", "-q", str(self.remote), "games")
        self.root = root

    def tearDown(self):
        self.tmp.cleanup()

    def clone(self, name: str, *patterns: str) -> Path:
        dst = self.root / name
        run("git", "clone", "-q", "--branch", "games", "--depth", "1", "--filter=blob:none", "--no-checkout",
            self.remote.as_uri(), str(dst))
        run("git", "-C", str(dst), "sparse-checkout", "set", "--no-cone", *patterns)
        run("git", "-C", str(dst), "checkout", "-q", "games")
        return dst

    def remote_file(self, path: str) -> str:
        return subprocess.run(["git", "-C", str(self.remote), "show", f"games:{path}"],
                              capture_output=True, text=True).stdout

    def test_lost_race_reapplies_on_top(self):
        a = self.clone("a", "/games/1/", "/stats/")
        b = self.clone("b", "/games/2/", "/stats/")

        work_a = actions.stage(a, "games/1")
        write(work_a / "frames/00002.png", "a")
        work_b = actions.stage(b, "games/2")
        write(work_b / "frames/00007.png", "b")
        (work_b / "state.json").write_text('{"n": 2, "moved": true}\n')

        self.assertTrue(publish(a, actions.apply_game("games/1", work_a, T0, moves=1), "a"))
        # b still sits on the old tip, so its first push is rejected.
        self.assertTrue(publish(b, actions.apply_game("games/2", work_b, T0, moves=2, deaths=1), "b"))

        self.assertEqual(self.remote_file("games/1/frames/00002.png"), "a")
        self.assertEqual(self.remote_file("games/2/frames/00007.png"), "b")
        self.assertIn("moved", self.remote_file("games/2/state.json"))
        self.assertEqual(self.remote_file("games/3/state.json"), '{"n": 3}\n')
        st = json.loads(self.remote_file("stats/stats.json"))
        self.assertEqual((st["total_moves"], st["deaths"]), (13, 1))
        self.assertIn("13", self.remote_file("stats/card.svg"))

    def test_sparse_checkout_never_deletes_other_games(self):
        a = self.clone("a", "/games/1/")
        work = actions.stage(a, "games/1")
        write(work / "x.txt", "x")
        publish(a, actions.apply_game("games/1", work, T0), "a")
        for n in (1, 2, 3):
            self.assertIn(str(n), self.remote_file(f"games/{n}/state.json"))

    def test_nothing_to_commit(self):
        a = self.clone("a", "/games/1/")
        work = actions.stage(a, "games/1")
        self.assertFalse(publish(a, actions.apply_game("games/1", work, T0), "noop"))

    def test_squash_keeps_tree_and_drops_history(self):
        a = self.clone("a", "/games/1/", "/stats/")
        for i in range(3):
            work = actions.stage(a, "games/1")
            write(work / f"f{i}", str(i))
            publish(a, actions.apply_game("games/1", work, T0, moves=1), f"move {i}")
        self.assertTrue(squash(a, "Game data"))
        log = subprocess.run(["git", "-C", str(self.remote), "rev-list", "--count", "games"],
                             capture_output=True, text=True).stdout.strip()
        self.assertEqual(log, "1")
        self.assertEqual(self.remote_file("games/1/f2"), "2")
        self.assertEqual(self.remote_file("games/3/state.json"), '{"n": 3}\n')

    def test_squash_lease_protects_concurrent_push(self):
        a = self.clone("a", "/games/1/", "/stats/")
        b = self.clone("b", "/games/2/", "/stats/")
        work = actions.stage(b, "games/2")
        write(work / "late", "b")
        publish(b, actions.apply_game("games/2", work, T0, moves=1), "b")
        # a's view of the tip is stale, so the lease must refuse.
        self.assertFalse(squash(a, "Game data"))
        self.assertEqual(self.remote_file("games/2/late"), "b")
        count = git(self.remote, "rev-list", "--count", "games").stdout.strip()
        self.assertEqual(count, "2")


if __name__ == "__main__":
    unittest.main()
