# Character memes: cut out who they're talking about

When the speaker talks about someone or something that appears in the video (a character, boss, NPC, teammate, enemy, item, pet, or the streamer), cut that subject out of the footage and bring it on screen as a meme that fits what is happening. A real cutout of the actual subject beats any stock meme: it is specific, it is funnier, and it already has the game's look.

Use this when the brief has `character_memes` set to `on_mention` or `big_moments` (`intake.md`, round 5). It needs meme overlays or animated graphics among the chosen effects.

## 1. Find the beats

- **Cast:** list who appears and every way the speaker refers to them:
  - names and nicknames;
  - the misspellings Whisper makes ("daronia" → Darunia);
  - pointers like "este man", "el parcero", "mira a este".

  Store it in `edit_brief.json.cast` so a series reuses it. Add the names to `subtitle_settings.fixes` too.
- **Search the transcript:** look through `segments[].words` for each name and alias, ignoring case and accents. Read the context to catch pointers that carry no name.
- **Keep a mention** when it carries a judgment, a joke, a reaction, or a turn in the story. Skip neutral repeats. With `big_moments`, keep only the 2-4 strongest.
- **Pacing:** character memes count toward `effect_density`. Use one per cluster of mentions. Without `intense`, leave about 8 s between them in short form and about 20 s in long form. Don't use the same treatment twice in a row.

## 2. Get the cutout

1. **Pick the frame.** Prefer the subject at, or just before, the mention. If they aren't on screen then, use their best appearance anywhere in the source and store it in `cast[].ref`. A good frame has:
   - the subject large and sharp, with no motion blur;
   - nothing in front of the subject, and little smoke, fire or particles around them;
   - no in-game subtitles or HUD over the subject;
   - a full body or a clear bust.

   Look at a dense contact sheet around the moment before choosing.
2. **Box it.** Run `python3 <skill>/scripts/visuals.py grid --video <src> --time <t> --name <id> --out fx/cast` and read the box (x,y,w,h as fractions) off the 10% grid. Re-run with `--box` and `--exclude` to see both drawn before cutting. Leave a margin around the subject. Exclude the facecam, subtitles and HUD wherever they overlap the box. Human segmentation keeps a facecam face if it sits inside the box.
3. **Cut it out:**

   ```bash
   python3 <skill>/scripts/visuals.py cutout --video <src> --time <t> --box x,y,w,h \
     --exclude <facecam box> --model <human|general|anime> --name <id> --out fx/cast
   ```

   - `human`: people, the facecam, and humanoid characters (it cut out a 3D Goron cleanly).
   - `general`: creatures, monsters, robots, vehicles and items. Needs `pip install "rembg[cpu]"`; the first use downloads a ~170 MB model.
   - `anime`: 2D, cel-shaded, cartoon and pixel-art characters. For pixel art, box tightly around the sprite and keep it pixel-sharp (`image-rendering: pixelated`, whole-number scales).
4. **Check** `<id>_check.jpg` (source, then over magenta, dark and white plates) and the printed JSON:
   - `solid` under 0.6 means a see-through matte. Try `--harden`, another `--model`, or a cleaner frame.
   - "cut by the box": widen `--box`.
   - "leaves the frame": the treatment must hide that edge. Have the subject rise from the screen edge, sit inside a panel, or be cropped as a bust.
   - Reject halos, chunks of background, missing limbs, a second subject, or text stuck to the cutout. Fix them with `--exclude` or another frame.
   - If no frame gives a clean matte, put `<id>_crop.png` inside a frame from the game's look (its UI frame, a portrait border, a TV). It still shows the real subject in the right style.
5. **`frame_box`** in the JSON gives where the cutout sits in the source frame (fractions), for a pop-out (below).

## 3. Treatments (moment → meme)

Build every treatment in HyperFrames from the cutout and the look profile (`effects.md`, "Art direction"): panel shapes, colors, fonts, particles and motion all come from the game. Each lasts 1.2-2.5 s. Animate it in within 0.25 s (0.4-0.6 s for heavy, cinematic looks) and have it fully out by the end. A short caption in the speaker's own words, set in the look's display font, belongs inside the animation.

| Moment | Treatment |
| --- | --- |
| First mention, or introducing someone | **Name card:** the cutout rises or slides in from the screen edge it was cropped at, next to a nameplate in the game's own title-card style. The real name goes small and the speaker's nickname big, or the reverse ("DARUNIA", "el parcero que no hizo nada"). |
| A roast, a betrayal, "useless", "bro..." | **Sticker slam:** the cutout with a thick outline in the look's light color, tilted 6-10°, slams in with a short shake and a caption tag. Or a **side-eye zoom:** a bust crop pushes in slowly, with a vignette and a bass hit. |
| An epic play, a clutch or a win | **Aura:** the cutout bathed in the look's glow color, with light rays or the world's own particles behind it and a slow push-in. |
| A death, a fail or a loss | **Exit:** the cutout drains to gray, cracks or breaks into pixels (pixel art), then falls or spins out. Or parody the game's own death or game-over screen with the cutout in it. |
| A boss, a threat, something scary | **Threat reveal:** a dark silhouette that lights up with a rim of `--fx-danger`, a heavy drop with a burst of the world's debris (dust, embers, snow), and a threat meter in the HUD's style. |
| Two subjects compared or facing off | **VS split:** both cutouts on a diagonal split in palette colors, "VS" in the display font, and a quick clash shake. |
| Deadpan, irony, an awkward pause | **Freeze stare:** freeze the frame (`fail_freeze`, on its own track), then slowly scale up the cutout's face. Use silence or a record scratch. |
| The streamer reacts to a character | **Face-off:** a facecam cutout (`human`) beside the character, trading looks. |
| An item or a reward | **Item get:** the item's cutout rises inside a parody of the game's own "you got" box, with a joke label. |

**Pop-out:** when the subject is on screen and the canvas shows the source frame 1:1 (native aspect, `scale` 1, no zoom at that moment), start the cutout exactly at `frame_box` converted to canvas pixels, so it lifts off the footage, then move it into the meme pose. In every other case, enter from an edge.

**Placement:** keep it off the action, off the subject on screen (except in a pop-out), and off the subtitles and the facecam, inside the safe zones (`retention.md`, section 5). In 9:16, use the top band or the side away from the action.

## 4. Render and place

- Make one composition per beat in `fx/meme_<id>_<treatment>/`, following the HyperFrames workflow in `effects.md`: canvas size, transparent background, and the look's `--fx-*` variables and fonts. Copy the cutout into the composition's own `assets/` folder and reference it as `assets/<id>.png`; HyperFrames only resolves project-relative `assets/` paths.
- Put captions in `data-var-text`, so the same treatment can be re-rendered for another mention.
- Render and verify it like any effect, fit check included. Then anchor it on the name as an `animated_overlay`:
  `{ "cut": "p01", "source_time": 413.2, "duration": 2.0, "type": "animated_overlay", "file": "fx/meme_darunia_namecard.mov" }`.
  Land the hit on the stressed syllable of the name. When SFX are on, pair it with a sound from the look's `sfx` palette.
- `video_fx` holds one overlay at a time. When a beat also needs an impact, a title or a counter, build them into the same composition instead of stacking two overlays.
- Reuse a cutout across mentions with different treatments. Keep the cast's cutouts in `fx/cast/` for the rest of the series.
