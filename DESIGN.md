# NOGEAR Design System

> FXXK FAKES. STAY NATURAL. · c/o NOGEAR, SEOUL

NOGEAR is a natural fitness movement built around participation and community.
Use direct, declarative copy and industrial labels such as `CAT.NO` and `LOT`.

## Ground palette

| Token | Hex | Use |
| --- | --- | --- |
| `--ng-black` | `#0A0A0A` | Primary ground |
| `--ng-ink` | `#141414` | Secondary ground |
| `--ng-carbon` | `#1C1C1C` | Card surface |
| `--ng-graphite` | `#2B2B2B` | Hairlines and button surfaces |
| `--ng-iron` | `#3A3A3A` | Dividers |
| `--ng-steel` | `#555555` | Disabled and secondary elements |
| `--ng-ash` | `#8A8A8A` | Captions and metadata |
| `--ng-smoke` | `#B8B8B8` | Secondary text |
| `--ng-bone` | `#E8E8E8` | Primary text |

## Red key ladder

Use one red per surface. The compiler emits `--ng-red` as the digital key.
The other entries document approved alternatives for manually authored work.

| Token | Hex | Use |
| --- | --- | --- |
| `--ng-red` | `#FF0000` | Digital key, primary CTA and alerts |
| `--ng-red-hi` | `#FF3A3A` | Hover or HUD |
| `--ng-red-live` | `#FF1A1A` | Live or active |
| `--ng-red-deep` | `#C8000F` | Pressed or washed black |
| `--ng-red-fade` | `#A30000` | Washed fabric |
| `--ng-red-ink` | `#8B0000` | Print |

## Typography

| Role | Font stack |
| --- | --- |
| `display` | `Bank Gothic, Archivo Black, Arial Black, sans-serif` |
| `body` | `Helvetica Neue, Noto Sans KR, Arial, sans-serif` |
| `label` | `Arial Narrow, Arial, sans-serif` |
| `mono` | `IBM Plex Mono, Courier, monospace` |

Use uppercase display at weight 900 with `0.22em` tracking and uppercase labels
with `0.18em` tracking. Use tabular numerals for specs and KPI values.
Use Noto Sans KR at 700 or 900 for Korean UI. Space Grotesk is a secondary
option for internal dashboards.

## Geometry and motion

| Token | Value |
| --- | --- |
| `radius` | `0px` |
| `hairline` | `1px` |
| `easing` | `cubic-bezier(.22, 1, .36, 1)` |

Use 2px hero and 4px poster borders with graphite hairlines and dashed internal
dividers. Keep corners square. Avoid decorative gradients, shadows and spring
motion. An offset graphite poster shadow may use `6px 6px 0 0`. A press state
moves by `translate(1px, 1px)`.

Use grain or halftone, crop marks, and lot numbers. Keep necessary UI icons
monochrome with 1.5px strokes.

## Creative review

Keep consumer copy free of emoji, inflated claims and generic sales filler.
Avoid rounded cards, decorative illustrations, unsupported figures and repetitive
card grids. Follow the channel restrictions in [BRAND.md](BRAND.md).
