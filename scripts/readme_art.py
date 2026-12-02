#!/usr/bin/env python3
"""Generates the README artwork in docs/art.

    python3 scripts/readme_art.py

Everything is plain SVG built from code: the pixel title, buttons, the
"how to play" steps and the controls keycaps, each in a dark and a light
version where it sits on the page background. Gameplay images are the
engine renders in docs/gallery, embedded so the SVGs work as <img>.
"""

from __future__ import annotations

import base64
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "art"
GALLERY = ROOT / "docs" / "gallery"

MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"

THEMES = {
    "dark": {
        "bg": "#0d1117", "panel": "#1a1310", "panel2": "#241a16", "border": "#3a2a22",
        "text": "#f0e2cc", "muted": "#b9a48f", "dim": "#8c7766",
        "accent": "#f2552c", "accent2": "#ffb347", "key": "#2a1f1a", "key_edge": "#120c0a",
    },
    "light": {
        "bg": "#ffffff", "panel": "#fffaf4", "panel2": "#f6ece1", "border": "#e6d5c4",
        "text": "#2a1d17", "muted": "#6f5a4b", "dim": "#9a8676",
        "accent": "#d9441f", "accent2": "#ef8a22", "key": "#ffffff", "key_edge": "#d9c6b3",
    },
}

