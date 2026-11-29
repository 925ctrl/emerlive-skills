#!/usr/bin/env python3
"""
Local Gameplay Analyzer for OBS Multitrack Recordings.

Extracts the isolated microphone track via FFmpeg, computes silence gaps and
vocal energy peaks, runs word-level transcription with faster-whisper, scans
local `assets/sfx` and `assets/memes` folders, and outputs `gameplay_intel.json`.

Requirements:
    - ffmpeg & ffprobe in PATH
    - pip install faster-whisper

Examples:
    python analyze_gameplay.py --video gameplay.mkv --list-tracks
    python analyze_gameplay.py --video gameplay.mkv --mic-track 1 --game-track 0 --language es
"""

import argparse
import array
import json
import math
import os
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Any, Dict, List, Tuple

AUDIO_EXTS = {".mp3", ".wav", ".ogg", ".m4a", ".flac"}
MEDIA_EXTS = {".mp4", ".mov", ".webm", ".gif", ".png", ".jpg", ".jpeg", ".webp"}


def run_cmd(cmd: List[str]) -> str:
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Command failed ({' '.join(cmd)}):\n{proc.stderr}")
    return proc.stdout


def probe_video(video_path: str) -> Dict[str, Any]:
    out = run_cmd([
        "ffprobe",
        "-v", "error",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        video_path,
    ])
    return json.loads(out)


def list_tracks(video_path: str) -> None:
    info = probe_video(video_path)
    audio_idx = 0
    print(f"\nFile: {video_path}")
    print(f"Duration: {float(info.get('format', {}).get('duration', 0)):.2f}s\n")
    print("Audio Tracks (use these indices for --mic-track and --game-track):")
    for stream in info.get("streams", []):
        if stream.get("codec_type") == "audio":
            tags = stream.get("tags", {})
            title = tags.get("title") or tags.get("handler_name") or "untitled"
            lang = tags.get("language", "und")
            codec = stream.get("codec_name", "?")
            ch = stream.get("channels", "?")
            print(f"  - Audio Track {audio_idx}: title='{title}', codec={codec}, channels={ch}, lang={lang}")
            audio_idx += 1
    if audio_idx == 0:
        print("  (No audio tracks found)")


def scan_local_assets(assets_dir: Path) -> Dict[str, List[str]]:
    sfx_dir = assets_dir / "sfx"
    memes_dir = assets_dir / "memes"
    sfx_files = sorted(
        p.name for p in sfx_dir.iterdir() if p.is_file() and p.suffix.lower() in AUDIO_EXTS
    ) if sfx_dir.exists() else []
    meme_files = sorted(
        p.name for p in memes_dir.iterdir() if p.is_file() and p.suffix.lower() in MEDIA_EXTS
    ) if memes_dir.exists() else []
    return {"sfx": sfx_files, "memes": meme_files}


def extract_mic_wav(video_path: str, mic_track: int, wav_path: str) -> None:
    run_cmd([
        "ffmpeg",
        "-y",
        "-v", "error",
        "-i", video_path,
        "-map", f"0:a:{mic_track}",
        "-ac", "1",
        "-ar", "16000",
        "-c:a", "pcm_s16le",
        wav_path,
    ])


def compute_window_rms_db(wav_path: str, window_sec: float = 0.25) -> List[Tuple[float, float, float]]:
    windows: List[Tuple[float, float, float]] = []
    with wave.open(wav_path, "rb") as wf:
        sr = wf.getframerate()
        n_channels = wf.getnchannels()
        if wf.getsampwidth() != 2:
            raise ValueError("Expected 16-bit PCM WAV.")
        frames_per_win = int(sr * window_sec)
        idx = 0
        while True:
            raw = wf.readframes(frames_per_win)
            if not raw:
                break
            samples = array.array("h")
            samples.frombytes(raw)
            if not samples:
                break
            if n_channels > 1:
                samples = samples[::n_channels]
            rms = math.sqrt(sum(s * s for s in samples) / len(samples))
            db = 20.0 * math.log10(max(rms, 1e-9) / 32768.0)
            start = round(idx * window_sec, 2)
            end = round(start + len(samples) / sr, 2)
            windows.append((start, end, round(db, 1)))
            idx += 1
    return windows


def detect_silences_and_peaks(
    windows: List[Tuple[float, float, float]],
    silence_db: float,
    min_silence: float,
    peak_db: float,
) -> Tuple[List[Dict[str, float]], List[Dict[str, Any]]]:
    silences: List[Dict[str, float]] = []
    cur_start = None
    cur_end = None
    for s, e, db in windows:
        if db <= silence_db:
            if cur_start is None:
                cur_start = s
            cur_end = e
        else:
            if cur_start is not None and (cur_end - cur_start) >= min_silence:
                silences.append({"start": round(cur_start, 2), "end": round(cur_end, 2), "dur": round(cur_end - cur_start, 2)})
            cur_start = None
            cur_end = None
    if cur_start is not None and cur_end is not None and (cur_end - cur_start) >= min_silence:
        silences.append({"start": round(cur_start, 2), "end": round(cur_end, 2), "dur": round(cur_end - cur_start, 2)})

    peaks: List[Dict[str, Any]] = []
    for s, e, db in windows:
        if db >= peak_db:
            if peaks and s - peaks[-1]["end"] <= 0.75:
                peaks[-1]["end"] = e
                peaks[-1]["max_db"] = max(peaks[-1]["max_db"], db)
            else:
                peaks.append({"start": s, "end": e, "max_db": db})

    peaks.sort(key=lambda x: x["max_db"], reverse=True)
    return silences, peaks[:40]


