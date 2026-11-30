#!/usr/bin/env python3
"""
Footage look board and subject cutouts, the inputs for on-style HyperFrames effects.

Subcommands:
    look    Sample frames, measure the real palette and write a look board
            (frames + swatches with hex codes). Prints the palette as JSON.
    grid    Write one frame with a labelled 10% grid, to read a subject box off it.
            Draws --box (green) and --exclude (red) when given, to check them.
    cutout  Cut a subject (character, enemy, item, streamer) out of one frame:
            trimmed transparent PNG, the raw crop, and a check sheet over
            magenta, dark and white plates. Prints metrics and warnings as JSON.
    palette Brand colors of a logo or image (transparent pixels ignored), with
            suggested roles (primary, accent, panel, ink, light). Prints JSON.

Boxes are frame fractions "x,y,w,h" (0-1), e.g. a facecam bottom-left: 0,0.72,0.22,0.28.

Models (cutout --model):
    human    `npx hyperframes remove-background` (u2net_human_seg). People, facecam,
             humanoid characters.
    general  rembg isnet-general-use. Creatures, monsters, 3D characters, vehicles, items.
    anime    rembg isnet-anime. 2D, cel-shaded, anime, cartoon and pixel-art characters.

Requirements:
    - ffmpeg & ffprobe in PATH, pip install pillow
    - human: Node (npx hyperframes)
    - general/anime: pip install "rembg[cpu]" (first use downloads a ~170 MB model to ~/.u2net)

Examples:
    python visuals.py look --video gameplay.mp4 --exclude 0,0.72,0.22,0.28 --out fx/look
    python visuals.py grid --video gameplay.mp4 --time 417 --name darunia --out fx/cast
    python visuals.py cutout --video gameplay.mp4 --time 417 --box 0.08,0,0.84,0.86 \\
        --exclude 0,0.72,0.22,0.28 --model human --name darunia --out fx/cast
"""

import argparse
import colorsys
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("Error: Pillow is required. Run: pip install pillow")

Box = Tuple[float, float, float, float]
REMBG_MODELS = {"general": "isnet-general-use", "anime": "isnet-anime"}
PLATES = [(255, 0, 255), (20, 20, 32), (255, 255, 255)]


# ---------------------------------------------------------------- helpers

def run(cmd: List[str]) -> str:
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        sys.exit(f"Error running {cmd[0]}: {res.stderr.strip()[-600:]}")
    return res.stdout


def probe_duration(video: Path) -> float:
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)])
    return float(out.strip())


def grab_frame(video: Path, t: float, out_png: Path, width: Optional[int] = None) -> Image.Image:
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1"]
    if width:
        cmd += ["-vf", f"scale={width}:-2"]
    run(cmd + [str(out_png)])
    if not out_png.is_file():
        sys.exit(f"Error: no frame at {t:.2f}s in {video}")
    return Image.open(out_png).convert("RGB")


def parse_box(text: str) -> Box:
    try:
        x, y, w, h = (float(v) for v in text.split(","))
    except ValueError:
        sys.exit(f"Error: box must be 'x,y,w,h' fractions, got '{text}'")
    if not (0 <= x < 1 and 0 <= y < 1 and 0 < w <= 1 - x + 1e-6 and 0 < h <= 1 - y + 1e-6):
        sys.exit(f"Error: box '{text}' must lie inside the frame (fractions 0-1)")
    return (x, y, w, h)


def box_px(box: Box, size: Tuple[int, int]) -> Tuple[int, int, int, int]:
    """Fractions -> pixel (left, top, right, bottom)."""
    W, H = size
    x, y, w, h = box
    return (round(x * W), round(y * H), min(W, round((x + w) * W)), min(H, round((y + h) * H)))


def font(size: int) -> Any:
    try:
        return ImageFont.load_default(size=size)  # Pillow >= 10.1
    except TypeError:
        return ImageFont.load_default()


def hex_of(rgb: Sequence[int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(*rgb[:3])


def exclude_mask(size: Tuple[int, int], excludes: List[Box]) -> Image.Image:
    """L mask: 255 = keep, 0 = excluded."""
    mask = Image.new("L", size, 255)
    draw = ImageDraw.Draw(mask)
    for b in excludes:
        l, t, r, btm = box_px(b, size)
        draw.rectangle([l, t, r - 1, btm - 1], fill=0)
    return mask


def emit(data: Dict[str, Any]) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False))


