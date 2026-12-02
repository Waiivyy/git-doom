import unittest

from tests import helpers  # noqa: F401  (sets up the import path)
from gitdoom import commands


class ParseTest(unittest.TestCase):
    def test_simple_moves(self):
        self.assertEqual(commands.parse("w a f").commands, ["w", "a", "f"])
        self.assertEqual(commands.parse("W  A\nF").commands, ["w", "a", "f"])

    def test_repeat_shorthand(self):
        self.assertEqual(commands.parse("w3").commands, ["w", "w", "w"])
        self.assertEqual(commands.parse("w3 a f").commands, ["w", "w", "w", "a", "f"])
        self.assertEqual(commands.parse(".2 u").commands, [".", ".", "u"])

    def test_weapons(self):
        self.assertEqual(commands.parse("2 f").commands, ["2", "f"])
        for bad in ("0", "8", "9", "23", "2x"):
            self.assertFalse(commands.parse(bad).ok, bad)

    def test_limit_counts_expanded_commands(self):
        self.assertTrue(commands.parse("w20").ok)
        self.assertTrue(commands.parse("w10 a10").ok)
        self.assertEqual(commands.parse("w10 a11").error, "too_many")
        self.assertEqual(commands.parse("w21").error, "too_many")
        self.assertEqual(commands.parse("w99").error, "too_many")
        self.assertEqual(commands.parse(" ".join("w" * 21)).error, "too_many")

    def test_rejects_anything_else(self):
        for body in ("hello", "w3 please", "w0", "w-1", "w1.5", "ww", "x", "w;a", "w,a",
                     "w\ta\x00", "<script>", "@someone", "w3 a f!"):
            self.assertFalse(commands.parse(body).ok, repr(body))

    def test_injection_attempts_are_rejected(self):
        for body in ("$(whoami)", "`whoami`", "w3 `id`", "w; rm -rf /", "w && curl x",
                     "${{ github.token }}", "w3 $(cat /etc/passwd)", "'; DROP TABLE"):
            mv = commands.parse(body)
            self.assertFalse(mv.ok, body)
            self.assertEqual(mv.commands, [])

    def test_inline_code_and_quotes(self):
        self.assertEqual(commands.parse("`w3 a`").commands, ["w", "w", "w", "a"])
        self.assertEqual(commands.parse("> Next: comment moves\n\nw2").commands, ["w", "w"])
        self.assertFalse(commands.parse("`w` `a`").ok)

    def test_restart(self):
        self.assertTrue(commands.parse("restart").restart)
        self.assertTrue(commands.parse("  RESTART \n").restart)
        self.assertTrue(commands.parse("`restart`").restart)
        self.assertFalse(commands.parse("restart w3").ok)
        self.assertFalse(commands.parse("restarts").ok)

    def test_empty(self):
        self.assertEqual(commands.parse("").error, "empty")
        self.assertEqual(commands.parse(None).error, "empty")
        self.assertEqual(commands.parse("> only a quote").error, "empty")

    def test_canonical_text(self):
        self.assertEqual(commands.parse("w w w a f f").text(), "w3 a f2")
        self.assertEqual(commands.parse("u u 2 2").text(), "u u 2 2")
        self.assertEqual(commands.parse("restart").text(), "restart")


class TicsTest(unittest.TestCase):
    def test_held_commands_fill_the_slot(self):
        self.assertEqual(commands.to_tics(["w", "a"], 3), "wwwaaa")
        self.assertEqual(commands.to_tics(["f"], 7), "fffffff")

    def test_tap_commands_are_one_tic(self):
        self.assertEqual(commands.to_tics(["u", "3"], 4), "u...3...")

    def test_length(self):
        mv = commands.parse("w3 a f u 2 .")
        self.assertEqual(len(commands.to_tics(mv.commands, 7)), 8 * 7)

    def test_bad_tics_per_command(self):
        with self.assertRaises(ValueError):
            commands.to_tics(["w"], 0)


if __name__ == "__main__":
    unittest.main()
