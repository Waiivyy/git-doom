"""Move parsing.

A move is a comment with up to MAX_COMMANDS commands separated by
whitespace, for example ``w3 a f``. Parsing is a strict allowlist: any
token that does not match is rejected and nothing from the comment is
echoed back.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

MAX_COMMANDS = 20
DEFAULT_TICS_PER_COMMAND = 7

# A movement/action letter with an optional repeat count, or a weapon slot.
TOKEN_RE = re.compile(r"\A(?:(?P<cmd>[wsadqefu.])(?P<count>[1-9][0-9]?)?|(?P<weapon>[1-7]))\Z")
RESTART_RE = re.compile(r"\A`?restart`?\Z")

# Commands that only need a single tic of input; the rest of the slot is idle.
TAP_COMMANDS = frozenset("u1234567")


@dataclass
class Move:
    commands: list[str] = field(default_factory=list)
    restart: bool = False
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None

    def text(self) -> str:
        """Canonical form, e.g. ['w', 'w', 'w', 'a'] -> 'w3 a'."""
        if self.restart:
            return "restart"
        out = []
        i = 0
        while i < len(self.commands):
            c = self.commands[i]
            j = i
            while j < len(self.commands) and self.commands[j] == c and c not in TAP_COMMANDS:
                j += 1
            run = max(j - i, 1)
            out.append(c if run == 1 else f"{c}{run}")
            i += run
        return " ".join(out)


def _strip_quotes(body: str) -> str:
    # Drop quoted lines so "quote reply" on a bot message still works.
    lines = [ln for ln in body.replace("\r\n", "\n").split("\n") if not ln.lstrip().startswith(">")]
    text = " ".join(lines).strip()
    # Accept a move pasted as inline code: `w3 a f`
    if len(text) >= 2 and text.startswith("`") and text.endswith("`") and text.count("`") == 2:
        text = text[1:-1].strip()
    return text


def parse(body: str | None) -> Move:
    text = _strip_quotes(body or "").lower()
    if not text:
        return Move(error="empty")

    if RESTART_RE.match(text):
        return Move(restart=True)

    commands: list[str] = []
    for token in text.split():
        m = TOKEN_RE.match(token)
        if m is None:
            return Move(error="invalid")
        if m.group("weapon"):
            commands.append(m.group("weapon"))
        else:
            count = int(m.group("count") or 1)
            if count > MAX_COMMANDS:
                return Move(error="too_many")
            commands.extend(m.group("cmd") * count)
        if len(commands) > MAX_COMMANDS:
            return Move(error="too_many")

    return Move(commands=commands)


def to_tics(commands: list[str], tics_per_command: int = DEFAULT_TICS_PER_COMMAND) -> str:
    """Expand commands into the engine's per-tic input log."""
    if tics_per_command < 1:
        raise ValueError("tics_per_command must be positive")
    parts = []
    for c in commands:
        if c in TAP_COMMANDS:
            parts.append(c + "." * (tics_per_command - 1))
        else:
            parts.append(c * tics_per_command)
    return "".join(parts)
