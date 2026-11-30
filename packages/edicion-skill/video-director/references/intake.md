# Intake interview (before any editing)

Goal: one round of answers that makes the first cut close to right and every later correction cheap. Briefing guides agree on the core: platform and length, goal, tone, pacing, reference videos, music, captions, must-include and must-avoid moments. A clear brief is what cuts revision rounds.

## Rules

- Ask **in the user's language** with the harness's structured question tool (in Claude Code, `AskUserQuestion`): at most 4 questions per call and 2-4 options each ("Other" is added automatically). Without such a tool, ask the same questions in chat as a numbered list with lettered options, say which allow several answers (multiSelect) and that a free answer is fine (Other), and ask for replies like "1b, 2a". Put the recommended option first, marked "(Recommended)", using the genre defaults from `genres.md`.
- **Before asking**, inspect the inputs yourself: `ffprobe` each file (duration, resolution, aspect, audio streams), list the folder (assets, music, B-roll), and check for an `edit_brief.json` from a previous edit. If one exists, ask first: *"Use the same brief as last time (<one-line summary>)?"* For a series, one click replaces the whole interview.
- **Style references (`EDIT_STYLE.md`):** if the user passed one or more, prefill the brief from them (`edit_style.md`, "Using references") and ask only what is specific to this video: length, must-keep moments, anything the references don't cover. If none was passed but sibling folders (`../*/EDIT_STYLE.md`) have one, the first question of round 1 is *"Use the style of an earlier video?"* (multiSelect, most recent first, plus "No, new style").
- Skip any question already answered in the conversation or obvious from the files (e.g. a 9:16 source for a TikTok request). Never ask about something you can measure.
- Start `analyze_gameplay.py` in the background (or with `nohup … &` if the harness can't) **before** round 1, so transcription runs while the user answers.
- Never ask about the visual style of effects when the footage has a designed world (game, film, branded set): measure the look (`effects.md`, "Art direction") and show it in the brief summary, where the user can correct it. Without one (camera, vlog, podcast, screen recording), ask round 5's `Estilo` question instead (`styles.md`). Skip it when a `brand_kit.json` is found: show it in the summary.
- If the user says "decide tú / you choose / just do it", stop asking, fill the rest from the genre defaults, and show the brief (below).
- Adapt round 5 to the genre. Leave out questions that don't apply.

## Round 1: Project (always)

1. **Video type** (header `Tipo`): Gameplay / Explainer or educational / Documentary or video essay / Talking head, podcast or vlog clip.
2. **Platform and format** (`Formato`): TikTok, Reels or Shorts 9:16 / YouTube 16:9 / Feed 4:5 or 1:1 / Both vertical and horizontal (= two plans built from one brief).
3. **Target length** (`Duración`). Options depend on the format:
   - Shorts: 15-30 s / 30-60 s / 60-90 s.
   - Long form: 3-6 min / 6-12 min / 12+ min.
   - Always add: "whatever the content needs".
4. **Main goal** (`Objetivo`): Reach and shares (viral) / Watch time and subscribers / Teach clearly / Tell a story or move people.

## Round 2: Style and pacing

1. **Pacing** (`Ritmo`): Frantic (a cut every 1-2 s) / Dynamic (every 2-4 s) / Calm and cinematic / Natural (keep real pauses).
2. **Tone** (`Tono`): Humor and memes / Epic or hype / Serious and informative / Emotional and cinematic.
3. **Opening** (`Hook`): Cold open with the best moment / Bold line or question / Result first, then how / Chronological.
4. **Ending** (`Final`): Seamless loop back to the start / Specific call to action / Punchline / Narrative close.

## Round 3: Text on screen

1. **Subtitles** (`Subtítulos`):
   - Dynamic, 1-3 words with color styles.
   - Clean sentences in the lower third.
   - Karaoke highlight.
   - No subtitles.
2. **Extra text** (`Textos`, multiSelect): Chapter or section titles / Animated numbers and facts / Name lower thirds / None.
3. **Words to spell right** (`Palabras`): "I'll list names, slang or terms now" / "Not needed". Anything listed goes into `subtitle_settings.fixes` and `keywords`.
4. **Profanity** (`Groserías`): Keep it / Cut those words out / Not applicable.

## Round 4: Effects and sound

1. **Visual effects** (`Efectos`, multiSelect): Animated graphics in the game's style (HyperFrames: impacts, title cards, callouts) / Memes (character cutouts and meme overlays) / Camera moves (zooms, shakes, freeze frames, slow motion) / Transitions between scenes / Layouts (split screen, me in a corner, text behind me; `layouts.md`). "None" goes through Other.
2. **Effect density** (`Intensidad`): Subtle (one every 15-30 s) / Medium (every 5-10 s) / Intense (every 2-4 s).
3. **Music** (`Música`):
   - My own track (path).
   - From `assets/music/`.
   - Leave room: I'll add a trending sound in the app.
   - No music.

   Trending sounds must be added inside TikTok or Instagram, for licensing.
4. **Sound effects** (`SFX`): Meme style (booms, record scratch) / Subtle (whooshes, pops, risers) / None.

## Round 5: Content (genre-specific; pick up to 4)

- **All genres:**
  - **Must keep** (`Obligatorio`): "I'll give timestamps or moments" / "Choose by energy and script".
  - **Avoid** (`Evitar`, multiSelect): Spoilers / Personal data on screen (usernames, chat, notifications) / Long menus or loading screens / Nothing.
  - **Style, footage without a designed world** (`Estilo`): My brand (no kit found: pause here so the user runs `/brand-kit`, then continue) / A preset from `styles.md` (recommend the one that fits the genre, name 2 more) / Match a reference video.
  - **Reference** (`Referencia`): "I'll share a video or creator I like" / "No reference". Ask what to copy from it: pacing, captions, effects, or music.
- **Gameplay, vertical from a horizontal recording** (`Encuadre`): Center crop fills the screen (`fill`) / Whole frame on a blurred background (`fit_blur`) / Facecam on top and game below. The last one is a manual step in CapCut; explain it.
- **Gameplay:** Keep the facecam visible? / Show the chat?
- **Gameplay, talking head and vlog, when memes or animated graphics were picked** (`Personajes`): "Cut out whoever I talk about and meme them (Recommended)" (`on_mention`) / "Only on the big moments" (`big_moments`) / "No cutouts" (`off`). See `character_memes.md`.
- **Explainer** (`B-roll`): I have clips and images in a folder / Find or generate images, icons and logos for what I mention (`media-use`) / Generate graphics with HyperFrames / Use only the speaker. Also ask whether it is faceless with a separate narration (`kind: voiceover`).
- **Documentary** (`Narración`): Recorded voice-over / Interviews only / Interviews plus narration / On-screen text only. Also ask about archive and photo folders, and the arc to emphasize: chronological, mystery reveal, or argument.
- **Talking head or podcast** (`Clips`): One clip of the best idea / Several clips (how many?). Also ask whether to use the speaker's on-camera punch-ins.

## After the interview

1. Write `edit_brief.json` next to the plan:

```json
{
  "version": 1,
  "type": "gameplay",
  "platforms": ["youtube"],
  "format": "16:9",
  "target_length": "6-12 min",
  "goal": "watch time",
  "pacing": "dynamic",
  "tone": ["humor"],
  "hook": "cold open best moment",
  "ending": "punchline",
  "subtitles": "dynamic",
  "extra_text": [],
  "fixes": {"parciero": "parcero"},
  "profanity": "keep",
  "effects": ["hyperframes", "camera"],
  "effect_density": "medium",
  "music": "none",
  "sfx": "meme",
  "must_keep": ["boss kill", "counting the 10 heart containers"],
  "avoid": ["menus"],
  "framing": "fill",
  "references": [],
  "notes": "Colombian slang, keep jokes about the partner who never helps",
  "character_memes": "on_mention",
  "cast": [
    {
      "id": "darunia",
      "names": ["Darunia", "daronia", "el parcero"],
      "model": "human",
      "ref": {"source_time": 420.0, "box": [0.26, 0.0, 0.54, 1.0]},
      "cutout": "fx/cast/darunia.png"
    }
  ],
  "look": {
    "game": "Zelda: Ocarina of Time (realistic 3D remake)",
    "art_style": "realistic 3D, epic fantasy",
    "mood": "volcanic fire temple, then an icy blue sacred realm",
    "palette": ["#421c18", "#8c3b29", "#662016", "#36394a", "#261e25"],
    "accents": {"primary": "#df631b", "secondary": "#67a1c6", "gold": "#f0a332", "danger": "#d9261c", "reward": "#e8445a"},
    "ui_grammar": "dark translucent panels with thin gold rules; boss title card with a small epithet over a large serif name",
    "fonts": {"display": "Cinzel 700", "body": "EB Garamond"},
    "motion": "weighty ease-out (power3/expo), 0.4-0.6 s reveals, no rubbery overshoot",
    "texture": "embers, soft bloom, light rays",
    "sfx": "deep booms, metal shing, magic chimes",
    "avoid": ["flat yellow and red bars", "neon", "glitch or RGB split", "monospace fonts"]
  }
}
```

`look.source` is `measured`, `brand_kit:<path>` or `preset:<id>`. A measured `look` comes from `visuals.py look` plus your reading of the frames, not from questions: `palette` and the first accents come from the script, and signature colors added by eye (here the heart container's `reward`) are labeled in the summary. `cast` grows as names come up in the transcript.

2. Show a **brief summary** of 5-8 lines in the user's language: type, format, length, hook, pacing, subtitles, effects, music, must-keep items, plus one line for the look (style, 3-4 hex colors, display font, motion) and the cast that will get cutouts. Then continue straight to analysis. The user corrects the brief if something is off; don't ask a separate "shall I proceed?" question.
3. After the analysis, write the **production plan** (`production_plan.md`) for every format, and wait for approval inside it before building, or rendering anything other than the style sample. Structure changes are cheap at this point and expensive after.
