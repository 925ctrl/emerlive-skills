#!/usr/bin/env python3
"""
Compact, token-cheap views of an intel JSON written by analyze_gameplay.py.

The intel JSON keeps every word with its timing, which is what make_subtitles.py
needs but far too much to read while planning. This script gives two views:

  summary  Every segment's text with its source time and loudness, every energy
           peak and every silence, one short line each. Nothing but the
           per-word timings is left out, so it is enough to pick the scenes.
  words    The word timings of one source window, to place a cut's exact
           start and end (padding around words, lead-ins that don't start
           mid-word).

Examples:
    python intel_view.py summary --intel main_intel.json            # writes main_intel_transcript.md
    python intel_view.py words --intel main_intel.json --from 754 --to 770
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List


def clock(t: float) -> str:
    m, s = divmod(max(0.0, float(t)), 60.0)
    h, m = divmod(int(m), 60)
    return f"{h}:{m:02d}:{s:04.1f}" if h else f"{m}:{s:04.1f}"


def summary_text(intel: Dict[str, Any]) -> str:
    peaks = sorted(intel.get("energy_peaks", []), key=lambda p: p["start"])
    silences = intel.get("silences", [])
    dead = intel.get("dead_air_summary", {})
    lines: List[str] = [
        f"# Transcript: {Path(intel.get('source_video', '')).name}",
        f"duration {intel.get('duration')}s ({clock(intel.get('duration', 0))}) · "
        f"silence {dead.get('total_silence_sec', 0)}s in {dead.get('silence_gaps_count', 0)} gaps · "
        f"{len(peaks)} peaks · times are source seconds",
        "",
        "## Energy peaks (start-end s, max dB)",
    ]
    lines += [f"{p['start']:.2f}-{p['end']:.2f} ({clock(p['start'])}) {p['max_db']}" for p in peaks] or ["none"]
    lines += ["", "## Silences (start-end s, dur)"]
    lines += [f"{s['start']:.2f}-{s['end']:.2f} {s['dur']}" for s in silences] or ["none"]
    lines += ["", "## Segments (start-end s (clock) avg/peak dB, ! = overlaps an energy peak | text)"]
    for seg in intel.get("segments", []):
        s0, s1 = seg["start"], seg["end"]
        hit = "!" if any(p["start"] < s1 and p["end"] > s0 for p in peaks) else ""
        lines.append(f"{s0:.2f}-{s1:.2f} ({clock(s0)}) {seg.get('avg_db', '')}/{seg.get('peak_db', '')}{hit} | {seg.get('text', '')}")
    return "\n".join(lines) + "\n"


def words_text(intel: Dict[str, Any], t0: float, t1: float) -> str:
    out = [f"words {t0:.2f}-{t1:.2f} s (start-end word; gaps between lines are pauses)"]
    for seg in intel.get("segments", []):
        if seg["end"] < t0 or seg["start"] > t1:
            continue
        for w in seg.get("words", []):
            if w["e"] >= t0 and w["s"] <= t1:
                out.append(f"{w['s']:.2f}-{w['e']:.2f} {w['w']}")
    return "\n".join(out) + "\n"


def transcript_path(intel_path: Path) -> Path:
    return intel_path.with_name(f"{intel_path.stem}_transcript.md")


def write_summary(intel: Dict[str, Any], intel_path: Path) -> Path:
    out = transcript_path(intel_path)
    out.write_text(summary_text(intel), encoding="utf-8")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Compact views of an analyze_gameplay.py intel JSON.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_sum = sub.add_parser("summary", help="Write <intel>_transcript.md (all text, peaks and silences, no word timings)")
    p_sum.add_argument("--intel", required=True)
    p_words = sub.add_parser("words", help="Print word timings inside a source window")
    p_words.add_argument("--intel", required=True)
    p_words.add_argument("--from", dest="t0", type=float, required=True, help="Window start, source seconds")
    p_words.add_argument("--to", dest="t1", type=float, required=True, help="Window end, source seconds")
    args = parser.parse_args()

    intel_path = Path(args.intel).expanduser().resolve()
    if not intel_path.exists():
        sys.exit(f"Error: intel file not found: {intel_path}")
    intel = json.loads(intel_path.read_text(encoding="utf-8"))
    if args.cmd == "summary":
        print(f"Saved {write_summary(intel, intel_path)}")
    else:
        if args.t1 <= args.t0:
            sys.exit("Error: --to must be greater than --from")
        sys.stdout.write(words_text(intel, args.t0, args.t1))


if __name__ == "__main__":
    main()
