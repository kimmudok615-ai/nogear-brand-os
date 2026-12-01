# NOGEAR Brand OS

The first open-source project from **FXXK FAKES STUDIO**.
FXXK FAKES. STAY NATURAL.

## Brand-as-Code

[BRAND.md](BRAND.md) defines the voice, channel rules, and video formats.
[DESIGN.md](DESIGN.md) defines the visual system. The compiler reads both files
and produces the same assets for the same inputs. The Anti-Slop linter checks
creative files against the studio’s production rules.

[BRAND.md](BRAND.md)는 브랜드 보이스, 채널 규칙, 영상 비율을 정의합니다.
[DESIGN.md](DESIGN.md)는 컬러, 서체, 형태, 모션을 정의합니다.
컴파일러는 두 문서를 읽어 동일한 입력에서 동일한 산출물을 생성합니다.
Anti-Slop 린터는 제작 파일에 브랜드 규칙을 적용합니다.

## Quick start · 시작하기

Python 3.9+ with no runtime dependencies. Python 3.9 이상 표준 라이브러리만 사용합니다.

```sh
/usr/bin/python3 brand_os.py
/usr/bin/python3 brand_lint.py dist/*
/usr/bin/python3 -m unittest discover -s tests -v
```

With a current pip, install from this checkout with `python3 -m pip install .` to use
`brand-os` and `brand-lint` on your PATH. Build isolation installs the packaging
backend when needed. The installed compiler uses the bundled sources by default.
Use `brand-os --source path/to/brand --out path/to/dist` for a custom source pair.

최신 pip로 현재 체크아웃에서 `python3 -m pip install .`를 실행하면 `brand-os`와
`brand-lint` 명령을 사용할 수 있습니다. 기본 입력은 패키지에 포함된
두 문서이며, `--source`로 입력 폴더를, `--out`으로 출력 경로를 지정합니다.

## Five targets · 출력 대상 5종

| Target · 대상 | Files in `dist/` · 파일 | How to use · 사용법 |
| --- | --- | --- |
| Web tokens | `tokens.css`, `tokens.json` | Import CSS for custom properties and the square-corner reset. Import JSON into a DTCG 2025.10-compatible pipeline. · CSS 변수와 직각 리셋을 적용하거나 DTCG 토큰을 가져옵니다. |
| Tailwind v4 | `tailwind_theme.css` | Import after Tailwind CSS, then use utilities such as `bg-ng-black`, `text-ng-bone`, and `rounded-ng`. · Tailwind 다음에 테마를 불러옵니다. |
| Video-as-Code | `hyperframes_theme.json`, `remotion_theme.ts` | Read JSON in your HyperFrames HTML composition or import `brandTheme` into your Remotion project. · 영상의 색상, 서체, 이징, 프레임 크기를 연결합니다. |
| Social artwork | `og_card_1200x630.svg`, `poster_9x16.svg` | Use the 1200×630 OG card and 1080×1920 poster as SVG templates. · OG 카드와 세로 포스터의 SVG 원본을 활용합니다. |
| Editorial | `lookbook_spec.typ` | Edit the `drop` record and run `typst compile dist/lookbook_spec.typ`. · 드롭 정보를 입력하고 Typst로 PDF를 생성합니다. |

The compiler reads the backticked token rows in `DESIGN.md` and the **Core Slogans**
and **Aspect Ratios** entries in `BRAND.md`. Keep those structures when editing.
The exports use one red, the digital key `--ng-red`. The red ladder documents
alternatives for manually authored surfaces. Install your selected fonts where
you render. The outputs provide font stacks and do not ship font files.

문서를 편집할 때 `DESIGN.md`의 토큰 표와 `BRAND.md`의 **Core Slogans**,
**Aspect Ratios** 항목 형식을 유지하세요. 생성물은 디지털 키 `--ng-red`를
사용합니다. 렌더링 환경에는 선택한 서체를 별도로 설치하세요.

Format references · 형식 참고
[DTCG](https://www.designtokens.org/tr/2025.10/format/) ·
[Tailwind](https://tailwindcss.com/docs/theme) ·
[HyperFrames](https://github.com/heygen-com/hyperframes/blob/main/packages/core/docs/core.md) ·
[Typst](https://typst.app/docs/reference/model/table/)

## Anti-Slop checks · 검수 규칙

`brand-lint` accepts files and directories and scans UTF-8 text recursively.
Diagnostics include the filename, line, column, and rule. Exit codes are
`0` for pass, `1` for violations, and `2` for input errors.

파일과 디렉터리를 인자로 받아 UTF-8 텍스트를 재귀 검사합니다.
파일명, 줄, 열, 위반 규칙을 표시합니다. 종료 코드는 `0` 통과,
`1` 위반, `2` 입력 오류입니다.

| Rule | Check · 검사 |
| --- | --- |
| `ROUND` | Nonzero CSS/JS border radius or SVG rectangle radius · 둥근 모서리 |
| `GRADIENT` | Purple or blue CSS/SVG gradient stops · 보라색·파란색 그라데이션 |
| `PURE_COLOR` | Pure black or white hex literals · 순수 검정·흰색 HEX 값 |
| `MIXED_RED` | More than one red hex color in a file · 파일 내 레드 혼용 |
| `EMOJI` | Consumer emoji, including common source escapes · 소비자 노출 문구의 이모지 |
| `CHANNEL` | Viral or experimental reels targeting `@nogear_official` · 공식 계정을 대상으로 한 바이럴·실험 릴스 |
| `SLOP` | Banned language such as “혁신적인”, “여러분을 위한”, “game-changer” and “revolutionize” · 금지 표현 |

Pass the deliverable paths you want to check. The linter checks source text
without rendering it or resolving CSS variables. Recursive scans skip hidden
directories, symbolic links, and binary files. Brand manuals contain examples
of restricted material, so the quick start checks `dist/`.

검수할 제작물 경로를 지정하세요. 린터는 렌더링이나 CSS 변수 해석 없이
소스 텍스트를 확인합니다. 하위 탐색에서 숨김 디렉터리, 심볼릭 링크,
바이너리 파일은 건너뜁니다. 브랜드 문서 자체에는 금지 사례가 있으므로
빠른 시작 명령은 `dist/`를 검사합니다.

## License · 라이선스

[MIT](LICENSE) © 2026 FXXK FAKES STUDIO / NOGEAR.
Unicode emoji property data is covered by the [Unicode License](UNICODE-LICENSE.txt).
