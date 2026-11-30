# Genre recipes

Use the recipe that matches `edit_brief.json.type`, then apply `retention.md`. These are the defaults recommended during the intake; whatever the user answers overrides them.

## Defaults at a glance

| | Gameplay short | Gameplay YouTube | Explainer reel | Explainer long | Documentary / video essay | Talking head / podcast clip |
| --- | --- | --- | --- | --- | --- | --- |
| Format | 9:16 | 16:9 | 9:16 | 16:9 | 16:9 (short docs 9:16) | 9:16 |
| Length | 30-60 s (max 90) | 6-15 min (3-5x compression) | 30-75 s | 6-15 min | 8-30 min | 30-60 s per clip |
| Hook | Peak reaction or climax in 0-2 s | 5-15 s cold open of the best moment | Bold claim or question in 0-3 s, promise by 5 s | Payoff preview in the first 15 s | Most intriguing moment or question, then title | Strongest line moved to the start |
| Silence cut | Gaps > 0.35 s | Gaps > 0.7 s, except tension | Gaps > 0.3 s, remove false starts | Gaps > 0.5 s | Keep breathing room after emotional lines | Gaps > 0.3 s, fillers out |
| Visual change | Every 1-3 s | Pattern interrupt every 15-30 s | Every 2-4 s (B-roll, punch-in, graphic) | Every 5-10 s | Shot length follows the mood | Punch-in alternation every sentence |
| Subtitles | Dynamic 1-3 words, reaction caps | Clean lower third or dynamic | Dynamic 2-3 words + keyword emphasis | Clean lower third | Clean sentences (or none) + lower thirds | Dynamic 2-3 words |
| Music | Optional or trending sound added in the app | Low bed in quiet stretches | Low bed (0.12-0.18) | Low bed, changes per chapter | Score that sets the tone, fades | Rarely |
| Effects | Impacts, memes, shakes, slow-mo replays | Same, sparser | Kinetic text, arrows, callouts, counters | Charts, section cards | Chapter cards, maps, dates, Ken Burns photos | Minimal |
| Transitions | Hard cuts, flash on the climax | Hard cuts, flash or glitch on reveals | Hard cuts, whoosh + slide between ideas | Push or slide between sections | Dissolves, fade to black between acts | Hard cuts |

## Gameplay short (9:16)

- **Hook:** open on the loudest or funniest beat (energy peaks plus transcript), or on the final blow, then rewind ("9 minutes earlier..."). Keep the setup before a play (the ~5 s context lead-in from `SKILL.md`) and 2 s of the reaction after it. The setup and the reaction make the clip. Only the hook itself starts on the peak.
- **Framing from 16:9:** `fill` (center crop, big and immersive, but loses the HUD and facecam), `fit_blur` (whole frame, smaller), or facecam-on-top split. The split is manual in CapCut: duplicate the clip, crop it to the webcam, and stack it. Use `pan_x` to keep the action centered when cropping.
- **Beats:** punch-in (1.2-1.35) plus a boom on every peak; `rage_shake` on deaths and screams; a 0.5x replay (`speed: 0.5`) of the clutch right after it happens; `fail_freeze` on fails. When the player calls out a character, boss or teammate, use a cutout meme of that subject (`character_memes.md`).
- **Graphics:** styled from the game's look (`effects.md`, "Art direction"). Parodies of the game's own UI (boss title card, item-get box, death screen) fit best.
- **Ending:** loop. Cut the last line so it flows into the first frame, or end on the punchline. No outro card.

## Gameplay YouTube (16:9)

