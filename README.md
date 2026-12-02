<div align="center">

# git doom

**Play Doom inside GitHub Issues. Every move runs in GitHub Actions.**

<img src="docs/hero.gif" alt="A marine runs down a corridor and takes out two zombies" width="640">

<a href="https://github.com/Waiivyy/git-doom/issues/new?template=new-game.yml"><img src="docs/start-button.svg" alt="Start your own game" height="64"></a>

</div>

Open an issue and you get a frame. Comment `w3 a f` and you get the next one, plus a GIF of what happened in between. Every issue is its own save slot, so any number of people can play at once. There is also one shared game where everybody steers the same marine.

## Community game

Everyone controls the same marine in the pinned [Community game](https://github.com/Waiivyy/git-doom/issues?q=is%3Aissue+is%3Aopen+label%3Acommunity-game) issue. Comment a move there and it joins the run, with your name on it below.

<p align="center">
  <img src="https://raw.githubusercontent.com/Waiivyy/git-doom/games/community/latest.png" alt="Latest frame of the community game" width="640">
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/Waiivyy/git-doom/games/community/feed.svg" alt="The last ten moves in the community game" width="640">
</p>

## Live stats

<p align="center">
  <img src="https://raw.githubusercontent.com/Waiivyy/git-doom/games/stats/card.svg" alt="Active games, total moves, furthest map and deaths" width="640">
</p>

## How to play

1. [Start a game](https://github.com/Waiivyy/git-doom/issues/new?template=new-game.yml). Pick a skill and a starting map and submit. Your first frame shows up in under a minute.
2. Comment a move: up to 20 commands separated by spaces. Add a number to repeat one, so `w3` is `w w w`.
3. The bot replies with the new frame and a replay of your move. Keep going.

| Command | Action |
|---|---|
| `w` / `s` | forward / back |
| `a` / `d` | turn left / right (15° each) |
| `q` / `e` | strafe left / right |
| `f` | fire |
| `u` | use (doors, switches) |
| `1`-`7` | switch weapon |
| `.` | wait |
| `restart` | start over (your own games only) |

Some moves to try:

| Comment | What it does |
|---|---|
| `w3` | run forward for a moment |
| `a6` | turn 90° left |
| `d12` | turn around |
| `w2 u` | walk up to a door and open it |
| `f5` | keep shooting for about a second |
| `3 .4 f` | switch to the shotgun, wait for it to come up, fire |
| `q2 f e2 f` | strafe, shoot, strafe back, shoot |

Each command lasts 7 game tics, which is 0.2 seconds. Weapons take about a second to swap, so wait a few `.` before firing. When you die, comment `restart`. Finish a map and you go straight on to the next one.

House rules: only the person who opened a game can move in it, one move every 10 seconds, at most two games per person at a time, and games with no moves for 7 days get closed.

## How it works

```mermaid
flowchart LR
    A["Comment: w3 a f"] --> B["GitHub Action"]
    B --> C["Replay engine"]
    C --> D["Frame + GIF"]
    D --> E["games branch"]
    E --> F["Reply in the issue"]
```

A game is stored as its settings plus every input it has ever had, one entry per game tic. Doom is deterministic: with the same inputs and the same random seed it plays out exactly the same way, which is how its demo recordings work. So there are no save files. Each move replays the whole log from the start in a headless build of the engine, which takes a fraction of a second, and only the last few seconds are rendered. A game is nothing but its own log in its own directory, so ten players means ten games that cannot get in each other's way.

The engine is [doomgeneric](https://github.com/ozkl/doomgeneric) with a small headless backend in [`engine/headless`](engine/headless): no window, no audio, no clock. The orchestrator in [`runner/`](runner) is plain Python. Game data lives on the [`games`](https://github.com/Waiivyy/git-doom/tree/games) branch, so `main` does not get a commit for every move.

## Limits

- It's turn based. You look at a frame, decide, comment. Nothing moves while you think.
- A move takes roughly 20 to 40 seconds, most of it waiting for an Actions runner.
- No audio.
- Only the last 30 frames of a game are kept, so images in older comments eventually disappear.

## Credits and license

Made by [@Waiivyy](https://github.com/Waiivyy).

- The Doom engine source code by id Software, released under the GPL.
- [doomgeneric](https://github.com/ozkl/doomgeneric) by ozkl, the portable Doom this is built on.
- Game data from the [Freedoom](https://freedoom.github.io) project, under its own [license](wad/COPYING-freedoom.txt). No commercial Doom data is used.

Licensed under the [GNU General Public License v2](LICENSE).

git doom is a fan project. It is not affiliated with or endorsed by id Software, Bethesda or ZeniMax.

## For maintainers

### Local development

You need a C compiler, `make`, zlib, Python 3.10 or newer, `curl` and `unzip`.

```bash
make
```

```bash
make test
```

```bash
python3 runner/play_local.py --moves "w3 a f"
```

`make` builds `build/doom-headless` and downloads `wad/freedoom1.wad` (checksum verified). `make test` runs the parser, state and pruning tests, the determinism tests and a short scripted game. `play_local.py` keeps a game in a temp directory between calls, prints the reply the bot would post and writes the frames next to it. Use `--new` to start over and `--script moves.txt` to play one move per line.

### One-time setup

After the first push, run this once with the GitHub CLI logged in:

```bash
python3 scripts/setup.py
```

It creates the `new-game` and `community-game` labels and the `games` branch, sets the description and topics, and opens and pins the Community game issue. It is safe to run again.

The workflows ask for the permissions they need. If runs fail with a 403 when pushing or commenting, check Settings → Actions → General → Workflow permissions and pick "Read and write".

### Layout

| Path | What |
|---|---|
| `engine/doomgeneric` | vendored doomgeneric, with three small marked changes ([details](engine/README.md)) |
| `engine/headless` | headless driver, PNG and GIF writers |
| `runner/` | orchestrator: parser, game logic, GitHub API, publishing to `games` |
| `.github/workflows` | `new-game`, `play`, `housekeeping` and `ci` |
| `scripts/` | setup and the Freedoom download |
