"""Thin wrapper around the headless engine binary."""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_BINARY = ROOT / "build" / "doom-headless"
DEFAULT_IWAD = ROOT / "wad" / "freedoom1.wad"
GIF_MAX_BYTES = 3_000_000


class EngineError(RuntimeError):
    pass


class Engine:
    def __init__(self, binary: Path | str = DEFAULT_BINARY, iwad: Path | str = DEFAULT_IWAD,
                 timeout: int = 120):
        self.binary = Path(binary)
        self.iwad = Path(iwad)
        self.timeout = timeout
        if not self.binary.exists():
            raise EngineError(f"engine not built: {self.binary} (run make)")
        if not self.iwad.exists():
            raise EngineError(f"game data missing: {self.iwad} (run make wad)")

    def run(self, config: dict, log: str, png: Path, gif: Path | None = None,
            window: int = 0, exit_at: int | None = None) -> dict:
        """Replay config + log and return the engine's status dict.

        window is the number of tics at the end of the log that go into the GIF.
        """
        with tempfile.TemporaryDirectory(prefix="gitdoom-") as tmp:
            log_path = Path(tmp) / "input.log"
            status_path = Path(tmp) / "status.json"
            log_path.write_text(log)

            args = [
                str(self.binary),
                "--iwad", str(self.iwad),
                "--skill", str(config["skill"]),
                "--episode", str(config["episode"]),
                "--map", str(config["map"]),
                "--seed", str(config["seed"]),
                "--turn", str(config["turn"]),
                "--log", str(log_path),
                "--png", str(png),
                "--status", str(status_path),
            ]
            if gif is not None and window > 0:
                args += ["--gif", str(gif), "--window", str(window),
                         "--gif-max-bytes", str(GIF_MAX_BYTES)]
            if exit_at is not None:
                args += ["--exit-at", str(exit_at)]

            try:
                proc = subprocess.run(args, capture_output=True, text=True, timeout=self.timeout)
            except subprocess.TimeoutExpired as exc:
                raise EngineError("engine timed out") from exc
            if proc.returncode != 0:
                raise EngineError(f"engine failed ({proc.returncode}): {proc.stderr.strip()[-500:]}")

            return json.loads(status_path.read_text())
