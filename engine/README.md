# Engine

`doomgeneric/` is [doomgeneric](https://github.com/ozkl/doomgeneric) by ozkl,
vendored from commit `e257a09527062bfb986b6e5e0780839b6cbd5b71` with the
platform backends left out. It is GPL-2.0, like the original Doom source
release by id Software it is based on (via Chocolate Doom).

`headless/` is the platform layer for git doom: no window, no audio and no
clock. `main.c` drives the game one tic at a time from an input log, so a
given config and log always replay to the same frame.

## Changes to the vendored code

Three small changes, all marked in the source:

- `d_main.c`: with `DG_HEADLESS`, `D_DoomLoop` sets up the game but does not
  run tics or draw. The headless driver does both itself.
- `m_config.c`: with `DG_HEADLESS`, there is no config directory, so no
  config file is read or written and no savegame directory is created.
- `m_random.c`: `M_ClearRandom` starts the gameplay RNG at `prndseed`
  instead of 0. It defaults to 0, which is the original behaviour.

## Building

`make engine` from the repo root builds `build/doom-headless`. It needs a C
compiler and zlib. `make wad` fetches Freedoom and checks its SHA-256.

## Command line

```
doom-headless --iwad wad/freedoom1.wad --skill 3 --episode 1 --map 1 --seed 42 \
  --log input.log --window 140 --png frame.png --gif move.gif --status status.json
```

The input log has one character per tic: `w s a d q e f u 1-7 .`. The binary
prints a hash of the final frame, which the determinism tests compare.
