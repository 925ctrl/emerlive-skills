#!/usr/bin/env python3
"""Read a CapCut Desktop draft (read-only) and report how the edit really ended up.

Used by /sync-edition to keep EDIT_STYLE.md in line with the manual changes the user made in
CapCut after build_capcut_draft.py generated the project.

- Measures the current draft: canvas, length, main cuts, speeds, volumes, keyframes, transitions,
  animations, effects and filters, and the dominant subtitle style.
- Diffs it against a baseline: on macOS the builder writes draft_content.json and CapCut saves the
  user's edits to draft_info.json, so an older draft_content.json is the builder's original.
  Without a distinct baseline, it compares track counts with edit_plan.json instead.
- Never writes inside the CapCut folder.

Usage:
    python read_capcut_draft.py --plan edit_plan.json [--out sync.json]
    python read_capcut_draft.py --draft Volvagia_Parcero_TikTok_v2
"""

import argparse
import difflib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_capcut_draft import AUDIO_LAYERS, default_capcut_draft_dir  # noqa: E402

US = 1_000_000
BUILDER_TRACKS = {"video_main", "video_broll", "video_memes", "video_fx", "audio_mic", "audio_game",
                  "audio_sfx", "subs_dynamic", "meme_captions", *AUDIO_LAYERS.values()}
VERSION_RE = re.compile(r"^(.*?)(?:_v(\d+))?$")


def version_of(name: str) -> Tuple[str, int]:
    m = VERSION_RE.match(name)
    return m.group(1), int(m.group(2) or 0)


def find_draft(name: str, drafts_dir: Path) -> Path:
    """Exact name, else the highest _vN draft sharing the base name (ties: newest)."""
    path = Path(name).expanduser()
    if path.is_dir():
        return path
    if (drafts_dir / name).is_dir():
        exact = drafts_dir / name
    else:
        exact = None
    base, _ = version_of(name)
    candidates = [p for p in drafts_dir.iterdir() if p.is_dir() and version_of(p.name)[0] == base]
    if not candidates:
        if exact:
            return exact
        sys.exit(f"No CapCut draft named '{name}' (or '{base}_vN') in {drafts_dir}")
    return max(candidates, key=lambda p: (version_of(p.name)[1], draft_files(p)[0].stat().st_mtime))


def draft_files(draft: Path) -> Tuple[Path, Optional[Path]]:
    """(current, baseline). Current is the newest JSON; baseline is an older, different one."""
    files = [draft / f for f in ("draft_info.json", "draft_content.json") if (draft / f).exists()]
    if not files:
        sys.exit(f"No draft_info.json or draft_content.json in {draft}")
    files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    current = files[0]
    baseline = None
    if len(files) == 2 and files[1].stat().st_mtime < current.stat().st_mtime - 1 \
            and files[1].read_bytes() != current.read_bytes():
        baseline = files[1]
    return current, baseline


def rgb_hex(rgb: Any) -> Optional[str]:
    if not isinstance(rgb, list) or len(rgb) < 3:
        return None
    return "#" + "".join(f"{max(0, min(255, round(float(c) * 255))):02X}" for c in rgb[:3])


