#!/usr/bin/env python3
"""
Fill `subtitles` in edit_plan.json from Whisper word timings (analyze_gameplay.py output).

It reuses the builder's cut layout (ids, speed ramps), so subtitles land on the edited
timeline exactly and never overlap. Re-run it after every change to `cuts`.

Word sources:
- source "main": plan["intel"]; other sources: plan["sources"][id]["intel"]
- narration: any `audio` item (e.g. kind "voiceover") with its own "intel"
- or override per source with --intel ID=path (repeatable)

Settings come from plan["subtitle_settings"] (all optional):
    max_words, max_chars   chunk size (defaults by format: 9:16 -> 3/18, 16:9 -> 5/32, other -> 4/24)
    case                   "reaction_upper" (default), "upper", "as_is"
    fixes                  {"wrong": "right"} word corrections (proper names, slang, Whisper errors)
    fillers                words to drop (e.g. ["eh", "este", "um"])
    keywords               words that get the gold `emphasis` style
    reaction_words         words that get the red `reaction` style (defaults: ay, oh, wow, omg...)
    loud_db                energy-peak threshold that marks a chunk as `reaction` (default -9.5)

Usage:
    python make_subtitles.py --plan edit_plan.json
    python make_subtitles.py --plan edit_plan.json --intel main=gameplay_intel.json --dry-run
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_capcut_draft import US, layout_cuts, make_time_resolver, resolve_path  # noqa: E402

DEFAULT_CHUNKS = {"9:16": (3, 18), "16:9": (5, 32)}
DEFAULT_REACTIONS = {"ay", "uy", "oh", "ah", "wow", "guau", "omg", "dios", "noo", "nooo", "what", "wtf"}
PUNCT_BREAK = (",", ".", "?", "!", ";", ":")


def bare(word: str) -> str:
    return re.sub(r"[^\w/+]", "", word.lower())


def load_words(path: Path) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    intel = json.loads(path.read_text(encoding="utf-8"))
    words = [w for seg in intel.get("segments", []) for w in seg.get("words", [])]
    return words, intel.get("energy_peaks", [])


def chunk_block(words: List[Dict[str, Any]], block_end: float, cfg: Dict[str, Any]) -> List[List[Tuple[str, float, float, bool]]]:
    """Group words of one contiguous block into 1..max_words chunks (source seconds)."""
    chunks: List[List[Tuple[str, float, float, bool]]] = []
    cur: List[Tuple[str, float, float, bool]] = []
    for w in words:
        raw = w["w"].strip()
        key = bare(raw)
        if not key or key in cfg["fillers"]:
            continue
        text = cfg["fixes"].get(key, raw.strip(",.?!¿¡;: "))
        if not text:
            continue
        too_long = len(" ".join([c[0] for c in cur] + [text])) > cfg["max_chars"]
        if cur and (len(cur) >= cfg["max_words"] or too_long or w["s"] - cur[-1][2] > cfg["gap"] or cur[-1][3]):
            chunks.append(cur)
            cur = []
        cur.append((text, float(w["s"]), min(float(w["e"]), block_end), raw.endswith(PUNCT_BREAK)))
    if cur:
        chunks.append(cur)
    return chunks


def style_for(chunk, peaks, cfg) -> str:
    tokens = {bare(c[0]) for c in chunk}
    start = chunk[0][1]
    loud = any(p["start"] - 0.3 <= start <= p["end"] and p.get("max_db", -99) >= cfg["loud_db"] for p in peaks)
    laugh = any(t.startswith(("jaja", "haha", "jeje")) for t in tokens)
    if tokens & cfg["reaction_words"] or loud or laugh:
        return "reaction"
    if tokens & cfg["keywords"]:
        return "emphasis"
    return "normal"


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate timeline subtitles for edit_plan.json from Whisper words.")
    parser.add_argument("--plan", required=True)
    parser.add_argument("--intel", action="append", default=[], help="ID=path to an analyze_gameplay.py JSON (repeatable)")
    parser.add_argument("--dry-run", action="store_true", help="Print the subtitles instead of writing the plan")
    parser.add_argument("--force", action="store_true",
                        help="Regenerate even if the subtitles were edited in CapCut (discards those edits)")
    args = parser.parse_args()

    plan_path = Path(args.plan).expanduser().resolve()
    plan_dir = plan_path.parent
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    fmt = plan.get("format", "16:9")
    st = plan.get("subtitle_settings", {})
    if st.get("edited_in_capcut") and not (args.force or args.dry_run):
        sys.exit("Error: these subtitles were edited by hand in CapCut and synced into the plan (they follow cut "
                 "changes on their own). Regenerating would discard those edits; pass --force to do it anyway.")
    max_words, max_chars = DEFAULT_CHUNKS.get(fmt, (4, 24))
    cfg = {
        "max_words": int(st.get("max_words", max_words)),
        "max_chars": int(st.get("max_chars", max_chars)),
        "gap": float(st.get("gap", 0.45)),
        "fixes": {bare(k): v for k, v in st.get("fixes", {}).items()},
        "fillers": {bare(w) for w in st.get("fillers", [])},
        "keywords": {bare(w) for w in st.get("keywords", [])},
        "reaction_words": {bare(w) for w in st.get("reaction_words", DEFAULT_REACTIONS)},
        "loud_db": float(st.get("loud_db", -9.5)),
        "case": st.get("case", "reaction_upper"),
    }

    intel_paths: Dict[str, Path] = {}
    if plan.get("intel"):
        intel_paths["main"] = resolve_path(plan["intel"], plan_dir)
    for sid, src in (plan.get("sources") or {}).items():
        if src.get("intel"):
            intel_paths[str(sid)] = resolve_path(src["intel"], plan_dir)
    for item in args.intel:
        sid, _, path = item.partition("=")
        if not path:
            sys.exit(f"Error: --intel expects ID=path, got {item!r}")
        intel_paths[sid] = resolve_path(path, Path.cwd())
    cache: Dict[Path, Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]] = {}

    def words_for(path: Path):
        if path not in cache:
            if not path.is_file():
                sys.exit(f"Error: intel file not found: {path}")
            cache[path] = load_words(path)
        return cache[path]

    layout = layout_cuts(plan.get("cuts", []))
    if not layout:
        sys.exit("Error: the plan has no usable cuts.")
    resolve = make_time_resolver(layout)
    total = (layout[-1]["start_us"] + layout[-1]["dur_us"]) / US

    # Blocks: (words, peaks, src_start, src_end, timeline_start, speed)
    blocks = []
    for e in layout:
        path = intel_paths.get(e["source"])
        if path:
            words, peaks = words_for(path)
            s0 = e["src_start_us"] / US
            blocks.append((words, peaks, s0, s0 + e["src_us"] / US, e["start_us"] / US, e["speed"]))
    for a in plan.get("audio", []):
        if a.get("intel"):
            words, peaks = words_for(resolve_path(a["intel"], plan_dir))
            t0 = resolve(a)
            s0 = float(a.get("source_start", 0.0))
            s1 = s0 + float(a.get("duration", total - t0))
            blocks.append((words, peaks, s0, s1, t0, 1.0))
    if not blocks:
        sys.exit("Error: no intel found. Set plan.intel / sources[id].intel / audio[].intel or pass --intel ID=path.")

    subs: List[Dict[str, Any]] = []
    for words, peaks, s0, s1, t0, speed in blocks:
        inside = [w for w in words if s0 <= float(w["s"]) < s1 - 0.05]
        chunks = chunk_block(inside, s1, cfg)
        for i, ch in enumerate(chunks):
            st_src = ch[0][1]
            en_src = min(ch[-1][2], st_src + 2.0 * speed, s1)
            if i + 1 < len(chunks):
                en_src = min(en_src, chunks[i + 1][0][1])
            en_src = max(en_src, min(st_src + 0.35 * speed, s1))
            style = style_for(ch, peaks, cfg)
            text = " ".join(c[0] for c in ch)
            if cfg["case"] == "upper" or (cfg["case"] == "reaction_upper" and style == "reaction"):
                text = text.upper()
            subs.append({
                "start": round(t0 + (st_src - s0) / speed, 3),
                "end": round(t0 + (en_src - s0) / speed, 3),
                "text": text,
                "style": style,
            })

    subs.sort(key=lambda x: x["start"])
    for a, b in zip(subs, subs[1:]):
        a["end"] = min(a["end"], b["start"])
    subs = [s for s in subs if s["end"] - s["start"] >= 0.12]

    if args.dry_run:
        for s in subs:
            print(f"{s['start']:8.2f} {s['end']:8.2f} {s['style']:9s} {s['text']}")
    else:
        plan["subtitles"] = subs
        plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    counts = {k: sum(1 for s in subs if s["style"] == k) for k in ("normal", "emphasis", "reaction")}
    print(f"{len(subs)} subtitles ({counts}) over {total:.1f}s{' [dry run]' if args.dry_run else ''}")


if __name__ == "__main__":
    main()
