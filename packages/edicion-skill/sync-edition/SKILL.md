---
name: sync-edition
description: Read the CapCut project of the video edited in the current folder (a video-director edit), write the user's manual CapCut changes back into edit_plan.json so the next revision recreates them, and update EDIT_STYLE.md with how the edit really ended up, so the next videos of the series follow the final style. Read-only on CapCut.
argument-hint: "[CapCut project name, e.g. Zelda_Cap1_v2]"
disable-model-invocation: true
context: fork
model: sonnet
---

# Sync edition

In Claude Code this already runs in a separate context on Sonnet (frontmatter). In other harnesses, if subagents or model choice exist, run it in a clean context on a fast model; the creative work is already in the plan. **Portability:** `/<name>` means invoking the skill `<name>`: in Claude Code the user types `/<name>`; in other harnesses invoke it however that harness runs skills. `$ARGUMENTS` below is the argument the user gave (Claude Code substitutes it; in other harnesses take it from the user's request), empty if none.

The user retouched a video-director project by hand in CapCut. Two jobs: carry those retouches into `edit_plan.json` so the next build recreates them, and make the style reference (`EDIT_STYLE.md`) reflect the final result. Write everything for the user in their language (the language of `EDIT_STYLE.md` or `production_plan.md`). Spend few tokens: filter output, read files partially, never print the JSON back.

`<skill>` below is the main video-director skill folder: the `video-director` folder next to this skill's own folder (`../video-director` relative to this SKILL.md). If it is not there, look in `~/.claude/skills/video-director` or the harness's skills directory.

## 1. Load

- In the working directory, find `edit_plan.json`. If there is none, stop and say this command runs inside the folder of a video edited with video-director.
- Read `EDIT_STYLE.md` if it exists, `REVISIONS.md` (last entry only), and the template and rules in `<skill>/references/edit_style.md`.
- Remind the user in one line to save in CapCut first (it doesn't need to be closed; nothing is written to CapCut).

## 2. Read the draft

```bash
python3 <skill>/scripts/read_capcut_draft.py --plan edit_plan.json --out <project_name>_exports/capcut_sync.json
```

Create the `_exports` folder if it is missing. 
Pass `--draft "$ARGUMENTS"` when an argument was given. Without one, the script picks the latest `_vN` of the plan's `project_name`; say which draft it read. If no draft is found, stop and list the drafts whose name starts like the project (`ls` the CapCut drafts folder).

The report has:
- `diff_vs_builder` (when CapCut saved the user's edits next to the builder's original): `changed` values (was → now), `cuts` removed/added/trimmed, `subtitles.text_edits`, `new_tracks` and `manual_texts_added`.
- `diff_vs_plan_counts` instead, when there is no separate original: only track counts against the plan.
- `measured`: the final values.

## 3. Write the changes into the plan

```bash
python3 <skill>/scripts/draft_to_plan.py --plan edit_plan.json [--draft "$ARGUMENTS"] --write --out <project_name>_exports/plan_sync.json
```

It snapshots the plan to `plans/edit_plan.before_sync_<draft>.json`, then updates `edit_plan.json` in place, and prints `changes` (what moved into the plan) and `not_recreated` (what the plan cannot hold). With no changes it writes nothing. It carries:
- cuts: order, trims, splits, removals, added source moments, speed, framing, transitions, mic/game volume;
- zooms: planned zooms stay when the draft still matches them; any edited cut gets its keyframes captured raw (`cuts[].keyframes`), replacing its planned zooms and shakes;
- overlays, memes, B-roll, music and SFX: removed, moved, retimed, resized, repositioned, volume;
- subtitles: text, timing, style, size, height. They become anchored to `cut` + `source_time` and `subtitle_settings.edited_in_capcut` is set, so `make_subtitles.py` refuses to overwrite them (they follow later cut changes on their own).

Do not edit `project_name`: the next build still takes a new `_vN`.

## 4. Update `EDIT_STYLE.md`

Create it from the template if it doesn't exist, filling sections 1-6 from `production_plan.md`, `edit_brief.json` and `measured`. Then:
- **Section 9:** replace it whole with a compact summary of `measured` (length, cuts and cuts per minute, average cut, subtitle style, transitions, effects, volumes).
- **Section 7:** add one dated line per real change, as was → now, in words the user recognizes (timeline time as m:ss, cut label from the plan when a removed/trimmed cut matches one). Group many small text edits into one line ("12 subtitle words corrected", with 2-3 examples) and add new spellings to section 3's fixes.
- **Section 8:** turn changes that show a preference into rules for the next video (subtitles 8 → 10 → "subtitles at size 10"; a zoom removed on every dialogue → "no zooms on dialogue"; a transition added between sections → use it there). Don't make a rule from a one-off content cut (a boring moment removed). Replace a rule that the new change contradicts.
- **Sections 2-6:** update any value that really changed (subtitle size, pacing numbers, levels, transitions in use).
- Header: `Updated: <today> (CapCut sync)` and the draft's name as the version.
- Ignore CapCut noise: the report already drops normalization; if something still looks like CapCut bookkeeping and not an editing decision, leave it out.

If nothing changed, only refresh section 9 and the header, and say so.

## 5. Log and report

- Append to `REVISIONS.md`: `<date> · CapCut sync <draft>: <N> changes (<short list>)`.
- Report in the user's language: which draft was read, the changes found, the rules added or changed in `EDIT_STYLE.md`, and its path.
- Say that the plan now holds these retouches (list `changes` in plain words), so the next revision with video-director keeps them, and name the snapshot to roll back to.
- List `not_recreated` items (CapCut effects, filters, stickers, manual tracks, media dropped onto the main track): a rebuild loses those, so the user should redo them in CapCut or ask for them as plan changes.
