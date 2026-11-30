# Layouts: split screen, picture-in-picture, text behind the speaker

Overlays sit on top of the footage. Layouts change the frame itself: the speaker shrinks or moves aside and a graphic takes the space. Use them where an overlay would cover the face or be too small: a chart that needs room, a step-by-step, a comparison, a big title. They suit talking heads, explainers, podcasts, tutorials and vlogs. In gameplay, use them only when the user asks.

## Types (`layouts[]` in `plan_schema.md`)

| type | What the viewer sees | Good for |
| --- | --- | --- |
| `split_left` / `split_right` (16:9, 1:1) | Speaker on one half, graphic on the other, full height | Charts, lists, comparisons, screenshots |
| `split_top` / `split_bottom` (9:16, 4:5) | Speaker on one half, graphic on the other | The same, in vertical |
| `corner_tl` / `corner_tr` / `corner_bl` / `corner_br` | Graphic fills the screen, speaker in a small window | Big numbers, B-roll you talk over, screen demos |
| `window` + `rect` | Speaker in any rectangle you give | Custom grids, a framed "TV" look |
| `behind` | Speaker stays full frame; a title or graphic sits between the background and the speaker | Hook titles, section names, a key word |

## How it builds

- The builder keyframes the main clip into the speaker rect over `transition` seconds (default 0.3), holds, and brings it back. The clip covers the rect and overflows it. `focus` ([x, y], 0..1 of the source frame) is the point kept at the rect's center, usually the speaker's face. Zooms and shakes inside a layout window are dropped, with a warning.
- **The graphic (`file`) is one full-canvas HyperFrames render**, opaque everywhere except a transparent hole over the speaker rect. It hides the overflow, so draw the panel around the hole, not just the content. Put a thin frame or shadow on the hole's edge. It goes on the `video_layout` track, above the main clip and below B-roll, memes and effects, so a `video_fx` overlay can still land on top.
- **Animate the graphic itself:** panel slides in while the speaker moves (same `transition` time), content builds after it, all out before the end. Use the look's `--fx-*` variables like any effect.

## `behind`: text behind the speaker

1. Cut the source window out of the source: `ffmpeg -ss <src_start> -t <duration> -i <source> -c:v libx264 -crf 12 -an fx/<name>_src.mp4`. The window must sit inside one cut with `speed: 1` and no zooms.
2. Remove the background: `npx hyperframes remove-background fx/<name>_src.mp4 -o fx/<name>_matte.webm` (see the `media-use` skill, `references/local.md`).
3. Convert for CapCut: `ffmpeg -c:v libvpx-vp9 -i fx/<name>_matte.webm -c:v prores_ks -profile:v 4444 -pix_fmt yuva444p10le fx/<name>_matte.mov`. Check the alpha with `ffprobe` (as for effects).
4. Render the title as a transparent overlay (`file`): big, bold, placed where the speaker's head and shoulders cross it.
5. The builder stacks main clip → title (`video_layout`) → speaker matte (`video_matte`) with the host cut's framing, so the speaker covers the title. Check one composite frame: no halo around the hair and no title edge showing through the body.

## Rules

- At most one layout every 15-20 s in short form and one every 30-60 s in long form, never two in a row of the same type. Each lasts 2.5-8 s, the time it takes to read the graphic.
- Start on a sentence boundary, keep the speaker's face inside the rect, and keep subtitles off the graphic's text: move `subtitle_settings.y` or skip a line.
- A layout counts toward the effect density, like an effect.
