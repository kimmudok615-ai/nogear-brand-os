#!/usr/bin/python3
"""Check creative source files for Anti-Slop violations."""

import argparse
import colorsys
import html
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path


HEX = re.compile(r"(?<![\w#])#(?:[\da-f]{8}|[\da-f]{6}|[\da-f]{4}|[\da-f]{3})(?![\w-])", re.I | re.ASCII)
RADIUS = re.compile(
    r"""(?<![\w-])(?:-webkit-|-moz-)?(?:border(?:-(?:top|bottom)-(?:left|right)|"""
    r"""-(?:start|end)-(?:start|end))?-radius|border(?:TopLeft|TopRight|BottomLeft|"""
    r"""BottomRight|StartStart|StartEnd|EndStart|EndEnd)?Radius)["']?\s*:\s*"""
    r"""("[^"\n]*"|'[^'\n]*'|[^;},<>"'\n]+)""",
    re.I,
)
ZERO = re.compile(r"^[+-]?(?:0+(?:\.0*)?|\.0+)(?:%|[a-z]+)?$", re.I)
RECT = re.compile(r"<rect\b[^>]*>", re.I)
RECT_RADIUS = re.compile(r"""\b(?:rx|ry)\s*=\s*(["'])(.*?)\1""", re.I)
CSS_GRADIENT = re.compile(r"\b(?:repeating-)?(?:linear|radial|conic)-gradient\s*\(", re.I)
SVG_GRADIENT = re.compile(r"<(linearGradient|radialGradient)\b[^>]*>[\s\S]*?</\1\s*>", re.I)
COLOR_FUNCTION = re.compile(r"\b(rgba?|hsla?|oklch|lch)\(([^()]*)\)", re.I)
COLOR_NAME = re.compile(
    r"\b(?:aliceblue|aqua|azure|blue|blueviolet|cornflowerblue|cyan|darkblue|darkcyan|"
    r"darkmagenta|darkorchid|darkslateblue|darkturquoise|darkviolet|deepskyblue|"
    r"dodgerblue|fuchsia|indigo|lavender|lightblue|lightcyan|lightskyblue|"
    r"lightslategray|lightsteelblue|magenta|mediumblue|mediumorchid|mediumpurple|"
    r"mediumslateblue|midnightblue|navy|orchid|paleturquoise|plum|"
    r"powderblue|purple|rebeccapurple|royalblue|skyblue|slateblue|steelblue|"
    r"turquoise|violet)\b",
    re.I,
)
SLOP = re.compile(r"혁신적인|여러분\s*을\s*위한|지금\s*만나보세요|\bgame[\s\-‐‑–—]+changer\b|\brevolutionize\b", re.I)
HANDLE = re.compile(r"(?<![\w@])@([a-z0-9_]+(?:\.[a-z0-9_]+)*)", re.I | re.ASCII)
REEL = re.compile(r"(?<![a-z0-9])reels?(?![a-z0-9])|릴스", re.I)
EXPERIMENT = re.compile(r"(?<![a-z0-9])(?:viral|experiment(?:al|s|ing)?)(?![a-z0-9])|바이럴|실험", re.I)
TEXT_BLOCK = re.compile(r"\S.*?(?=\n[ \t]*\n|\Z)", re.S)
CLAUSE_END = re.compile(r"[;.!?](?=\s|$)")
ENTITY = re.compile(r"&#(?:x[0-9a-f]+|[0-9]+);|&(?:[a-z][a-z0-9]+);", re.I)
ESCAPED_UNICODE = re.compile(
    r"""(?:\\u[0-9a-f]{4})+|\\u\{[0-9a-f]{1,6}\}|\\U[0-9a-f]{8}""",
    re.I,
)

# Unicode 17.0 Emoji_Presentation ranges. See UNICODE-LICENSE.txt.
EMOJI_RANGES = """
231A-231B 23E9-23EC 23F0 23F3 25FD-25FE 2614-2615 2648-2653 267F 2693 26A1
26AA-26AB 26BD-26BE 26C4-26C5 26CE 26D4 26EA 26F2-26F3 26F5 26FA 26FD 2705
270A-270B 2728 274C 274E 2753-2755 2757 2795-2797 27B0 27BF 2B1B-2B1C 2B50
2B55 1F004 1F0CF 1F18E 1F191-1F19A 1F1E6-1F1FF 1F201 1F21A 1F22F 1F232-1F236
1F238-1F23A 1F250-1F251 1F300-1F320 1F32D-1F335 1F337-1F37C 1F37E-1F393
1F3A0-1F3CA 1F3CF-1F3D3 1F3E0-1F3F0 1F3F4 1F3F8-1F43E 1F440 1F442-1F4FC
1F4FF-1F53D 1F54B-1F54E 1F550-1F567 1F57A 1F595-1F596 1F5A4 1F5FB-1F64F
1F680-1F6C5 1F6CC 1F6D0-1F6D2 1F6D5-1F6D8 1F6DC-1F6DF 1F6EB-1F6EC
1F6F4-1F6FC 1F7E0-1F7EB 1F7F0 1F90C-1F93A 1F93C-1F945 1F947-1F9FF
1FA70-1FA7C 1FA80-1FA8A 1FA8E-1FAC6 1FAC8 1FACD-1FADC 1FADF-1FAEA 1FAEF-1FAF8
"""
EMOJI_DEFAULT = re.compile(
    "[" + "".join("-".join(chr(int(point, 16)) for point in span.split("-"))
                  for span in EMOJI_RANGES.split()) + r"](?!\ufe0e)"
)
# Variation selector, keycap and common pictographs often used bare in copy.
EMOJI_SYMBOL = re.compile(r"[^\s]\ufe0f|[#*0-9]\u20e3|[☀☁☕☠☢☣☹☺♥♻⚠✋✌✊✈❄❣❤](?!\ufe0e)")