- **Structure:** cold open (best 5-15 s) → setup (goal, stakes, 20-40 s) → escalation (cut the dead loops, keep the attempts that change something) → climax (full, untouched) → payoff (reward, reaction) → a short ending or teaser.
- **Moment cuts:** every cut chosen for a scream, reaction or event gets the ~5 s context lead-in (`SKILL.md`, non-negotiables), so the viewer sees what happened before the reaction.
- **Pacing:** re-hook every 60-90 s with an open loop ("and then this happens...") or a preview. Use `speed: 1.2-1.5` for traversal you need to keep for continuity. Keep the silence in stealth or tension sections.
- Chapters: list section start times in the delivery summary so the user can paste them as YouTube chapters.
- Section cards and character memes in the game's own title-card and UI style (`effects.md`, `character_memes.md`).

## Explainer reel (talking head or faceless)

- **Workflow:** get the spoken edit right first (hook, one idea per beat, payoff), then B-roll, then graphics, then sound. Polish can't fix a weak spoken edit.
- **Hook:** a bold claim, a counterintuitive fact, a question, or the result first. State the promise ("in 40 seconds you'll know...") by second 5.
- **Show what's said:** every noun or number on screen. Use B-roll when the speaker names a thing, and a HyperFrames callout (arrow, highlight, counter, mini chart) when they give a number or a step. The beats file lists them all (`beats.py`). A chart or list that needs room gets a layout (`layouts.md`): split screen or the speaker in a corner. Vary the rhythm; don't cut on a fixed timer.
- **Jump cuts:** alternate `scale` 1.0 and 1.12-1.15 between consecutive talking-head cuts, so a removed pause reads as a new angle.
- **Faceless:** put the narration in `audio` (`kind: voiceover`, with `intel` for subtitles), make the visual spine out of B-roll `cuts` from clip sources (`volume: 0`), and sync visual changes to sentence boundaries.
- **Ending:** the payoff, then one specific call to action ("save this for...", "follow for part 2"), or a loop.

## Explainer long (16:9)

- **Structure:** a cold open that states the question and previews the payoff → a promise → sections, each opening with a HyperFrames section card or kinetic title → a recap → a call to action.
- Use graphics for every list, comparison or number. Keep a low music bed that changes at section boundaries (`audio` items with fades).

## Documentary / video essay

- **Assembly order** (standard documentary practice): first a "radio edit" from interviews or narration only, building the story by sound. Then B-roll and archive that illustrate or prove each line. Then music. Then graphics.
- **Structure:** cold open (the most intriguing moment or question) → title card → act 1 (context, characters) → act 2 (conflict, turning points) → act 3 (resolution) → a reflection or open question. Non-linear works too: start with the end, then explain how we got there.
- **B-roll:** to illustrate (show the thing named), to prove (archive: something really happened), to hide interview jump cuts, and as a bridge between sections. Photos get `ken_burns_in`/`out`, alternating direction.
- **J and L cuts:** let narration start over the previous shot. Do it by anchoring `broll` over the end of one cut while the next voice line starts, or by placing a `voiceover` item before the visual change.
- **Pacing:** faster cuts for conflict, longer holds and silence after emotional lines. Separate acts with `flash_black` or `dissolve`.
- **Graphics (HyperFrames):** chapter cards, name and role lower thirds, date and location stamps, maps, timelines, quote cards.
- **Music:** different cues per act. Duck to 0.10-0.15 under speech, fade in and out at act boundaries. Make sure the music and archive are licensed.

## Talking head / podcast clip

- Find standalone ideas of 30-60 s that make sense without context: strong opinion, story, surprising fact. Move the best line to the first second, with its key word behind the speaker (`behind` layout) when it is a title.
- Remove fillers, false starts and repeated takes (`subtitle_settings.fillers` also cleans the captions). Alternate punch-ins every sentence. Use B-roll sparingly.
- Several clips: make one plan per clip (`project_name` ..._clip1, _clip2) from the same brief.

## Vlog / tutorial

- **Vlog:** a hook from the best moment, chronological after that, music-driven pacing (cut on beats), ambience kept for atmosphere.
- **Tutorial:** show the result first, then steps with a numbered title per step, zoom into UI details (`punch_in` or a cropped `broll`), and cut every waiting moment.
