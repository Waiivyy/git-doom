<a id="readme-top"></a>

<p align="center">
  <img src="docs/art/banner.svg" alt="git doom: play Doom inside GitHub Issues. Every move runs in GitHub Actions." width="100%">
</p>

<p align="center">
  <a href="https://github.com/Waiivyy/git-doom/issues/new?template=new-game.yml"><img src="https://img.shields.io/badge/play-start%20a%20game-f2552c?style=for-the-badge&labelColor=1a1310" alt="Start a game"></a>
  <a href="https://github.com/Waiivyy/git-doom/issues/1"><img src="https://img.shields.io/badge/community-join%20the%20run-ffb347?style=for-the-badge&labelColor=1a1310" alt="Join the community game"></a>
  <a href="#live-stats"><img src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FWaiivyy%2Fgit-doom%2Fgames%2Fstats%2Fstats.json&query=%24.total_moves&label=moves%20played&style=for-the-badge&color=f2552c&labelColor=1a1310&cacheSeconds=300" alt="Moves played"></a>
  <a href="#live-stats"><img src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FWaiivyy%2Fgit-doom%2Fgames%2Fstats%2Fstats.json&query=%24.active_games&label=games%20running&style=for-the-badge&color=ffb347&labelColor=1a1310&cacheSeconds=300" alt="Games running"></a>
  <br>
  <a href="https://github.com/Waiivyy/git-doom/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/Waiivyy/git-doom/ci.yml?branch=main&style=for-the-badge&label=ci&labelColor=1a1310" alt="CI status"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--2.0-b9a48f?style=for-the-badge&labelColor=1a1310" alt="License: GPL-2.0"></a>
  <a href="https://github.com/ozkl/doomgeneric"><img src="https://img.shields.io/badge/engine-doomgeneric-8c7766?style=for-the-badge&labelColor=1a1310" alt="Engine: doomgeneric"></a>
  <a href="https://freedoom.github.io"><img src="https://img.shields.io/badge/game%20data-Freedoom-8c7766?style=for-the-badge&labelColor=1a1310" alt="Game data: Freedoom"></a>
</p>

<p align="center">
  <a href="#play-in-three-steps"><b>Play</b></a>
  &nbsp;·&nbsp;
  <a href="#controls"><b>Controls</b></a>
  &nbsp;·&nbsp;
  <a href="#community-game"><b>Community game</b></a>
  &nbsp;·&nbsp;
  <a href="#gallery"><b>Gallery</b></a>
  &nbsp;·&nbsp;
  <a href="#how-it-works"><b>How it works</b></a>
  &nbsp;·&nbsp;
  <a href="#faq"><b>FAQ</b></a>
</p>

<p align="center">
  <img src="docs/hero.gif" alt="A marine runs down a corridor and takes out two zombies" width="720">
  <br>
  <sub>Real gameplay, rendered by the engine from the comment <code>w9 a f4 f4 a2 f4 f4 w3</code>.</sub>
</p>

<p align="center">
  <a href="https://github.com/Waiivyy/git-doom/issues/new?template=new-game.yml"><img src="docs/art/button-start.svg" alt="Start your own game" height="56"></a>
  &nbsp;
  <a href="https://github.com/Waiivyy/git-doom/issues/1"><img src="docs/art/button-community.svg" alt="Join the community game" height="56"></a>
</p>

Open an issue and you get a frame. Comment `w3 a f` and you get the next one, plus a GIF of what happened in between. Every issue is its own save slot, so any number of people can play at once, and there is one shared game where everybody steers the same marine.

> [!TIP]
> New here? Hit **Start your own game**, submit the form, and comment `w3 a f` on your issue once the first frame shows up.

## Play in three steps

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/art/steps-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/art/steps-light.svg">
  <img src="docs/art/steps-light.svg" alt="1. Open an issue. 2. Comment a move. 3. Get the next frame." width="100%">
</picture>