@dataclass(frozen=True, order=True)
class Violation:
    line: int
    column: int
    rule: str
    message: str


def hex_rgb(value):
    digits = value[1:]
    if len(digits) in (3, 4):
        digits = "".join(digit * 2 for digit in digits)
    return tuple(int(digits[index:index + 2], 16) for index in (0, 2, 4))


def rgb_hsv(rgb):
    hue, saturation, brightness = colorsys.rgb_to_hsv(*(channel / 255 for channel in rgb))
    return hue * 360, saturation, brightness


def hue_angle(value):
    match = re.fullmatch(r"([+-]?(?:\d*\.)?\d+)(deg|turn|rad|grad)?", value, re.I)
    if not match:
        raise ValueError("Invalid hue")
    scale = {"deg": 1, "turn": 360, "rad": 57.295779513, "grad": 0.9}
    return (float(match[1]) * scale[(match[2] or "deg").lower()]) % 360


def blue_purple(body):
    for match in HEX.finditer(body):
        hue, saturation, _ = rgb_hsv(hex_rgb(match[0]))
        if 185 <= hue <= 315 and saturation >= 0.18:
            return True
    for mode, value in COLOR_FUNCTION.findall(body):
        mode = mode.lower()
        channels = re.split(r"[,\s/]+", value.strip())[:3]
        if len(channels) != 3:
            continue
        try:
            if mode.startswith("rgb"):
                rgb = [
                    float(channel[:-1]) * 2.55 if channel.endswith("%") else float(channel)
                    for channel in channels
                ]
                hue, saturation, _ = rgb_hsv(rgb)
            elif mode.startswith("hsl"):
                hue = hue_angle(channels[0])
                saturation = float(channels[1].rstrip("%")) / 100
            else:
                hue = hue_angle(channels[2])
                chroma = float(channels[1].rstrip("%"))
                minimum = (7.5 if mode == "oklch" else 10) if channels[1].endswith("%") else (
                    0.03 if mode == "oklch" else 15
                )
                if 200 <= hue <= 330 and chroma >= minimum:
                    return True
                continue
        except ValueError:
            continue
        if 185 <= hue <= 315 and saturation >= 0.18:
            return True
    return bool(COLOR_NAME.search(body))


def gradient_body(source, start):
    depth = 1
    for index in range(start, len(source)):
        if source[index] == "(":
            depth += 1
        elif source[index] == ")":
            depth -= 1
            if depth == 0:
                return source[start:index]
    return ""


def square_radius(value):
    value = re.sub(r"/\*.*?\*/|!important\b", "", value, flags=re.I | re.S)
    value = value.strip().rstrip(",").strip().strip("\"'`")
    parts = value.replace("/", " ").split()
    return bool(parts) and all(ZERO.fullmatch(part) for part in parts)


def emoji_at(source):
    matches = (pattern.search(source) for pattern in (EMOJI_DEFAULT, EMOJI_SYMBOL))
    return min((match.start() for match in matches if match), default=None)


def unescape_unicode(match):
    value = match[0]
    try:
        if value[2] == "{":
            return chr(int(value[3:-1], 16))
        if value.startswith("\\U"):
            return chr(int(value[2:], 16))
        raw = "".join(chr(int(code, 16)) for code in re.findall(r"\\u([0-9a-f]{4})", value, re.I))
        return raw.encode("utf-16-le", "surrogatepass").decode("utf-16-le")
    except (ValueError, UnicodeError):
        return value