def segment_db_stats(windows: List[Tuple[float, float, float]], start: float, end: float) -> Tuple[float, float]:
    vals = [db for s, e, db in windows if e > start and s < end]
    if not vals:
        return -60.0, -60.0
    return round(sum(vals) / len(vals), 1), round(max(vals), 1)


def transcribe_mic(wav_path: str, model_size: str, language: str, device: str) -> List[Dict[str, Any]]:
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("Error: faster-whisper is not installed. Run: pip install faster-whisper")

    compute_type = "float16" if device == "cuda" else "int8"
    model = WhisperModel(model_size, device=device, compute_type=compute_type)
    segments_gen, _ = model.transcribe(
        wav_path,
        language=None if language == "auto" else language,
        vad_filter=True,
        word_timestamps=True,
    )

    results: List[Dict[str, Any]] = []
    for seg in segments_gen:
        words = [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)} for w in (seg.words or [])]
        results.append({
            "start": round(seg.start, 2),
            "end": round(seg.end, 2),
            "text": seg.text.strip(),
            "words": words,
        })
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze OBS multitrack gameplay video for AI editing.")
    parser.add_argument("--video", required=True, help="Path to raw gameplay video (.mkv or .mp4)")
    parser.add_argument("--list-tracks", action="store_true", help="List audio tracks and exit")
    parser.add_argument("--mic-track", type=int, default=1, help="0-based audio stream index for microphone (default: 1)")
    parser.add_argument("--game-track", type=int, default=0, help="0-based audio stream index for game audio (default: 0)")
    parser.add_argument("--assets-dir", default="./assets", help="Folder containing optional sfx/ and memes/ subfolders")
    parser.add_argument("--model", default="small", help="Whisper model size: tiny, base, small, medium, large-v3")
    parser.add_argument("--language", default="es", help="Language code (es, en, auto). Default: es")
    parser.add_argument("--device", default="cpu", choices=["cpu", "cuda"], help="Inference device")
    parser.add_argument("--silence-db", type=float, default=-38.0, help="Silence threshold in dBFS")
    parser.add_argument("--min-silence", type=float, default=0.7, help="Minimum silence gap in seconds")
    parser.add_argument("--peak-db", type=float, default=-14.0, help="Reaction peak threshold in dBFS")
    parser.add_argument("--out", default="gameplay_intel.json", help="Output JSON file path")
    args = parser.parse_args()

    video_abs = str(Path(args.video).expanduser().resolve())
    if not os.path.exists(video_abs):
        sys.exit(f"Error: video file not found: {video_abs}")

    if args.list_tracks:
        list_tracks(video_abs)
        return

    info = probe_video(video_abs)
    duration = round(float(info.get("format", {}).get("duration", 0.0)), 2)
    video_stream = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), {})
    audio_count = sum(1 for s in info.get("streams", []) if s.get("codec_type") == "audio")
    if audio_count == 0:
        sys.exit("Error: the file has no audio stream to transcribe.")
    if args.mic_track >= audio_count:
        print(f"Warning: only {audio_count} audio stream(s); using stream 0 as the voice track.")
        args.mic_track = 0
    if args.game_track is not None and (args.game_track >= audio_count or args.game_track == args.mic_track):
        args.game_track = None
    width = int(video_stream.get("width", 1920))
    height = int(video_stream.get("height", 1080))
    fps_str = video_stream.get("r_frame_rate", "30/1")
    num, den = (int(x) for x in fps_str.split("/")) if "/" in fps_str else (int(fps_str), 1)
    fps = round(num / max(den, 1), 2)

    assets_path = Path(args.assets_dir).expanduser().resolve()
    local_assets = scan_local_assets(assets_path)

    with tempfile.TemporaryDirectory() as tmpdir:
        mic_wav = os.path.join(tmpdir, "mic_16k.wav")
        print(f"[1/3] Extracting microphone track (audio stream {args.mic_track})...")
        extract_mic_wav(video_abs, args.mic_track, mic_wav)

        print("[2/3] Analyzing silences and vocal energy peaks...")
        windows = compute_window_rms_db(mic_wav, window_sec=0.25)
        silences, peaks = detect_silences_and_peaks(windows, args.silence_db, args.min_silence, args.peak_db)

        print(f"[3/3] Transcribing mic track with faster-whisper ({args.model}, {args.language})...")
        segments = transcribe_mic(mic_wav, args.model, args.language, args.device)

    for seg in segments:
        avg_db, max_db = segment_db_stats(windows, seg["start"], seg["end"])
        seg["avg_db"] = avg_db
        seg["peak_db"] = max_db

    total_silence = round(sum(s["dur"] for s in silences), 2)
    payload = {
        "source_video": video_abs,
        "assets_dir": str(assets_path),
        "duration": duration,
        "width": width,
        "height": height,
        "fps": fps,
        "mic_track": args.mic_track,
        "game_track": args.game_track,
        "available_assets": local_assets,
        "dead_air_summary": {
            "silence_gaps_count": len(silences),
            "total_silence_sec": total_silence,
            "estimated_speech_sec": round(max(0.0, duration - total_silence), 2),
        },
        "silences": silences,
        "energy_peaks": peaks,
        "segments": segments,
    }

    out_path = Path(args.out).expanduser().resolve()
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    from intel_view import write_summary
    transcript = write_summary(payload, out_path)

    print(f"\nDone! Saved: {out_path}")
    print(f"Compact transcript for planning: {transcript}")
    print(f"Duration: {duration}s | Cuttable silence: {total_silence}s | Peaks: {len(peaks)}")
    print(f"Local assets detected -> SFX: {len(local_assets['sfx'])}, Memes: {len(local_assets['memes'])}")


if __name__ == "__main__":
    main()
