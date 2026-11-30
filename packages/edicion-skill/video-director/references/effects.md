# Effects: animated graphics, camera moves, sound

Only add the layers the user picked in the intake (`edit_brief.json.effects`, `effect_density`, `sfx`).

**Visual effects are animated graphics, never just text.** A `meme_card` (static text sticker) does not count as a visual effect on its own. Every visual beat gets an `animated_overlay`, and any words become part of that animation. Kinetic typography counts, because the text itself moves.

**Every effect looks like part of the game.** Its palette, type, shapes, motion and texture come from the look profile (below), never from a generic template. Footage with no designed world (camera, vlog, podcast, screen recording) takes its look from a brand kit or a preset instead (`styles.md`); the rules below apply the same way. When the speaker talks about someone or something on screen, cut it out and turn it into a meme (`character_memes.md`).

## Art direction: the look profile

Generic social-media graphics paste a template over someone else's world: flat yellow and red bars, Archivo Black or Montserrat, neon glows, glitch on everything. Build the look from the footage instead. In other genres it comes from the footage plus the creator's brand. Make it once per game or series and reuse it: a first pass during the intake (workflow step 0, evenly spaced frames), refined in step 2 with times picked from the contact sheets if menus or loading screens skewed it.

### 1. Measure and read

1. **Measure:**

   ```bash
   python3 <skill>/scripts/visuals.py look --video <src> [--times <8-14 moments>] --exclude <facecam box> --out fx/look
   ```

   Without `--times` it samples 12 evenly spaced frames. With it, pick times from the contact sheets: real gameplay, the HUD, a title card or dialogue box, a hit, a reward, and each distinct area (biome, boss arena). The board shows the frames, the palette with each color's share of the screen, and vivid accents (UI highlights, hit sparks, loot, glows).
2. **Read** `fx/look/look_board.jpg` plus 2-3 full-resolution frames of the HUD, a dialogue box or title card, and a hit or reward. Note down:
   - **Art style:** pixel art (8- or 16-bit), 2D cartoon, anime or cel-shaded, stylized 3D, realistic 3D, low-poly or PS1, voxel, hand-drawn.
   - **Mood:** epic fantasy, horror, cozy, sci-fi or cyberpunk, military, cartoon chaos, melancholic...
   - **UI grammar:** what the game's HUD, dialogue boxes, title cards, damage numbers, item pickups, and death and victory screens look like. Note their shapes (rounded, beveled, angular brackets, parchment, pixel boxes), borders, materials (metal, stone, glass, paper) and lettering (fantasy serif caps, condensed sci-fi, chunky cartoon, bitmap).
   - **Signature colors** too small for the script to catch: the health bar, coins or rupees, rarity tiers, magic, the hit spark.
   - **Motion:** how things move in the game: snappy and stepped, bouncy and squashy, heavy and slow, jittery and digital, or floaty.
3. **Write** it to `edit_brief.json.look` (schema in `intake.md`) and give it one line in the brief summary. A reference video or brand the user names overrides it.

### 2. Style map

These are starting points. Then match the actual game.

| Art style | Type (Google Fonts) | Shapes and texture | Motion | Transitions and SFX |
| --- | --- | --- | --- | --- |
| Pixel art | Press Start 2P, Silkscreen, Pixelify Sans, VT323 | Hard pixel edges, 1-2 px borders, dithering, no blur or gradients | `steps()` easing, whole-pixel positions, a 12 fps feel, blinks | Hard cut, `flash_white`; chiptune blips, 8-bit hits |
| 2D cartoon | Bangers, Luckiest Guy, Lilita One | Thick outlines, offset shadows, halftone, starbursts | Squash and stretch, `back`/`elastic` overshoot | Push, slide; boings, cartoon whooshes |
| Anime / cel-shaded | Dela Gothic One, M PLUS Rounded 1c, Zen Dots | Speed lines, flat cel shadows, impact frames | Smears, sharp holds | `flash_white`; anime swooshes, impacts |
| Realistic or epic fantasy | Cinzel, Cormorant SC, Marcellus, EB Garamond | Thin gold or metal borders, dark translucent panels, embers, light rays, soft bloom | Slow ease-out (power3/expo), 0.4-0.7 s reveals, weight | `dissolve`, `flash_white`; deep booms, a metal shing, choir hits |
| Sci-fi / cyberpunk | Orbitron, Chakra Petch, Rajdhani, Share Tech Mono | Corner brackets, scanlines, hex grids, holographic glow | Jitter, RGB split, typing, digital wipes | `glitch`, `rgb_glitch`; synth zaps, data blips |
| Horror | Creepster, Special Elite, Nosifer (sparingly) | Grain, vignette, scratches, blood red only as an accent | Flicker, a slow creep, a sudden snap | `flash_black`; low drones, stingers |
| Military / tactical | Oswald, Bebas Neue, Saira Condensed | Stencil, HUD brackets, hit markers, desaturated with one signal color | Fast and precise, no bounce | Hard cuts; clicks, radio beeps |
| Cozy / pastel | Fredoka, Baloo 2, Nunito | Rounded panels, soft shadows, sparkles, paper | Gentle bounce, floating | `dissolve`; chimes, pops |

