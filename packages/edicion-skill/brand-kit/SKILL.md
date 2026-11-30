---
name: brand-kit
description: Create or update the creator's brand kit (brand_kit.json plus a brand/ folder with logo, fonts and colors) once, before editing, so every video-director edit of footage without its own look (camera, vlog, podcast, tutorial, screen recording) uses the same identity. Reads the colors from the logo, accepts Google Fonts or the user's own font files, and can start from the EDIT_STYLE.md of a finished video. Use for "crea mi kit de marca", "mi marca", "brand kit", "cambia mis colores o mi logo".
argument-hint: "[folder for the kit, e.g. ~/Videos/MyChannel]"
---

# Brand kit

Build the creator's identity once; `video-director` only reads it. Talk to the user in their language. Spend few tokens: run the scripts, don't paste their JSON back, ask at most one round of questions.

`<vd>` below is the video-director skill folder: `../video-director` relative to this SKILL.md, else `~/.claude/skills/video-director` or the harness's skills directory. The schema and the presets are in `<vd>/references/styles.md`; read only its "`brand_kit.json`" and "Presets" sections.

**Portability:** `/<name>` means invoking the skill `<name>`. `$ARGUMENTS` is the folder the user gave (Claude Code substitutes it; elsewhere take it from the request), empty if none. Questions use the harness's structured question tool (in Claude Code, `AskUserQuestion`); without one, a numbered list with lettered options.

## What the user brings (best first)

| Item | Best | Also works |
| --- | --- | --- |
| Logo | PNG with a transparent background, at least 1000 px wide | SVG, JPG/WebP (colors read from the opaque part only) |
| Logo variants | A white or one-color version for dark footage | Made later; without it, the logo sits on a `panel` chip |
| Fonts | Google Fonts family names ("Space Grotesk 700") | Own files: `.woff2` (best), `.ttf`, `.otf` |
| Colors | Nothing: they are read from the logo | 2-3 hex codes or names ("electric blue") |
| Start point | `EDIT_STYLE.md` of a finished non-game video | A preset id from `styles.md` |
| Extras | Channel banner or thumbnails (more color evidence) | — |

## 1. Where the kit lives

- `video-director` looks in the video's folder and up to **two** parent folders. So the kit goes in the folder that holds the user's video projects (e.g. `Videos/` for `Videos/<series>/<episode>/`). Use `$ARGUMENTS` if given; otherwise propose that folder from the current path and confirm it in the question round.
- If the user keeps videos deeper than two levels below it, tell them to pass the path when editing ("usa mi kit en <path>").
- If `<root>/brand_kit.json` exists: **update mode**. Show a 4-line summary (logo, colors, fonts, base) and ask only what to change. Keep everything else.

## 2. One round of questions

Skip what the conversation or the files already answer:
1. **Logo** (`Logo`): the path, or "I don't have one yet" (the kit works without it).
2. **Fonts** (`Fuentes`): "Pick them from my style (Recommended)" / "I'll name Google Fonts" / "I have font files (path)".
3. **Base style** (`Estilo`): recommend the preset that fits their content, name 2 more (`styles.md` ids), or "Copy a video I already edited" (`EDIT_STYLE.md` path).
4. **Subtitles** (`Subtítulos`): "Pop, white with my accent color (Recommended)" / "Karaoke" / "Clean fade" / "From my edited video".

## 3. Colors

```bash
python3 <vd>/scripts/visuals.py palette --image <logo> [--image <banner>]
```

Use its `suggested` roles (`primary`, `accent`, `panel`, `ink`, `light`). Fill `danger` and `reward` from the base preset, or a red and green that don't clash with `primary`. Check that `light` on `panel` and `ink` on `primary` read clearly; if not, darken `panel` or lighten `light`. Show the colors as a short list (role: hex) and keep going: the user corrects them in the summary.

With an `EDIT_STYLE.md` start point, take its section 3 (subtitles) and section 4 (palette, fonts, motion, avoid) instead, and the logo colors only for what it lacks.

## 4. Files into `<root>/brand/`

- Copy the logo and its variants to `brand/` (keep the original names). Never edit the originals.
- Fonts go to `brand/fonts/`:
  - Google Fonts: download each family and weight once (the `curl` command in `<vd>/references/effects.md`, "Fonts"), so effects render offline.
  - Own files: copy them and list them in `fonts.files` (family name → path).
- Paths inside the kit are relative to `brand_kit.json` (`./brand/logo.png`).

## 5. Write `<root>/brand_kit.json`

Follow the schema in `styles.md`. Then check it: `python3 -c "import json,sys; json.load(open(sys.argv[1]))" <root>/brand_kit.json`, every path exists, every color is a 6-digit hex. Fix and re-check before reporting.

## 6. Report (5 lines max)

Kit path · logo · colors (primary, accent, panel) · fonts · base style. Then: "From now on, `video-director` uses it in every video under <root> that has no look of its own. In gameplay, the game's look still wins unless you ask for your brand. Run `/brand-kit` again to change it."
