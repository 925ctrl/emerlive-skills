# Production plan: approved before anything is edited

The production plan puts every creative decision into one document that the user reads and approves before anything is rendered or built. Once approved, execution is mechanical. Any model can carry it out (`/implement-plan-editor` runs it on Sonnet in a clean context), and the result is what the user approved. The plan file is the only thing the executor sees, so anything left out of it does not happen.

## Rules

- **File:** `production_plan.md` next to `edit_brief.json`. A variant gets its own file, such as `production_plan_tiktok.md`. The file name stays in English so it is always found.
- **Language:** write everything inside in the language of the conversation: headings, labels, explanations and the approval block. Keep ids, file paths, hex colors, commands and JSON keys exactly as they are.
- **Status marker:** the first line is the marker, which the executor checks whatever the language: `<!-- plan-status: pending -->`. It changes only on approval, to `<!-- plan-status: approved YYYY-MM-DD -->`. Below the title, add a visible status line in the user's language, e.g. "Estado: pendiente de aprobación".
- **Complete:** cover every cut, effect, meme and sound, with exact anchors (`cut` + `source_time`), exact on-screen text, and sizes, timings and colors. Never write "TBD", "something like" or "a cool effect". If a choice is still open, write the default, mark it as the default, and list it under open decisions; approval accepts the defaults.
- **Numbered items:** give each item a stable number the user can cite: C1… for cuts, E1… for effects, M1… for memes, A1… for audio.
- **Judgment before approval:** do the visual work that needs judgment while planning:
  - Make and check every cutout (`visuals.py cutout`) and list its file.
  - For a look with no earlier effects in this project, series or style references, build, render and composite one **style sample**: the most representative effect, usually a name card or the main hit. List both paths, so the user approves the look by seeing it.

  The executor derives the other effects from that sample.
- **Fallbacks:** write one for every risky item:
  - a matte that fails → the raw crop in a framed panel;
  - a render failure → a camera effect plus SFX;
  - a missing file → skip it and log it.
- **Lead-ins and reuse:** cut times already include the ~5 s context lead-in on moment cuts (`SKILL.md`). Note `+ctx N s` in the cut's row, or why there is none (hook, continuous with the previous cut). Assets taken from style references are listed by path as `reutilizado`; only `nuevo` items get built.
- **Readable:** use tables with one line per item and no padding. In long form, group the cuts by section with a subtotal per section.
- **Chat:** don't paste the plan into the chat. Show a 5-8 line summary, the file path, the style sample image, and the approval options. Then stop.

## Template

Translate the headings and labels into the conversation's language.

```markdown
<!-- plan-status: pending -->
# Production plan: <Project> v<N>
Status: pending approval · <date> · Sources: <files>

## 1. Summary
Format and platform, target → estimated length (compression), hook, ending, pacing, tone,
subtitles, music, SFX, effect density, character memes. 3-6 lines.

## 2. Look
- Style and mood: …
- Colors: --fx-panel #…, --fx-primary #…, --fx-accent #…, --fx-danger #…, --fx-reward #…, --fx-light #…, --fx-ink #…
  (which come from look_board and which were added by eye)
- Fonts: display <family weight> (bundled | fx/look/fonts/<file>.woff2), body <…>
- UI to parody: … · Motion: easing, in/out timings · Texture and particles: … · SFX palette: …
- Avoid: …
- Style sample: fx/<sample>.mov + fx/<sample>_check.jpg (composited over <cut, time>)
- Style references: <paths to EDIT_STYLE.md> (which one gives the look and the style sample; inherited rules applied)

## 3. Cast and cutouts
| # | id | names / aliases | cutout | source: time, box, model | notes |

## 4. Cuts (timeline order)
| # | id | source | in → out (s) | speed | framing (fit, scale, pan) | zooms | transition | what happens |
Estimated total: …

## 5. Effects and layouts
| # | anchor (cut + source_time) | duration | family | effect | text on screen (exact) | position | build | SFX |
Layouts as L<n>: | # | anchor | duration | type | focus | graphic | matte |
Variety check: no family twice in a row (`effects.md`, "Density"); beats from `<name>_beats.md` left without a graphic, and why.
"build" is either "from sample, variables: …" or "spec E<n>" below.
Spec E<n>: canvas layout and sizes, colors (--fx-*), font, entry → hold → exit with timings and eases,
particles and texture, fallback.

## 6. Character memes
| # | mention (cut + source_time, word) | cast id | treatment | caption (exact) | position | pop-out | SFX |

## 7. Subtitles
Animation, size, y, colors (normal / emphasis / reaction), max words, case, fixes, fillers, keywords.

## 8. Audio
| # | kind | file or prompt | anchor | duration | volume | fades / ducking |

## 9. Execution
Project name and version · files to be created (fx/…, edit_plan.json, exports) · manual steps in CapCut.

## 10. Risks and fallbacks
One line per risk: item → fallback.

## 11. Approval
Open decisions (each with its default): …
- Approve and edit on Sonnet in a clean context (recommended, fewest tokens): type `/implement-plan-editor` (in other harnesses: invoke the `implement-plan-editor` skill)
- Approve and edit in this conversation with the current model: reply "<approve word in the user's language>"
- Changes: name the numbers (C3, E2, M1…) and what to change; the plan is updated and sent again.

## 12. Incidents
(Written during execution: what could not be done as planned, and the fallback used.)
```

## Example approval block (Spanish conversation)

```markdown
## 11. Aprobación
Decisiones abiertas: ninguna (M2 usa por defecto «Sticker slam»; cámbialo si prefieres «Freeze stare»).
- Aprobar y editar con Sonnet en un contexto limpio (recomendado, menos tokens): escribe `/implement-plan-editor` (en otros harnesses: invoca la skill `implement-plan-editor`)
- Aprobar y editar en esta conversación con el modelo actual: responde «apruebo»
- Cambios: dime los números (C3, E2, M1…) y qué cambiar; actualizo el plan y te lo vuelvo a pasar.
```

## After approval

- Whoever executes sets the marker to `approved YYYY-MM-DD` and the visible status line to its translation of "approved".
- During execution, the plan is read and never redesigned. Anything that can't be done as written goes to section 12 together with the fallback used, and the delivery message names it.
- Revisions that add effects or memes, or change the look, become a short "Revision vN" section in the same plan, set the marker back to `pending`, and ask for approval again. Mechanical revisions (cuts, trims, volumes, sizes) skip the plan (`revisions.md`).