1. **[Open a game](https://github.com/Waiivyy/git-doom/issues/new?template=new-game.yml).** Pick a skill and a starting map. Your first frame shows up in under a minute.
2. **Comment a move.** Up to 20 commands separated by spaces. Add a number to repeat one, so `w3` is `w w w`.
3. **Watch the reply.** The bot answers with the new frame and a replay of your move. Keep going.

## Controls

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/art/controls-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/art/controls-light.svg">
  <img src="docs/art/controls-light.svg" alt="Controls: q w e, a s d to move and turn, f to fire, u to use, . to wait, 1 to 7 for weapons, restart to start over" width="100%">
</picture>

| Command | Action | | Command | Action |
|:-:|---|---|:-:|---|
| <kbd>w</kbd> / <kbd>s</kbd> | forward / back | | <kbd>f</kbd> | fire |
| <kbd>a</kbd> / <kbd>d</kbd> | turn left / right, 15° each | | <kbd>u</kbd> | use (doors, switches) |
| <kbd>q</kbd> / <kbd>e</kbd> | strafe left / right | | <kbd>1</kbd> … <kbd>7</kbd> | switch weapon |
| <kbd>.</kbd> | wait | | `restart` | start over (your own games) |

Each command lasts 7 game tics, which is 0.2 seconds of game time.[^tics]

<details>
<summary><b>Moves to try</b></summary>
<br>

| Comment | What it does |
|---|---|
| `w3` | run forward for a moment |
| `a6` | turn 90° left |
| `d12` | turn around |
| `w2 u` | walk up to a door and open it |
| `f5` | keep shooting for about a second |
| `3 .4 f` | switch to the shotgun, wait for it to come up, fire |
| `q2 f e2 f` | strafe, shoot, strafe back, shoot |
| `w9 a f4 f4` | the opening of the clip at the top of this page |

</details>

> [!TIP]
> Weapons take about a second to swap. Put a few `.` between the number and `f`, like `3 .4 f`.

> [!NOTE]
> House rules: only the person who opened a game can move in it, one move every 10 seconds, at most two games per person at a time, and games with no moves for a week get closed. When you die, comment `restart`. Finish a map and you go straight on to the next one.

## What a move looks like

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screens/issue-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="docs/screens/issue-light.png">
  <img src="docs/screens/issue-light.png" alt="A comment with the move w2 f3 and the bot's reply: the new frame, a collapsed replay, and the status line" width="600">
</picture>

A real exchange from the community game. You comment, the bot answers in the same issue with the new frame, a collapsed **Replay this move** GIF and a status line: health, armor, ammo, kills and the map you are on.

## Community game

Everyone controls the same marine in the pinned [Community game](https://github.com/Waiivyy/git-doom/issues/1). Comment a move there and it joins the run, with your name on it below. When the marine dies, the next move starts a fresh run.

<p align="center">
  <a href="https://github.com/Waiivyy/git-doom/issues/1"><img src="https://raw.githubusercontent.com/Waiivyy/git-doom/games/community/latest.png" alt="Latest frame of the community game" width="640"></a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/Waiivyy/git-doom/games/community/feed.svg" alt="The last ten moves in the community game" width="640">
</p>

<p align="center"><sub>Live from the <code>games</code> branch. Refreshes within about five minutes of a move.</sub></p>

## Live stats

<p align="center">
  <img src="https://raw.githubusercontent.com/Waiivyy/git-doom/games/stats/card.svg" alt="Active games, total moves, furthest map and deaths" width="640">
</p>

## Gallery

Every image here is a frame the engine rendered from an input log, same as the ones the bot posts.

<table>
  <tr>
    <td align="center"><img src="docs/gallery/e1m1-fight.png" alt="Shooting a zombie in a corridor" width="100%"><br><sub><b>E1M1</b> · close quarters</sub></td>
    <td align="center"><img src="docs/gallery/e2m1-torches.png" alt="A long hall lit by green torches" width="100%"><br><sub><b>E2M1</b> · torch hall</sub></td>
    <td align="center"><img src="docs/gallery/e3m1-hell.png" alt="Red rock walls under a red sky" width="100%"><br><sub><b>E3M1</b> · somewhere warmer</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/gallery/e2m2-lava.png" alt="A lava pool in front of a computer room" width="100%"><br><sub><b>E2M2</b> · mind the floor</sub></td>
    <td align="center"><img src="docs/gallery/e1m3-doors.png" alt="A heavy metal door" width="100%"><br><sub><b>E1M3</b> · try <code>u</code></sub></td>
    <td align="center"><img src="docs/gallery/e1m1-death.png" alt="The view from the floor after dying, two zombies standing over you" width="100%"><br><sub><b>E1M1</b> · comment <code>restart</code></sub></td>
  </tr>
</table>

## How it works

```mermaid
sequenceDiagram
    autonumber
    actor You
    participant Issue as Your issue
    participant Action as GitHub Action
    participant Data as games branch
    participant Engine as Replay engine
    You->>Issue: comment "w3 a f"
    Issue->>Action: issue_comment event
    Action->>Data: load state.json
    Action->>Engine: config + every input so far
    Engine-->>Action: frame.png, move.gif, status
    Action->>Data: commit frame, GIF, longer log
    Action->>Issue: reply with frame and replay
```

A game is stored as its settings plus every input it has ever had, one entry per game tic:

```math
\text{game} \;=\; \text{config} \;+\; \left(\, i_1,\ i_2,\ \dots,\ i_n \,\right)
```

Doom is deterministic: with the same inputs and the same random seed it plays out exactly the same way, which is how its demo recordings work. So there are no save files. Each move replays the whole log from the start in a headless build of the engine, which takes a fraction of a second, and only the last few seconds are rendered. A frame rendered on a laptop is byte for byte the same as the one a GitHub runner posted. A game is nothing but its own log in its own directory, so ten players means ten games that cannot get in each other's way.

<details>
<summary><b>Under the hood</b></summary>
<br>

| Part | What it does |
|---|---|
| **Engine** | [doomgeneric](https://github.com/ozkl/doomgeneric) with a headless backend in [`engine/headless`](engine/headless): no window, no audio, no clock. It runs one tic at a time from the input log and writes a 640×400 PNG, a GIF of the move (kept under 3 MB) and a JSON status. |
| **Orchestrator** | Plain Python in [`runner/`](runner), standard library only. Parses moves with a strict allowlist, runs the engine, writes replies and stats. |
| **Storage** | The [`games`](https://github.com/Waiivyy/git-doom/tree/games) branch: one directory per game with `state.json` and its last 30 frames. `main` never gets a commit for a move. |
| **Workflows** | `new-game` and `play` per issue, `housekeeping` every hour, `ci` on every push. One run per game at a time, and every run handles all comments it has not seen yet. |
| **Races** | Many games push to the same branch. A run that loses the race fetches the new tip and applies its changes again on top. |
| **Safety** | Comment text never reaches a shell or a workflow expression. Actions are pinned to commit SHAs and every workflow asks for the smallest permissions it needs. |
| **Tests** | Parser, state, dedup, pruning and push races, plus determinism: the same log twice must give identical frames. |

```mermaid
flowchart LR
    A["Comment"] --> B["Action"]
    B --> C["Replay engine"]
    C --> D["Frame + GIF"]
    D --> E["games branch"]
    E --> F["Reply"]
```

</details>

## Limits

> [!IMPORTANT]
> - It's turn based. You look at a frame, decide, comment. Nothing moves while you think.
> - A move takes roughly 20 to 40 seconds, most of it waiting for an Actions runner.
> - No audio.
> - Only the last 30 frames of a game are kept, so images in older comments eventually disappear.

## FAQ

<details>
<summary><b>Is this real Doom?</b></summary>
<br>

The engine is: it's the original game code from id Software's source release, through doomgeneric. The levels, monsters and art come from Freedoom[^freedoom], so no commercial game data is involved.

</details>

<details>
<summary><b>Why does a move take half a minute?</b></summary>
<br>

GitHub needs a few seconds to start a runner and check out the code. Replaying your whole game and rendering the move takes well under a second of that.

</details>

<details>
<summary><b>Can someone else play my game?</b></summary>
<br>

No. Only the person who opened the issue can move. Anyone else who comments gets one short note pointing them to their own game or the community game.

</details>

<details>
<summary><b>What happens when I finish a map, or the whole episode?</b></summary>
<br>

You go straight to the next map with everything you were carrying. After the last map of an episode the next move starts the following episode, and beating all four closes the game with a well done.

</details>

<details>
<summary><b>Can I play without GitHub?</b></summary>
<br>

Yes. Build it and run the local player:

```bash
python3 runner/play_local.py --moves "w3 a f"
```

</details>

<details>
<summary><b>What if I type something it doesn't understand?</b></summary>
<br>

Nothing happens to your game. The bot replies with the controls and you try again. Moves are checked against a short list of allowed commands and anything else is ignored.

</details>

## Credits and license

Made by [@Waiivyy](https://github.com/Waiivyy).

- The Doom engine source code by id Software, released under the GPL.
- [doomgeneric](https://github.com/ozkl/doomgeneric) by ozkl, the portable Doom this is built on.
- Game data from the [Freedoom](https://freedoom.github.io) project, under its own [license](wad/COPYING-freedoom.txt).

Licensed under the [GNU General Public License v2](LICENSE).

> [!CAUTION]
> git doom is a fan project. It is not affiliated with or endorsed by id Software, Bethesda or ZeniMax.

## For maintainers

<details>
<summary><b>Local development</b></summary>
<br>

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

</details>

<details>
<summary><b>One-time setup</b></summary>
<br>

After the first push, run this once with the GitHub CLI logged in:

```bash
python3 scripts/setup.py
```

It creates the `new-game` and `community-game` labels and the `games` branch, sets the description and topics, and opens and pins the Community game issue. It is safe to run again.

The workflows ask for the permissions they need. If runs fail with a 403 when pushing or commenting, check Settings → Actions → General → Workflow permissions and pick "Read and write". For link previews, upload [`docs/art/social-preview.png`](docs/art/social-preview.png) under Settings → General → Social preview.

</details>

<details>
<summary><b>Artwork</b></summary>
<br>

The banner, buttons, steps and controls are SVGs generated from code, and the gallery is rendered by the engine:

```bash
python3 scripts/readme_art.py
```

</details>

<details>
<summary><b>Layout</b></summary>
<br>

| Path | What |
|---|---|
| `engine/doomgeneric` | vendored doomgeneric, with three small marked changes ([details](engine/README.md)) |
| `engine/headless` | headless driver, PNG and GIF writers |
| `runner/` | orchestrator: parser, game logic, GitHub API, publishing to `games` |
| `.github/workflows` | `new-game`, `play`, `housekeeping` and `ci` |
| `scripts/` | setup, artwork and the Freedoom download |
| `docs/` | README images |

</details>

> [!WARNING]
> The `games` branch is rewritten into a single commit once a day so old frames really go away. Don't build anything on its history.

---

<p align="center">
  <sub>Made by <a href="https://github.com/Waiivyy">@Waiivyy</a> · <a href="https://github.com/Waiivyy/git-doom/issues/new?template=new-game.yml">start a game</a> · <a href="#readme-top">back to top</a></sub>
</p>

[^tics]: Doom runs at 35 tics per second, so 7 tics is one fifth of a second.
[^freedoom]: Freedoom is a free, open-content game made to run on Doom engines. Its levels, art and sounds are original work by its contributors.
