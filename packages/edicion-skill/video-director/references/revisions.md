# Revisions: making corrections cheap

## Files kept per project

| File | Purpose |
| --- | --- |
| `edit_brief.json` | The intake answers. Reused for the next video in a series. |
| `EDIT_STYLE.md` | How the edit really ended up, including the user's manual CapCut changes (`/sync-edition`). Passed as a style reference to the next videos. |
| `production_plan.md` | The approved plan, in the user's language, with its status marker and incidents. The executor's only source. |
| `edit_plan.json` | The current plan. |
| `plans/edit_plan.v<N>.json` | A snapshot of every built version. |
| `REVISIONS.md` | Changelog: version, date, what the user asked for, what changed. |
| `<project>_vN_exports/edit_checklist.md` | Numbered cuts with timeline times, plus every effect, B-roll and audio item. The user refers to this when asking for changes. |
| `fx/` | HyperFrames effect sources and renders. Re-render with new text instead of starting over. |
| `fx/look/` | Look board and downloaded fonts. `edit_brief.json.look` holds the profile, reused across a series. |
| `fx/cast/` | Character cutouts, crops and check sheets. `edit_brief.json.cast` lists who is who. |

## Rules

1. **Every build gets a new version name:** `project_name` = `<Name>_v1`, `_v2`... (`--project-name` works too). Building over the same name would erase any manual tweaks the user made in CapCut. Tell the user which version to open.
2. Before changing anything, snapshot the plan to `plans/edit_plan.v<N>.json`. After building, append to `REVISIONS.md`.
3. Feedback arrives as cut numbers or ids ("remove cut 12"), output timestamps ("at 1:20 it drags"), or general notes ("too slow"). Map timestamps to cuts with the checklist. If a note is ambiguous, ask one focused question with options. Don't guess a whole new edit.
4. Anchor effects with `cut` + `source_time`, so they move with their cut. When a cut is deleted, the builder stops on every item still anchored to it: delete or re-anchor those items deliberately.
5. After any change to `cuts`, re-run `make_subtitles.py` before building, unless `subtitle_settings.edited_in_capcut` is set: then the subtitles were edited by hand and synced (anchored to cuts), so leave them; regenerate only if the user asks (`--force`).
5b. If the user retouched the last version in CapCut, run `/sync-edition` (or `draft_to_plan.py --write`) before changing the plan, so the new build keeps their retouches.
6. If a change adds effects or memes, or changes the look, add a "Revision vN" section to `production_plan.md`, set its marker back to `pending`, and get approval before building.
7. Change only what was asked. Report the diff in plain words: "v2: removed cuts 7 and 12 (−14 s), music 0.18 → 0.12, subtitles 20% bigger".
8. If the user asks for the same kind of change twice ("less effects again"), update `edit_brief.json` so future edits start there, and say so.

## Common feedback → plan changes

| Feedback | Change |
| --- | --- |
| "Too slow / it drags" | Drop the weakest cuts (lowest energy, no transcript value). Trim pauses inside cuts using `silences`. Set `speed` 1.15-1.3 on gameplay filler. Shorten holds. |
| "Too fast / dizzying" | Longer cuts, fewer zooms (at least 4 s apart), fewer transitions, lower `effect_density`. |
| "The start doesn't hook" | Swap the first cut for the strongest peak or quote. Add a HyperFrames title hook over it. Make sure the promise lands by 3-5 s. Offer 2-3 hook variants as separate projects. |
| "Cut that part" | Delete the cut, then resolve the items anchored to it. |
| "There's no context / you can't tell what happened" | Move the moment cut's `source_start` ~5 s earlier (the context lead-in), capped at the previous cut's end in source and kept clear of excluded content. Skip the hook and cuts already continuous with the previous one. Report the added length. |
| "Keep more of X" | Widen `source_start`/`source_end`, or restore the cut from an older version. |
| "Subtitles too big / small / low" | `subtitle_settings.size` (±0.15 steps) or `y`. |
| "Wrong word in subtitles" | Add it to `subtitle_settings.fixes`, then re-run `make_subtitles.py`. |
| "Fewer / more effects" | Remove or add `memes` and SFX by priority. Update `effect_density` in the brief. |
| "The effects don't fit the game / look generic" | Re-read the game's UI and rebuild `look` (more frames: HUD, title cards, hits). Restyle the compositions through their `--fx-*` variables, fonts and easing, run the fit check on one, then re-render all of them. |
| "Meme the character when I talk about them" / "fewer character memes" | Set `character_memes` in the brief (`on_mention`, `big_moments`, `off`), then add or remove memes by how strong each mention is. |
| "Bad cutout / wrong character" | Try another frame, box or `--model`, or put the raw crop in a framed panel (`character_memes.md`, step 2). |
| "The meme covers the action" | Move it to the free side or the top band, or shorten it. |
| "Music too loud / quiet / wrong" | `audio[].volume` (±0.04 steps for beds) or swap the `file`. |
| "Different ending" | Loop: end on a frame or line that flows into cut 1. Call to action: add a HyperFrames card in the last 2-3 s. |
| "Make a vertical version too" | Copy the plan with `format: "9:16"`, choose `fit` with the user, shorten to the short-form length, and re-pick the hook. |

## Delivery message (every version)

- Version name, length and compression, and what changed since the last version.
- How to open it: fully quit CapCut (Cmd+Q / close from the tray), reopen it, then open the project.
- How to ask for changes: "tell me cut numbers from `edit_checklist.md`, or minute:second marks."