# 5x7 bitmap glyphs for the title. Drawn as blocks, nothing borrowed.
GLYPHS = {
    "G": [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
}


def png_data_uri(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()


def svg(w: int, h: int, label: str, body: list[str], defs: list[str] | None = None) -> str:
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{label}">')
    parts = [head, f"<title>{label}</title>"]
    if defs:
        parts += ["<defs>", *defs, "</defs>"]
    parts += body
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def game_view(href: str, x: float, y: float, w: float, h: float, extra: str = "") -> str:
    """A gameplay render cropped to the 3D view (the status bar is cut off)."""
    return (f'<svg x="{x}" y="{y}" width="{w}" height="{h}" viewBox="0 0 640 336" '
            f'preserveAspectRatio="xMidYMid slice"{extra}>'
            f'<image href="{href}" xlink:href="{href}" width="640" height="400" '
            f'style="image-rendering:pixelated"/></svg>')


def pixel_title(text: str, x0: float, y0: float, p: float, fill: str) -> list[str]:
    shadow, blocks, shine = [], [], []
    col = 0
    for ch in text:
        for r, row in enumerate(GLYPHS[ch]):
            for c, bit in enumerate(row):
                if bit != "#":
                    continue
                x = x0 + (col + c) * p
                y = y0 + r * p
                shadow.append(f'<rect x="{x + p * 0.42:.1f}" y="{y + p * 0.42:.1f}" width="{p - 2:.1f}" height="{p - 2:.1f}"/>')
                blocks.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{p - 2:.1f}" height="{p - 2:.1f}"/>')
                shine.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{p - 2:.1f}" height="{p * 0.22:.1f}"/>')
        col += 6
    return [
        f'<g fill="#000" opacity="0.6">{"".join(shadow)}</g>',
        f'<g fill="{fill}">{"".join(blocks)}</g>',
        f'<g fill="#fff" opacity="0.28">{"".join(shine)}</g>',
    ]


def title_width(text: str, p: float) -> float:
    return (len(text) * 6 - 1) * p


# banner

def banner() -> str:
    w, h = 1280, 440
    bg = png_data_uri(GALLERY / "e2m1-torches.png")
    p = 17
    tw = title_width("GIT DOOM", p)
    defs = [
        '<filter id="blur" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="3.5"/></filter>',
        '<linearGradient id="title" x1="0" y1="0" x2="0" y2="1" gradientUnits="objectBoundingBox">'
        '<stop offset="0" stop-color="#ffe08a"/><stop offset="0.45" stop-color="#ff8a3d"/>'
        '<stop offset="1" stop-color="#c8321a"/></linearGradient>',
        '<radialGradient id="vignette" cx="0.5" cy="0.45" r="0.75">'
        '<stop offset="0" stop-color="#120d0b" stop-opacity="0.45"/>'
        '<stop offset="1" stop-color="#0a0706" stop-opacity="0.97"/></radialGradient>',
        '<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse">'
        '<rect width="4" height="1" fill="#000" opacity="0.35"/></pattern>',
        f'<clipPath id="round"><rect width="{w}" height="{h}" rx="18"/></clipPath>',
    ]
    body = [
        '<g clip-path="url(#round)">',
        f'<rect width="{w}" height="{h}" fill="#120d0b"/>',
        f'<g filter="url(#blur)">{game_view(bg, -40, -40, w + 80, h + 80)}</g>',
        f'<rect width="{w}" height="{h}" fill="url(#vignette)"/>',
        f'<rect width="{w}" height="{h}" fill="url(#scan)"/>',
        f'<g transform="translate(0 0)">',
        *pixel_title("GIT DOOM", (w - tw) / 2, 86, p, "url(#title)"),
        '</g>',
        f'<text x="{w / 2}" y="270" text-anchor="middle" font-family="{SANS}" font-size="34" '
        f'font-weight="700" fill="#f6e7cf">Play Doom inside GitHub Issues.</text>',
        f'<text x="{w / 2}" y="312" text-anchor="middle" font-family="{SANS}" font-size="22" '
        f'fill="#c9b39b">Every move runs in GitHub Actions.</text>',
        # the "comment box" chip
        f'<rect x="{w / 2 - 150}" y="346" width="300" height="50" rx="10" fill="#0d0907" fill-opacity="0.85" '
        f'stroke="#f2552c" stroke-opacity="0.7"/>',
        f'<text x="{w / 2 - 128}" y="378" font-family="{MONO}" font-size="20" fill="#8c7766">comment</text>',
        f'<text x="{w / 2 - 28}" y="378" font-family="{MONO}" font-size="22" font-weight="700" '
        f'fill="#ffb347">w3 a f</text>',
        f'<rect x="{w / 2 + 64}" y="361" width="11" height="22" fill="#ffb347">'
        '<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.5;1" dur="1.1s" '
        'repeatCount="indefinite"/></rect>',
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="17" fill="none" stroke="#3a2a22" stroke-width="2"/>',
        '</g>',
    ]
    return svg(w, h, "git doom: play Doom inside GitHub Issues", body, defs)


# buttons

def button(label: str, width: int, primary: bool, icon: str) -> str:
    h = 64
    if primary:
        defs = ['<linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff6a3d"/>'
                '<stop offset="1" stop-color="#c2361b"/></linearGradient>']
        fill, stroke, text = "url(#g)", "#6b1e0e", "#fff6ea"
    else:
        defs = []
        fill, stroke, text = "#1a1310", "#f2552c", "#f6e7cf"
    if icon == "play":
        glyph = f'<path d="M30 20 L48 32 L30 44 Z" fill="{text}"/>'
    else:
        glyph = (f'<g fill="{text}"><circle cx="32" cy="26" r="6"/><path d="M21 44 a11 9 0 0 1 22 0 z"/>'
                 f'<circle cx="46" cy="24" r="5" opacity="0.7"/><path d="M38 42 a9 8 0 0 1 18 0 z" opacity="0.7"/></g>')
    body = [
        f'<rect x="1" y="1" width="{width - 2}" height="{h - 2}" rx="12" fill="{fill}" stroke="{stroke}" stroke-width="2"/>',
        f'<rect x="4" y="4" width="{width - 8}" height="2" rx="1" fill="#fff" opacity="0.25"/>',
        glyph,
        f'<text x="{(width + 50) / 2:.0f}" y="40" text-anchor="middle" fill="{text}" font-family="{MONO}" '
        f'font-size="20" font-weight="700" letter-spacing="0.4">{label}</text>',
    ]
    return svg(width, h, label, body, defs)


# how to play steps

def steps(theme: str) -> str:
    t = THEMES[theme]
    w, h = 980, 300
    thumb = png_data_uri(GALLERY / "e2m1-torches.png")
    card_w, card_h, gap = 300, 270, 40
    body = []
    titles = ["Open an issue", "Comment a move", "Get the next frame"]
    subs = ["Pick a skill and a starting map", "Up to 20 commands per comment", "A new frame and a replay GIF"]
    for i in range(3):
        x = i * (card_w + gap)
        body += [
            f'<rect x="{x + 1}" y="15" width="{card_w - 2}" height="{card_h - 2}" rx="16" fill="{t["panel"]}" '
            f'stroke="{t["border"]}" stroke-width="2"/>',
            f'<circle cx="{x + 34}" cy="49" r="17" fill="{t["accent"]}"/>',
            f'<text x="{x + 34}" y="56" text-anchor="middle" font-family="{MONO}" font-size="19" '
            f'font-weight="700" fill="#fff">{i + 1}</text>',
            f'<text x="{x + 62}" y="56" font-family="{SANS}" font-size="20" font-weight="700" '
            f'fill="{t["text"]}">{titles[i]}</text>',
            f'<text x="{x + card_w / 2}" y="{card_h - 3}" text-anchor="middle" font-family="{SANS}" '
            f'font-size="15" fill="{t["muted"]}">{subs[i]}</text>',
        ]
    # 1: a tiny issue form
    x = 0
    body += [
        f'<rect x="{x + 28}" y="88" width="244" height="132" rx="10" fill="{t["panel2"]}" stroke="{t["border"]}"/>',
        f'<circle cx="{x + 48}" cy="110" r="8" fill="none" stroke="{t["accent"]}" stroke-width="2.5"/>',
        f'<circle cx="{x + 48}" cy="110" r="2.5" fill="{t["accent"]}"/>',
        f'<text x="{x + 64}" y="116" font-family="{SANS}" font-size="16" font-weight="700" fill="{t["text"]}">New game</text>',
    ]
    for j, (k, v) in enumerate([("Skill", "Hurt me plenty"), ("Map", "E1M1")]):
        y = 134 + j * 40
        body += [
            f'<text x="{x + 44}" y="{y + 4}" font-family="{SANS}" font-size="11" fill="{t["dim"]}">{k}</text>',
            f'<rect x="{x + 44}" y="{y + 9}" width="212" height="22" rx="5" fill="{t["panel"]}" stroke="{t["border"]}"/>',
            f'<text x="{x + 52}" y="{y + 25}" font-family="{MONO}" font-size="12" fill="{t["text"]}">{v}</text>',
            f'<path d="M{x + 240} {y + 17} l5 5 l5 -5" fill="none" stroke="{t["muted"]}" stroke-width="1.6"/>',
        ]
    # 2: a comment bubble
    x = card_w + gap
    body += [
        f'<rect x="{x + 30}" y="96" width="240" height="96" rx="14" fill="{t["panel2"]}" stroke="{t["border"]}"/>',
        f'<path d="M{x + 70} 191 l-14 22 l34 -22 z" fill="{t["panel2"]}" stroke="{t["border"]}"/>',
        f'<rect x="{x + 66}" y="189" width="30" height="4" fill="{t["panel2"]}"/>',
        f'<text x="{x + 150}" y="156" text-anchor="middle" font-family="{MONO}" font-size="38" '
        f'font-weight="700" fill="{t["accent"]}">w3 a f</text>',
    ]
    # 3: a frame with a replay pill
    x = 2 * (card_w + gap)
    body += [
        f'<rect x="{x + 28}" y="86" width="244" height="140" rx="8" fill="#000"/>',
        game_view(thumb, x + 32, 90, 236, 132),
        f'<rect x="{x + 182}" y="196" width="82" height="22" rx="11" fill="#000" fill-opacity="0.7"/>',
        f'<path d="M{x + 194} 201 l9 6 l-9 6 z" fill="#ffb347"/>',
        f'<text x="{x + 210}" y="212" font-family="{MONO}" font-size="12" fill="#f6e7cf">replay</text>',
    ]
    # arrows between cards
    for i in range(2):
        ax = (i + 1) * card_w + i * gap + gap / 2
        body.append(f'<path d="M{ax - 8} 140 l10 10 l-10 10" fill="none" stroke="{t["accent"]}" '
                    f'stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>')
    return svg(w, h, "How to play: open an issue, comment a move, get the next frame", body)


# controls keycaps

def keycap(t: dict, x: float, y: float, label: str, caption: str, w: float = 64, hot: bool = False) -> list[str]:
    face = t["accent"] if hot else t["key"]
    ink = "#fff" if hot else t["text"]
    edge = "#8a2a12" if hot else t["key_edge"]
    return [
        f'<rect x="{x}" y="{y + 5}" width="{w}" height="60" rx="10" fill="{edge}"/>',
        f'<rect x="{x}" y="{y}" width="{w}" height="60" rx="10" fill="{face}" stroke="{t["border"]}"/>',
        f'<text x="{x + w / 2}" y="{y + 40}" text-anchor="middle" font-family="{MONO}" font-size="26" '
        f'font-weight="700" fill="{ink}">{label}</text>',
        f'<text x="{x + w / 2}" y="{y + 88}" text-anchor="middle" font-family="{SANS}" font-size="13" '
        f'fill="{t["muted"]}">{caption}</text>',
    ]


def controls(theme: str) -> str:
    t = THEMES[theme]
    w, h = 980, 330
    body = [
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="18" fill="{t["panel"]}" stroke="{t["border"]}" stroke-width="2"/>',
        f'<text x="36" y="46" font-family="{SANS}" font-size="15" font-weight="700" letter-spacing="1.5" '
        f'fill="{t["dim"]}">MOVE</text>',
        f'<text x="420" y="46" font-family="{SANS}" font-size="15" font-weight="700" letter-spacing="1.5" '
        f'fill="{t["dim"]}">ACT</text>',
    ]
    k, gap = 64, 14
    for i, (lbl, cap) in enumerate([("q", "strafe left"), ("w", "forward"), ("e", "strafe right")]):
        body += keycap(t, 36 + i * (k + gap), 66, lbl, cap)
    for i, (lbl, cap) in enumerate([("a", "turn left"), ("s", "back"), ("d", "turn right")]):
        body += keycap(t, 56 + i * (k + gap), 176, lbl, cap)
    for i, (lbl, cap, hot) in enumerate([("f", "fire", True), ("u", "use", False), (".", "wait", False)]):
        body += keycap(t, 420 + i * (k + gap), 66, lbl, cap, hot=hot)
    body += keycap(t, 420 + 3 * (k + gap), 66, "restart", "start over", w=150)
    for i in range(7):
        body += keycap(t, 420 + i * (k - 2 + 10), 176, str(i + 1), "", w=k - 2)
    body.append(f'<text x="{420 + 3.5 * (k + 8) - 8}" y="264" text-anchor="middle" font-family="{SANS}" '
                f'font-size="13" fill="{t["muted"]}">switch weapon</text>')
    body.append(f'<text x="{w / 2}" y="{h - 22}" text-anchor="middle" font-family="{MONO}" font-size="14" '
                f'fill="{t["dim"]}">w3 = w w w   ·   15° per turn   ·   0.2 s per command   ·   20 per comment</text>')
    return svg(w, h, "Controls", body)


# social preview (rasterised separately to PNG)

def social() -> str:
    w, h = 1280, 640
    bg = png_data_uri(GALLERY / "e1m1-fight.png")
    shot = png_data_uri(GALLERY / "e2m1-torches.png")
    p = 13
    tw = title_width("GIT DOOM", p)
    defs = [
        '<filter id="blur"><feGaussianBlur stdDeviation="6"/></filter>',
        '<linearGradient id="title" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffe08a"/>'
        '<stop offset="0.45" stop-color="#ff8a3d"/><stop offset="1" stop-color="#c8321a"/></linearGradient>',
        '<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse">'
        '<rect width="4" height="1" fill="#000" opacity="0.35"/></pattern>',
    ]
    body = [
        f'<rect width="{w}" height="{h}" fill="#120d0b"/>',
        f'<g filter="url(#blur)" opacity="0.45">{game_view(bg, -40, -40, w + 80, h + 80)}</g>',
        f'<rect width="{w}" height="{h}" fill="#0a0706" opacity="0.55"/>',
        f'<rect width="{w}" height="{h}" fill="url(#scan)"/>',
        *pixel_title("GIT DOOM", 80, 150, p, "url(#title)"),
        f'<text x="80" y="330" font-family="{SANS}" font-size="40" font-weight="700" fill="#f6e7cf">Play Doom inside</text>',
        f'<text x="80" y="380" font-family="{SANS}" font-size="40" font-weight="700" fill="#f6e7cf">GitHub Issues.</text>',
        f'<text x="80" y="430" font-family="{SANS}" font-size="24" fill="#c9b39b">Every move runs in GitHub Actions.</text>',
        f'<text x="80" y="510" font-family="{MONO}" font-size="24" fill="#ffb347">comment  w3 a f</text>',
        f'<rect x="782" y="182" width="420" height="276" rx="14" fill="#000" stroke="#3a2a22" stroke-width="3"/>',
        f'<svg x="792" y="192" width="400" height="256" viewBox="0 0 640 400" preserveAspectRatio="xMidYMid slice">'
        f'<image href="{shot}" xlink:href="{shot}" width="640" height="400"/></svg>',
    ]
    return svg(w, h, "git doom", body, defs)


#  gallery: (episode, map, skill, seed, moves as you would comment them)
SHOTS = {
    "e1m1-fight": (1, 1, 3, 0, ["w9", "a", "f4"]),
    "e1m3-doors": (1, 3, 3, 0, [".3"]),
    "e2m1-torches": (2, 1, 3, 0, [".3"]),
    "e2m2-lava": (2, 2, 3, 0, [".3"]),
    "e3m1-hell": (3, 1, 3, 0, [".3"]),
    "e1m1-death": (1, 1, 5, 216, ["w9"] + [".20"] * 6),
}


def render_gallery() -> None:
    import sys
    sys.path.insert(0, str(ROOT / "runner"))
    from gitdoom import commands, state as gstate
    from gitdoom.engine import Engine, EngineError

    try:
        engine = Engine()
    except EngineError as exc:
        print(f"skipping gallery: {exc}")
        return
    GALLERY.mkdir(parents=True, exist_ok=True)
    for name, (ep, mp, skill, seed, moves) in SHOTS.items():
        log = "".join(commands.to_tics(commands.parse(m).commands) for m in moves)
        engine.run(gstate.new_config(skill, ep, mp, seed), log, GALLERY / f"{name}.png")
        print(f"docs/gallery/{name}.png")


def main() -> None:
    render_gallery()
    OUT.mkdir(parents=True, exist_ok=True)
    files = {
        "banner.svg": banner(),
        "button-start.svg": button("Start your own game", 380, True, "play"),
        "button-community.svg": button("Join the community game", 420, False, "people"),
        "steps-dark.svg": steps("dark"),
        "steps-light.svg": steps("light"),
        "controls-dark.svg": controls("dark"),
        "controls-light.svg": controls("light"),
    }
    for name, text in files.items():
        (OUT / name).write_text(text)
        print(f"docs/art/{name}  {len(text) // 1024} KB")

    # The social preview is uploaded by hand (Settings > Social preview), so
    # only the SVG is written; render it to a 1280x640 PNG with any browser.
    social_svg = ROOT / "build" / "social.svg"
    social_svg.parent.mkdir(exist_ok=True)
    social_svg.write_text(social())
    print(f"{social_svg.relative_to(ROOT)}  (render to docs/art/social-preview.png)")


if __name__ == "__main__":
    main()
