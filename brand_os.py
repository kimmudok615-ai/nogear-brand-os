#!/usr/bin/python3
"""Compile the Brand-as-Code sources into portable design assets."""

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.sax.saxutils import escape, quoteattr


SOURCE = Path(__file__).resolve().parent
FONT_ROLES = ("display", "body", "label", "mono")
GENERIC_FONTS = {"sans-serif", "serif", "monospace"}
SVG_COLORS = ("black", "red", "graphite", "bone")


@dataclass(frozen=True)
class Brand:
    colors: dict[str, str]
    fonts: dict[str, list[str]]
    radius: int
    hairline: int
    easing: list[float]
    formats: dict[str, dict[str, int]]
    slogan: str
    signature: str


def code_rows(markdown):
    """Read two code-formatted cells at the beginning of a Markdown table row."""
    return re.findall(r"^\|\s*`([^`\n]+)`\s*\|\s*`([^`\n]+)`\s*\|", markdown, re.M)


def load_brand(source: Path) -> Brand:
    design = (source / "DESIGN.md").read_text(encoding="utf-8")
    brand = (source / "BRAND.md").read_text(encoding="utf-8")
    settings = {}
    for name, value in code_rows(design):
        if name in settings:
            raise ValueError(f"DESIGN.md has duplicate token {name}")
        settings[name] = value

    def setting(name, pattern):
        value = settings.get(name, "")
        if not re.fullmatch(pattern, value):
            raise ValueError(f"DESIGN.md has a missing or invalid {name} token")
        return value

    colors = {}
    for name in settings:
        if name.startswith("--ng-") and not name.startswith("--ng-red-"):
            token = setting(name, r"#[0-9a-fA-F]{6}").upper()
            if not re.fullmatch(r"--ng-[a-z][a-z0-9-]*", name):
                raise ValueError(f"DESIGN.md has an invalid color name {name}")
            colors[name[5:]] = token
    if not set(SVG_COLORS) <= colors.keys():
        raise ValueError("DESIGN.md must define black, red, graphite and bone")
    fonts = {
        role: setting(role, r"[\w -]+(?:,\s*[\w -]+)*").split(",")
        for role in FONT_ROLES
    }
    fonts = {role: [family.strip() for family in stack] for role, stack in fonts.items()}
    radius = int(setting("radius", r"0px")[:-2])
    hairline = int(setting("hairline", r"[1-9]\d*px")[:-2])

    curve = setting("easing", r"cubic-bezier\([0-9., \-]+\)")
    try:
        easing = [float(value) for value in curve[13:-1].split(",")]
    except ValueError as error:
        raise ValueError("DESIGN.md has an invalid easing curve") from error
    if len(easing) != 4 or not (0 <= easing[0] <= 1 and 0 <= easing[2] <= 1):
        raise ValueError("DESIGN.md requires four cubic-bezier values with x coordinates in [0, 1]")

    copy = re.search(r"^\s*- \*\*Core Slogans:\*\* (.+)$", brand, re.M)
    slogans = re.findall(r"`([^`\x00-\x1f]+)`", copy[1]) if copy else []
    if len(slogans) < 3 or ". " not in slogans[0]:
        raise ValueError("BRAND.md must define a two-part opening slogan and a signature")
    aspect_row = re.search(r"^\s*- \*\*Aspect Ratios:\*\* (.+)$", brand, re.M)
    formats = {}
    if aspect_row:
        for a, b, w, h in re.findall(r"`([1-9]\d*):([1-9]\d*)` \(`([1-9]\d*)x([1-9]\d*)`", aspect_row[1]):
            width, height = int(w), int(h)
            if width * int(b) != height * int(a):
                raise ValueError(f"BRAND.md frame {w}x{h} disagrees with {a}:{b}")
            formats[f"{a}:{b}"] = {"width": width, "height": height}
    if not {"9:16", "16:9", "4:5"} <= formats.keys():
        raise ValueError("BRAND.md must define 9:16, 16:9 and 4:5 aspect ratios")
    return Brand(colors, fonts, radius, hairline, easing, formats, slogans[0], slogans[2])


def json_text(value):
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def font_stack(families):
    return ", ".join(name if name in GENERIC_FONTS else json.dumps(name, ensure_ascii=False) for name in families)


def css_curve(points):
    return "cubic-bezier(" + ", ".join(format(point, "g") for point in points) + ")"


