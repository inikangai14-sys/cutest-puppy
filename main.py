#!/usr/bin/env python3
"""Draw the Cutest Puppy — make.fun bounty u-aff-the-assassin-draw-the-cutest-puppy-06560d63.

A single original puppy, drawn entirely with code (PIL shapes, no photo,
no copied artwork), rendered to output/entry.png (1024x1024, <=1 MiB).

Design: one big-headed golden puppy pup, face front and centre, filling
the frame — huge glossy eyes, long floppy caramel ears, tiny nose and
mouth, blushing cheeks, a little coral bow and a red collar with a gold
tag, two tiny front paws. Warm cream/peach palette, plain soft background
so the puppy is the whole picture.

Deterministic: no randomness, no clock, no network. Everything is drawn
at 2x scale and downscaled with LANCZOS for smooth edges, so two runs
produce byte-identical PNGs.

Usage:
  python3 main.py              # render output/entry.png
  python3 main.py --check      # render twice, compare hashes, check size
  python3 main.py --out DIR    # render into DIR/entry.png
"""

from __future__ import annotations

import argparse
import hashlib
import math
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent
W, H = 1024, 1024
MAX_BYTES = 1_048_576  # make.fun gate: PNG <= 1 MiB, <= 1024x1024
SS = 2  # supersample factor: draw at 2048, downscale to 1024

# ---------------------------------------------------------------- palette
CREAM_TOP = (255, 221, 187)     # warm peach, top of background
CREAM_BOTTOM = (255, 243, 226)  # pale cream, bottom of background
FUR = (242, 193, 130)           # golden puppy fur
FUR_LIGHT = (255, 231, 196)     # muzzle, belly, paws, ear inner
EAR = (198, 132, 74)            # caramel floppy ears
OUTLINE = (122, 72, 32)         # warm brown outline
EYE = (43, 28, 20)              # big dark eyes
NOSE = (90, 52, 40)             # little nose
MOUTH = (122, 72, 32)
BLUSH = (244, 150, 138)         # cheek blush (drawn on alpha overlay)
TONGUE = (244, 143, 158)        # tiny pink tongue
BOW = (232, 90, 90)             # coral bow
BOW_DARK = (198, 62, 62)
COLLAR = (214, 90, 90)          # red collar
GOLD = (240, 190, 90)           # collar tag
SHADOW = (190, 140, 100)        # soft ground shadow
PAWPRINT = (238, 186, 148)      # faint background paw prints
WHITE = (255, 255, 255)


def s(v: int) -> int:
    """Scale a 1024-space coordinate to the supersampled canvas."""
    return v * SS


def box(x0: int, y0: int, x1: int, y1: int) -> list[int]:
    return [s(x0), s(y0), s(x1), s(y1)]


def pt(x: int, y: int) -> tuple[int, int]:
    return (s(x), s(y))


def outline_ellipse(draw: ImageDraw.ImageDraw, b, fill, outline_w: int = 5):
    """Ellipse with a clean outline: a slightly larger outline-coloured
    ellipse underneath, then the fill ellipse on top."""
    x0, y0, x1, y1 = b
    draw.ellipse([x0 - outline_w * SS, y0 - outline_w * SS,
                  x1 + outline_w * SS, y1 + outline_w * SS], fill=OUTLINE)
    draw.ellipse(b, fill=fill)


def vgrad(draw: ImageDraw.ImageDraw, top, bottom) -> None:
    """Vertical gradient in 1px bands (deterministic)."""
    for i in range(H * SS):
        t = i / (H * SS)
        col = tuple(round(top[c] + (bottom[c] - top[c]) * t) for c in range(3))
        draw.line([(0, i), (W * SS, i)], fill=col)


