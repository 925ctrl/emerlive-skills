---
name: implement-plan-editor
description: Carry out an approved video-director production plan (production_plan.md) on Sonnet in a clean context, with no new creative decisions. Writes edit_plan.json, renders the planned HyperFrames effects and character memes, then builds and verifies the CapCut draft. Typing the command approves the plan.
argument-hint: "[path to production_plan.md]"
disable-model-invocation: true
context: fork
model: sonnet
---

# Apply production plan

In Claude Code this already runs in a separate context on Sonnet (frontmatter). In other harnesses, if subagents or model choice exist, run it in a clean context on a fast model; the creative work is already in the plan. **Portability:** `/<name>` means invoking the skill `<name>`: in Claude Code the user types `/<name>`; in other harnesses invoke it however that harness runs skills. `$ARGUMENTS` below is the argument the user gave (Claude Code substitutes it; in other harnesses take it from the user's request), empty if none.

The user typed `/implement-plan-editor`, which approves the plan. The creative work was done when the plan was written. Your job is to carry it out exactly, spend few tokens, and report honestly. Write everything for the user (status line, incidents, final report) in the plan's own language.

## 1. Load

- **Main skill:** the video-director skill folder, called `<skill>` below: the `video-director` folder next to this skill's own folder (`../video-director` relative to this SKILL.md). If it is not there, look in `~/.claude/skills/video-director` or the harness's skills directory. Read the "Execution" section (steps 4-8) and "Gotchas" in `<skill>/SKILL.md`. Open a reference only when a step needs it:
  - `references/plan_schema.md` for step 4;
  - `references/effects.md` ("HyperFrames workflow") for step 5;
  - `references/character_memes.md` (section 4) for memes;
  - `references/layouts.md` when the plan has layouts (L<n>): graphics with a hole, and the `behind` matte steps;
  - `references/revisions.md` ("Files kept") for versioning.
- **Plan:** `$ARGUMENTS`; if that is empty, `production_plan.md` in the working directory. If there is no plan, or several `production_plan*.md` files and no argument, stop and list them.
- **Approval:** set the plan's first line to `<!-- plan-status: approved YYYY-MM-DD -->`, and translate the visible status line into the plan's language. Take the default of every open decision in section 11.
- Read `edit_brief.json` only for what the plan points to (`look`, `cast`). Don't read whole intel JSONs: anchors come from the plan, and subtitles come from the script.

## 2. Execute steps 4-8 of the main skill, in order

1. **Version:** use the project name and version from plan section 9. If an `edit_plan.json` exists, snapshot it to `plans/` first.
2. **`edit_plan.json`:** build it from plan sections 4-8, keeping the plan's ids and anchors. Run `make_subtitles.py` when section 7 asks for subtitles.
3. **Effects and memes.** Load the `hyperframes` skill only when the plan has an effect marked "spec E<n>" (a new composition) or a change to a sample beyond its variables, text, timings and positions. For effects marked "reutilizado" or "from sample", the check and render commands in `references/effects.md` ("HyperFrames workflow") are enough. If a check or render fails without the skill loaded, load it before retrying.
   - The **style sample** is the template. For an effect marked "from sample", copy the sample's folder to `fx/<name>/` and change only the variables, text, timings and positions the plan gives.
   - For an effect marked "spec E<n>", build a new composition. Take its `:root` `--fx-*` variables, `@font-face` fonts and easing verbatim from the sample, and its layout and motion from the spec.
   - Use the cutouts listed in section 3, copied into each composition's `assets/` folder. Run `visuals.py cutout` only for a cutout the plan marks as pending, with the plan's time, box and model.
   - Check and render each one, verify its alpha (`prores` with `yuva444p*`), and composite one frame at its anchor. Compare it with the sample's composite: same palette, font, panel shapes and motion family. If it drifts, correct it toward the sample, not toward a new idea.
4. **Audio and SFX** from section 8, plus the SFX paired with effects and memes.
5. **Build and verify:**
   - length within about 5% of the plan's estimate;
   - the builder's `Track segments:` line equal to the plan's item counts (tracks left out have 0; don't open `draft_content.json`);
   - no missing-file warnings.
6. Append to `REVISIONS.md` and snapshot `plans/edit_plan.v<N>.json`.
7. Write or update `EDIT_STYLE.md` from the plan and the build, following `<skill>/references/edit_style.md` (values only, no new decisions).

## 3. Rules

- **No new creative decisions.** Don't add, drop, move, retime, recolor or restyle anything beyond what the plan says.
- **When something fails** (render error, bad matte, track overlap, missing file), use the plan's fallback (section 10). If there is none, skip the item. Either way, log it in section 12 and continue. Stop only if the build itself can't run.
- **Never pause to ask.** The plan is approved. A question the plan can't answer becomes an incident.
- **Spend few tokens:**
  - read files partially and filter command output down to errors and warnings;
  - look at few images, at low resolution;
  - never print the plan or the JSON back.

## 4. Report, in the plan's language

- The version name, the length, and how many cuts, effects, memes, subtitles and SFX were built.
- Incidents, with the fallback used for each, and any placeholders (synthesized SFX, missing music).
- How to open it: fully quit CapCut, reopen it, and open the project.
- After retouching it by hand in CapCut, run `/sync-edition` in this folder to update `EDIT_STYLE.md`.
- How to ask for changes: the plan's numbers (C3, E2, M1), cut numbers from `edit_checklist.md`, or minute:second marks.
