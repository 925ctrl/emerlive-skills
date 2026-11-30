#!/usr/bin/env python3
"""Write the user's manual CapCut edits back into edit_plan.json, so the next build recreates them.

Used by /sync-edition. Reads the CapCut draft (never writes inside the CapCut folder) and reconciles
it with the plan that built it:

- cuts (video_main): order, trims, splits, removals, added source moments, speed, framing
  (scale / pan), transitions, mic and game volume
- zooms: kept as plan zooms when the draft still matches what the builder generates; otherwise the
  cut's keyframes are captured raw (`cuts[].keyframes`, source-time anchored) and replace them
- overlays, memes and B-roll: removed, moved, retimed, resized, repositioned, duplicated
- music / SFX: removed, moved, volume
- subtitles: text, timing, style, size and height; anchored to cut + source_time so they follow
  later cut changes (`subtitle_settings.edited_in_capcut` stops make_subtitles.py overwriting them)

What the plan cannot express (CapCut effects, filters, stickers, manual tracks, foreign media on the
main track) is listed under `not_recreated`.

Usage:
    python draft_to_plan.py --plan edit_plan.json                 # dry run: report only
    python draft_to_plan.py --plan edit_plan.json --write         # snapshot the plan, then update it
    python draft_to_plan.py --plan edit_plan.json --draft My_Edit_v3 --out sync_plan.json
"""

import argparse
import copy
import json
import shutil
import sys
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_capcut_draft import (  # noqa: E402
    AUDIO_LAYERS, FORMATS, SCALE_KEYFRAMES, SUBTITLE_COLORS, SUBTITLE_Y, TRANSITIONS, US, apply_rage_shake,
    apply_layout_keyframes, apply_zoom_keyframes, default_capcut_draft_dir, fit_scale, layout_cuts, layout_spans,
    layout_windows, load_sources, make_time_resolver, outside_spans, position_xy, resolve_path, to_us,
)
from read_capcut_draft import draft_files, find_draft, text_style  # noqa: E402

TRANSITION_NAMES = {v: k for k, v in TRANSITIONS.items()}
T_TOL = 0.02          # seconds: smaller timing differences are CapCut rounding, not edits
KF_T_TOL = 2_000      # µs
V_TOL = 2e-3


def r3(x: float) -> float:
    return round(float(x), 3)


def clock(t: float) -> str:
    m, s = divmod(max(0.0, t), 60)
    return f"{int(m)}:{s:04.1f}"


class Recorder:
    """Stands in for a pycapcut segment to capture the keyframes the builder would write."""

    def __init__(self) -> None:
        self.kf: Dict[str, List[Tuple[int, float]]] = {}

    def add_keyframe(self, prop: Any, t_us: int, val: float) -> "Recorder":
        lst = self.kf.setdefault(prop.value, [])
        lst[:] = [p for p in lst if p[0] != t_us] + [(t_us, float(val))]  # same time replaces, like pycapcut
        return self


def kf_of(seg: Dict[str, Any]) -> Dict[str, List[Tuple[int, float]]]:
    return {k["property_type"]: sorted((int(x["time_offset"]), float(x["values"][0])) for x in k.get("keyframe_list", []))
            for k in seg.get("common_keyframes") or [] if k.get("keyframe_list")}


def same_kf(a: Dict[str, List[Tuple[int, float]]], b: Dict[str, List[Tuple[int, float]]]) -> bool:
    a = {k: sorted(v) for k, v in a.items() if v}
    b = {k: sorted(v) for k, v in b.items() if v}
    if a.keys() != b.keys():
        return False
    for k in a:
        if len(a[k]) != len(b[k]):
            return False
        for (ta, va), (tb, vb) in zip(a[k], b[k]):
            if abs(ta - tb) > KF_T_TOL or abs(va - vb) > V_TOL * max(1.0, abs(va)):
                return False
    return True


