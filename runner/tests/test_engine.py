"""Tests against the real engine. Skipped until `make` has been run."""

import random
import tempfile
import unittest
from pathlib import Path

from tests.helpers import LINKS, T0, comment
from gitdoom import commands, state as gstate
from gitdoom.engine import DEFAULT_BINARY, DEFAULT_IWAD, Engine
from gitdoom.game import Game

HAVE_ENGINE = DEFAULT_BINARY.exists() and DEFAULT_IWAD.exists()
CONFIG = gstate.new_config(skill=3, episode=1, map_=1, seed=42)
PNG_SIG = b"\x89PNG\r\n\x1a\n"


def scripted_log(n_moves: int, seed: int = 5) -> str:
    rng = random.Random(seed)
    pool = ["w3", "a2 f2", "d3 w2", "f3", "q2 e2", "u", "2 f", ".2", "w5 u", "s2 a3"]
    tics = ""
    for _ in range(n_moves):
        tics += commands.to_tics(commands.parse(rng.choice(pool)).commands)
    return tics


@unittest.skipUnless(HAVE_ENGINE, "engine not built (run make)")
class DeterminismTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.engine = Engine()

    def tearDown(self):
        self.tmp.cleanup()

    def run_engine(self, log, name, window=0, config=CONFIG, **kw):
        png = self.dir / f"{name}.png"
        gif = self.dir / f"{name}.gif" if window else None
        return self.engine.run(config, log, png, gif, window=window, **kw), png, gif

    def test_same_log_same_frames(self):
        log = scripted_log(60)
        a, png_a, _ = self.run_engine(log, "a")
        b, png_b, _ = self.run_engine(log, "b")
        self.assertEqual(a["frame_hash"], b["frame_hash"])
        self.assertEqual(png_a.read_bytes(), png_b.read_bytes())
        self.assertEqual(a, b)

    def test_rendering_does_not_change_the_game(self):
        # Rendering only the last tic vs. the last 140 must give the same result.
        log = scripted_log(60)
        a, _, _ = self.run_engine(log, "a", window=0)
        b, _, gif = self.run_engine(log, "b", window=140)
        self.assertEqual(a["frame_hash"], b["frame_hash"])
        self.assertTrue(gif.read_bytes().startswith(b"GIF89a"))

    def test_prefix_replay_matches(self):
        # Replaying a prefix of the log reproduces the earlier frame exactly.
        log = scripted_log(30)
        half = len(log) // 2
        early, _, _ = self.run_engine(log[:half], "early")
        again, _, _ = self.run_engine(log[:half], "again")
        full, _, _ = self.run_engine(log, "full")
        self.assertEqual(early["frame_hash"], again["frame_hash"])
        self.assertNotEqual(early["frame_hash"], full["frame_hash"])

    def test_seed_changes_the_game(self):
        # Bullet puffs land at random heights, so firing shows the RNG on screen.
        hashes = {self.run_engine("f" * 30, f"s{s}", config=dict(CONFIG, seed=s))[0]["frame_hash"]
                  for s in range(4)}
        self.assertGreater(len(hashes), 1)

    def test_outputs(self):
        log = scripted_log(5)
        status, png, gif = self.run_engine(log, "out", window=len(log))
        self.assertTrue(png.read_bytes().startswith(PNG_SIG))
        # IHDR width/height: 640x400
        self.assertEqual(png.read_bytes()[16:24], (640).to_bytes(4, "big") + (400).to_bytes(4, "big"))
        self.assertLess(gif.stat().st_size, 3_000_000)
        for key in ("map_name", "health", "armor", "ammo", "kills", "dead", "levels_completed"):
            self.assertIn(key, status)
        self.assertEqual(status["tics"], len(log))

    def test_level_exit_skips_tally_screen(self):
        status, _, _ = self.run_engine("w" * 60, "exit", exit_at=20)
        self.assertEqual(status["map_name"], "E1M2")
        self.assertEqual(status["gamestate"], "level")
        self.assertEqual(status["levels_completed"], 1)

    def test_last_map_of_episode_ends_in_finale(self):
        status, _, _ = self.run_engine("w" * 60, "fin", config=dict(CONFIG, map=8), exit_at=20)
        self.assertTrue(status["episode_complete"])

    def test_bad_log_is_rejected(self):
        from gitdoom.engine import EngineError
        with self.assertRaises(EngineError):
            self.run_engine("w$x", "bad")


@unittest.skipUnless(HAVE_ENGINE, "engine not built (run make)")
class SmokeGameTest(unittest.TestCase):
    def test_scripted_game(self):
        moves = ["w3", "a2 f2", "d3 w2", "f3", "u", "2 f", "w5 u", "s2 a3", "q2 e2", "w10"]
        with tempfile.TemporaryDirectory() as tmp:
            game, welcome = Game.create("personal", 1, "alice", 3, 1, 1, Path(tmp), Engine(), LINKS, T0,
                                        random.Random(3))
            res = game.process([comment(i + 1, m) for i, m in enumerate(moves)], T0)
            self.assertEqual(res.moves, len(moves))
            self.assertEqual(len(res.replies), len(moves))
            for seq in range(2, len(moves) + 2):
                png = Path(tmp) / "frames" / f"{seq:05d}.png"
                gif = Path(tmp) / "frames" / f"{seq:05d}.gif"
                self.assertTrue(png.read_bytes().startswith(PNG_SIG), png)
                self.assertTrue(gif.read_bytes().startswith(b"GIF89a"), gif)
            self.assertEqual(game.state["status"]["map_name"], "E1M1")


if __name__ == "__main__":
    unittest.main()