**Fonts:** only the families bundled with HyperFrames resolve by name: Oswald, League Gothic, EB Garamond, Playfair Display, Nunito, Archivo Black, Space Mono and a few others (see the hyperframes skill's `format.md`). Any other family needs its `.woff2` file in the effect's `assets/fonts/` and an `@font-face` rule. Never fall back to a bundled family just because it is bundled. Download each family once per project into `fx/look/fonts/`:

```bash
curl -s -A "Mozilla/5.0 (Macintosh) AppleWebKit/537.36 Chrome/130 Safari/537.36" \
  "https://fonts.googleapis.com/css2?family=Cinzel:wght@700" \
  | awk '/\/\* latin \*\//{f=1} f&&/url\(/{match($0,/url\([^)]*\)/); print substr($0,RSTART+4,RLENGTH-5); exit}' \
  | xargs curl -s -o fx/look/fonts/Cinzel-700.woff2
```

The `latin` subset covers Spanish accents and ñ.

### 3. Rules for every effect

- **Colors come only from the look:** the measured palette and accents, plus the signature colors you noted. Declare them once at the top of each composition as `--fx-panel`, `--fx-primary`, `--fx-accent`, `--fx-danger`, `--fx-reward`, `--fx-light`, `--fx-ink`, `--fx-font-display` and `--fx-font-body`. Use brand colors only when the user asks for them.
- **Parody the game's own UI first.** The best-fitting effect is the game talking back:
  - its boss title card, carrying the streamer's nickname for the enemy;
  - its item-get box, announcing a joke reward;
  - its damage numbers, for a roast;
  - its quest-complete toast;
  - its death screen, for a fail.

  Rebuild the shapes in HTML and CSS. Never paste the game's logo or ripped UI images.
- **Particles and textures come from the world:** embers in a fire level, snow in an ice level, pixel debris in pixel art, ink splats in a painted game.
- **Registry blocks are skeletons:** restyle their colors, fonts, easing and texture before using one. Never ship a block in its default look.
- **Legibility still wins.** If a palette color doesn't read over the footage, put it on a dark panel from the palette (`--fx-panel`) or outline it in `--fx-ink`. Don't switch to a color from outside the look.
- Transitions and SFX follow the style map too: `glitch` in a fantasy game or chiptune in a realistic one breaks the look as much as a wrong font does.
- When the user didn't choose subtitle colors, set `subtitle_settings.colors.emphasis` to the look's main accent.

## Density

| `effect_density` | Short form | Long form |
| --- | --- | --- |
| subtle | 2-4 per video | one every 30-60 s |
| medium | one every 5-10 s | one every 15-30 s |
| intense | one every 2-4 s | one every 8-15 s |

Each effect must land on a reason: a peak, a punchline, a number, a reveal or a section change. Never place one on a timer. Character memes and layouts count toward the density.

**Variety:** give every effect a family (`impact`, `kinetic_text`, `counter_chart`, `callout`, `card`, `broll`, `meme`, `layout`, `camera`). Never use the same family twice in a row, and in any 5 consecutive beats use at least 3 families. Repeat only a recurring series element (the same chapter card). Reuse one render for repeated beats, but vary position and entry direction.

## Catalog by genre (ideas, all built in HyperFrames and styled from the look)

- **Gameplay:**
  - Impact burst on kills (radial lines, a flash ring, a word pop), in the game's hit-spark colors.
  - A hit marker shaped like the game's own.
  - Cracked screen on fails, or glitch only in a digital or sci-fi game.
  - Damage vignette pulse on hits, in the game's damage color.
  - An "x minutes later" stinger styled like the game's loading or title screens.
  - A combo or kill counter in the HUD's number style.
  - Falling hearts or loot sparkle on rewards, in the game's rarity or pickup colors.
  - A sweep transition into the cold open.
  - Character memes when the speaker calls someone out (`character_memes.md`).
- **Explainer:**
  - Kinetic titles (word-by-word slam, typewriter).
  - Arrows and circles that draw on.
  - Highlight boxes on UI or screen recordings.
  - Animated counters and stat cards.
  - Mini bar or line charts.
  - Step badges (1, 2, 3).
  - Checklists ticking in.
  - Comparison split (A vs B).
- **Documentary:**
  - Chapter or act title cards.
  - Name and role lower thirds.
  - Date and location stamps.
  - Animated maps and route lines.
  - Timelines.
  - Quote cards.
  - Archive frame borders.
  - A slow light leak or film burn between acts.
- **Layouts (any genre with a speaker):** split screen, speaker in a corner, text behind the speaker (`layouts.md`).
- **Talking head:**
  - Keyword pop-ups beside the speaker.
  - Emoji or reaction bursts.
  - A progress bar for list videos.

Search `/hyperframes-registry` first. Many of these (transitions, glitch, lower thirds, counters, charts, kinetic type) already exist as editable blocks. Restyle them from the look before use.

## HyperFrames workflow

**Load the `hyperframes` skill first** (and `hyperframes-cli` for commands); its contract rules apply.

1. **Pick the beats** from the energy peaks, the transcript, the beats file (`<name>_beats.md`: numbers, changes, comparisons, lists, dates, names) and the outline. Each beat gets the effect that fits it.
2. **One HyperFrames project per effect** in `<project_dir>/fx/<effect_name>/`: `npx hyperframes init fx/<effect_name> --skip-skills --skill=hyperframes`. Then write `index.html` at the plan's canvas size (1920x1080, 1080x1920, 1080x1080 or 1080x1350), with:
   - `html, body { background: transparent; }` and no full-frame background for overlays. The footage must show through. Full-screen title or chapter cards may be opaque.
   - A root `data-duration` of 0.6-2.5 s for hits, and 2-4 s for lower thirds, cards and charts. Animate in fast (under 0.2 s for hits, about 0.4 s for cards; heavy, cinematic looks may take 0.4-0.6 s) and be fully out before the end.
   - The look's `--fx-*` variables, fonts (copied into `assets/fonts/` with `@font-face`), shapes, texture and motion. GSAP motion: scale, rotation, opacity, translation, stroke draw-on, with the look's easing. High contrast that reads over busy footage, achieved with the look's own colors.
   - Images (cutouts, textures, icons, logos) copied into the effect's `assets/` folder and referenced as `assets/...`. Get missing ones with the `media-use` skill.
   - Copy as variables (`data-var-text`), so one effect can be re-rendered with new text.
   - Content inside the 90% action-safe area. On 9:16, keep it out of the bottom 25% and the right 120 px.
3. **Check and render:** `npx hyperframes check --json` (fix errors), then from inside the effect folder: `npx hyperframes render --format mov --quality looks --skill=hyperframes -o ../<effect_name>.mov`.
4. **Verify:**
   - `ffprobe -show_entries stream=codec_name,pix_fmt` must show `prores` with `yuva444p*` (alpha).
   - Composite one mid-effect frame over two footage frames where the effect is used: `ffmpeg -ss <src_t> -i source.mp4 -ss <0.5> -i fx/x.mov -filter_complex "[0:v]scale=W:H[b];[b][1:v]overlay" -frames:v 1 check.jpg`.
   - **Fit check:** look at the composite next to the plain frame and ask whether it would pass as part of the game's own UI or its official trailer. Red flags: a color from outside the look, a font from another genre, neon or glitch in a non-digital game, smooth vector shapes in pixel art, glossy gradients in a flat game, motion bouncier or stiffer than the game, text wrapping onto an orphan word. Fix the first effect before rendering the rest.
5. **Reference it:** `{ "cut": "hook", "source_time": 256.7, "duration": 1.4, "type": "animated_overlay", "file": "fx/impact_burst.mov" }`. When the user picked sound effects, pair it with an SFX at the same moment.

Reuse one render for repeated beats of the same kind. Before a batch of renders, run `npx hyperframes usage --json`. If rendering is unavailable, tell the user and fall back to camera effects (punch-in, `rage_shake`, `fail_freeze`, slow motion) plus SFX, not text-only cards.

## Camera effects (no render needed)

- **`punch_in`** (`scale` 1.18-1.35, 0.6-1.5 s hold): peaks, punchlines, deaths, key words.
- **`slow_zoom`** (1.08-1.15 over 2-4 s): build-up, tension, deadpan, emotional lines.
- **`rage_shake`:** screams, deaths, explosions. Under 0.8 s.
- **`fail_freeze`:** gray freeze frame plus a caption, for fails and "and that's how it ended" beats.
- **`speed: 0.5`** replay cut right after a clutch play; **`speed: 1.2-1.5`** for filler you must keep.
- **Transitions:** hard cuts by default, then whatever the look's row in the style map allows. Use `flash_white` on climaxes, `glitch`/`rgb_glitch` on reveals only in digital, sci-fi or tech looks, `slide_left`/`push_in` between explainer ideas, and `dissolve`/`flash_black` between documentary acts.

## Sound effects

- **Meme style:** `vine_boom`, record scratch, bruh, sad trombone. **Subtle:** whoosh on transitions, pop on text, riser into reveals, impact on hits, ding on rewards. Lean toward the look's `sfx` palette (chiptune for pixel art, metal and magic for fantasy, synth for sci-fi), and keep meme sounds for the punchlines.
- Use files in `assets/sfx/` first (`source: "local"`). Otherwise `source: "ai_sfx"` with an English prompt that names the game's sound world ("a heavy fantasy sword clang with an ember crackle"). ElevenLabs or Freesound keys give real sounds; without keys it falls back to a plain synth thud. If no keys are set, synthesize distinct sounds with FFmpeg into `assets/sfx/` (boom, whoosh, ding) and tell the user they can replace them.
- Keep SFX off the words. Use `duck_game_to` when there is a split game track.
