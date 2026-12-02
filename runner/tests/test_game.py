import random
import tempfile
import unittest
from pathlib import Path

from tests.helpers import LINKS, T0, FakeEngine, comment
from gitdoom import state as gstate
from gitdoom.game import COOLDOWN_SECONDS, KEEP_FRAMES, Game, prune


def new_game(tmp, engine=None, kind="personal", **kw):
    engine = engine or FakeEngine()
    owner = None if kind == "community" else "alice"
    game, welcome = Game.create(kind, 7, owner, kw.get("skill", 3), kw.get("episode", 1),
                                kw.get("map", 1), Path(tmp), engine, LINKS, T0, random.Random(1))
    return game, welcome, engine


class GameTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_new_game_renders_first_frame(self):
        game, welcome, engine = new_game(self.dir)
        self.assertTrue((self.dir / "frames" / "00001.png").exists())
        self.assertTrue((self.dir / "state.json").exists())
        self.assertIn("frames/00001.png", welcome)
        self.assertIn("**New game on E1M1** (Hurt me plenty).", welcome)
        self.assertIn("| `f` | fire |", welcome)
        self.assertEqual(engine.runs[0]["log"], "")

    def test_move_appends_to_log_and_replays_from_start(self):
        game, _, engine = new_game(self.dir)
        res = game.process([comment(1, "w3 a")], T0)
        self.assertEqual(res.moves, 1)
        self.assertEqual(game.state["log"], "w" * 21 + "a" * 7)
        game.process([comment(2, "f")], T0)
        self.assertEqual(engine.runs[-1]["log"], "w" * 21 + "a" * 7 + "f" * 7)
        self.assertEqual(engine.runs[-1]["window"], 7)
        self.assertIn("Health 100 | Armor 0 | Ammo 50 | Kills 0 | E1M1", res.replies[0])
        self.assertIn("Replay this move", res.replies[0])

    def test_processes_every_unseen_comment_in_order(self):
        game, _, engine = new_game(self.dir)
        res = game.process([comment(3, "a"), comment(1, "w"), comment(2, "s")], T0)
        self.assertEqual(res.moves, 3)
        self.assertEqual(game.state["log"], "w" * 7 + "s" * 7 + "a" * 7)
        self.assertEqual(game.state["last_comment_id"], 3)
        self.assertEqual(len(res.replies), 3)

    def test_dedup_by_comment_id(self):
        game, _, engine = new_game(self.dir)
        game.process([comment(1, "w"), comment(2, "a")], T0)
        runs = len(engine.runs)
        res = game.process([comment(1, "w"), comment(2, "a")], T0)
        self.assertFalse(res.changed)
        self.assertEqual(res.replies, [])
        self.assertEqual(len(engine.runs), runs)
        res = game.process([comment(1, "w"), comment(2, "a"), comment(3, "d")], T0)
        self.assertEqual(res.moves, 1)
        self.assertEqual(game.state["log"].count("d"), 7)

    def test_rejected_comments_still_advance_the_pointer(self):
        game, _, _ = new_game(self.dir)
        res = game.process([comment(5, "$(whoami)")], T0)
        self.assertEqual(game.state["last_comment_id"], 5)
        self.assertEqual(game.state["log"], "")
        self.assertIn("couldn't read that", res.replies[0])
        self.assertNotIn("whoami", res.replies[0])

    def test_bot_comments_are_ignored(self):
        game, _, _ = new_game(self.dir)
        res = game.process([comment(1, "w3", user="github-actions[bot]", bot=True)], T0)
        self.assertEqual(res.replies, [])
        self.assertEqual(game.state["log"], "")
        self.assertEqual(game.state["last_comment_id"], 1)

    def test_only_owner_moves_and_others_get_one_note(self):
        game, _, _ = new_game(self.dir)
        res = game.process([comment(1, "w", user="bob"), comment(2, "w", user="bob"),
                            comment(3, "w", user="Alice")], T0)
        self.assertEqual(res.moves, 1)
        self.assertEqual(len([r for r in res.replies if "alice's game" in r]), 1)

    def test_cooldown(self):
        game, _, _ = new_game(self.dir)
        res = game.process([comment(1, "w", seconds=0), comment(2, "w", seconds=COOLDOWN_SECONDS - 1),
                            comment(3, "w", seconds=COOLDOWN_SECONDS + 1)], T0)
        self.assertEqual(res.moves, 2)
        self.assertIn("Too quick", res.replies[1])

    def test_cooldown_is_per_user_in_community(self):
        game, _, _ = new_game(self.dir, kind="community")
        res = game.process([comment(1, "w", user="a", seconds=0), comment(2, "w", user="b", seconds=1),
                            comment(3, "w", user="a", seconds=2)], T0)
        self.assertEqual(res.moves, 2)

    def test_death_then_restart(self):
        engine = FakeEngine(lambda cfg, log: {"dead": "f" in log, "health": 0 if "f" in log else 100})
        game, _, _ = new_game(self.dir, engine)
        res = game.process([comment(1, "f")], T0)
        self.assertEqual(res.deaths, 1)
        self.assertIn("You died. Comment `restart` to try again.", res.replies[0])
        res = game.process([comment(2, "w")], T0)
        self.assertEqual(res.moves, 0)
        self.assertIn("You're dead", res.replies[0])
        seed_before = game.state["config"]["seed"]
        res = game.process([comment(3, "restart")], T0)
        self.assertIn("Fresh start", res.replies[0])
        self.assertEqual(game.state["log"], "")
        self.assertEqual(game.state["run"], 2)
        self.assertNotEqual(game.state["config"]["seed"], seed_before)
        res = game.process([comment(4, "w")], T0)
        self.assertEqual(res.moves, 1)
        self.assertEqual(game.state["deaths"], 1)

    def test_restart_keeps_the_chosen_start(self):
        game, _, engine = new_game(self.dir, episode=2, map=5)
        game.process([comment(1, "w"), comment(2, "restart")], T0)
        self.assertEqual((game.state["config"]["episode"], game.state["config"]["map"]), (2, 5))

    def test_community_cannot_restart_and_resets_on_death(self):
        engine = FakeEngine(lambda cfg, log: {"dead": "f" in log})
        game, welcome, _ = new_game(self.dir, engine, kind="community")
        self.assertIn("Community game", welcome)
        self.assertIn("No moves yet", (self.dir / "feed.svg").read_text())
        res = game.process([comment(1, "restart", user="x")], T0)
        self.assertIn("only works in your own games", res.replies[0])
        res = game.process([comment(2, "f", user="x")], T0)
        self.assertIn("fresh run on E1M1", res.replies[0])
        self.assertEqual(game.state["log"], "")
        self.assertEqual(game.state["deaths"], 1)
        res = game.process([comment(3, "w", user="y")], T0)
        self.assertEqual(res.moves, 1)

    def test_community_feed_and_latest(self):
        game, _, _ = new_game(self.dir, kind="community")
        game.process([comment(1, "w3 a", user="x"), comment(2, "f", user="<y>")], T0)
        self.assertEqual([h["user"] for h in game.state["history"]], ["x", "<y>"])
        self.assertEqual(game.state["history"][0]["text"], "w3 a")
        self.assertTrue((self.dir / "latest.png").exists())
        feed = (self.dir / "feed.svg").read_text()
        self.assertIn("&lt;y&gt;", feed)
        self.assertNotIn("<y>", feed)

    def test_level_complete_message(self):
        def hook(cfg, log):
            if "u" in log:
                return {"levels_completed": 1, "map": 2, "map_name": "E1M2",
                        "completions": [{"map_name": "E1M1", "tic": 10}]}
        game, _, _ = new_game(self.dir, FakeEngine(hook))
        res = game.process([comment(1, "u")], T0)
        self.assertIn("**Level complete!** E1M1 cleared. Now on E1M2.", res.replies[0])
        self.assertEqual(game.state["furthest"], "E1M2")
        res = game.process([comment(2, "w")], T0)
        self.assertNotIn("Level complete", res.replies[0])
        self.assertEqual(game.state["levels_completed"], 1)

    def test_episode_complete_moves_on(self):
        hook = lambda cfg, log: {"episode_complete": bool(log), "gamestate": "finale"}  # noqa: E731
        game, _, engine = new_game(self.dir, FakeEngine(hook), episode=3, map=8)
        res = game.process([comment(1, "w")], T0)
        self.assertIn("Episode 3 complete", res.replies[0])
        self.assertEqual((game.state["config"]["episode"], game.state["config"]["map"]), (4, 1))
        self.assertEqual(game.state["log"], "")

    def test_last_episode_finishes_personal_game(self):
        hook = lambda cfg, log: {"episode_complete": bool(log)}  # noqa: E731
        game, _, _ = new_game(self.dir, FakeEngine(hook), episode=4, map=8)
        res = game.process([comment(1, "w"), comment(2, "w")], T0)
        self.assertTrue(res.finished)
        self.assertIn("You beat all four episodes", res.replies[0])
        self.assertTrue(game.state["finished"])

    def test_unique_frame_names_and_pruning(self):
        game, _, _ = new_game(self.dir)
        for i in range(1, KEEP_FRAMES + 6):
            game.process([comment(i, "w")], T0)
        frames = sorted(p.name for p in (self.dir / "frames").iterdir())
        pngs = [f for f in frames if f.endswith(".png")]
        self.assertEqual(len(pngs), KEEP_FRAMES)
        self.assertEqual(pngs[-1], f"{KEEP_FRAMES + 6:05d}.png")
        self.assertEqual(len(set(pngs)), len(pngs))

    def test_close_keeps_only_final_frame(self):
        game, _, _ = new_game(self.dir)
        for i in range(1, 5):
            game.process([comment(i, "w")], T0)
        game.close()
        self.assertEqual(sorted(p.name for p in (self.dir / "frames").iterdir()), ["00005.png"])
        self.assertTrue(gstate.load(self.dir / "state.json")["closed"])

    def test_engine_failure_does_not_lose_state(self):
        from gitdoom.engine import EngineError

        class Broken(FakeEngine):
            def run(self, config, log, png, gif=None, window=0, exit_at=None):
                if log:
                    raise EngineError("boom")
                return super().run(config, log, png, gif, window)

        game, _, _ = new_game(self.dir, Broken())
        res = game.process([comment(1, "w")], T0)
        self.assertEqual(game.state["log"], "")
        self.assertEqual(res.moves, 0)
        self.assertIn("Something went wrong", res.replies[0])

    def test_state_roundtrip(self):
        game, _, _ = new_game(self.dir)
        game.process([comment(1, "w3")], T0)
        loaded = gstate.load(self.dir / "state.json")
        self.assertEqual(loaded, game.state)


class PruneTest(unittest.TestCase):
    def test_prune_ignores_other_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            frames = Path(tmp) / "frames"
            frames.mkdir()
            for i in range(1, 6):
                (frames / f"{i:05d}.png").write_text("x")
                (frames / f"{i:05d}.gif").write_text("x")
            (frames / "notes.txt").write_text("x")
            removed = prune(Path(tmp), keep=2)
            self.assertEqual(len(removed), 6)
            self.assertEqual(sorted(p.name for p in frames.iterdir()),
                             ["00004.gif", "00004.png", "00005.gif", "00005.png", "notes.txt"])

    def test_prune_missing_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(prune(Path(tmp), keep=3), [])


if __name__ == "__main__":
    unittest.main()