def scan(source: str) -> list[Violation]:
    found = []

    def report(offset, rule, message):
        line = source.count("\n", 0, offset) + 1
        column = offset - source.rfind("\n", 0, offset)
        found.append(Violation(line, column, rule, message))

    for match in RADIUS.finditer(source):
        if not square_radius(match[1]):
            report(match.start(), "ROUND", "Set border radius to 0.")
    for rect in RECT.finditer(source):
        for radius in RECT_RADIUS.finditer(rect[0]):
            if not square_radius(radius[2]):
                report(rect.start() + radius.start(), "ROUND", "Set SVG rectangle radii to 0.")

    style = re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m[0]), source, flags=re.S)
    for match in CSS_GRADIENT.finditer(style):
        if blue_purple(gradient_body(style, match.end())):
            report(match.start(), "GRADIENT", "Remove the purple or blue gradient.")
    for match in SVG_GRADIENT.finditer(style):
        stops = " ".join(re.findall(r"<stop\b[^>]*>", match[0], re.I))
        if blue_purple(stops):
            report(match.start(), "GRADIENT", "Remove the purple or blue SVG gradient.")

    reds = {}
    pure_colors = {(0, 0, 0): "#0A0A0A", (255, 255, 255): "#E8E8E8"}
    for match in HEX.finditer(source):
        rgb = hex_rgb(match[0])
        if rgb in pure_colors:
            report(match.start(), "PURE_COLOR", f"Use {pure_colors[rgb]} in place of {match[0]}.")
        hue, saturation, brightness = rgb_hsv(rgb)
        if (hue <= 18 or hue >= 340) and saturation >= 0.45 and brightness >= 0.20:
            reds.setdefault(rgb, match.start())
    if len(reds) > 1:
        palette = ", ".join("#%02X%02X%02X" % rgb for rgb in reds)
        report(list(reds.values())[1], "MIXED_RED", f"Use one red hex value per file. Found {palette}.")

    # Decode common source escapes per line so diagnostics retain their line number.
    offset = 0
    for line in source.splitlines(keepends=True):
        position = emoji_at(line)
        if position is not None:
            report(offset + position, "EMOJI", "Remove emoji from consumer-facing content.")
        else:
            decoded = ESCAPED_UNICODE.sub(unescape_unicode, html.unescape(line))
            if emoji_at(decoded) is not None:
                escaped = re.search(f"{ENTITY.pattern}|{ESCAPED_UNICODE.pattern}", line, re.I)
                report(offset + (escaped.start() if escaped else 0), "EMOJI",
                       "Remove emoji from consumer-facing content.")
        offset += len(line)

    for block in TEXT_BLOCK.finditer(source):
        handles = list(HANDLE.finditer(block[0]))
        multiple_accounts = len({handle[1].lower() for handle in handles}) > 1
        for handle in handles:
            if handle[1].lower() != "nogear_official":
                continue
            # Bound the campaign context so nearby unrelated sections are ignored.
            start = max(0, handle.start() - 120)
            end = handle.end() + 120
            if multiple_accounts:
                before = list(CLAUSE_END.finditer(block[0], start, handle.start()))
                after = CLAUSE_END.search(block[0], handle.end(), end)
                if before:
                    start = before[-1].end()
                if after:
                    end = after.start()
            context = block[0][start:end]
            if REEL.search(context) and EXPERIMENT.search(context):
                report(block.start() + handle.start(), "CHANNEL", "Route viral or experimental reels away from @nogear_official.")
    for match in SLOP.finditer(source):
        report(match.start(), "SLOP", f"Replace generic copy {match[0]!r}.")
    return sorted(found)


def files_to_scan(paths, on_error):
    seen = set()
    for path in paths:
        if path.is_symlink():
            on_error(path, "symbolic links are outside the scan")
            continue
        if path.is_file():
            files = [path]
        elif path.is_dir():
            files = []
            for root, directories, names in os.walk(path, onerror=lambda error: on_error(path, error)):
                directories[:] = sorted(name for name in directories if not name.startswith(".") and name != "__pycache__")
                files.extend(Path(root) / name for name in sorted(names))
        else:
            on_error(path, "expected an existing file or directory")
            continue
        for file in files:
            if file.is_symlink() or not file.is_file():
                continue
            canonical = file.resolve()
            if canonical not in seen:
                seen.add(canonical)
                yield file


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path, help="Text files and directories to scan")
    args = parser.parse_args(argv)
    errors = []

    def on_error(path, message):
        errors.append(f"{path}: {message}")

    violations = 0
    scanned = 0
    for path in files_to_scan(args.paths, on_error):
        try:
            data = path.read_bytes()
            if b"\x00" in data:
                continue
            source = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            continue
        except OSError as error:
            on_error(path, error)
            continue
        scanned += 1
        for issue in scan(source):
            print(f"{path}:{issue.line}:{issue.column}: {issue.rule} {issue.message}")
            violations += 1
    for error in errors:
        print(f"brand-lint: {error}", file=sys.stderr)
    if errors:
        return 2
    if violations:
        return 1
    print(f"Anti-Slop passed on {scanned} text file{'s' if scanned != 1 else ''}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
