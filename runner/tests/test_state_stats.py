import unittest

from tests.helpers import T0
from gitdoom import actions, state as gstate, stats


class MapTest(unittest.TestCase):
    def test_further(self):
        self.assertEqual(gstate.further("E1M3", "E1M2"), "E1M3")
        self.assertEqual(gstate.further("E1M9", "E2M1"), "E2M1")
        self.assertEqual(gstate.further(None, "E1M1"), "E1M1")
        self.assertEqual(gstate.further("E1M1", None), "E1M1")
        self.assertEqual(gstate.map_key("junk"), (0, 0))

    def test_config_validation(self):
        with self.assertRaises(ValueError):
            gstate.new_config(6, 1, 1, 0)
        with self.assertRaises(ValueError):
            gstate.new_config(3, 5, 1, 0)
        self.assertEqual(gstate.new_config(3, 1, 1, 300)["seed"], 300 & 0xFF)

    def test_iso_roundtrip(self):
        self.assertEqual(gstate.parse_iso(gstate.iso(T0)), T0)


class StatsTest(unittest.TestCase):
    def test_delta(self):
        s = stats.apply_delta(None, T0, moves=3, deaths=1, furthest="E1M2", started=1, active=1)
        s = stats.apply_delta(s, T0, moves=2, furthest="E1M1")
        self.assertEqual((s["total_moves"], s["deaths"], s["furthest"], s["games_started"], s["active_games"]),
                         (5, 1, "E1M2", 1, 1))

    def test_recompute(self):
        states = [
            {"kind": "personal", "moves": 4, "deaths": 1, "furthest": "E1M3"},
            {"kind": "personal", "moves": 1, "deaths": 0, "furthest": None},
            {"kind": "community", "moves": 10, "deaths": 2, "furthest": "E2M1"},
        ]
        s = stats.recompute(states, active_games=1, now=T0)
        self.assertEqual((s["total_moves"], s["deaths"], s["furthest"], s["games_started"], s["active_games"]),
                         (15, 3, "E2M1", 2, 1))

    def test_card_svg(self):
        svg = stats.render_card(stats.apply_delta(None, T0, moves=1234, furthest="E1M4"))
        self.assertTrue(svg.startswith("<svg"))
        self.assertIn("1,234", svg)
        self.assertIn("E1M4", svg)

    def test_feed_escapes_and_truncates(self):
        st = {"moves": 2, "history": [
            {"move": 1, "user": "a&b", "text": "w3", "at": gstate.iso(T0), "map": "E1M1"},
            {"move": 2, "user": "c", "text": "w a " * 20, "at": gstate.iso(T0), "map": "E1M1"},
        ]}
        svg = stats.render_feed(st)
        self.assertIn("a&amp;b", svg)
        self.assertIn("…", svg)
        self.assertLess(svg.index(">c<"), svg.index("a&amp;b"))  # newest first


class FormTest(unittest.TestCase):
    def test_parse_issue_form(self):
        body = "### Skill\n\nUltra-Violence\n\n### Starting map\n\nE2M4\n"
        self.assertEqual(actions.parse_form(body), (4, 2, 4))

    def test_defaults_on_junk(self):
        self.assertEqual(actions.parse_form(None), (3, 1, 1))
        self.assertEqual(actions.parse_form("### Skill\n\n$(whoami)\n\n### Starting map\n\nE9M9"), (3, 1, 1))
        self.assertEqual(actions.parse_form("### Skill\r\n\r\nNightmare!\r\n"), (5, 1, 1))

    def test_game_kind(self):
        self.assertEqual(actions.game_kind({"labels": [{"name": "community-game"}]}), "community")
        self.assertEqual(actions.game_kind({"labels": [{"name": "new-game"}]}), "personal")
        self.assertIsNone(actions.game_kind({"labels": [{"name": "bug"}]}))
        self.assertEqual(actions.prefix_for("personal", 12), "games/12")
        self.assertEqual(actions.prefix_for("community", 12), "community")


if __name__ == "__main__":
    unittest.main()
