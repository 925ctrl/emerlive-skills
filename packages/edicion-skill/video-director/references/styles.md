# Styles for footage without its own look: brand kit and presets

Read this only when the footage has no designed world to measure: camera talking heads, vlogs, podcasts, interviews, screen recordings, faceless narration over stock. Games, films, animations and branded footage keep the measured look (`effects.md`, "Art direction").

## Where the look comes from (first match wins)

1. **Style references** (`EDIT_STYLE.md` passed or picked): their look is binding.
2. **Brand kit** (`brand_kit.json`): look for it in the project folder, then up to two parent folders (`../`, `../../`). The user can also give a path.
3. **Measured look** (`visuals.py look`): when the footage has a designed world (game HUD, film grade, branded set).
4. **Preset** (table below): pick by genre and tone, and show it in the brief summary so the user can swap it. Record `look.source: "preset:<id>"`.

A brand kit can sit on top of a preset (`"base": "<preset id>"`): the kit's values win and the preset fills the gaps.

## `brand_kit.json`

Written once per creator by the `brand-kit` skill (`/brand-kit`), reused by every video. Never create or edit it during an edit: when the user wants their brand and there is no kit, offer `/brand-kit` first, or a preset now.

```json
{
  "name": "My channel",
  "base": "creator_bold",
  "logo": "./brand/logo.png",
  "colors": {"panel": "#111318", "primary": "#2F6BFF", "accent": "#FFC83D", "light": "#F5F7FA", "ink": "#0B0C0F",
             "danger": "#FF4D4D", "reward": "#3DDC84"},
  "fonts": {"display": "Space Grotesk 700", "body": "Inter 500",
            "files": {"Space Grotesk 700": "./brand/fonts/SpaceGrotesk-700.woff2", "Inter 500": "./brand/fonts/Inter-500.woff2"}},
  "motion": "snappy ease-out, 0.25 s in, small overshoot",
  "subtitles": {"animation": "pop", "colors": {"normal": "#FFFFFF", "emphasis": "#FFC83D"}},
  "lower_third": "name in display font on a primary bar, role below in body",
  "avoid": ["neon glow", "glitch"]
}
```

Map it straight onto the `--fx-*` variables and `edit_brief.json.look` (`fonts`, `accents`, `motion`, `avoid`). Paths are relative to the kit file. `fonts.files` holds the font files (downloaded Google Fonts or the user's own): copy them into each effect's `assets/fonts/` instead of downloading again. The logo goes only on the intro, outro and lower thirds unless the user asks for more.

## Presets

Starting points for footage with no look of its own. Fonts are Google Fonts (download them as `effects.md` says). Palette: panel · primary · accent · light.

| id | Fits | Fonts (display / body) | Palette | Shapes and texture | Motion | Transitions and SFX |
| --- | --- | --- | --- | --- | --- | --- |
| `finance_clean` | money, business, data | Inter Tight 800 / Inter | #0E1116 · #18C37E · #FFD166 · #F4F6F8 | Thin rules, rounded 12 px cards, up green / down red, grid lines | Fast ease-out, counters that tick, bars that grow from the baseline | Hard cut, `slide_left`; cash register, soft clicks, risers |
| `tech_product` | software, AI, tutorials | Space Grotesk 700 / IBM Plex Sans | #0B0D12 · #6C8CFF · #3EE6C1 · #EEF1F6 | Glass panels, 1 px borders, cursor and window chrome, soft glow | Snappy, 0.25 s, slight overshoot, typing | `push_in`; UI blips, keyboard ticks |
| `science_edu` | science, history, how things work | Lexend 700 / Atkinson Hyperlegible | #12233B · #4FB3FF · #FFB547 · #F7F9FC | Diagrams, labelled arrows, dotted guides, paper grain | Draw-on strokes, step reveals, 0.4 s | `dissolve`; pencil scratch, pops |
| `editorial_minimal` | essays, opinion, interviews | Fraunces 700 / Inter | #111111 · #F2EDE4 · #E4572E · #FFFFFF | Big serif type, lots of space, one accent, thin underlines | Slow ease-out, 0.5 s, no bounce | `dissolve`, `flash_black`; paper, soft whoosh |
| `creator_bold` | YouTube talking head, challenges, reactions | Anton / Montserrat 600 | #111111 · #FFE600 · #FF3D57 · #FFFFFF | Thick strokes, offset shadows, stickers, arrows, emoji | Punchy pop-ins, squash and stretch, 0.15 s | `push_in`, `shake`; whooshes, boings, dings |
| `collage_zine` | culture, music, storytelling | Archivo Black / Space Mono | #F3EEE3 · #1D1D1D · #FF5A36 · #2D6CDF | Paper cutouts, tape, halftone, torn edges, stop-motion jitter | Stepped 12 fps, rotations, slaps | Hard cut; paper rips, stamps, camera shutter |
| `cinematic_doc` | documentary, true story, travel | Cormorant Garamond 600 / Inter | #0A0A0A · #D9C7A3 · #B23A2E · #F2F2F2 | Letterbox, film grain, thin frames, date stamps, map lines | Slow 0.6-0.8 s fades and pushes | `dissolve`, `flash_black`; low booms, ambience swells |
| `lifestyle_warm` | vlog, food, fitness, wellness | DM Serif Display / DM Sans | #2B2520 · #F4A259 · #8CB369 · #FFF8EF | Rounded stickers, hand-drawn underlines, soft shadows | Gentle bounce, floating, 0.35 s | `dissolve`, `slide_right`; pops, chimes |
| `podcast_studio` | podcast and interview clips | Bricolage Grotesque 700 / Inter | #121212 · #FF6B3D · #FFD23F · #FAFAFA | Speaker name tags, waveform bars, quote cards | Calm, 0.3 s, waveform pulses on the voice | Hard cut; subtle whooshes only |

Pick one preset per video and keep it: consistency reads as quality. A whole new episode in a proven channel style (not an overlay pack) is the `style-sampling` skill's job: suggest it when the user wants that.