# ---------------------------------------------------------------- look

def quantize(pixels: List[Tuple[int, int, int]], colors: int) -> List[Tuple[Tuple[int, int, int], float]]:
    """Median-cut palette of a pixel list -> [(rgb, share)], largest share first."""
    strip = Image.new("RGB", (len(pixels), 1))
    strip.putdata(pixels)
    method = getattr(getattr(Image, "Quantize", Image), "MEDIANCUT")
    q = strip.quantize(colors=colors, method=method)
    pal = q.getpalette()
    total = float(len(pixels))
    found = [((pal[i * 3], pal[i * 3 + 1], pal[i * 3 + 2]), n / total) for n, i in q.getcolors(colors) or []]
    return sorted(found, key=lambda c: -c[1])


def pick_accents(pixels: List[Tuple[int, int, int]], n: int = 5, bins: int = 24) -> List[Tuple[Tuple[int, int, int], float]]:
    """Small but vivid colors (UI highlights, hit sparks, loot, glows) that a palette average swallows.

    Hue histogram of bright, saturated pixels only. Each hue bin covering >= 0.1% of the screen
    gives the mean of its most vivid half; bins are taken largest first, skipping colors that
    are close to one already picked. Returns [(rgb, share)].
    """
    groups: List[List[Tuple[float, Tuple[int, int, int]]]] = [[] for _ in range(bins)]
    for p in pixels:
        h, s, v = colorsys.rgb_to_hsv(p[0] / 255, p[1] / 255, p[2] / 255)
        if s >= 0.35 and v >= 0.7:
            groups[int(h * bins) % bins].append((s * v, p))
    total = float(len(pixels))
    accents: List[Tuple[Tuple[int, int, int], float]] = []
    for g in sorted(groups, key=len, reverse=True):
        if len(g) / total < 0.001 or len(accents) == n:
            break
        top = sorted(g, reverse=True)[: max(1, len(g) // 2)]
        rgb = tuple(round(sum(p[k] for _, p in top) / len(top)) for k in range(3))
        if all(sum((a - b) ** 2 for a, b in zip(rgb, other)) ** 0.5 >= 60 for other, _ in accents):
            accents.append((rgb, len(g) / total))
    return accents


def cmd_look(args: argparse.Namespace) -> None:
    video = Path(args.video).expanduser().resolve()
    out_dir = Path(args.out).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    excludes = [parse_box(b) for b in args.exclude]
    if args.times:
        times = [float(t) for t in args.times.split(",")]
    else:
        dur = probe_duration(video)
        n = max(2, args.count)
        times = [dur * (0.05 + 0.9 * i / (n - 1)) for i in range(n)]

    frames: List[Image.Image] = []
    pixels: List[Tuple[int, int, int]] = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, t in enumerate(times):
            im = grab_frame(video, t, Path(tmp) / f"f{i}.png", width=480)
            frames.append(im)
            keep = exclude_mask(im.size, excludes).getdata()
            data = im.getdata()
            pixels.extend(p for j, (p, k) in enumerate(zip(data, keep)) if k and j % 2 == 0)
    if not pixels:
        sys.exit("Error: the exclude boxes cover every pixel.")

    palette = quantize(pixels, args.colors)
    accents = pick_accents(pixels)
    lum = [0.2126 * r + 0.7152 * g + 0.0722 * b for r, g, b in pixels[::7]]
    mean_l = sum(lum) / len(lum) / 255
    contrast = (sum((v / 255 - mean_l) ** 2 for v in lum) / len(lum)) ** 0.5
    sat = sum(colorsys.rgb_to_hsv(*(c / 255 for c in p))[1] for p in pixels[::7]) / len(lum)

    # Board: frames in a 4-wide grid (excluded areas dimmed), then palette and accent swatches.
    cols, fw = 4, 480
    fh = frames[0].height
    rows = (len(frames) + cols - 1) // cols
    sw_h = 120
    board = Image.new("RGB", (cols * fw, rows * fh + 2 * (sw_h + 40)), (12, 12, 16))
    draw = ImageDraw.Draw(board)
    for i, im in enumerate(frames):
        tile = im.copy()
        dim = Image.new("RGB", tile.size, (0, 0, 0))
        tile = Image.composite(tile, Image.blend(tile, dim, 0.75), exclude_mask(tile.size, excludes))
        x, y = (i % cols) * fw, (i // cols) * fh
        board.paste(tile, (x, y))
        draw.text((x + 8, y + 6), f"{times[i]:.1f}s", fill=(255, 255, 255), font=font(18), stroke_width=2, stroke_fill=(0, 0, 0))

    def swatches(row_y: int, title: str, items: List[Tuple[Tuple[int, int, int], str]]) -> None:
        draw.text((10, row_y + 8), title, fill=(220, 220, 220), font=font(20))
        w = board.width // max(len(items), 1)
        for k, (rgb, label) in enumerate(items):
            x0, y0 = k * w, row_y + 40
            draw.rectangle([x0, y0, x0 + w - 4, y0 + sw_h - 4], fill=rgb)
            ink = (0, 0, 0) if sum(rgb) > 382 else (255, 255, 255)
            draw.text((x0 + 10, y0 + 10), label, fill=ink, font=font(22))

    base_y = rows * fh
    swatches(base_y, "Palette (share of screen)", [(rgb, f"{hex_of(rgb)}\n{share * 100:.0f}%") for rgb, share in palette])
    swatches(base_y + sw_h + 40, "Accents (small, vivid: UI, sparks, loot, glows)",
             [(rgb, f"{hex_of(rgb)}\n{share * 100:.1f}%") for rgb, share in accents])
    board_path = out_dir / "look_board.jpg"
    board.save(board_path, quality=90)

    emit({
        "board": str(board_path),
        "frames": [round(t, 2) for t in times],
        "palette": [{"hex": hex_of(rgb), "share": round(share, 3)} for rgb, share in palette],
        "accents": [{"hex": hex_of(rgb), "share": round(share, 4)} for rgb, share in accents],
        "luminance": round(mean_l, 3),
        "contrast": round(contrast, 3),
        "saturation": round(sat, 3),
    })


# ---------------------------------------------------------------- grid

def cmd_grid(args: argparse.Namespace) -> None:
    video = Path(args.video).expanduser().resolve()
    out_dir = Path(args.out).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        im = grab_frame(video, args.time, Path(tmp) / "f.png", width=1280)
    draw = ImageDraw.Draw(im, "RGBA")
    W, H = im.size
    for k in range(1, 10):
        x, y = W * k / 10, H * k / 10
        draw.line([(x, 0), (x, H)], fill=(255, 255, 0, 150), width=1)
        draw.line([(0, y), (W, y)], fill=(255, 255, 0, 150), width=1)
        draw.text((x + 3, 3), f".{k}", fill=(255, 255, 0), font=font(16), stroke_width=2, stroke_fill=(0, 0, 0))
        draw.text((3, y + 3), f".{k}", fill=(255, 255, 0), font=font(16), stroke_width=2, stroke_fill=(0, 0, 0))
    for b in args.exclude:
        l, t, r, btm = box_px(parse_box(b), (W, H))
        draw.rectangle([l, t, r - 1, btm - 1], fill=(255, 0, 0, 70), outline=(255, 40, 40, 255), width=3)
    if args.box:
        l, t, r, btm = box_px(parse_box(args.box), (W, H))
        draw.rectangle([l, t, r - 1, btm - 1], outline=(0, 255, 90, 255), width=4)
    path = out_dir / f"{args.name}_grid.jpg"
    im.save(path, quality=90)
    emit({"grid": str(path), "time": args.time})


# ---------------------------------------------------------------- cutout

def segment(crop_png: Path, model: str, tmp: Path) -> Image.Image:
    # CPU on purpose: one frame takes seconds, while a CoreML/Neural Engine compile can
    # stall for many minutes and blocks every other CoreML job until it finishes.
    if model == "human":
        out = tmp / "seg.png"
        run(["npx", "--yes", "hyperframes", "remove-background", str(crop_png), "-o", str(out),
             "--device", "cpu", "--json"])
        return Image.open(out).convert("RGBA")
    try:
        from rembg import new_session, remove
    except ImportError:
        sys.exit('Error: --model general/anime needs rembg. Run: pip install "rembg[cpu]" '
                 "(or use --model human for people and humanoid characters).")
    session = new_session(REMBG_MODELS[model], providers=["CPUExecutionProvider"])
    return remove(Image.open(crop_png).convert("RGB"), session=session).convert("RGBA")


def harden(alpha: Image.Image, lo: int = 48, hi: int = 200) -> Image.Image:
    """Levels on alpha: makes a half-transparent body solid while keeping a soft edge."""
    return alpha.point(lambda a: 0 if a <= lo else 255 if a >= hi else round((a - lo) * 255 / (hi - lo)))


def touched_sides(alpha: Image.Image, margin: int = 2, min_px: int = 6) -> List[str]:
    W, H = alpha.size
    solid = alpha.point(lambda a: 255 if a > 128 else 0)
    regions = {
        "left": (0, 0, margin, H), "right": (W - margin, 0, W, H),
        "top": (0, 0, W, margin), "bottom": (0, H - margin, W, H),
    }
    sides = []
    for side, rect in regions.items():
        hist = solid.crop(rect).histogram()
        if hist[255] >= min_px:
            sides.append(side)
    return sides


def cmd_cutout(args: argparse.Namespace) -> None:
    video = Path(args.video).expanduser().resolve()
    out_dir = Path(args.out).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    box = parse_box(args.box)
    excludes = [parse_box(b) for b in args.exclude]

    with tempfile.TemporaryDirectory() as tmp_s:
        tmp = Path(tmp_s)
        frame = grab_frame(video, args.time, tmp / "frame.png")
        l, t, r, b = box_px(box, frame.size)
        crop = frame.crop((l, t, r, b))
        crop_path = out_dir / f"{args.name}_crop.png"
        crop.save(crop_path)
        cut = segment(crop_path, args.model, tmp)

    if cut.size != crop.size:
        cut = cut.resize(crop.size)
    alpha = cut.getchannel("A")
    # Excludes are frame fractions: shift them into crop space and clear them.
    keep = exclude_mask(frame.size, excludes).crop((l, t, r, b))
    alpha = Image.composite(alpha, Image.new("L", crop.size, 0), keep)
    if args.harden:
        alpha = harden(alpha)
    cut.putalpha(alpha)

    sides = touched_sides(alpha)
    frame_edges = {"left": l == 0, "top": t == 0, "right": r >= frame.width, "bottom": b >= frame.height}
    bbox = alpha.point(lambda a: 255 if a > 16 else 0).getbbox()
    if not bbox:
        sys.exit("Error: the model found no subject in the box. Try another frame, a tighter box or another --model.")

    hist = alpha.histogram()
    visible = sum(hist[17:])
    solid = sum(hist[201:]) / visible if visible else 0.0
    coverage = sum(hist[129:]) / float(alpha.width * alpha.height)

    pad = args.pad
    trim = (max(0, bbox[0] - pad), max(0, bbox[1] - pad), min(crop.width, bbox[2] + pad), min(crop.height, bbox[3] + pad))
    final = cut.crop(trim)
    cut_path = out_dir / f"{args.name}.png"
    final.save(cut_path)

    # Check sheet: source crop | over magenta | over dark | over white.
    panels = [crop.crop(trim).convert("RGBA")]
    for rgb in PLATES:
        plate = Image.new("RGBA", final.size, rgb + (255,))
        plate.alpha_composite(final)
        panels.append(plate)
    sheet = Image.new("RGB", (final.width * len(panels) + 12 * (len(panels) - 1), final.height), (90, 90, 90))
    for i, p in enumerate(panels):
        sheet.paste(p.convert("RGB"), (i * (final.width + 12), 0))
    sheet.thumbnail((1800, 900))
    check_path = out_dir / f"{args.name}_check.jpg"
    sheet.save(check_path, quality=88)

    warnings = []
    for side in sides:
        if frame_edges[side]:
            warnings.append(f"subject leaves the frame on the {side}: anchor that side to a screen edge or a panel border")
        else:
            warnings.append(f"subject is cut by the box on the {side}: widen --box")
    if solid < 0.6:
        warnings.append(f"only {solid:.0%} of the subject is solid: weak matte; try --harden, another --model or another frame")
    if coverage < 0.03:
        warnings.append("subject covers under 3% of the box: tighten --box or check the model picked the right thing")

    W, H = frame.size
    fx0, fy0 = l + trim[0], t + trim[1]
    emit({
        "cutout": str(cut_path),
        "crop": str(crop_path),
        "check": str(check_path),
        "size": list(final.size),
        "frame_box": [round(fx0 / W, 4), round(fy0 / H, 4), round(final.width / W, 4), round(final.height / H, 4)],
        "model": args.model,
        "solid": round(solid, 3),
        "coverage": round(coverage, 3),
        "warnings": warnings,
    })


# ---------------------------------------------------------------- palette (logos, brand images)

def cmd_palette(args: argparse.Namespace) -> None:
    """Brand colors of one or more images (logo, banner, thumbnail): transparent pixels are ignored,
    and the colors get suggested roles for brand_kit.json."""
    pixels: List[Tuple[int, int, int]] = []
    for path in args.image:
        im = Image.open(Path(path).expanduser()).convert("RGBA")
        im.thumbnail((400, 400))
        pixels.extend(p[:3] for p in im.getdata() if p[3] >= 128)
    if not pixels:
        sys.exit("Error: the images have no opaque pixels.")
    palette = quantize(pixels, args.colors)

    def hsv(rgb: Sequence[int]) -> Tuple[float, float, float]:
        return colorsys.rgb_to_hsv(*(c / 255 for c in rgb[:3]))

    def lum(rgb: Sequence[int]) -> float:
        return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]

    vivid = sorted((c for c in palette if hsv(c[0])[1] >= 0.3 and hsv(c[0])[2] >= 0.25),
                   key=lambda c: -c[1] * (0.5 + hsv(c[0])[1]))
    roles: Dict[str, str] = {}
    if vivid:
        roles["primary"] = hex_of(vivid[0][0])
        far = [c for c in vivid[1:] if abs(hsv(c[0])[0] - hsv(vivid[0][0])[0]) > 0.08]
        if far:
            roles["accent"] = hex_of(far[0][0])
    darkest = min(palette, key=lambda c: lum(c[0]))[0]
    lightest = max(palette, key=lambda c: lum(c[0]))[0]
    roles["panel"] = hex_of(darkest) if lum(darkest) < 40 else "#111318"
    roles["ink"] = hex_of(darkest) if lum(darkest) < 60 else "#0b0c0f"
    roles["light"] = hex_of(lightest) if lum(lightest) > 200 else "#f5f7fa"
    emit({"palette": [{"hex": hex_of(c), "share": round(s, 3)} for c, s in palette],
          "accents": [hex_of(c) for c, _ in pick_accents(pixels)],
          "suggested": roles})


# ---------------------------------------------------------------- main

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    lk = sub.add_parser("look", help="palette and look board from sampled frames")
    lk.add_argument("--video", required=True)
    lk.add_argument("--times", help="comma-separated source seconds (default: evenly spaced)")
    lk.add_argument("--count", type=int, default=12, help="frames when --times is not given")
    lk.add_argument("--colors", type=int, default=8)
    lk.add_argument("--exclude", action="append", default=[], help="x,y,w,h fractions to ignore (facecam, overlays)")
    lk.add_argument("--out", default="fx/look")
    lk.set_defaults(func=cmd_look)

    gr = sub.add_parser("grid", help="frame with a 10%% grid to read a subject box")
    gr.add_argument("--video", required=True)
    gr.add_argument("--time", type=float, required=True)
    gr.add_argument("--name", default="frame")
    gr.add_argument("--box")
    gr.add_argument("--exclude", action="append", default=[])
    gr.add_argument("--out", default="fx/cast")
    gr.set_defaults(func=cmd_grid)

    co = sub.add_parser("cutout", help="transparent PNG of one subject")
    co.add_argument("--video", required=True)
    co.add_argument("--time", type=float, required=True)
    co.add_argument("--box", required=True, help="x,y,w,h fractions around the subject")
    co.add_argument("--exclude", action="append", default=[], help="x,y,w,h fractions to clear (facecam, subtitles, HUD)")
    co.add_argument("--model", choices=["human", "general", "anime"], default="general")
    co.add_argument("--harden", action="store_true", help="make a half-transparent matte solid")
    co.add_argument("--pad", type=int, default=12)
    co.add_argument("--name", required=True)
    co.add_argument("--out", default="fx/cast")
    co.set_defaults(func=cmd_cutout)

    pa = sub.add_parser("palette", help="brand colors of a logo or image, with suggested roles")
    pa.add_argument("--image", action="append", required=True, help="PNG/JPG/WebP (repeat for several)")
    pa.add_argument("--colors", type=int, default=6)
    pa.set_defaults(func=cmd_palette)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
