import json
import re
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from brand_lint import scan
FILES = {
    "tokens.css",
    "tokens.json",
    "tailwind_theme.css",
    "hyperframes_theme.json",
    "remotion_theme.ts",
    "og_card_1200x630.svg",
    "poster_9x16.svg",
    "lookbook_spec.typ",
}


def cli(script, *args):
    return subprocess.run(
        [sys.executable, str(ROOT / script), *map(str, args)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


class CompilerTests(unittest.TestCase):
    def test_outputs_are_deterministic_and_lint_clean(self):
        with TemporaryDirectory(dir=ROOT) as workspace:
            output = Path(workspace) / "dist"
            compiled = cli("brand_os.py", "--out", output)
            self.assertEqual(compiled.returncode, 0, compiled.stderr)
            first = {path.name: path.read_bytes() for path in output.iterdir()}
            self.assertEqual(set(first), FILES)

            compiled = cli("brand_os.py", "--out", output)
            self.assertEqual(compiled.returncode, 0, compiled.stderr)
            second = {path.name: path.read_bytes() for path in output.iterdir()}
            self.assertEqual(first, second)

            for paths in ([output], sorted(output.iterdir())):
                lint = cli("brand_lint.py", *paths)
                self.assertEqual(lint.returncode, 0, lint.stdout + lint.stderr)
                self.assertIn("8 text files", lint.stdout)

            css = first["tokens.css"].decode()
            self.assertIn("--ng-black: #0A0A0A;", css)
            self.assertIn("border-radius: 0px;", css)
            self.assertIn("@theme static {", first["tailwind_theme.css"].decode())
            tokens = json.loads(first["tokens.json"])
            self.assertEqual(tokens["color"]["$type"], "color")
            self.assertEqual(tokens["color"]["red"]["$value"]["components"], [1, 0, 0])
            self.assertEqual(tokens["geometry"]["radius"]["$value"], {"value": 0, "unit": "px"})

            theme = json.loads(first["hyperframes_theme.json"])
            self.assertEqual(theme["formats"]["9:16"], {"width": 1080, "height": 1920})
            typescript = first["remotion_theme.ts"].decode()
            self.assertEqual(json.loads(typescript.split(" = ", 1)[1].rsplit(" as const;", 1)[0]), theme)

            for name, dimensions in (
                ("og_card_1200x630.svg", ("1200", "630")),
                ("poster_9x16.svg", ("1080", "1920")),
            ):
                image = ElementTree.fromstring(first[name])
                self.assertEqual((image.attrib["width"], image.attrib["height"]), dimensions)
                self.assertEqual(
                    set(re.findall(rb"#[0-9A-F]{6}", first[name])),
                    {b"#0A0A0A", b"#FF0000", b"#2B2B2B", b"#E8E8E8"},
                )
            self.assertIn(b"#table(", first["lookbook_spec.typ"])

    def test_source_edits_flow_into_assets(self):
        with TemporaryDirectory(dir=ROOT) as workspace:
            source = Path(workspace)
            design = (ROOT / "DESIGN.md").read_text(encoding="utf-8")
            brand = (ROOT / "BRAND.md").read_text(encoding="utf-8")
            (source / "DESIGN.md").write_text(design.replace("#2B2B2B", "#2C2C2C"), encoding="utf-8")
            (source / "BRAND.md").write_text(brand.replace("1080x1920", "720x1280"), encoding="utf-8")
            output = source / "dist"
            result = cli("brand_os.py", "--source", source, "--out", output)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("#2C2C2C", (output / "tokens.css").read_text(encoding="utf-8"))
            poster = ElementTree.parse(output / "poster_9x16.svg").getroot()
            self.assertEqual(poster.attrib["width"], "720")

            (source / "BRAND.md").write_text(brand.replace("1080x1920", "900x1920"), encoding="utf-8")
            result = cli("brand_os.py", "--source", source, "--out", output)
            self.assertEqual(result.returncode, 1)
            self.assertIn("disagrees with 9:16", result.stderr)
            self.assertEqual(ElementTree.parse(output / "poster_9x16.svg").getroot().attrib["width"], "720")


class LinterTests(unittest.TestCase):
    def test_negative_fixtures_exit_nonzero(self):
        fixtures = (
            ("ROUND", ".card { border-radius: 8px; }"),
            ("ROUND", ".card { border-start-start-radius: 0 10px !important; }"),
            ("ROUND", 'const style = {borderRadius: "5px", color: "#E8E8E8"};'),
            ("ROUND", '<rect rx="2"/>'),
            ("GRADIENT", "background: linear-gradient(135deg, #6366f1, #8b5cf6);"),
            ("GRADIENT", "background: radial-gradient(\nrgba(30, 64, 175, .5), #0A0A0A);"),
            ("GRADIENT", "background: conic-gradient(hsl(.75turn 90% 50%), purple);"),
            ("GRADIENT", "background: linear-gradient(oklch(62% 0.2 274), #0A0A0A);"),
            ("GRADIENT", '<linearGradient><stop stop-color="royalblue"/></linearGradient>'),
            ("PURE_COLOR", "background: #000000;"),
            ("PURE_COLOR", "color: #FFFFFF;"),
            ("PURE_COLOR", "background: #000;"),
            ("MIXED_RED", "color: #f00; border-color: #C8000F;"),
            ("MIXED_RED", "key = #E5121F; alternate = #ff0000;"),
            ("EMOJI", "New drop 🔥"),
            ("EMOJI", "New drop ⚡"),
            ("EMOJI", "New drop ❤️"),
            ("EMOJI", "Number 1️⃣"),
            ("EMOJI", "New drop &#x1f525;"),
            ("EMOJI", r'{"message": "New drop \ud83d\udd25"}'),
            ("CHANNEL", "Produce viral reels for @nogear_official."),
            ("CHANNEL", '@NOGEAR_OFFICIAL\nexperimental Instagram reel'),
            ("CHANNEL", "Format: viral_reels. Target: @nogear_official."),
            ("CHANNEL", "@nogear_official 대상으로 바이럴 릴스 제작"),
            ("SLOP", "혁신적인 신제품"),
            ("SLOP", "여러분을 위한 신제품"),
            ("SLOP", "지금 만나보세요"),
            ("SLOP", "This is a GAME-CHANGER."),
            ("SLOP", "This will revolutionize training."),
        )
        with TemporaryDirectory(dir=ROOT) as workspace:
            for index, (rule, content) in enumerate(fixtures):
                with self.subTest(rule=rule, content=content):
                    fixture = Path(workspace) / f"fixture-{index}.txt"
                    fixture.write_text(f"CAT.NO / NG\n{content}\n", encoding="utf-8")
                    result = cli("brand_lint.py", fixture)
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    self.assertRegex(result.stdout, rf"fixture-{index}\.txt:[23]:\d+: {rule} ")
                    self.assertTrue(all(issue.rule == rule for issue in scan(content)))

    def test_allowed_values_and_channels(self):
        source = """
.card { border-radius: 0 0px / 0rem 0% !important; }
<div style="border-radius: 0"></div>
const styles = {borderRadius: 0, color: "#E8E8E8"};
<rect rx="0" ry="0px"/>
color: #F00; fill: #ff0000; stroke: #FF0000FF;
background: linear-gradient(#0A0A0A, #2B2B2B);
Editorial reels for @nogear_official. Viral reels for @nogear_nosteroid.
© NOGEAR · 1200 × 630 → DROP
"""
        self.assertEqual(scan(source), [])

    def test_missing_input_is_an_error(self):
        with TemporaryDirectory(dir=ROOT) as workspace:
            result = cli("brand_lint.py", Path(workspace) / "missing")
            self.assertEqual(result.returncode, 2)
            self.assertIn("expected an existing file or directory", result.stderr)


if __name__ == "__main__":
    unittest.main()
