# Factory dashboard design system

The checkable spec for `factory/dashboard.html`.
It is taken from the styles already in `dashboard.html` (a warm cream and ink
system based on the "Mastercard" DESIGN.md from getdesign.md). Build against
it; do not redefine it per page.

## Colour tokens (CSS variables)

| Token | Light | Dark | Use |
| --- | --- | --- | --- |
| `--bg` | `#f3f0ee` | `#141413` | page canvas, never pure white |
| `--panel` | `#fcfbfa` | `#1c1c1b` | lanes, drawer, sections |
| `--card` | `#ffffff` | `#262627` | cards, header pill, stat tiles |
| `--line` | `#e3ddd6` | `#34332f` | hairlines |
| `--whisper` | `#d1cdc7` | `#4a4843` | dashed and empty borders |
| `--text` | `#141413` | `#f3f0ee` | ink |
| `--muted` | `#696969` | `#aaa59d` | secondary text |
| `--faint` | `#8c877f` | `#7f7a73` | disabled, empty text |
| `--active` | `#3860be` | `#8fabf2` | running work, links, focus ring |
| `--pass` | `#2e6b4a` | `#74c493` | passing checks |
| `--changes` | `#9a3a0a` | `#e39a66` | changes requested, waiting on you |
| `--human` | `#cf4500` | `#f37338` | needs a human: the one loud colour |
| `--accent` | `#f37338` | same | eyebrow dots, lane arrows |

Status colours are used as text on a tint: `color-mix(in srgb, <token>
var(--tint), transparent)`, with `--tint` 11% light and 18% dark. Never use raw
colour values in components.

## Type

- One family: Sofia Sans (fallback Inter, Arial), weights 450 body and 500
  headings, 700 only for eyebrows, counts and verdicts.
- Mono: `ui-monospace` stack for branches, commits, commands and verdict lines.
- Scale: 11.5 px eyebrow (uppercase, +4% tracking, orange dot: the only
  uppercase), 12–13 px meta, 14.5 px body, 15 px card title, 16 px lane title,
  19–24 px section and drawer titles, 30 px stat values.

## Shape and depth

- Radius: 999 px pills and chips, 20 px cards, 24–28 px lanes and sections,
  40 px drawer (left edge only).
- Shadows: `--lift` resting (`0 4px 24px` at 4%), `--halo` on hover and
  overlays (`0 24px 48px` at 8%).
- Spacing: 4, 6, 8, 10, 12, 14, 16, 20, 24, 28, 32 px. Gaps, never margins
  between siblings in a flex or grid.

## Components (named after their shadcn counterparts)

| Component | Rule |
| --- | --- |
| Badge | pill, 11–12 px, 700, tinted status colour |
| Tabs | pill row; the selected tab is ink on cream (`--text` background) |
| ToggleGroup | the Board / Features switch in the header |
| Progress | 8 px track in `--line`, fill in `--pass` (or `--active` while running) |
| Table | hairline borders in `--line`, header row in `--muted` eyebrow style |
| Empty | dashed `--whisper` border, `--panel` fill, centred text with a command |
| Skeleton | `--line` blocks with a slow opacity pulse while the first poll loads |
| Dialog | the drawer: `role="dialog"`, always a visible title, Escape closes |

## States

Every view has four: populated, empty (no jobs or features yet), loading
(skeleton before the first poll) and error (the status dot turns `--human` and
says why).

## Motion

- Functional surface: motion only for state change (drawer open, view switch)
  and one entrance on first load.
- GSAP drives those two moments, transform and opacity only, 200–450 ms,
  ease-out. Nothing loops except the running pulse.
- `prefers-reduced-motion: reduce` turns all of it off. Without the GSAP script
  (offline) the page works with no animation.