def text_style(material: Dict[str, Any], clip: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    try:
        content = json.loads(material.get("content") or "{}")
    except json.JSONDecodeError:
        content = {}
    styles = content.get("styles") or [{}]
    s = styles[0]
    stroke = (s.get("strokes") or [{}])[0]
    font = (s.get("font") or {}).get("path") or material.get("font_path") or ""
    style = {
        "size": s.get("size", material.get("font_size")),
        "color": rgb_hex(((s.get("fill") or {}).get("content") or {}).get("solid", {}).get("color")),
        "stroke": rgb_hex(((stroke.get("content") or {}).get("solid") or {}).get("color")),
        "stroke_width": round(stroke.get("width", 0), 3) if stroke else None,
        "bold": s.get("bold"),
        "font": Path(font).name or None,
        "pos_y": round((clip.get("transform") or {}).get("y", 0.0), 3),
        "scale": round((clip.get("scale") or {}).get("x", 1.0), 3),
    }
    # Emphasis colors live in later style ranges.
    colors = [rgb_hex(((x.get("fill") or {}).get("content") or {}).get("solid", {}).get("color")) for x in styles]
    style["colors_used"] = sorted({c for c in colors if c})
    return content.get("text", ""), style


def median(values: List[float]) -> Optional[float]:
    if not values:
        return None
    v = sorted(values)
    return round(v[len(v) // 2], 3)


def measure(d: Dict[str, Any]) -> Dict[str, Any]:
    mats = d.get("materials", {})
    by_id = {m.get("id"): (kind, m) for kind, lst in mats.items() if isinstance(lst, list)
             for m in lst if isinstance(m, dict)}
    videos = {m["id"]: m.get("path", "") for m in mats.get("videos", [])}
    tracks, cuts, subs = [], [], []
    keyframes, speeds, volumes = 0, [], {}
    transitions, animations = Counter(), Counter()
    for t in d.get("tracks", []):
        name = t.get("name") or f"(manual {t.get('type')})"
        segs = t.get("segments", [])
        tracks.append({"name": name, "type": t.get("type"), "segments": len(segs),
                       "manual": name not in BUILDER_TRACKS})
        vols = []
        for s in segs:
            keyframes += len(s.get("common_keyframes") or [])
            if abs(float(s.get("speed", 1.0)) - 1.0) > 1e-3:
                speeds.append(round(float(s["speed"]), 2))
            vols.append(float(s.get("volume", 1.0)))
            for ref in s.get("extra_material_refs") or []:
                kind, m = by_id.get(ref, (None, {}))
                if kind == "transitions":
                    transitions[m.get("name") or m.get("effect_id")] += 1
                elif kind == "material_animations":
                    for a in m.get("animations") or []:
                        animations[f"{a.get('type')}:{a.get('name') or a.get('id')}"] += 1
            tr, sr = s.get("target_timerange") or {}, s.get("source_timerange") or {}
            if t.get("name") == "video_main":
                cuts.append({"file": Path(videos.get(s.get("material_id"), "")).name,
                             "src": round(sr.get("start", 0) / US, 2), "dur": round(sr.get("duration", 0) / US, 2),
                             "at": round(tr.get("start", 0) / US, 2), "speed": round(float(s.get("speed", 1.0)), 2)})
            if t.get("type") == "text" and (name == "subs_dynamic" or name not in BUILDER_TRACKS):
                kind, m = by_id.get(s.get("material_id"), (None, {}))
                if kind == "texts":
                    text, style = text_style(m, s.get("clip") or {})
                    subs.append({"track": name, "at": round(tr.get("start", 0) / US, 2),
                                 "dur": round(tr.get("duration", 0) / US, 2), "text": text, "style": style})
        if t.get("type") == "audio" or t.get("name") == "video_main":
            volumes[name] = median(vols)
    sub_main = [s for s in subs if s["track"] == "subs_dynamic"]
    style_counts = Counter(json.dumps({k: v for k, v in s["style"].items() if k != "colors_used"}, sort_keys=True)
                           for s in sub_main)
    words = [len(s["text"].split()) for s in sub_main if s["text"]]
    effects = Counter(m.get("name") or m.get("type") for k in ("video_effects", "effects", "filters", "stickers", "text_templates")
                      for m in mats.get(k, []) if isinstance(m, dict))
    cut_durs = [c["dur"] / (c["speed"] or 1) for c in cuts]
    length = round(d.get("duration", 0) / US, 2)
    return {
        "canvas": d.get("canvas_config"),
        "length_s": length,
        "tracks": tracks,
        "main_cuts": {"count": len(cuts), "avg_s": round(sum(cut_durs) / len(cut_durs), 2) if cuts else None,
                      "per_min": round(len(cuts) / (length / 60), 1) if length else None},
        "speeds_not_1x": Counter(speeds),
        "keyframes": keyframes,
        "volumes_median": volumes,
        "transitions": dict(transitions),
        "animations": dict(animations.most_common(10)),
        "effects_filters_stickers": dict(effects),
        "subtitles": {"count": len(sub_main), "words_per_chunk_avg": round(sum(words) / len(words), 2) if words else None,
                      "dominant_style": json.loads(style_counts.most_common(1)[0][0]) if style_counts else None,
                      "colors_used": sorted({c for s in sub_main for c in s["style"]["colors_used"]})},
        "manual_texts": [{"at": s["at"], "text": s["text"]} for s in subs if s["track"] != "subs_dynamic"][:20],
        "_cuts": cuts,
        "_subs": sub_main,
    }


def overlap(a: Dict[str, Any], b: Dict[str, Any]) -> float:
    if a["file"] != b["file"]:
        return 0.0
    return max(0.0, min(a["src"] + a["dur"], b["src"] + b["dur"]) - max(a["src"], b["src"]))


def diff_cuts(base: List[Dict[str, Any]], cur: List[Dict[str, Any]]) -> Dict[str, Any]:
    def same(b: Dict[str, Any], c: Dict[str, Any]) -> bool:
        return b["file"] == c["file"] and abs(b["src"] - c["src"]) <= 0.05 and abs(b["dur"] - c["dur"]) <= 0.05 \
            and abs(b["speed"] - c["speed"]) <= 0.01

    used, trimmed, added, pending = set(), [], [], []
    for c in cur:  # pass 1: unchanged cuts (a source moment can be used twice, e.g. hook + full scene)
        i = next((i for i, b in enumerate(base) if i not in used and same(b, c)), None)
        if i is None:
            pending.append(c)
        else:
            used.add(i)
    for c in pending:  # pass 2: trimmed cuts = most overlap, then closest timeline position
        best = max(((overlap(b, c), -abs(b["at"] - c["at"]), i) for i, b in enumerate(base) if i not in used),
                   default=(0.0, 0, -1))
        if best[0] <= 0:
            added.append(c)
            continue
        used.add(best[2])
        trimmed.append({"was": base[best[2]], "now": c})
    removed = [b for i, b in enumerate(base) if i not in used]
    return {"removed": removed, "added": added, "trimmed": trimmed}


def diff_subs(base: List[Dict[str, Any]], cur: List[Dict[str, Any]]) -> Dict[str, Any]:
    sm = difflib.SequenceMatcher(a=[s["text"] for s in base], b=[s["text"] for s in cur], autojunk=False)
    edits = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op != "equal":
            edits.append({"op": op, "was": [s["text"] for s in base[i1:i2]], "now": [s["text"] for s in cur[j1:j2]],
                          "at": cur[j1]["at"] if j1 < len(cur) else None})
    return {"text_edits": len(edits), "examples": edits[:12]}


def compare(base: Dict[str, Any], cur: Dict[str, Any]) -> Dict[str, Any]:
    # CapCut normalizes some fields on save (extra canvas keys, rounding, default font filled in): ignore those.
    canvas = lambda c: {k: (c or {}).get(k) for k in ("width", "height", "ratio")}  # noqa: E731
    changed = {}
    if canvas(base["canvas"]) != canvas(cur["canvas"]):
        changed["canvas"] = {"was": canvas(base["canvas"]), "now": canvas(cur["canvas"])}
    if abs(base["length_s"] - cur["length_s"]) > 0.05:
        changed["length_s"] = {"was": base["length_s"], "now": cur["length_s"]}
    for key in ("main_cuts", "speeds_not_1x", "keyframes", "volumes_median", "transitions",
                "animations", "effects_filters_stickers"):
        if base[key] != cur[key]:
            changed[key] = {"was": base[key], "now": cur[key]}
    bs, cs = dict(base["subtitles"]), dict(cur["subtitles"])
    if bs.get("dominant_style") and cs.get("dominant_style"):
        bs["dominant_style"] = {k: v for k, v in bs["dominant_style"].items() if v is not None}
        cs["dominant_style"] = {k: v for k, v in cs["dominant_style"].items() if k in bs["dominant_style"]}
    if bs != cs:
        changed["subtitles"] = {"was": bs, "now": cs}
    base_tracks = {t["name"] for t in base["tracks"]}
    return {
        "changed": changed,
        "new_tracks": [t for t in cur["tracks"] if t["name"] not in base_tracks],
        "cuts": diff_cuts(base["_cuts"], cur["_cuts"]),
        "subtitles": diff_subs(base["_subs"], cur["_subs"]),
        "manual_texts_added": [t for t in cur["manual_texts"] if t not in base["manual_texts"]],
    }


def compare_plan(plan: Dict[str, Any], cur: Dict[str, Any]) -> Dict[str, Any]:
    counts = {t["name"]: t["segments"] for t in cur["tracks"]}
    planned = {"video_main": len(plan.get("cuts", [])), "subs_dynamic": len(plan.get("subtitles", [])),
               "audio_sfx": len(plan.get("sfx", []))}
    return {k: {"plan": v, "draft": counts.get(k, 0)} for k, v in planned.items() if counts.get(k, 0) != v}


def main() -> None:
    ap = argparse.ArgumentParser(description="Read-only report of a CapCut draft vs. what the builder generated.")
    ap.add_argument("--plan", help="edit_plan.json (finds the draft by project_name, latest _vN)")
    ap.add_argument("--draft", help="Draft name or folder (overrides the plan's project_name)")
    ap.add_argument("--draft-dir", help="CapCut drafts folder (auto-detected if omitted)")
    ap.add_argument("--out", help="Write the JSON here instead of stdout")
    args = ap.parse_args()
    if not (args.plan or args.draft):
        ap.error("pass --plan or --draft")
    plan = json.loads(Path(args.plan).read_text(encoding="utf-8")) if args.plan else {}
    drafts_dir = Path(args.draft_dir).expanduser() if args.draft_dir else default_capcut_draft_dir()
    draft = find_draft(args.draft or plan.get("project_name", ""), drafts_dir)
    current, baseline = draft_files(draft)
    cur = measure(json.loads(current.read_text(encoding="utf-8")))
    report: Dict[str, Any] = {"draft": draft.name, "draft_path": str(draft), "read_from": current.name,
                              "baseline": baseline.name if baseline else None}
    if baseline:
        report["diff_vs_builder"] = compare(measure(json.loads(baseline.read_text(encoding="utf-8"))), cur)
    elif plan:
        report["diff_vs_plan_counts"] = compare_plan(plan, cur)
    report["measured"] = {k: v for k, v in cur.items() if not k.startswith("_")}
    text = json.dumps(report, ensure_ascii=False, indent=1)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
        print(f"Saved {args.out}")
    else:
        print(text)


if __name__ == "__main__":
    main()
