#!/usr/bin/env python3
"""
CapCut Desktop Draft Builder for any edit (gameplay, explainers, documentaries, talking heads).

Reads `edit_plan.json` and builds an editable CapCut draft (Windows & macOS):
- cuts from one or more sources (`source_video` = "main", plus `sources`), with speed ramps,
  transitions, punch-in/slow zooms and fill / fit / fit_blur framing for any aspect ratio
- OBS multitrack audio split into mic/game tracks (per source), game ducking under SFX
- B-roll/cutaways (video or photos with Ken Burns) over the main track
- layouts: split screen, picture-in-picture corners, custom windows and text behind the speaker
  (`layouts[]`: the main clip is keyframed into the window under a layout graphic)
- music / voiceover / ambience beds with fades
- local or AI SFX (ElevenLabs / Freesound / FFmpeg fallback)
- visual memes (`meme_card`, `fail_freeze`, `rage_shake`, `local_overlay`) and animated
  effects (`animated_overlay`: transparent MOV/WebM, e.g. rendered with HyperFrames)
- animated, outlined subtitles with normal / emphasis / reaction styles

Timed items take `time` (output seconds) or `cut` + `source_time` (anchored to a cut id,
so they stay in sync when other cuts change). Writes `<project>_exports/` with an SRT and a
numbered cut checklist for revisions.

Requirements:
    - ffmpeg & ffprobe in PATH
    - pip install pycapcut pillow requests

Optional env vars for AI SFX generation/fetching:
    - ELEVENLABS_API_KEY
    - FREESOUND_API_KEY

Examples:
    python build_capcut_draft.py --plan edit_plan.json
    python build_capcut_draft.py --plan edit_plan.json --project-name My_Edit_v2
    python build_capcut_draft.py --plan edit_plan.json --template TEMPLATE_EMPTY
"""

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def default_capcut_draft_dir() -> Path:
    system = platform.system()
    if system == "Windows":
        local_app = os.environ.get("LOCALAPPDATA", "")
        return Path(local_app) / "CapCut" / "User Data" / "Projects" / "com.lveditor.draft"
    if system == "Darwin":
        return Path.home() / "Movies" / "CapCut" / "User Data" / "Projects" / "com.lveditor.draft"
    return Path.cwd() / "capcut_drafts"


def run_cmd(cmd: List[str]) -> str:
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Command failed ({' '.join(cmd)}):\n{proc.stderr}")
    return proc.stdout


def probe_duration(media_path: Path) -> float:
    out = run_cmd([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(media_path),
    ]).strip()
    try:
        return max(0.1, float(out))
    except ValueError:
        return 1.5


def probe_rotation(media_path: Path) -> int:
    """Display rotation in degrees (phone footage stores portrait video as rotated landscape)."""
    try:
        out = run_cmd([
            "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream_side_data=rotation:stream_tags=rotate",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(media_path),
        ])
    except RuntimeError:
        return 0
    for line in out.split():
        try:
            return int(round(float(line))) % 360
        except ValueError:
            continue
    return 0


def load_video_material(cc: Any, path: Path) -> Any:
    """VideoMaterial with display dimensions: pycapcut reads coded width/height and ignores rotation."""
    mat = cc.VideoMaterial(str(path))
    if mat.material_type != "photo" and probe_rotation(path) in (90, 270):
        mat.width, mat.height = mat.height, mat.width
    return mat


def extract_audio_track(video_path: Path, track_idx: int, out_wav: Path) -> Path:
    if out_wav.exists():
        return out_wav
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    run_cmd([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(video_path),
        "-map", f"0:a:{track_idx}",
        "-c:a", "pcm_s16le",
        "-ar", "48000",
        str(out_wav),
    ])
    return out_wav