def web_css(brand, tailwind=False):
    if tailwind:
        lines = ["@theme static {", "  --color-*: initial;", "  --radius-*: initial;"]
        color_prefix, font_prefix = "--color-ng-", "--font-ng-"
        radius, hairline, easing = "--radius-ng", "--border-width-ng", "--ease-ng"
    else:
        lines = [":root {"]
        color_prefix, font_prefix = "--ng-", "--ng-font-"
        radius, hairline, easing = "--ng-radius", "--ng-hairline", "--ng-easing"
    lines.extend(f"  {color_prefix}{name}: {value};" for name, value in brand.colors.items())
    lines.extend(f"  {font_prefix}{role}: {font_stack(stack)};" for role, stack in brand.fonts.items())
    lines.extend([
        f"  {radius}: {brand.radius}px;",
        f"  {hairline}: {brand.hairline}px;",
        f"  {easing}: {css_curve(brand.easing)};",
        "}",
    ])
    if not tailwind:
        lines.extend([
            "",
            "*, *::before, *::after {",
            "  box-sizing: border-box;",
            f"  border-radius: {brand.radius}px;",
            "}",
            "",
            "body {",
            "  margin: 0;",
            "  background: var(--ng-black);",
            "  color: var(--ng-bone);",
            "  font-family: var(--ng-font-body);",
            "}",
        ])
    return "\n".join(lines) + "\n"


def design_tokens(brand):
    colors = {
        name: {
            "$value": {
                "colorSpace": "srgb",
                "components": [int(value[i:i + 2], 16) / 255 for i in (1, 3, 5)],
                "hex": value,
            }
        }
        for name, value in brand.colors.items()
    }
    return {
        "color": {"$type": "color", **colors},
        "font": {"$type": "fontFamily", **{role: {"$value": stack} for role, stack in brand.fonts.items()}},
        "geometry": {
            "$type": "dimension",
            "radius": {"$value": {"value": brand.radius, "unit": "px"}},
            "hairline": {"$value": {"value": brand.hairline, "unit": "px"}},
        },
        "motion": {"easing": {"$type": "cubicBezier", "$value": brand.easing}},
    }


def video_theme(brand):
    return {
        "colors": brand.colors,
        "fonts": {role: font_stack(stack) for role, stack in brand.fonts.items()},
        "geometry": {"radius": brand.radius, "hairline": brand.hairline},
        "motion": {"easing": brand.easing, "cssEasing": css_curve(brand.easing)},
        "formats": brand.formats,
        "copy": {"slogan": brand.slogan, "signature": brand.signature},
    }


def svg(brand, width, height, *, vertical):
    black, red, graphite, bone = (brand.colors[name] for name in SVG_COLORS)
    first, second = map(escape, brand.slogan.split(". ", 1))
    signature = escape(brand.signature)
    display = quoteattr(font_stack(brand.fonts["display"]))
    mono = quoteattr(font_stack(brand.fonts["mono"]))
    view_width, view_height = (1080, 1920) if vertical else (1200, 630)
    margin = 64
    edge = view_width - margin
    bottom = view_height - margin
    first_y, second_y = (740, 869) if vertical else (285, 389)
    size, sub_size = (126, 90) if vertical else (121, 96)
    rule_y = 1120 if vertical else 465
    texture_y = 1295 if vertical else 488
    grid = " ".join(
        f"M{x} {texture_y}v{bottom - texture_y - 62}"
        for x in range(edge - 270, edge + 1, 24)
    )
    grid += " " + " ".join(
        f"M{edge - 270} {y}H{edge}"
        for y in range(texture_y, bottom - 62, 24)
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {view_width} {view_height}" role="img" aria-labelledby="title">
  <title id="title">{escape(brand.slogan)}</title>
  <rect width="{view_width}" height="{view_height}" fill="{black}"/>
  <path d="M{margin} 120V{margin}H120 M{edge - 56} {margin}H{edge}v56 M{margin} {bottom - 30}v30h30 M{edge - 30} {bottom}h30v-30" fill="none" stroke="{graphite}" stroke-width="{4 if vertical else 2}"/>
  <path d="M{margin} {rule_y}H{edge} {grid}" fill="none" stroke="{graphite}" stroke-width="{brand.hairline}"/>
  <rect x="{margin}" y="{first_y - size - 30}" width="68" height="8" fill="{red}"/>
  <g fill="{bone}" font-family={mono} font-size="{24 if vertical else 20}" letter-spacing="2">
    <text x="{margin + 25}" y="110">{signature}</text>
    <text x="{edge - 24}" y="110" text-anchor="end">CAT.NO / NG</text>
    <text x="{margin}" y="{bottom - 22}">LOT / NATURAL</text>
    <text x="{edge - 24}" y="{bottom - 22}" text-anchor="end">{width} × {height}</text>
  </g>
  <g font-family={display} font-weight="900" letter-spacing="4">
    <text x="{margin}" y="{first_y}" fill="{bone}" font-size="{size}">{first}.</text>
    <text x="{margin}" y="{second_y}" fill="{red}" font-size="{sub_size}">{second}</text>
  </g>
</svg>
'''


def typst(brand):
    def literal(value):
        return json.dumps(value, ensure_ascii=False)

    def fonts(role):
        names = [name for name in brand.fonts[role] if name not in GENERIC_FONTS]
        names.append("DejaVu Sans Mono")
        return "(" + ", ".join(map(literal, names)) + ",)"

    return f'''// Edit this record for each drop.
#let drop = (
  name: "DROP TITLE",
  catalog: "NG-000",
  lot: "000",
  garment: "TEE",
  material: "Enter fabric and composition",
  weight: "Enter GSM",
  fit: "Enter fit and measurements",
  colorway: "Enter colorway",
  sizes: "Enter size run",
  release: "Enter release date",
)

