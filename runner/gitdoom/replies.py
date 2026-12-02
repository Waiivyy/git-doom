"""Bot reply text. Kept short: a frame, a status line, what to do next."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import quote

from .commands import MAX_COMMANDS
from .state import SKILLS, map_name


@dataclass
class Links:
    repo_url: str      # https://github.com/owner/repo
    image_base: str    # where files under the game dir are served from, ends with "/"

    def image(self, rel: str) -> str:
        return self.image_base + quote(rel)

    @property
    def controls(self) -> str:
        return self.repo_url + "#how-to-play"

    @property
    def new_game(self) -> str:
        return self.repo_url + "/issues/new?template=new-game.yml"

    @property
    def community(self) -> str:
        return self.repo_url + "/issues?q=is%3Aissue+is%3Aopen+label%3Acommunity-game"


CONTROLS_TABLE = """\
| Command | Action |
|---|---|
| `w` / `s` | forward / back |
| `a` / `d` | turn left / right (15° each) |
| `q` / `e` | strafe left / right |
| `f` | fire |
| `u` | use (doors, switches) |
| `1`-`7` | switch weapon |
| `.` | wait |
| `restart` | start over (your own games only) |"""


def status_line(status: dict) -> str:
    ammo = status.get("ammo")
    return (
        f"Health {status['health']} | Armor {status['armor']} | "
        f"Ammo {'-' if ammo is None else ammo} | Kills {status['kills']} | {status['map_name']}"
    )


def frame(links: Links, png: str) -> str:
    return f"![frame]({links.image(png)})"


def replay(links: Links, gif: str) -> str:
    return (
        "<details><summary>Replay this move</summary>\n\n"
        f'<img src="{links.image(gif)}" alt="replay" width="640">\n\n'
        "</details>"
    )


def next_hint(links: Links) -> str:
    return f"Next: comment moves like `w3 a f`. [Controls]({links.controls})"


def welcome(links: Links, state: dict, png: str) -> str:
    cfg = state["config"]
    where = map_name(cfg["episode"], cfg["map"])
    if state["kind"] == "community":
        intro = (
            "**Community game.** Everyone here controls the same marine. "
            f"Comment a move and it joins the run, credited to you on the [README]({links.repo_url})."
        )
    else:
        intro = f"**New game on {where}** ({SKILLS[cfg['skill']]}). This issue is your save slot."
    return "\n\n".join([
        intro,
        frame(links, png),
        f"Comment your moves to play. Separate commands with spaces and add a number to "
        f"repeat one (`w3` is `w w w`), up to {MAX_COMMANDS} per comment.",
        CONTROLS_TABLE,
        "Try `w3 a f` to get going.",
    ])


def move(links: Links, state: dict, status: dict, png: str, gif: str,
         header: list[str], footer: str | None) -> str:
    parts = list(header)
    parts.append(frame(links, png))
    parts.append(replay(links, gif))
    tail = status_line(status)
    tail += "\n" + (footer if footer else next_hint(links))
    parts.append(tail)
    return "\n\n".join(parts)


def credit(user: str, number: int, text: str) -> str:
    return f"Move {number} by [{user}](https://github.com/{quote(user)}): `{text}`"


def level_complete(done: list[str], now_on: str) -> str:
    cleared = ", ".join(done)
    return f"**Level complete!** {cleared} cleared. Now on {now_on}."


def died_personal() -> str:
    return "You died. Comment `restart` to try again."


def died_community(where: str, next_where: str) -> str:
    return f"The marine died on {where}. The next move starts a fresh run on {next_where}."


def episode_complete(episode: int, next_where: str) -> str:
    return f"**Episode {episode} complete!** The next move starts {next_where}."


def game_won() -> str:
    return ("**You beat all four episodes.** That's the whole game. Thanks for playing! "
            "Closing this one, start another any time.")


def restarted(links: Links, where: str, png: str) -> str:
    return "\n\n".join([f"**Fresh start** on {where}.", frame(links, png), next_hint(links)])


def help_text(links: Links, error: str) -> str:
    if error == "too_many":
        first = f"That's more than {MAX_COMMANDS} commands. Split it over a few comments."
    else:
        first = (
            "I couldn't read that as a move. Separate commands with spaces and add a number "
            f"to repeat one (`w3` is `w w w`), up to {MAX_COMMANDS} per comment."
        )
    return "\n\n".join([first, CONTROLS_TABLE])


def cooldown(seconds: int) -> str:
    return f"Too quick: one move every {seconds} seconds. That one was skipped."


def still_dead() -> str:
    return "You're dead. Comment `restart` to start over."


def restart_community() -> str:
    return "`restart` only works in your own games. This run keeps going until the marine dies."


def game_over(links: Links) -> str:
    return f"This game is over. [Start a new one]({links.new_game})."


def not_your_game(links: Links, owner: str) -> str:
    return (
        f"This is {owner}'s game, so only they can move here. "
        f"[Start your own]({links.new_game}) or join the [community game]({links.community})."
    )


def too_many_games(links: Links, limit: int) -> str:
    return (
        f"You already have {limit} games running. Finish or close one first, "
        f"or join the [community game]({links.community})."
    )


def inactive(days: int) -> str:
    return f"Closing this game after {days} days without a move. Start a new one any time."