class Sync:
    def __init__(self, plan: Dict[str, Any], plan_dir: Path, draft: Dict[str, Any]) -> None:
        import pycapcut as cc
        self.cc = cc
        self.plan = plan
        self.plan_dir = plan_dir
        self.d = draft
        self.new = copy.deepcopy(plan)
        self.changes: List[str] = []
        self.not_recreated: List[str] = []
        self.W, self.H = FORMATS.get(plan.get("format", "16:9"), (1920, 1080))
        mats = draft.get("materials", {})
        self.mat = {m.get("id"): (kind, m) for kind, lst in mats.items() if isinstance(lst, list)
                    for m in lst if isinstance(m, dict)}
        self.tracks: Dict[str, List[Dict[str, Any]]] = {}
        self.manual_tracks: List[Dict[str, Any]] = []
        for t in draft.get("tracks", []):
            segs = sorted(t.get("segments", []), key=lambda s: s["target_timerange"]["start"])
            if t.get("name") in self.tracks or not t.get("name"):
                self.manual_tracks.append(t)
            else:
                self.tracks[t["name"]] = segs
        self.sources = load_sources(plan, plan_dir, None)
        self.old_layout = layout_cuts(plan.get("cuts", []))
        self.old_resolve = make_time_resolver(self.old_layout)

    # ---------- helpers ----------
    def path_of(self, seg: Dict[str, Any]) -> str:
        return (self.mat.get(seg.get("material_id"), (None, {}))[1]).get("path", "")

    def same_file(self, a: str, b: Any) -> bool:
        try:
            return Path(a).resolve() == resolve_path(b, self.plan_dir).resolve()
        except (OSError, TypeError):
            return False

    def rel(self, p: str) -> str:
        try:
            return "./" + str(Path(p).resolve().relative_to(self.plan_dir.resolve()))
        except ValueError:
            return p

    def times(self, seg: Dict[str, Any]) -> Tuple[float, float]:
        tr = seg["target_timerange"]
        return tr["start"] / US, tr["duration"] / US

    def anchor(self, t: float) -> Dict[str, Any]:
        """Output time -> cut + source_time on the NEW layout (falls back to `time`)."""
        t_us = to_us(t)
        for e in self.new_layout:
            if e["start_us"] - 1000 <= t_us < e["start_us"] + e["dur_us"]:
                return {"cut": e["id"], "source_time": r3((e["src_start_us"] + max(0, t_us - e["start_us"]) * e["speed"]) / US)}
        return {"time": r3(t)}

    def set_anchor(self, item: Dict[str, Any], t: float) -> None:
        for k in ("cut", "source_time", "time"):
            item.pop(k, None)
        item.update(self.anchor(t))

    # ---------- cuts ----------
    def sync_cuts(self) -> None:
        segs = self.tracks.get("video_main", [])
        cur = []
        for s in segs:
            path = self.path_of(s)
            sid = next((k for k, v in self.sources.items() if self.same_file(path, v["path"])), None)
            if sid is None:
                self.not_recreated.append(f"media '{Path(path).name}' placed on the main track at {clock(self.times(s)[0])}")
                continue
            sr = s["source_timerange"]
            if sr["duration"] <= 50_000:  # empty leftover, the builder skips these too
                continue
            cur.append({"seg": s, "sid": sid, "s0": sr["start"] / US, "s1": (sr["start"] + sr["duration"]) / US,
                        "speed": float(s.get("speed", 1.0))})
        old = self.old_layout
        used: Dict[int, int] = {}
        match: List[Optional[int]] = [None] * len(cur)
        for j, c in enumerate(cur):  # pass 1: unchanged
            for i, e in enumerate(old):
                if i not in used and e["source"] == c["sid"] and abs(e["src_start_us"] / US - c["s0"]) <= T_TOL \
                        and abs((e["src_start_us"] + e["src_us"]) / US - c["s1"]) <= T_TOL:
                    used[i] = j
                    match[j] = i
                    break
        for j, c in enumerate(cur):  # pass 2: trimmed / split = most overlap with a cut of the same source
            if match[j] is not None:
                continue
            scored = [((i not in used), ov, i) for i, e in enumerate(old) if e["source"] == c["sid"]
                      for ov in [min(c["s1"], (e["src_start_us"] + e["src_us"]) / US) - max(c["s0"], e["src_start_us"] / US)]
                      if ov > 0]
            bi = max(scored)[2] if scored else None
            match[j] = bi
            if bi is not None and bi not in used:
                used[bi] = j

        new_cuts: List[Dict[str, Any]] = []
        origin: List[Optional[int]] = []
        ids = set()
        for j, c in enumerate(cur):
            i = match[j]
            if i is not None:
                base = old[i]["cut"]
                cut = copy.deepcopy(base)
                cid = str(base.get("id", i))
                if cid in ids:  # second half of a split cut
                    k = 2
                    while f"{cid}_{k}" in ids:
                        k += 1
                    cid = f"{cid}_{k}"
                    cut["id"] = cid
                    self.changes.append(f"cut '{base.get('id', i)}' split in CapCut: new part '{cid}' at {clock(self.times(c['seg'])[0])}")
            else:
                k = 1
                while f"capcut_{k}" in ids:
                    k += 1
                cid = f"capcut_{k}"
                cut = {"id": cid, "label": "added in CapCut"}
                if c["sid"] != "main":
                    cut["source"] = c["sid"]
                self.changes.append(f"cut added in CapCut at {clock(self.times(c['seg'])[0])} "
                                    f"(source {c['s0']:.2f}-{c['s1']:.2f}) as '{cid}'")
            ids.add(cid)
            cut.setdefault("id", cid)
            was = (float(cut.get("source_start", -1)), float(cut.get("source_end", -1)), float(cut.get("speed", 1.0)))
            cut["source_start"], cut["source_end"] = r3(c["s0"]), r3(c["s1"])
            if abs(c["speed"] - float(cut.get("speed", 1.0))) > 1e-3:
                cut["speed"] = round(c["speed"], 3)
            if i is not None and (abs(was[0] - c["s0"]) > T_TOL or abs(was[1] - c["s1"]) > T_TOL):
                self.changes.append(f"cut '{cid}' trimmed: source {was[0]:.2f}-{was[1]:.2f} -> {c['s0']:.2f}-{c['s1']:.2f}")
            if i is not None and abs(was[2] - c["speed"]) > 1e-3:
                self.changes.append(f"cut '{cid}' speed {was[2]:g}x -> {c['speed']:g}x")
            new_cuts.append(cut)
            origin.append(i)
        for i, e in enumerate(old):
            if i not in used:
                self.changes.append(f"cut '{e['id']}' removed ({(e['src_start_us']) / US:.2f}-{(e['src_start_us'] + e['src_us']) / US:.2f}"
                                    f"{', ' + e['cut']['label'] if e['cut'].get('label') else ''})")
        if [o for o in origin if o is not None] != sorted(o for o in origin if o is not None):
            self.changes.append("cut order changed")

        # Zooms of a split cut go to the part that contains them.
        for j, cut in enumerate(new_cuts):
            zs = []
            for z in cut.get("zooms", []):
                st = z.get("source_time")
                if st is None or cut["source_start"] - 1e-3 <= float(st) < cut["source_end"]:
                    zs.append(z)
            if zs:
                cut["zooms"] = zs
            else:
                cut.pop("zooms", None)
        self.new["cuts"] = new_cuts
        self.new_layout = layout_cuts(new_cuts)
        self.new_resolve = make_time_resolver(self.new_layout)
        self.cur_cuts = cur
        self.cut_origin = origin

    def sync_cut_details(self) -> None:
        """Framing, keyframes, transitions and volume of each main cut."""
        cc = self.cc
        fit_default = self.plan.get("fit", "fill")
        shakes = [m for m in self.new.get("memes", []) if m.get("type") == "rage_shake"]
        mic_default = float(self.plan.get("mic_volume", 1.0))
        game_default = float(self.plan.get("game_volume", 0.65))
        audio = {k: {s["target_timerange"]["start"]: s for s in self.tracks.get(f"audio_{k}", [])} for k in ("mic", "game")}
        sfx_times = [(self.new_resolve(s), s) for s in self.new.get("sfx", []) if self._resolvable(s)]
        n = len(self.new_layout)
        windows = layout_windows([lay for lay in self.new.get("layouts", []) if self._resolvable(lay)],
                                 self.new_resolve, self.plan.get("format", "16:9"))
        for idx, (e, c) in enumerate(zip(self.new_layout, self.cur_cuts)):
            cut, seg = e["cut"], c["seg"]
            cid = e["id"]
            mat = self.mat.get(seg.get("material_id"), (None, {}))[1]
            fit = fit_scale(mat.get("width"), mat.get("height"), self.W, self.H, cut.get("fit", fit_default))
            clip = seg.get("clip") or {}
            # framing
            sc = float((clip.get("scale") or {}).get("x", fit)) / fit if fit else 1.0
            if abs(sc - float(cut.get("scale", 1.0))) > V_TOL:
                self.changes.append(f"cut '{cid}' framing scale {float(cut.get('scale', 1.0)):.2f} -> {sc:.2f}")
                cut["scale"] = r3(sc)
            tf = clip.get("transform") or {}
            for axis, key in (("x", "pan_x"), ("y", "pan_y")):
                v = float(tf.get(axis, 0.0))
                if abs(v - float(cut.get(key, 0.0))) > V_TOL:
                    self.changes.append(f"cut '{cid}' {key} {float(cut.get(key, 0.0)):.3f} -> {v:.3f}")
                    cut[key] = r3(v)
            base = fit * float(cut.get("scale", 1.0))
            # keyframes: does the draft still match what the plan generates?
            rec = Recorder()
            dur_s, src0, speed = e["dur_us"] / US, e["src_start_us"] / US, e["speed"]
            start_s = e["start_us"] / US
            if cut.get("keyframes"):
                from build_capcut_draft import apply_raw_keyframes
                apply_raw_keyframes(cc, rec, cut["keyframes"], base)
            else:
                zooms = []
                for z in cut.get("zooms", []):
                    z = dict(z)
                    if "source_time" in z:
                        z["offset"] = (to_us(z["source_time"]) - e["src_start_us"]) / speed / US
                    zooms.append(z)
                # same filtering as the builder, so layout moves are not mistaken for manual edits
                spans = layout_spans(windows, start_s, dur_s)
                zooms = outside_spans(zooms, spans, lambda z: float(z.get("offset", 0.0)),
                                      lambda z: float(z.get("duration", 0.8)), f"cut '{cid}' zoom")
                base_pos = (float(cut.get("pan_x", 0.0)), float(cut.get("pan_y", 0.0)))
                if zooms:
                    apply_zoom_keyframes(cc, rec, zooms, base, dur_s, base_pos, src0, speed)
                if spans:
                    apply_layout_keyframes(cc, rec, spans, base, base_pos, dur_s, src0, speed)
                cut_shakes = [(self.new_resolve(rs), rs) for rs in shakes if self._resolvable(rs)]
                cut_shakes = outside_spans([p for p in cut_shakes if start_s <= p[0] < start_s + dur_s], spans,
                                           lambda p: p[0] - start_s, lambda p: float(p[1].get("duration", 0.5)),
                                           f"cut '{cid}' rage_shake")
                for t, rs in cut_shakes:
                    apply_rage_shake(cc, rec, t - start_s, float(rs.get("duration", 0.5)),
                                     rs.get("intensity", "high"), dur_s, src0, speed)
            actual = kf_of(seg)
            if not same_kf(rec.kf, actual):
                cut["keyframes"] = self.capture_keyframes(actual, base, seg)
                had = len(cut.pop("zooms", []) or [])
                desc = ", ".join(f"{k}: {len(v)}" for k, v in cut["keyframes"].items()) or "none"
                self.changes.append(f"cut '{cid}' zoom/keyframes edited in CapCut ({desc} keyframes"
                                    f"{f'; replaces {had} planned zoom(s)' if had else ''})")
            # transitions
            tr_name, tr_dur = None, None
            for ref in seg.get("extra_material_refs") or []:
                kind, m = self.mat.get(ref, (None, {}))
                if kind == "transitions":
                    tr_name = TRANSITION_NAMES.get(m.get("name"), m.get("name"))
                    tr_dur = r3(float(m.get("duration", 0)) / US)
            if idx < n - 1:
                if tr_name != cut.get("transition"):
                    self.changes.append(f"cut '{cid}' transition {cut.get('transition') or 'none'} -> {tr_name or 'none'}")
                    if tr_name:
                        cut["transition"] = tr_name
                    else:
                        cut.pop("transition", None)
                        cut.pop("transition_duration", None)
                if tr_name and tr_dur and abs(tr_dur - float(cut.get("transition_duration", 0.5))) > T_TOL:
                    cut["transition_duration"] = tr_dur
            # volume
            src = self.sources.get(e["source"], {})
            cut_vol = float(cut.get("volume", 1.0))
            mic = audio["mic"].get(e["start_us"])
            game = audio["game"].get(e["start_us"])
            if mic is None and game is None:
                v = float(seg.get("volume", 1.0))
                if abs(v - cut_vol) > V_TOL:
                    self.changes.append(f"cut '{cid}' volume {cut_vol:.2f} -> {v:.2f}")
                    cut["volume"] = r3(v)
            for kind, a, dflt in (("mic", mic, mic_default), ("game", game, game_default)):
                if a is None:
                    continue
                expected = float(cut.get(f"{kind}_volume", float(src.get(f"{kind}_volume", dflt)) * cut_vol))
                if kind == "game" and f"game_volume" not in cut:
                    for t, sfx in sfx_times:
                        if start_s <= t < start_s + dur_s and "duck_game_to" in sfx:
                            expected = min(expected, float(sfx["duck_game_to"]))
                v = float(a.get("volume", 1.0))
                if abs(v - expected) > V_TOL:
                    self.changes.append(f"cut '{cid}' {kind} volume {expected:.2f} -> {v:.2f}")
                    cut[f"{kind}_volume"] = r3(v)
        main_starts = {c["seg"]["target_timerange"]["start"] for c in self.cur_cuts}
        for kind in ("mic", "game"):
            extra = [s for s in self.tracks.get(f"audio_{kind}", []) if s["target_timerange"]["start"] not in main_starts]
            if extra:
                self.not_recreated.append(f"{len(extra)} {kind} audio clip(s) moved off their video cut")

    def capture_keyframes(self, actual: Dict[str, List[Tuple[int, float]]], base: float,
                          seg: Dict[str, Any]) -> Dict[str, List[List[float]]]:
        names = {p.value: p.name for p in self.cc.KeyframeProperty}
        out: Dict[str, List[List[float]]] = {}
        uniform = (seg.get("uniform_scale") or {}).get("on", True)
        sx, sy = actual.get("KFTypeScaleX"), actual.get("KFTypeScaleY")
        if sx and (not sy and uniform or sy and same_kf({"s": sx}, {"s": sy})):
            out["scale"] = [[r3(t / US), round(v / base, 4)] for t, v in sx]
            actual = {k: v for k, v in actual.items() if k not in ("KFTypeScaleX", "KFTypeScaleY")}
        for prop, pts in actual.items():
            name = names.get(prop)
            if name is None:
                self.not_recreated.append(f"keyframes of type {prop}")
                continue
            div = base if name in SCALE_KEYFRAMES else 1.0
            out[name] = [[r3(t / US), round(v / div, 4)] for t, v in pts]
        return out

    def _resolvable(self, item: Dict[str, Any]) -> bool:
        return "time" in item or str(item.get("cut")) in {e["id"] for e in self.new_layout}

    # ---------- overlays, memes, B-roll, audio beds, SFX ----------
    def sync_items(self) -> None:
        memes, broll = self.new.get("memes", []), self.new.get("broll", [])
        groups = [
            ("video_fx", memes, lambda m: m.get("type") == "animated_overlay", "none", "animated_overlay"),
            ("video_memes", memes, lambda m: m.get("type") in ("meme_card", "fail_freeze", "local_overlay"), "none", None),
            ("video_broll", broll, lambda b: True, "fill", None),
        ]
        keep: Dict[int, bool] = {}
        for track, items, pred, fit_default, add_type in groups:
            self._sync_group(track, items, pred, fit_default, add_type, keep, visual=True)
        self.new["memes"] = [m for i, m in enumerate(memes) if keep.get(id(m), True)]
        self.new["broll"] = [b for i, b in enumerate(broll) if keep.get(id(b), True)]
        audio, sfx = self.new.get("audio", []), self.new.get("sfx", [])
        for kind, track in AUDIO_LAYERS.items():
            self._sync_group(track, audio, lambda a, k=kind: a.get("kind", "music") == k, None, None, keep, visual=False)
        self._sync_group("audio_sfx", sfx, lambda s: True, None, None, keep, visual=False)
        if "audio" in self.new:
            self.new["audio"] = [a for a in audio if keep.get(id(a), True)]
        if "sfx" in self.new:
            self.new["sfx"] = [s for s in sfx if keep.get(id(s), True)]
        # rage_shake / anchored items whose cut disappeared
        for m in list(self.new.get("memes", [])):
            if not self._resolvable(m):
                self.new["memes"].remove(m)
                self.changes.append(f"{m.get('type')} at cut '{m.get('cut')}' removed with its cut")

    def _item_file_match(self, seg_path: str, item: Dict[str, Any]) -> bool:
        if item.get("file") and self.same_file(seg_path, item["file"]):
            return True
        name = Path(seg_path).name
        t = item.get("type")
        if t == "local_overlay" and item.get("file"):
            return name == Path(item["file"]).name
        return (t == "meme_card" and name.startswith("meme_card_")) or (t == "fail_freeze" and name.startswith("fail_freeze_"))

    def _sync_group(self, track: str, items: List[Dict[str, Any]], pred, fit_default: Optional[str],
                    add_type: Optional[str], keep: Dict[int, bool], visual: bool) -> None:
        segs = list(self.tracks.get(track, []))
        cands = [it for it in items if pred(it) and self._resolvable_old(it)]
        free = list(range(len(segs)))
        pairs = []
        for it in sorted(cands, key=self.old_resolve):
            t_old = self.old_resolve(it)
            # visual items pair by file; audio beds and SFX by time
            options = [j for j in free if not visual or self._item_file_match(self.path_of(segs[j]), it)]
            best = min(options, key=lambda j: abs(self.times(segs[j])[0] - t_old), default=None)
            if best is None or (track == "audio_sfx" and abs(self.times(segs[best])[0] - t_old) > 3.0):
                keep[id(it)] = False
                self.changes.append(f"{self._label(it)} at {clock(t_old)} removed")
                continue
            free.remove(best)
            pairs.append((it, segs[best], t_old))
        for it, seg, t_old in pairs:
            t, dur = self.times(seg)
            label = self._label(it)
            if abs(t - self.new_resolve(it)) > T_TOL if self._resolvable(it) else True:
                self.set_anchor(it, t)
                if abs(t - t_old) > T_TOL:
                    self.changes.append(f"{label} moved {clock(t_old)} -> {clock(t)}")
            if it.get("type") != "rage_shake" and abs(dur - float(it.get("duration", dur))) > T_TOL:
                self.changes.append(f"{label} duration {float(it.get('duration', 0)):.2f} -> {dur:.2f} s")
                it["duration"] = r3(dur)
            v = float(seg.get("volume", 0.0))
            default_vol = float(it.get("volume", 0.0 if visual else v))
            if abs(v - default_vol) > V_TOL:
                self.changes.append(f"{label} volume {default_vol:.2f} -> {v:.2f}")
                it["volume"] = r3(v)
            if visual and it.get("type") not in ("fail_freeze",):
                self._sync_placement(it, seg, fit_default, label)
        for j in free:  # added in CapCut
            seg = segs[j]
            t, dur = self.times(seg)
            path = self.path_of(seg)
            if not visual or not path or "_media/" in path:
                self.not_recreated.append(f"{track} clip '{Path(path).name}' added at {clock(t)}")
                continue
            item: Dict[str, Any] = {"file": self.rel(path), "duration": r3(dur)}
            if add_type or track != "video_broll":
                item = {"type": add_type or "animated_overlay", **item}
            self.set_anchor(item, t)
            if seg.get("source_timerange") and seg["source_timerange"].get("start"):
                item["source_start"] = r3(seg["source_timerange"]["start"] / US)
            self._sync_placement(item, seg, fit_default or "none", None)
            (self.new.setdefault("broll", []) if track == "video_broll" else self.new.setdefault("memes", [])).append(item)
            self.changes.append(f"{track.replace('video_', '')} '{Path(path).name}' added at {clock(t)}")

    def _resolvable_old(self, it: Dict[str, Any]) -> bool:
        return "time" in it or str(it.get("cut")) in {e["id"] for e in self.old_layout}

    def _label(self, it: Dict[str, Any]) -> str:
        name = Path(str(it.get("file") or it.get("prompt") or it.get("text") or "")).name
        return f"{it.get('type') or it.get('kind') or 'item'} '{name}'" if name else str(it.get("type") or it.get("kind") or "item")

    def _sync_placement(self, it: Dict[str, Any], seg: Dict[str, Any], fit_default: str, label: Optional[str]) -> None:
        clip = seg.get("clip") or {}
        mat = self.mat.get(seg.get("material_id"), (None, {}))[1]
        if it.get("type") == "meme_card":
            fit, default_scale, default_pos = 1.0, 0.85, "top_center"
        else:
            fit = fit_scale(mat.get("width"), mat.get("height"), self.W, self.H, it.get("fit", fit_default))
            default_scale = 0.75 if it.get("type") == "local_overlay" else 1.0
            default_pos = "center"
        sc = float((clip.get("scale") or {}).get("x", fit)) / fit if fit else 1.0
        if abs(sc - float(it.get("scale", default_scale))) > V_TOL:
            if label:
                self.changes.append(f"{label} scale {float(it.get('scale', default_scale)):.2f} -> {sc:.2f}")
            it["scale"] = r3(sc)
        tf = clip.get("transform") or {}
        x, y = float(tf.get("x", 0.0)), float(tf.get("y", 0.0))
        px, py = position_xy(it.get("position", default_pos))
        if abs(x - px) > V_TOL or abs(y - py) > V_TOL:
            if label:
                self.changes.append(f"{label} moved on screen to x {x:.2f}, y {y:.2f}")
            it["position"] = [r3(x), r3(y)]

    # ---------- subtitles ----------
    def sync_subtitles(self) -> None:
        segs = self.tracks.get("subs_dynamic")
        if segs is None:
            if self.plan.get("subtitles"):
                self.changes.append(f"all {len(self.plan['subtitles'])} subtitles removed")
                self.new["subtitles"] = []
            return
        st = self.new.setdefault("subtitle_settings", {})
        fmt = self.plan.get("format", "16:9")
        sizes = {"normal": 6.5, "emphasis": 7.8, "reaction": 9.0} if fmt == "16:9" else {"normal": 8.0, "emphasis": 9.5, "reaction": 11.0}
        colors = {k: v.upper() for k, v in {**SUBTITLE_COLORS, **st.get("colors", {})}.items()}

        def rgb(h: str) -> Tuple[int, ...]:
            h = h.lstrip("#")
            return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

        subs, ratios, ys, odd = [], [], [], 0
        for s in segs:
            kind, m = self.mat.get(s.get("material_id"), (None, {}))
            if kind != "texts":
                continue
            text, style = text_style(m, s.get("clip") or {})
            col = (style.get("color") or "#FFFFFF").upper()
            name = min(colors, key=lambda k: sum((a - b) ** 2 for a, b in zip(rgb(colors[k]), rgb(col))))
            if sum((a - b) ** 2 for a, b in zip(rgb(colors[name]), rgb(col))) > 30 ** 2:
                odd += 1
            if style.get("size"):
                ratios.append(float(style["size"]) / sizes[name])
            ys.append(float(style.get("pos_y") or 0.0))
            t, dur = self.times(s)
            sub = {"text": text, "style": name, "duration": r3(dur)}
            sub.update(self.anchor(t))
            if "time" in sub:
                sub = {"start": r3(t), "end": r3(t + dur), "text": text, "style": name}
            subs.append(sub)
        old_texts = [x.get("text") for x in self.plan.get("subtitles", [])]
        new_texts = [x["text"] for x in subs]
        if old_texts != new_texts:
            import difflib
            sm = difflib.SequenceMatcher(a=old_texts, b=new_texts, autojunk=False)
            for op, i1, i2, j1, j2 in sm.get_opcodes():
                if op == "equal":
                    continue
                t = self.times(segs[j1])[0] if j1 < len(segs) else None
                where = f" at {clock(t)}" if t is not None else ""
                self.changes.append(f"subtitles {op}{where}: {old_texts[i1:i2]} -> {new_texts[j1:j2]}")
        else:
            old_t = [round(float(x["start"]), 2) for x in self.plan.get("subtitles", []) if "start" in x]
            if old_t and old_t != [round(self.times(s)[0], 2) for s in segs][:len(old_t)]:
                self.changes.append("subtitle timings adjusted")
        if odd:
            self.not_recreated.append(f"{odd} subtitle(s) with a custom color (mapped to the nearest style)")
        if ratios:
            med = sorted(ratios)[len(ratios) // 2]
            if abs(med - float(st.get("size", 1.0))) > 0.02:
                self.changes.append(f"subtitle size x{float(st.get('size', 1.0)):.2f} -> x{med:.2f}")
                st["size"] = round(med, 2)
        if ys:
            y = sorted(ys)[len(ys) // 2]
            if abs(y - float(st.get("y", SUBTITLE_Y.get(fmt, -0.72)))) > V_TOL:
                self.changes.append(f"subtitle height {float(st.get('y', SUBTITLE_Y.get(fmt, -0.72))):.2f} -> {y:.2f}")
                st["y"] = r3(y)
        self.new["subtitles"] = subs
        if subs:
            st["edited_in_capcut"] = True

    # ---------- what the plan cannot hold ----------
    def sync_unsupported(self) -> None:
        for t in self.manual_tracks:
            self.not_recreated.append(f"manual {t.get('type')} track with {len(t.get('segments', []))} clip(s)")
        for name in ("video_layout", "video_matte"):  # rebuilt from `layouts[]`; edits there are not read back
            if name in self.tracks:
                self.not_recreated.append(f"track '{name}': manual changes are not synced (edit `layouts` in the plan)")
        known = {"video_main", "video_layout", "video_matte", "video_broll", "video_memes", "video_fx",
                 "audio_mic", "audio_game", "audio_sfx",
                 "subs_dynamic", "meme_captions", *AUDIO_LAYERS.values()}
        for name in self.tracks:
            if name not in known:
                self.not_recreated.append(f"track '{name}' ({len(self.tracks[name])} clip(s))")
        mats = self.d.get("materials", {})
        for k in ("video_effects", "effects", "filters", "stickers", "text_templates"):
            for m in mats.get(k, []) or []:
                if isinstance(m, dict):
                    self.not_recreated.append(f"{k[:-1].replace('_', ' ')} '{m.get('name') or m.get('type')}'")

    def run(self) -> Dict[str, Any]:
        self.sync_cuts()
        self.sync_items()
        self.sync_cut_details()
        self.sync_subtitles()
        self.sync_unsupported()
        return {"changes": self.changes, "not_recreated": sorted(set(self.not_recreated))}


def main() -> None:
    ap = argparse.ArgumentParser(description="Write manual CapCut edits back into edit_plan.json.")
    ap.add_argument("--plan", required=True)
    ap.add_argument("--draft", help="Draft name or folder (default: latest _vN of the plan's project_name)")
    ap.add_argument("--draft-dir", help="CapCut drafts folder (auto-detected if omitted)")
    ap.add_argument("--write", action="store_true", help="Snapshot the plan to plans/ and write the synced plan")
    ap.add_argument("--out", help="Also save the report JSON here")
    args = ap.parse_args()

    plan_path = Path(args.plan).expanduser().resolve()
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    drafts_dir = Path(args.draft_dir).expanduser() if args.draft_dir else default_capcut_draft_dir()
    draft = find_draft(args.draft or plan.get("project_name", ""), drafts_dir)
    current, _ = draft_files(draft)
    sync = Sync(plan, plan_path.parent, json.loads(current.read_text(encoding="utf-8")))
    report = {"draft": draft.name, "read_from": current.name, **sync.run()}
    if args.write and report["changes"]:
        snap_dir = plan_path.parent / "plans"
        snap_dir.mkdir(exist_ok=True)
        snap = snap_dir / f"{plan_path.stem}.before_sync_{draft.name}.json"
        shutil.copy2(plan_path, snap)
        sync.new.setdefault("sync", {}).update({"from_draft": draft.name, "date": date.today().isoformat()})
        plan_path.write_text(json.dumps(sync.new, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        report["written"] = str(plan_path)
        report["snapshot"] = str(snap)
    text = json.dumps(report, ensure_ascii=False, indent=1)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