#let ground = rgb("{brand.colors["black"]}")
#let key = rgb("{brand.colors["red"]}")
#let rule = rgb("{brand.colors["graphite"]}")
#let bone = rgb("{brand.colors["bone"]}")
#let body = {fonts("body")}
#let display = {fonts("display")}
#let mono = {fonts("mono")}

#set page(paper: "a4", margin: 18mm, fill: ground)
#set text(font: body, size: 10pt, fill: bone)
#set par(leading: 0.7em)
#grid(
  columns: (1fr, auto),
  text(font: mono, tracking: 1pt, {literal(brand.signature)}),
  text(font: mono, "DROP SPEC"),
)
#v(11mm)
#text(font: display, weight: 900, size: 46pt, drop.name)
#v(2mm)
#text(font: mono, weight: 700, fill: key, {literal(brand.slogan)})
#v(6mm)
#line(length: 100%, stroke: 1.5pt + key)
#v(5mm)
#table(
  columns: (33%, 1fr),
  inset: 10pt,
  stroke: 0.75pt + rule,
  table.header([*FIELD*], [*SPECIFICATION*]),
  [CAT.NO], drop.catalog,
  [LOT], drop.lot,
  [GARMENT], drop.garment,
  [MATERIAL], drop.material,
  [GSM], drop.weight,
  [FIT], drop.fit,
  [COLORWAY], drop.colorway,
  [SIZE RUN], drop.sizes,
  [RELEASE], drop.release,
)
'''


def compile_brand(source: Path, output: Path) -> list[str]:
    brand = load_brand(source)
    theme_json = json_text(video_theme(brand))
    portrait = brand.formats["9:16"]
    artifacts = {
        "tokens.css": web_css(brand),
        "tokens.json": json_text(design_tokens(brand)),
        "tailwind_theme.css": web_css(brand, tailwind=True),
        "hyperframes_theme.json": theme_json,
        "remotion_theme.ts": "export const brandTheme = " + theme_json.rstrip("\n") + " as const;\n",
        "og_card_1200x630.svg": svg(brand, 1200, 630, vertical=False),
        "poster_9x16.svg": svg(brand, portrait["width"], portrait["height"], vertical=True),
        "lookbook_spec.typ": typst(brand),
    }
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".brand-os-", dir=output) as staging:
        for name, content in artifacts.items():
            (Path(staging) / name).write_bytes(content.encode("utf-8"))
        for name in artifacts:
            (Path(staging) / name).replace(output / name)
    return list(artifacts)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE, help="Directory containing BRAND.md and DESIGN.md")
    parser.add_argument("--out", type=Path, default=Path("dist"), help="Output directory (default: ./dist)")
    args = parser.parse_args(argv)
    try:
        names = compile_brand(args.source, args.out)
    except (OSError, ValueError) as error:
        print(f"brand-os: {error}", file=sys.stderr)
        return 1
    print(f"Compiled {len(names)} assets into {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