def paw_print(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, col) -> None:
    """One tiny paw print: a pad + three toes."""
    draw.ellipse(box(cx - r, cy - r // 2, cx + r, cy + r), fill=col)
    for dx, dy in ((-r, -r), (0, -r - r // 3), (r, -r)):
        draw.ellipse(box(cx + dx - r // 2, cy + dy - r // 2,
                         cx + dx + r // 2, cy + dy + r // 2), fill=col)


def heart(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, col) -> None:
    """A small heart from two circles + a triangle."""
    draw.ellipse(box(cx - r, cy - r // 2, cx, cy + r // 2), fill=col)
    draw.ellipse(box(cx, cy - r // 2, cx + r, cy + r // 2), fill=col)
    draw.polygon([pt(cx - r, cy), pt(cx + r, cy), pt(cx, cy + r)], fill=col)


def teardrop(cx: int, top: int, length: int, max_w: float,
               y_lo: int = 0, y_hi: int | None = None) -> list[tuple[int, int]]:
    """Points of a teardrop outline (wide at the top, rounded tip at the
    bottom): right edge down, then left edge back up. Coordinates are in
    1024-space; callers scale them."""
    if y_hi is None:
        y_hi = length
    right, left = [], []
    y = y_lo
    while y <= y_hi:
        t = y / length
        w = max_w * math.sin(math.pi * (0.12 + 0.88 * t)) ** 0.8
        right.append((cx + w, top + y))
        left.append((cx - w, top + y))
        y += 6
    return right + left[::-1]


def floppy_ear(base: Image.Image, cx: int, cy_top: int, angle: int) -> None:
    """One long floppy ear: a caramel teardrop with a soft inner ear,
    drawn on its own layer, rotated so the tip flares outward, pasted
    on before the head so the head covers the ear's inner edge."""
    layer = Image.new("RGBA", (320 * SS, 440 * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx_l, top_l = 160, 10
    # outline (slightly fatter teardrop), then caramel, then inner ear
    for w_extra, col in ((6.0, OUTLINE), (0.0, EAR)):
        pts = [(s(int(x)), s(int(y))) for x, y in
               teardrop(cx_l, top_l, 390, 56 + w_extra)]
        d.polygon(pts, fill=col + (255,))
    pts = [(s(int(x)), s(int(y))) for x, y in
           teardrop(cx_l, top_l, 390, 26, y_lo=50, y_hi=250)]
    d.polygon(pts, fill=(224, 166, 112) + (255,))
    layer = layer.rotate(angle, resample=Image.BICUBIC,
                         center=(s(cx_l), s(top_l)))
    base.alpha_composite(layer, (s(cx) - s(cx_l), s(cy_top) - s(top_l)))


def render(out_path: Path) -> Image.Image:
    img = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 255))
    draw = ImageDraw.Draw(img)

    # --- background: warm vertical gradient, plain so the puppy pops
    vgrad(draw, CREAM_TOP, CREAM_BOTTOM)

    # --- faint paw prints in the top corners (background only, low-key)
    paw_print(draw, 120, 110, 26, PAWPRINT)
    paw_print(draw, 904, 110, 26, PAWPRINT)
    paw_print(draw, 90, 930, 22, PAWPRINT)
    paw_print(draw, 934, 930, 22, PAWPRINT)

    # --- ground shadow under the puppy
    shadow = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.ellipse(box(296, 878, 728, 938), fill=SHADOW + (110,))
    shadow = shadow.filter(ImageFilter.GaussianBlur(14 * SS))
    img.alpha_composite(shadow)
    draw = ImageDraw.Draw(img)

    # --- body: small and round under the big head, with a pale belly
    outline_ellipse(draw, box(330, 648, 694, 908), FUR)
    draw.ellipse(box(424, 706, 600, 884), fill=FUR_LIGHT)

    # --- collar: thin red arc on a circle around the head centre, so
    # only the crescent under the chin shows (the head covers the rest)
    # + a round gold tag hanging just below it
    draw.arc(box(267, 225, 757, 715), start=35, end=145, fill=OUTLINE,
             width=26 * SS)
    draw.arc(box(267, 225, 757, 715), start=35, end=145, fill=COLLAR,
             width=18 * SS)
    draw.ellipse(box(498, 714, 526, 742), fill=OUTLINE)
    draw.ellipse(box(502, 718, 522, 738), fill=GOLD)
    heart(draw, 512, 728, 5, BOW_DARK)

    # --- floppy ears (behind the head edge, tips below the cheeks)
    # left ear tilts so its tip flares left, right ear mirrors it
    floppy_ear(img, 300, 270, -14)
    floppy_ear(img, 724, 270, 14)
    draw = ImageDraw.Draw(img)

    # --- head: one big round face, the whole picture
    outline_ellipse(draw, box(252, 235, 772, 705), FUR)

    # --- tuft of fur on top of the head: three little spikes
    for (tx0, ty0, tx1, ty1, tx2, ty2) in (
            (472, 252, 492, 196, 510, 250),
            (498, 250, 518, 190, 536, 248),
            (524, 250, 546, 198, 562, 252)):
        draw.polygon([pt(tx0, ty0), pt(tx1, ty1), pt(tx2, ty2)],
                     fill=FUR, outline=OUTLINE)

    # --- muzzle: pale oval the nose and mouth sit on
    outline_ellipse(draw, box(362, 500, 662, 668), FUR_LIGHT, outline_w=3)

    # --- eyes: HUGE, round, glossy — the "aww" lives here
    for ecx in (405, 619):
        draw.ellipse(box(ecx - 56, 399, ecx + 56, 511), fill=OUTLINE)
        draw.ellipse(box(ecx - 50, 405, ecx + 50, 505), fill=EYE)
        # big sparkle highlight, upper-left, + a tiny second sparkle
        draw.ellipse(box(ecx - 34, 415, ecx - 2, 447), fill=WHITE)
        draw.ellipse(box(ecx + 16, 462, ecx + 32, 478), fill=WHITE)
    # gentle eyebrows: two short arcs above the eyes
    draw.arc(box(349, 352, 461, 420), start=200, end=340, fill=OUTLINE,
             width=7 * SS)
    draw.arc(box(563, 352, 675, 420), start=200, end=340, fill=OUTLINE,
             width=7 * SS)

    # --- nose: small rounded triangle + shine
    draw.polygon([pt(468, 548), pt(556, 548), pt(512, 600)], fill=NOSE)
    for nx, ny in ((468, 548), (556, 548), (512, 600)):
        draw.ellipse(box(nx - 11, ny - 11, nx + 11, ny + 11), fill=NOSE)
    draw.ellipse(box(484, 550, 510, 566), fill=WHITE)
    # philtrum + little "w" mouth
    draw.line([pt(512, 600), pt(512, 628)], fill=MOUTH, width=6 * SS)
    draw.arc(box(450, 600, 514, 664), start=5, end=175, fill=MOUTH,
             width=6 * SS)
    draw.arc(box(510, 600, 574, 664), start=5, end=175, fill=MOUTH,
             width=6 * SS)
    # tiny tongue peeking out under the mouth
    draw.ellipse(box(494, 640, 530, 692), fill=OUTLINE)
    draw.ellipse(box(498, 644, 526, 688), fill=TONGUE)
    draw.line([pt(512, 652), pt(512, 684)], fill=BOW_DARK, width=3 * SS)

    # --- blush: soft pink cheeks on the alpha overlay
    blush = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    bd = ImageDraw.Draw(blush)
    bd.ellipse(box(300, 552, 384, 604), fill=BLUSH + (120,))
    bd.ellipse(box(640, 552, 724, 604), fill=BLUSH + (120,))
    blush = blush.filter(ImageFilter.GaussianBlur(8 * SS))
    img.alpha_composite(blush)
    draw = ImageDraw.Draw(img)

    # --- coral bow on the top-left of the head: two round loops + knot
    draw.ellipse(box(330, 278, 382, 322), fill=OUTLINE)
    draw.ellipse(box(334, 282, 378, 318), fill=BOW)
    draw.ellipse(box(388, 278, 440, 322), fill=OUTLINE)
    draw.ellipse(box(392, 282, 436, 318), fill=BOW)
    draw.ellipse(box(374, 288, 398, 314), fill=BOW_DARK)

    # --- front paws: two tiny paws at the bottom, with toe lines
    for pcx in (402, 622):
        outline_ellipse(draw, box(pcx - 72, 822, pcx + 72, 906), FUR_LIGHT)
        for tx in (pcx - 24, pcx + 24):
            draw.line([pt(tx, 862), pt(tx, 900)], fill=OUTLINE, width=4 * SS)
    # one small heart floating by the right paw
    heart(draw, 760, 850, 16, BOW)

    # --- downscale to 1024 and save (Pillow PNG output is deterministic)
    img = img.convert("RGB").resize((W, H), Image.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG")
    return img


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_check(out_dir: Path) -> int:
    """--check: render twice to temp files, hashes must match; then
    render the real entry and verify size + dimensions. Exit 0 = pass."""
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        a, b = td / "a.png", td / "b.png"
        render(a)
        render(b)
        ha, hb = sha256_file(a), sha256_file(b)
        if ha != hb:
            print(f"FAIL non-deterministic render: {ha[:12]} != {hb[:12]}")
            return 1
        print(f"PASS determinism sha256={ha[:16]}...")
    entry = out_dir / "entry.png"
    render(entry)
    with Image.open(entry) as im:
        if im.size != (W, H):
            print(f"FAIL size {im.size} != (1024, 1024)")
            return 1
    nbytes = entry.stat().st_size
    if nbytes > MAX_BYTES:
        print(f"FAIL entry.png {nbytes} bytes > 1 MiB limit")
        return 1
    print(f"PASS entry.png {nbytes} bytes, 1024x1024, "
          f"sha256={sha256_file(entry)[:16]}...")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(ROOT / "output"),
                    help="output directory (entry.png is written inside it)")
    ap.add_argument("--check", action="store_true",
                    help="render twice + verify determinism, size, dimensions")
    args = ap.parse_args(argv)
    out_dir = Path(args.out)
    if args.check:
        return run_check(out_dir)
    entry = out_dir / "entry.png"
    render(entry)
    print(f"wrote {entry} ({entry.stat().st_size} bytes, "
          f"sha256={sha256_file(entry)[:16]}...)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