def generate_ai_sfx(prompt: str, duration: float, out_path: Path) -> Tuple[Path, str]:
    """Generate/fetch SFX via ElevenLabs, Freesound, or FFmpeg synth fallback."""
    if out_path.exists():
        return out_path, "cached"

    out_path.parent.mkdir(parents=True, exist_ok=True)
    eleven_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    freesound_key = os.environ.get("FREESOUND_API_KEY", "").strip()

    try:
        import requests
    except ImportError:
        requests = None

    if eleven_key and requests is not None:
        resp = requests.post(
            "https://api.elevenlabs.io/v1/sound-generation",
            headers={"xi-api-key": eleven_key, "Content-Type": "application/json"},
            json={"text": prompt, "duration_seconds": max(0.5, min(duration, 22.0)), "prompt_influence": 0.4},
            timeout=45,
        )
        if resp.status_code == 200:
            out_path.write_bytes(resp.content)
            return out_path, "elevenlabs"

    if freesound_key and requests is not None:
        search = requests.get(
            "https://freesound.org/apiv2/search/text/",
            params={"query": prompt, "fields": "id,name,previews,duration", "page_size": 3, "token": freesound_key},
            timeout=20,
        )
        if search.status_code == 200:
            results = search.json().get("results", [])
            if results:
                preview_url = results[0].get("previews", {}).get("preview-hq-mp3")
                if preview_url:
                    audio_resp = requests.get(preview_url, timeout=30)
                    if audio_resp.status_code == 200:
                        out_path.write_bytes(audio_resp.content)
                        return out_path, "freesound"

    # Fallback: synthesize a punchy bass impact or whoosh tone with FFmpeg so timeline stays complete
    dur = max(0.4, min(duration, 3.0))
    p_low = prompt.lower()
    if any(k in p_low for k in ("whoosh", "swoosh", "wind", "transition")):
        af = f"anoisesrc=d={dur}:c=pink:a=0.35,bandpass=f=900:width_type=h:w=700,afade=t=in:st=0:d={dur*0.3:.2f},afade=t=out:st={dur*0.5:.2f}:d={dur*0.5:.2f}"
    else:
        af = f"sine=frequency=95:duration={dur},afade=t=in:st=0:d=0.02,afade=t=out:st=0.05:d={max(0.2, dur-0.05):.2f},volume=0.8"

    run_cmd(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", af, "-c:a", "libmp3lame", "-q:a", "4", str(out_path)])
    return out_path, "ffmpeg_fallback"


def render_fail_freeze_frame(video_path: Path, source_time: float, out_png: Path) -> Path:
    out_png.parent.mkdir(parents=True, exist_ok=True)
    run_cmd([
        "ffmpeg", "-y", "-v", "error",
        "-ss", f"{max(0.0, source_time):.3f}",
        "-i", str(video_path),
        "-frames:v", "1",
        "-vf", "hue=s=0,eq=contrast=1.25:brightness=-0.04,vignette=PI/3.5",
        str(out_png),
    ])
    return out_png


def render_meme_card_png(text: str, out_png: Path, canvas_w: int) -> Path:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        sys.exit("Error: Pillow is required for meme_card overlays. Run: pip install pillow")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img_w = min(980, int(canvas_w * 0.88))
    img_h = 240
    img = Image.new("RGBA", (img_w, img_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    font = None
    font_candidates = [
        "C:/Windows/Fonts/impact.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "/System/Library/Fonts/Supplemental/Impact.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for fp in font_candidates:
        if os.path.exists(fp):
            font = ImageFont.truetype(fp, 72)
            break
    if font is None:
        font = ImageFont.load_default()

    # Rounded badge background
    pad_x, pad_y = 26, 26
    draw.rounded_rectangle(
        [pad_x, pad_y, img_w - pad_x, img_h - pad_y],
        radius=28,
        fill=(18, 18, 22, 225),
        outline=(255, 215, 35, 255),
        width=8,
    )

    label = text.upper()
    bbox = draw.textbbox((0, 0), label, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = (img_w - tw) / 2
    ty = (img_h - th) / 2 - 6
    draw.text((tx, ty), label, font=font, fill=(255, 255, 255, 255), stroke_width=4, stroke_fill=(0, 0, 0, 255))

    img.save(out_png)
    return out_png


def format_srt_time(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    h = ms_total // 3_600_000
    rem = ms_total % 3_600_000
    m = rem // 60_000
    rem %= 60_000
    s = rem // 1000
    ms = rem % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


US = 1_000_000

FORMATS = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080), "4:5": (1080, 1350)}
SUBTITLE_Y = {"9:16": -0.32, "16:9": -0.72, "1:1": -0.62, "4:5": -0.55}
POSITIONS = {
    "center": (0.0, 0.0),
    "top_center": (0.0, 0.58),
    "top_left": (-0.42, 0.58),
    "top_right": (0.42, 0.58),
    "bottom_center": (0.0, -0.52),
    "bottom_left": (-0.42, -0.52),
    "bottom_right": (0.42, -0.52),
}


def position_xy(value: Any, default: Tuple[float, float] = (0.0, 0.0)) -> Tuple[float, float]:
    """A named position, or [x, y] in CapCut transform units (half canvas; y up)."""
    if isinstance(value, (list, tuple)) and len(value) == 2:
        return float(value[0]), float(value[1])
    return POSITIONS.get(value, default) if value is not None else default
# Friendly names -> free (non-VIP) CapCut transitions / text intros.
TRANSITIONS = {
    "dissolve": "叠化",
    "flash_white": "闪白",
    "flash_black": "闪黑",
    "push_in": "推近",
    "pull_out": "拉远",
    "slide_left": "向左",
    "slide_right": "向右",
    "glitch": "故障",
    "rgb_glitch": "色差故障",
    "shake": "震动",
}
TEXT_ANIMATIONS = {
    "pop": "弹出",
    "fade": "渐显",
    "zoom": "放大",
    "typewriter": "打字机",
    "karaoke": "卡拉OK",
    "slide_up": "向上滑动",
    "glitch": "故障",
}
TEXT_OUTROS = {
    "fade": "渐隐",
    "shrink": "缩小",
    "slide_down": "向下滑动",
    "dissolve": "溶解_出场",
    "glow_fade": "辉光渐隐",
    "blur": "模糊",
}
AUDIO_LAYERS = {"music": "audio_music", "voiceover": "audio_voiceover", "ambience": "audio_ambience"}
SUBTITLE_COLORS = {"normal": "#FFFFFF", "emphasis": "#FFE026", "reaction": "#FF402E"}


def to_us(seconds: float) -> int:
    return int(round(float(seconds) * US))


def resolve_path(value: Any, base: Path) -> Path:
    p = Path(str(value)).expanduser()
    return (p if p.is_absolute() else base / p).resolve()


def hex_rgb(value: str) -> Tuple[float, float, float]:
    h = value.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))  # type: ignore[return-value]


def fit_scale(mat_w: Optional[int], mat_h: Optional[int], canvas_w: int, canvas_h: int, mode: str) -> float:
    """CapCut shows media fitted inside the canvas at scale 1.0; 'fill' scales it up to cover the canvas."""
    if mode != "fill" or not mat_w or not mat_h:
        return 1.0
    a, b = canvas_w / mat_w, canvas_h / mat_h
    return max(a, b) / min(a, b)


def load_sources(plan: Dict[str, Any], plan_dir: Path, video_override: Optional[str]) -> Dict[str, Dict[str, Any]]:
    """`source_video` (+ top-level mic/game tracks) is source "main"; `sources` adds more by id."""
    sources: Dict[str, Dict[str, Any]] = {}
    main_video = video_override or plan.get("source_video")
    if main_video:
        sources["main"] = {
            "path": main_video,
            "mic_track": plan.get("mic_track"),
            "game_track": plan.get("game_track"),
            "intel": plan.get("intel"),
        }
    for sid, src in (plan.get("sources") or {}).items():
        sources[str(sid)] = dict(src)
    for sid, src in sources.items():
        src["path"] = resolve_path(src["path"], plan_dir)
        if not src["path"].exists():
            sys.exit(f"Error: source '{sid}' not found: {src['path']}")
        if src.get("game_track") is not None and src.get("game_track") == src.get("mic_track"):
            print(f"Warning: source '{sid}' uses the same stream for mic and game; using it once (mic).")
            src["game_track"] = None
    return sources


def layout_cuts(cuts: List[Dict[str, Any]], limits: Optional[Dict[str, float]] = None) -> List[Dict[str, Any]]:
    """Place cuts back to back on the output timeline, in integer microseconds (no float drift)."""
    limits = limits or {}
    out: List[Dict[str, Any]] = []
    cursor = 0
    seen = set()
    for idx, cut in enumerate(cuts):
        cid = str(cut.get("id", idx))
        if cid in seen:
            sys.exit(f"Error: duplicate cut id '{cid}'.")
        seen.add(cid)
        sid = str(cut.get("source", "main"))
        s0 = float(cut["source_start"])
        s1 = float(cut["source_end"])
        if sid in limits and s1 > limits[sid]:
            print(f"Warning: cut '{cid}' ends after its source; trimmed to {limits[sid]:.3f}s.")
            s1 = limits[sid]
        speed = float(cut.get("speed", 1.0))
        if not 0.1 <= speed <= 10.0:
            sys.exit(f"Error: cut '{cid}' speed {speed} is outside 0.1-10.")
        src_us = to_us(s1 - s0)
        if src_us <= 50_000:
            print(f"Warning: cut '{cid}' is shorter than 0.05s; skipped.")
            continue
        dur_us = int(round(src_us / speed))
        out.append({
            "cut": cut, "id": cid, "index": idx, "source": sid, "speed": speed,
            "src_start_us": to_us(s0), "src_us": src_us, "start_us": cursor, "dur_us": dur_us,
        })
        cursor += dur_us
    return out


def make_time_resolver(layout: List[Dict[str, Any]]):
    """Items take either `time` (output seconds) or `cut` (+ optional `source_time`, source seconds)."""
    by_id = {e["id"]: e for e in layout}

    def resolve(item: Dict[str, Any]) -> float:
        if "cut" in item:
            e = by_id.get(str(item["cut"]))
            if e is None:
                sys.exit(f"Error: item references unknown or skipped cut id {item['cut']!r}: {item}")
            src_t = to_us(item.get("source_time", e["src_start_us"] / US))
            return (e["start_us"] + (src_t - e["src_start_us"]) / e["speed"]) / US
        if "time" not in item:
            sys.exit(f"Error: item needs `time` or `cut`: {item}")
        return float(item["time"])

    return resolve


def subtitle_span(sub: Dict[str, Any], resolve) -> Optional[Tuple[float, float]]:
    """(start, end) in output seconds. Subtitles synced from CapCut are anchored like effects
    (`cut` + `source_time` + `duration`) so they follow later cut changes; a removed cut drops them."""
    if "cut" in sub:
        try:
            s0 = resolve(sub)
        except SystemExit:
            print(f"Warning: subtitle '{sub.get('text', '')}' is anchored to a missing cut {sub['cut']!r}; skipped.")
            return None
        return s0, s0 + float(sub.get("duration", 0.5))
    return float(sub["start"]), float(sub["end"])


def source_at_timeline(layout: List[Dict[str, Any]], t: float) -> Tuple[str, float]:
    t_us = to_us(t)
    for e in layout:
        if e["start_us"] <= t_us < e["start_us"] + e["dur_us"]:
            return e["source"], (e["src_start_us"] + (t_us - e["start_us"]) * e["speed"]) / US
    last = layout[-1]
    return last["source"], (last["src_start_us"] + last["src_us"]) / US


def fmt_clock(seconds: float) -> str:
    m, s = divmod(max(0.0, seconds), 60)
    return f"{int(m):02d}:{s:05.2f}"


def write_fallback_files(plan: Dict[str, Any], layout: List[Dict[str, Any]], resolve, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    srt_lines = []
    spans = [(sub, subtitle_span(sub, resolve)) for sub in plan.get("subtitles", [])]
    for idx, (sub, span) in enumerate([x for x in spans if x[1]], start=1):
        srt_lines.append(f"{idx}\n{format_srt_time(span[0])} --> {format_srt_time(span[1])}\n{sub['text']}\n")
    (out_dir / "subtitles.srt").write_text("\n".join(srt_lines), encoding="utf-8")

    total = (layout[-1]["start_us"] + layout[-1]["dur_us"]) / US if layout else 0.0
    md = [
        f"# Edit Checklist - {plan.get('project_name', 'Video_Edit')}",
        "",
        f"Format {plan.get('format', '16:9')} | length {fmt_clock(total)} | {len(layout)} cuts",
        "Refer to cuts by number or id when asking for changes.",
        "",
        "## Cuts",
        "",
        "| # | id | timeline | source in-out | speed | transition | label |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for n, e in enumerate(layout, start=1):
        c = e["cut"]
        s0 = e["src_start_us"] / US
        md.append(
            f"| {n} | {e['id']} | {fmt_clock(e['start_us'] / US)}-{fmt_clock((e['start_us'] + e['dur_us']) / US)} "
            f"| {e['source']} {s0:.2f}-{s0 + e['src_us'] / US:.2f} | {e['speed']:g}x | {c.get('transition', '')} | {c.get('label', '')} |"
        )
    events = []
    for sfx in plan.get("sfx", []):
        events.append((resolve(sfx), "SFX", sfx.get("file") or sfx.get("filename") or sfx.get("prompt", "sfx")))
    for m in plan.get("memes", []):
        events.append((resolve(m), m.get("type", "overlay"), m.get("text") or m.get("caption") or m.get("file") or m.get("intensity", "")))
    for b in plan.get("broll", []):
        events.append((resolve(b), "broll", b.get("file", "")))
    for a in plan.get("audio", []):
        events.append((resolve(a), a.get("kind", "music"), a.get("file", "")))
    md += ["", "## Effects, B-roll and audio", ""]
    md += [f"- **{fmt_clock(t)}** `[{kind}]` {desc}" for t, kind, desc in sorted(events, key=lambda x: x[0])]
    (out_dir / "edit_checklist.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def make_timerange(cc: Any, start_sec: float, dur_sec: float) -> Any:
    return cc.Timerange(to_us(start_sec), to_us(dur_sec))


def focus_offset(focus: List[float], rel_scale: float) -> Tuple[float, float]:
    """Pan (CapCut transform units: half canvas, y up) that brings `focus` ([x, y] in 0..1 of the
    frame, y down) toward the center at `rel_scale`, clamped so the frame never uncovers the canvas.
    Assumes the clip fills the canvas (fit: fill)."""
    limit = max(0.0, rel_scale - 1.0) / 2.0

    def axis(f: float) -> float:
        return max(-limit, min(limit, -rel_scale * (float(f) - 0.5)))

    return 2.0 * axis(focus[0]), -2.0 * axis(focus[1])


def kf_time_us(cc: Any, t_sec: float, clip_dur: float, src_start: float, speed: float) -> int:
    """CapCut keyframe `time_offset` is measured on the source media (µs from the start of the file),
    not from the start of the segment: map a segment-local time to it."""
    return int(round((src_start + max(0.0, min(t_sec, clip_dur)) * speed) * cc.SEC))


def apply_zoom_keyframes(cc: Any, seg: Any, zooms: List[Dict[str, Any]], base_scale: float, clip_dur: float,
                         base_pos: Tuple[float, float] = (0.0, 0.0), src_start: float = 0.0,
                         speed: float = 1.0) -> None:
    """`scale` is relative to the clip's base scale (1.25 = 25% closer). Optional `focus` [x, y]
    (0..1 of the frame) zooms toward that point instead of the center."""
    kp = cc.KeyframeProperty

    def set_scale(t_sec: float, val: float) -> None:
        t_us = kf_time_us(cc, t_sec, clip_dur, src_start, speed)
        # Explicit X and Y keyframes: CapCut 9.x ignores the single-axis "uniform scale" form.
        seg.add_keyframe(kp.scale_x, t_us, val)
        seg.add_keyframe(kp.scale_y, t_us, val)

    def set_pos(t_sec: float, pos: Tuple[float, float]) -> None:
        t_us = kf_time_us(cc, t_sec, clip_dur, src_start, speed)
        seg.add_keyframe(kp.position_x, t_us, pos[0])
        seg.add_keyframe(kp.position_y, t_us, pos[1])

    for z in zooms:
        offset = float(z.get("offset", 0.0))
        dur = max(0.15, float(z.get("duration", 0.8)))
        rel = float(z.get("scale", 1.25))
        target = base_scale * rel
        focus = z.get("focus")
        tpos = base_pos
        if focus:
            dx, dy = focus_offset(focus, rel)
            tpos = (base_pos[0] + dx, base_pos[1] + dy)
        if offset >= clip_dur:
            continue
        if z.get("type", "punch_in") == "slow_zoom":
            set_scale(offset, base_scale)
            set_scale(min(offset + dur, clip_dur), target)
            if focus:
                set_pos(offset, base_pos)
                set_pos(min(offset + dur, clip_dur), tpos)
        else:
            set_scale(max(0.0, offset - 0.04), base_scale)
            set_scale(min(offset + 0.04, clip_dur), target)
            if focus:
                set_pos(max(0.0, offset - 0.04), base_pos)
                set_pos(min(offset + 0.04, clip_dur), tpos)
            end_hold = min(offset + dur, clip_dur)
            if end_hold < clip_dur - 0.12:
                set_scale(end_hold, target)
                set_scale(min(end_hold + 0.12, clip_dur), base_scale)
                if focus:
                    set_pos(end_hold, tpos)
                    set_pos(min(end_hold + 0.12, clip_dur), base_pos)


SCALE_KEYFRAMES = {"scale", "scale_x", "scale_y", "uniform_scale"}

# Speaker window of each layout, [x, y, w, h] in 0..1 of the canvas (y down). `behind` keeps the frame.
LAYOUT_RECTS = {
    "split_left": [0.0, 0.0, 0.5, 1.0], "split_right": [0.5, 0.0, 0.5, 1.0],
    "split_top": [0.0, 0.0, 1.0, 0.5], "split_bottom": [0.0, 0.5, 1.0, 0.5],
    "corner_tl": [0.04, 0.04, 0.34, 0.34], "corner_tr": [0.62, 0.04, 0.34, 0.34],
    "corner_bl": [0.04, 0.62, 0.34, 0.34], "corner_br": [0.62, 0.62, 0.34, 0.34],
}
LAYOUT_TYPES = set(LAYOUT_RECTS) | {"window", "behind"}


def layout_windows(layouts: List[Dict[str, Any]], resolve, fmt: str) -> List[Dict[str, Any]]:
    """Resolve `layouts[]` to output-time windows with the speaker rect each one moves the main clip into."""
    out = []
    for idx, lay in enumerate(layouts):
        kind = lay.get("type", "")
        if kind not in LAYOUT_TYPES:
            sys.exit(f"Error: layout #{idx} type must be one of {', '.join(sorted(LAYOUT_TYPES))}.")
        rect = lay.get("rect") or LAYOUT_RECTS.get(kind)
        if kind == "window" and not rect:
            sys.exit(f"Error: layout #{idx} (window) needs `rect` [x, y, w, h].")
        if fmt == "9:16" and kind.startswith("corner_b") and not lay.get("rect"):
            rect = [rect[0], 0.40, rect[2], rect[3]]  # stay above the subtitles and the bottom UI
        t0 = resolve(lay)
        out.append({"index": idx, "item": lay, "type": kind, "t0": t0, "t1": t0 + float(lay.get("duration", 4.0)),
                    "rect": None if kind == "behind" else [float(v) for v in rect],
                    "focus": lay.get("focus", [0.5, 0.5]), "ease": float(lay.get("transition", 0.3))})
    ordered = sorted(out, key=lambda w: w["t0"])
    for a, b in zip(ordered, ordered[1:]):
        if b["t0"] < a["t1"] - 1e-3:
            sys.exit(f"Error: layout #{b['index']} overlaps layout #{a['index']}. Move or shorten it.")
    return out


def layout_spans(windows: List[Dict[str, Any]], start_s: float, dur_s: float) -> List[Dict[str, Any]]:
    """Windows that move the main clip inside one cut, as cut-local [a, b] spans."""
    spans = []
    for w in windows:
        a, b = max(0.0, w["t0"] - start_s), min(dur_s, w["t1"] - start_s)
        if b - a > 0.05 and w["rect"] is not None:
            spans.append({**w, "a": a, "b": b})
    return spans


def outside_spans(items: List[Any], spans: List[Dict[str, Any]], at, length, what: str) -> List[Any]:
    """Drop zooms or shakes that would fight a layout's keyframes."""
    kept = []
    for it in items:
        t, d = at(it), length(it)
        if any(t < s["b"] + s["ease"] and t + d > s["a"] - s["ease"] for s in spans):  # include the moves
            print(f"Warning: {what} {t:.2f}s into the cut falls inside a layout; skipped.")
        else:
            kept.append(it)
    return kept


def apply_layout_keyframes(cc: Any, seg: Any, spans: List[Dict[str, Any]], base_scale: float,
                           base_pos: Tuple[float, float], clip_dur: float, src_start: float, speed: float) -> None:
    """Shrink and move the main clip so it covers the layout's speaker rect, then bring it back.
    `focus` ([x, y], 0..1 of the frame) is the point kept at the rect center (the speaker's face)."""
    kp = cc.KeyframeProperty

    def key(t: float, scale: float, pos: Tuple[float, float]) -> None:
        t_us = kf_time_us(cc, t, clip_dur, src_start, speed)
        seg.add_keyframe(kp.scale_x, t_us, scale)
        seg.add_keyframe(kp.scale_y, t_us, scale)
        seg.add_keyframe(kp.position_x, t_us, pos[0])
        seg.add_keyframe(kp.position_y, t_us, pos[1])

    for s in spans:
        rx, ry, rw, rh = s["rect"]
        rel = max(rw, rh)  # cover the rect; the layout graphic hides the overflow
        fx, fy = (float(v) for v in s["focus"])
        lim_x, lim_y = max(0.0, rel - rw), max(0.0, rel - rh)
        x = (rx + rw / 2 - 0.5) * 2 + max(-lim_x, min(lim_x, -rel * (fx - 0.5) * 2))
        y = -(ry + rh / 2 - 0.5) * 2 + max(-lim_y, min(lim_y, rel * (fy - 0.5) * 2))
        target, ease = base_scale * rel, s["ease"]
        if s["a"] > 0:
            key(max(0.0, s["a"] - ease), base_scale, base_pos)
        key(s["a"], target, (x, y))
        key(s["b"], target, (x, y))
        if s["b"] < clip_dur:
            key(min(clip_dur, s["b"] + ease), base_scale, base_pos)


def apply_raw_keyframes(cc: Any, seg: Any, keyframes: Dict[str, List[List[float]]], base_scale: float) -> None:
    """Replay keyframes captured from CapCut: {property: [[source_time_s, value], ...]}. Scale values are
    relative to the clip's base scale; "scale" sets X and Y together. Times are on the source media."""
    kp = cc.KeyframeProperty
    for name, points in keyframes.items():
        props = [kp.scale_x, kp.scale_y] if name in ("scale", "uniform_scale") else [getattr(kp, name)]
        for t, val in points:
            v = float(val) * base_scale if name in SCALE_KEYFRAMES else float(val)
            for prop in props:
                seg.add_keyframe(prop, to_us(float(t)), v)


def apply_rage_shake(cc: Any, seg: Any, local_offset: float, dur: float, intensity: str, clip_dur: float,
                     src_start: float = 0.0, speed: float = 1.0) -> None:
    kp = cc.KeyframeProperty
    amp = 0.045 if intensity == "high" else 0.022
    step = 0.05
    t = local_offset
    idx = 0
    while t < min(local_offset + dur, clip_dur):
        t_us = kf_time_us(cc, t, clip_dur, src_start, speed)
        dx = amp if idx % 2 == 0 else -amp
        dy = (amp * 0.7) if (idx % 3 == 0) else -(amp * 0.7)
        seg.add_keyframe(kp.position_x, t_us, dx)
        seg.add_keyframe(kp.position_y, t_us, dy)
        t += step
        idx += 1
    end_us = kf_time_us(cc, local_offset + dur + 0.04, clip_dur, src_start, speed)
    seg.add_keyframe(kp.position_x, end_us, 0.0)
    seg.add_keyframe(kp.position_y, end_us, 0.0)


def sync_macos_draft_json(draft_path: Path) -> None:
    if platform.system() != "Darwin":
        return
    c_json = draft_path / "draft_content.json"
    i_json = draft_path / "draft_info.json"
    if c_json.exists() and not i_json.exists():
        shutil.copy2(c_json, i_json)


def lookup_enum(enum_cls: Any, name: str, friendly: Dict[str, str], what: str) -> Optional[Any]:
    member = getattr(enum_cls, friendly.get(name, name), None)
    if member is None:
        print(f"Warning: unknown {what} '{name}'; skipped. Use one of: {', '.join(friendly)}")
    return member


def build_draft(
    plan: Dict[str, Any],
    sources: Dict[str, Dict[str, Any]],
    assets_dir: Path,
    plan_dir: Path,
    draft_dir: Path,
    template_name: Optional[str],
    split_obs_audio: bool,
    fallback_dir: Path,
) -> Path:
    try:
        import pycapcut as cc
    except ImportError:
        sys.exit("Error: pycapcut is not installed. Run: pip install pycapcut")

    track_counts: Dict[str, int] = {}

    def add_seg(seg: Any, track: str, what: str) -> None:
        try:
            script.add_segment(seg, track)
            track_counts[track] = track_counts.get(track, 0) + 1
        except Exception as exc:  # pycapcut raises SegmentOverlap for clashes on one track
            if type(exc).__name__ == "SegmentOverlap":
                sys.exit(f"Error: {what} overlaps another item on track '{track}'. Move or shorten it. ({exc})")
            raise

    project_name = plan.get("project_name", "Video_Edit")
    fmt = plan.get("format", "16:9")
    if fmt not in FORMATS:
        sys.exit(f"Error: format must be one of {', '.join(FORMATS)}")
    width, height = FORMATS[fmt]
    fps = int(plan.get("fps", 30))

    draft_dir.mkdir(parents=True, exist_ok=True)
    draft_folder = cc.DraftFolder(str(draft_dir))
    if template_name:
        script = draft_folder.duplicate_as_template(template_name, project_name)
    else:
        script = draft_folder.create_draft(project_name, width, height, fps=fps, allow_replace=True)

    media_cache = plan_dir / f"{project_name}_media"
    media_cache.mkdir(parents=True, exist_ok=True)

    # Split OBS multitrack audio per source; never cut past the shortest stream.
    wavs: Dict[Tuple[str, str], Path] = {}
    limits: Dict[str, float] = {}
    for sid, src in sources.items():
        limit = probe_duration(src["path"])
        for kind in ("mic", "game"):
            idx = src.get(f"{kind}_track")
            if split_obs_audio and idx is not None:
                print(f"Extracting {kind} audio (stream {idx}) from source '{sid}'...")
                wav = extract_audio_track(src["path"], int(idx), media_cache / f"{sid}_{src['path'].stem}_{kind}{idx}.wav")
                wavs[(sid, kind)] = wav
                limit = min(limit, probe_duration(wav))
        limits[sid] = limit - 0.002

    cuts = plan.get("cuts", [])
    for c in cuts:
        if str(c.get("source", "main")) not in sources:
            sys.exit(f"Error: cut {c.get('id', '')!r} uses unknown source {c.get('source')!r}.")
    layout = layout_cuts(cuts, limits)
    if not layout:
        sys.exit("Error: the plan has no usable cuts.")
    resolve = make_time_resolver(layout)
    total_sec = (layout[-1]["start_us"] + layout[-1]["dur_us"]) / US

    memes = plan.get("memes", [])
    broll = plan.get("broll", [])
    audio_items = plan.get("audio", [])
    sfx_list = plan.get("sfx", [])
    subtitles = plan.get("subtitles", [])
    layouts = plan.get("layouts", [])
    windows = layout_windows(layouts, resolve, fmt)

    # Track order = stacking order (later video tracks draw on top).
    script.add_track(cc.TrackType.video, "video_main")
    if any(lay.get("file") for lay in layouts):
        script.add_track(cc.TrackType.video, "video_layout")
    if any(lay.get("matte") for lay in layouts):
        script.add_track(cc.TrackType.video, "video_matte")
    if broll:
        script.add_track(cc.TrackType.video, "video_broll")
    script.add_track(cc.TrackType.video, "video_memes")
    if any(m.get("type") == "animated_overlay" for m in memes):
        script.add_track(cc.TrackType.video, "video_fx")
    if any(k == "mic" for _, k in wavs):
        script.add_track(cc.TrackType.audio, "audio_mic")
    if any(k == "game" for _, k in wavs):
        script.add_track(cc.TrackType.audio, "audio_game")
    for kind in sorted({a.get("kind", "music") for a in audio_items}):
        if kind not in AUDIO_LAYERS:
            sys.exit(f"Error: audio kind must be one of {', '.join(AUDIO_LAYERS)}")
        script.add_track(cc.TrackType.audio, AUDIO_LAYERS[kind])
    script.add_track(cc.TrackType.audio, "audio_sfx")
    script.add_track(cc.TrackType.text, "subs_dynamic")
    script.add_track(cc.TrackType.text, "meme_captions")

    # Main cuts
    mic_vol_default = float(plan.get("mic_volume", 1.0))
    game_vol_default = float(plan.get("game_volume", 0.65))
    fit_default = plan.get("fit", "fill")
    sfx_times = [(resolve(s), s) for s in sfx_list]
    shakes = [(resolve(m), m) for m in memes if m.get("type") == "rage_shake"]
    materials: Dict[str, Any] = {}

    for n, e in enumerate(layout):
        cut, sid = e["cut"], e["source"]
        src = sources[sid]
        if sid not in materials:
            materials[sid] = load_video_material(cc, Path(src["path"]))
        mat = materials[sid]
        mode = cut.get("fit", fit_default)
        base = fit_scale(mat.width, mat.height, width, height, mode) * float(cut.get("scale", 1.0))
        split = (sid, "mic") in wavs or (sid, "game") in wavs
        cut_vol = float(cut.get("volume", 1.0))
        start_s, dur_s = e["start_us"] / US, e["dur_us"] / US
        label = f"cut '{e['id']}'"

        v_seg = cc.VideoSegment(
            mat,
            cc.Timerange(e["start_us"], e["dur_us"]),
            source_timerange=cc.Timerange(e["src_start_us"], e["src_us"]),
            speed=e["speed"],
            volume=0.0 if split else cut_vol,
            clip_settings=cc.ClipSettings(
                scale_x=base, scale_y=base,
                transform_x=float(cut.get("pan_x", 0.0)), transform_y=float(cut.get("pan_y", 0.0)),
            ),
        )
        if mode == "fit_blur":
            v_seg.add_background_filling("blur", 0.375)
        zooms = []
        for z in cut.get("zooms", []):
            z = dict(z)
            if "source_time" in z:
                z["offset"] = (to_us(z["source_time"]) - e["src_start_us"]) / e["speed"] / US
            zooms.append(z)
        spans = [] if cut.get("keyframes") else layout_spans(windows, start_s, dur_s)
        zooms = outside_spans(zooms, spans, lambda z: float(z.get("offset", 0.0)),
                              lambda z: float(z.get("duration", 0.8)), f"{label} zoom")
        cut_shakes = outside_spans([(t, rs) for t, rs in shakes if start_s <= t < start_s + dur_s], spans,
                                   lambda p: p[0] - start_s, lambda p: float(p[1].get("duration", 0.5)),
                                   f"{label} rage_shake")
        base_pos = (float(cut.get("pan_x", 0.0)), float(cut.get("pan_y", 0.0)))
        if cut.get("keyframes"):  # captured from a CapCut edit: replaces generated zooms, shakes and layouts
            apply_raw_keyframes(cc, v_seg, cut["keyframes"], base)
        else:
            if zooms:
                apply_zoom_keyframes(cc, v_seg, zooms, base, dur_s, base_pos, e["src_start_us"] / US, e["speed"])
            if spans:
                apply_layout_keyframes(cc, v_seg, spans, base, base_pos, dur_s, e["src_start_us"] / US, e["speed"])
        for t, rs in cut_shakes:
            if not cut.get("keyframes"):
                apply_rage_shake(cc, v_seg, t - start_s, float(rs.get("duration", 0.5)), rs.get("intensity", "high"), dur_s,
                                 e["src_start_us"] / US, e["speed"])
        if cut.get("transition") and n < len(layout) - 1:
            tr = lookup_enum(cc.TransitionType, cut["transition"], TRANSITIONS, "transition")
            if tr is not None:
                v_seg.add_transition(tr, duration=to_us(cut.get("transition_duration", 0.5)))
        add_seg(v_seg, "video_main", label)

        for kind in ("mic", "game"):
            wav = wavs.get((sid, kind))
            if not wav:
                continue
            if kind == "mic":
                vol = float(cut.get("mic_volume", float(src.get("mic_volume", mic_vol_default)) * cut_vol))
            else:
                vol = float(cut.get("game_volume", float(src.get("game_volume", game_vol_default)) * cut_vol))
                for t, sfx in sfx_times:  # duck game audio under SFX hits inside this clip
                    if start_s <= t < start_s + dur_s and "duck_game_to" in sfx:
                        vol = min(vol, float(sfx["duck_game_to"]))
            a_seg = cc.AudioSegment(
                str(wav),
                cc.Timerange(e["start_us"], e["dur_us"]),
                source_timerange=cc.Timerange(e["src_start_us"], e["src_us"]),
                speed=e["speed"],
                volume=vol,
            )
            add_seg(a_seg, f"audio_{kind}", f"{label} {kind} audio")

    def place_media(path: Path, t: float, dur: float, item: Dict[str, Any], track: str, what: str,
                    default_fit: str = "none", default_scale: float = 1.0, default_motion: str = "none") -> None:
        mat = load_video_material(cc, path)
        is_photo = mat.material_type == "photo"
        kwargs: Dict[str, Any] = {}
        ss = 0.0
        if not is_photo:
            ss = float(item.get("source_start", 0.0))
            dur = min(dur, mat.duration / US - ss)
            if dur <= 0.05:
                print(f"Warning: {what} has no footage after source_start {ss}s; skipped.")
                return
            kwargs["source_timerange"] = make_timerange(cc, ss, dur)
        base = fit_scale(mat.width, mat.height, width, height, item.get("fit", default_fit)) * float(item.get("scale", default_scale))
        px, py = position_xy(item.get("position", "center"))
        seg = cc.VideoSegment(
            mat,
            make_timerange(cc, t, dur),
            volume=float(item.get("volume", 0.0)),
            clip_settings=cc.ClipSettings(transform_x=px, transform_y=py, scale_x=base, scale_y=base),
            **kwargs,
        )
        motion = item.get("motion", default_motion)
        if motion == "auto":
            motion = "ken_burns_in" if is_photo else "none"
        if motion == "ken_burns_in":
            apply_zoom_keyframes(cc, seg, [{"offset": 0.0, "duration": dur, "scale": 1.12, "type": "slow_zoom"}], base, dur, src_start=ss)
        elif motion == "ken_burns_out":
            apply_zoom_keyframes(cc, seg, [{"offset": 0.0, "duration": dur, "scale": 1 / 1.12, "type": "slow_zoom"}], base * 1.12, dur, src_start=ss)
        add_seg(seg, track, what)

    # B-roll / cutaways over the main track (main audio keeps playing underneath).
    for idx, b in enumerate(broll):
        path = resolve_path(b["file"], plan_dir)
        if not path.is_file():
            print(f"Warning: B-roll file not found ({path}); skipped.")
            continue
        place_media(path, resolve(b), float(b.get("duration", 3.0)), b, "video_broll", f"B-roll #{idx} ({path.name})",
                    default_fit="fill", default_motion="auto")

    # Layout graphics (opaque around the speaker window) and, for `behind`, the speaker matte on top.
    for w in windows:
        lay, dur, what = w["item"], w["t1"] - w["t0"], f"layout #{w['index']} ({w['type']})"
        if lay.get("file"):
            path = resolve_path(lay["file"], plan_dir)
            if path.is_file():
                place_media(path, w["t0"], dur, {}, "video_layout", what)
            else:
                print(f"Warning: {what} graphic not found ({path}); skipped.")
        if lay.get("matte"):
            path = resolve_path(lay["matte"], plan_dir)
            host = next((e for e in layout if e["start_us"] / US <= w["t0"] + 1e-3 < (e["start_us"] + e["dur_us"]) / US), None)
            if not path.is_file() or host is None:
                print(f"Warning: {what} matte not found ({path}) or outside the edit; skipped.")
                continue
            c = host["cut"]  # the matte must sit exactly over the speaker: same framing as the host cut
            place_media(path, w["t0"], dur, {"fit": c.get("fit", fit_default), "scale": c.get("scale", 1.0),
                                             "position": [c.get("pan_x", 0.0), c.get("pan_y", 0.0)]},
                        "video_matte", f"{what} matte")

    # Music, voiceover and ambience beds
    for idx, a in enumerate(audio_items):
        kind = a.get("kind", "music")
        path = resolve_path(a["file"], plan_dir)
        if not path.is_file():
            print(f"Warning: {kind} file not found ({path}); skipped.")
            continue
        t = resolve(a)
        mat = cc.AudioMaterial(str(path))
        ss = float(a.get("source_start", 0.0))
        dur = min(float(a.get("duration", total_sec - t)), mat.duration / US - ss, total_sec - t)
        if dur <= 0.05:
            continue
        default_vol = 0.18 if kind == "music" else (0.35 if kind == "ambience" else 1.0)
        seg = cc.AudioSegment(mat, make_timerange(cc, t, dur), source_timerange=make_timerange(cc, ss, dur),
                              volume=float(a.get("volume", default_vol)))
        fade_in = float(a.get("fade_in", 1.0 if kind == "music" else 0.0))
        fade_out = float(a.get("fade_out", 1.5 if kind == "music" else 0.0))
        if fade_in or fade_out:
            seg.add_fade(to_us(min(fade_in, dur / 2)), to_us(min(fade_out, dur / 2)))
        add_seg(seg, AUDIO_LAYERS[kind], f"{kind} #{idx} ({path.name})")

    # SFX (local + AI generated)
    for idx, (t, sfx) in enumerate(sfx_times):
        vol = float(sfx.get("volume", 0.9))
        audio_file: Optional[Path] = None
        if sfx.get("source", "local") == "local":
            candidate = assets_dir / "sfx" / sfx.get("file", "")
            if not candidate.is_file():
                candidate = resolve_path(sfx.get("file", ""), plan_dir)
            if candidate.is_file():
                audio_file = candidate
            else:
                print(f"Warning: local SFX not found ({sfx.get('file')}), synthesizing fallback...")
                audio_file, _ = generate_ai_sfx(sfx.get("file", "impact"), 1.0, media_cache / f"sfx_fallback_{idx}.mp3")
        else:
            fname = sfx.get("filename") or f"ai_sfx_{idx}.mp3"
            audio_file, backend = generate_ai_sfx(sfx.get("prompt", "impact boom"), float(sfx.get("duration", 1.2)), media_cache / "ai_sfx" / fname)
            print(f"SFX [{backend}]: {fname} @ {t:.2f}s")
        if audio_file and audio_file.exists():
            sfx_mat = cc.AudioMaterial(str(audio_file))
            file_dur = sfx_mat.duration / US
            # at least 0.2 s so the clip stays visible, but never longer than the file itself
            sfx_dur = min(max(0.2, float(sfx.get("duration", file_dur))), file_dur)
            add_seg(cc.AudioSegment(sfx_mat, make_timerange(cc, t, sfx_dur), volume=vol), "audio_sfx", f"SFX #{idx}")

    # Visual memes and effects
    for idx, m in enumerate(memes):
        m_type = m.get("type", "")
        t = resolve(m)
        dur = max(0.3, float(m.get("duration", 1.2)))
        what = f"{m_type} #{idx} at {t:.2f}s"

        if m_type == "meme_card":
            png_path = render_meme_card_png(m.get("text", "GG"), media_cache / f"meme_card_{idx}.png", width)
            px, py = position_xy(m.get("position", "top_center"), (0.0, 0.58))
            sc = float(m.get("scale", 0.85))
            seg = cc.VideoSegment(str(png_path), make_timerange(cc, t, dur),
                                  clip_settings=cc.ClipSettings(transform_x=px, transform_y=py, scale_x=sc, scale_y=sc))
            apply_zoom_keyframes(cc, seg, [{"offset": 0.0, "duration": 0.16, "scale": 1.12, "type": "punch_in"}], sc, dur)
            add_seg(seg, "video_memes", what)

        elif m_type == "fail_freeze":
            sid, src_t = source_at_timeline(layout, t)
            png_path = render_fail_freeze_frame(sources[sid]["path"], src_t, media_cache / f"fail_freeze_{idx}.png")
            seg = cc.VideoSegment(str(png_path), make_timerange(cc, t, dur))
            apply_zoom_keyframes(cc, seg, [{"offset": 0.0, "duration": dur, "scale": 1.16, "type": "slow_zoom"}], 1.0, dur)
            add_seg(seg, "video_memes", what)
            if m.get("caption"):
                cap = cc.TextSegment(
                    m["caption"],
                    make_timerange(cc, t, dur),
                    style=cc.TextStyle(size=7.5, color=(1.0, 1.0, 1.0), bold=True, align=1),
                    clip_settings=cc.ClipSettings(transform_y=0.05),
                    border=cc.TextBorder(),
                )
                add_seg(cap, "meme_captions", f"{what} caption")

        elif m_type == "local_overlay":
            candidate = assets_dir / "memes" / m.get("file", "")
            if candidate.is_file():
                place_media(candidate, t, dur, m, "video_memes", what, default_scale=0.75)
            else:
                print(f"Warning: local overlay not found ({candidate}); skipped.")

        elif m_type == "animated_overlay":
            fx_path = resolve_path(m.get("file", ""), plan_dir)
            if fx_path.is_file():
                place_media(fx_path, t, dur, m, "video_fx", what)
            else:
                print(f"Warning: animated overlay not found ({fx_path}); skipped.")

        elif m_type != "rage_shake":
            print(f"Warning: unknown meme type '{m_type}'; skipped.")

    # Subtitles
    st = plan.get("subtitle_settings", {})
    sub_y = float(st.get("y", SUBTITLE_Y[fmt]))
    size_mult = float(st.get("size", 1.0))
    sizes = {"normal": 6.5, "emphasis": 7.8, "reaction": 9.0} if fmt == "16:9" else {"normal": 8.0, "emphasis": 9.5, "reaction": 11.0}
    colors = {**SUBTITLE_COLORS, **st.get("colors", {})}
    anim_name = st.get("animation", "pop")
    intro = None if anim_name == "none" else lookup_enum(cc.TextIntro, anim_name, TEXT_ANIMATIONS, "subtitle animation")
    out_name = st.get("animation_out", "none")
    outro = None if out_name == "none" else lookup_enum(cc.TextOutro, out_name, TEXT_OUTROS, "subtitle exit animation")
    prev_end = 0.0
    for idx, sub in enumerate(subtitles):
        span = subtitle_span(sub, resolve)
        if span is None:
            continue
        s0 = max(span[0], prev_end)  # anchored times can round a hair into the previous subtitle
        sdur = max(0.1, span[1] - s0)
        prev_end = s0 + sdur
        style = sub.get("style", "normal") if sub.get("style") in sizes else "normal"
        t_seg = cc.TextSegment(
            sub["text"],
            make_timerange(cc, s0, sdur),
            style=cc.TextStyle(size=sizes[style] * size_mult, color=hex_rgb(colors[style]), bold=True, align=1,
                               auto_wrapping=True, max_line_width=0.82),
            clip_settings=cc.ClipSettings(transform_y=sub_y),
            border=cc.TextBorder(width=float(st.get("outline_width", 40.0))) if st.get("outline", True) else None,
        )
        if intro is not None:
            t_seg.add_animation(intro, duration=to_us(sdur if anim_name == "karaoke" else min(0.25, sdur / 2)))
        if outro is not None and anim_name != "karaoke":
            t_seg.add_animation(outro, duration=to_us(min(0.15, sdur / 3)))
        add_seg(t_seg, "subs_dynamic", f"subtitle #{idx} '{sub['text']}' at {s0:.2f}s")

    script.save()
    final_path = draft_dir / project_name
    sync_macos_draft_json(final_path)
    write_fallback_files(plan, layout, resolve, fallback_dir)
    print("Track segments: " + " · ".join(f"{name}: {n}" for name, n in track_counts.items()))
    return final_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Build an editable CapCut Desktop draft from edit_plan.json.")
    parser.add_argument("--plan", required=True, help="Path to edit_plan.json")
    parser.add_argument("--video", help="Override source_video path (source 'main')")
    parser.add_argument("--assets-dir", help="Override assets folder (containing sfx/ and memes/)")
    parser.add_argument("--draft-dir", help="CapCut drafts folder (auto-detected if omitted)")
    parser.add_argument("--template", help="Optional existing blank CapCut draft name (helps on CapCut v8.4+)")
    parser.add_argument("--project-name", help="Override project_name (use a new name per revision, e.g. My_Edit_v2)")
    parser.add_argument("--no-split-audio", action="store_true", help="Keep embedded video audio instead of splitting OBS tracks")
    args = parser.parse_args()

    plan_path = Path(args.plan).expanduser().resolve()
    plan_dir = plan_path.parent
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    if args.project_name:
        plan["project_name"] = args.project_name

    sources = load_sources(plan, plan_dir, args.video)
    if not sources:
        sys.exit("Error: the plan needs `source_video` or `sources`.")
    assets_dir = resolve_path(args.assets_dir or plan.get("assets_dir", "./assets"), plan_dir)
    draft_dir = Path(args.draft_dir).expanduser().resolve() if args.draft_dir else default_capcut_draft_dir()
    fallback_dir = plan_dir / f"{plan.get('project_name', 'Video_Edit')}_exports"

    final_draft = build_draft(
        plan=plan,
        sources=sources,
        assets_dir=assets_dir,
        plan_dir=plan_dir,
        draft_dir=draft_dir,
        template_name=args.template,
        split_obs_audio=not args.no_split_audio,
        fallback_dir=fallback_dir,
    )

    print(f"\nCapCut draft created: {final_draft}")
    print(f"Fallback SRT + numbered cut checklist saved in: {fallback_dir}")
    print("Restart CapCut Desktop to open and polish your edit.")


if __name__ == "__main__":
    main()
