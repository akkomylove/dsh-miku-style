#!/usr/bin/env python3
"""Draw the animated Miku mascot pack from the user-supplied character sheet.

The supplied illustration is the model sheet, not a sprite. This script cuts the
character out of that sheet, separates the two twintails from the body, rigs
the cut-out with breathing, head tilt, eyelid and mouth drawings, then renders
every action to a WebP spritesheet for the Miku mascot pack.

Usage (from the package root):
    python scripts/art/draw-miku.py [--only idle,happy] [--no-sheets]
Requires Pillow and numpy.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = ROOT / "docs" / "miku" / "reference-sheet.png"
PACK = ROOT / "miku-pack"
DEBUG = ROOT / ".debug" / "miku"

SRC = 2048
FRAME = 480
COLUMNS = 8
TAU = math.tau

# Rig pivots in the 2048 px model-sheet space.
FOOT_X, FOOT_Y = 1034.0, 1948.0
NECK_X, NECK_Y = 1040.0, 872.0
TAIL_Y0, TAIL_Y1 = 285.0, 1665.0

EYE_BOXES = {
    "left": (942.0, 621.0, 59.0, 63.0),
    "right": (1174.0, 618.0, 61.0, 62.0),
}
MOUTH_BOX = (1062.0, 736.0, 52.0, 36.0)

# Hand centres and radii for the small finger-tap deformation, in model-sheet pixels.
HAND_AREAS = {
    "handL": (146.0 * SRC / FRAME, 273.0 * SRC / FRAME, 24.0 * SRC / FRAME, 22.0 * SRC / FRAME),
    "handR": (354.0 * SRC / FRAME, 268.0 * SRC / FRAME, 25.0 * SRC / FRAME, 23.0 * SRC / FRAME),
}


# ---------------------------------------------------------------------------
# Image helpers
# ---------------------------------------------------------------------------
def flood(mask: np.ndarray, seed: tuple[int, int]) -> np.ndarray:
    """4-connected flood-fill of a boolean mask, returned as a new mask."""
    canvas = Image.fromarray(mask.astype(np.uint8) * 255, "L").copy()
    if canvas.getpixel(seed) != 255:
        raise ValueError(f"flood seed {seed} is outside its mask")
    ImageDraw.floodfill(canvas, seed, 128, thresh=0)
    return np.asarray(canvas) == 128


def morph(mask: np.ndarray, size: int, grow: bool) -> np.ndarray:
    img = Image.fromarray(mask.astype(np.uint8) * 255, "L")
    out = img.filter(ImageFilter.MaxFilter(size) if grow else ImageFilter.MinFilter(size))
    return np.asarray(out) > 0


def ellipse_mask(cx: float, cy: float, rx: float, ry: float) -> np.ndarray:
    yy, xx = np.ogrid[0:SRC, 0:SRC]
    return ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0


# ---------------------------------------------------------------------------
# Cut-out and rig layers
# ---------------------------------------------------------------------------
class Rig:
    def __init__(self, reference: Path):
        rgb = np.asarray(Image.open(reference).convert("RGB")).astype(np.float32)
        if rgb.shape[:2] != (SRC, SRC):
            raise ValueError("the Miku model sheet must be 2048 x 2048")
        self.rgb = rgb.astype(np.uint8)
        self.layer = rgb / 255.0
        self._build_cutout()
        self._build_tails()
        self._build_masks()
        self._variant_cache: dict[tuple[str, str], np.ndarray] = {}
        self.tail_left, self.tail_right = self._premultiply_tail()

    # -- cut-out -----------------------------------------------------------
    def _build_cutout(self) -> None:
        rgb = self.rgb.astype(np.float32)
        yy = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
        self.lum = yy
        passable = np.where(yy >= 140, 255, 0).astype(np.uint8)
        pimg = Image.fromarray(passable, "L").copy()
        ImageDraw.floodfill(pimg, (0, 0), 128, thresh=0)
        bg_outer = np.asarray(pimg) == 128
        cand = (~bg_outer).astype(np.uint8) * 255
        cimg = Image.fromarray(cand, "L").copy()
        ImageDraw.floodfill(cimg, (1024, 720), 128, thresh=0)
        solid = np.asarray(cimg) == 128

        holes = np.zeros_like(solid)
        for seed in [(800, 820), (1320, 850), (1870, 1350)]:
            if not (solid[seed[1], seed[0]] and yy[seed[1], seed[0]] >= 140):
                continue
            pocket = solid & (yy >= 140) & flood(solid & (yy >= 140), seed)
            solid &= ~pocket
            holes |= pocket
        # The pocket cut can leave detached ink flecks beside a loop; keep the character component.
        solid = flood(solid, (1024, 720))
        self.solid = solid

        solid_u8 = Image.fromarray((solid * 255).astype(np.uint8), "L")
        eroded = np.asarray(solid_u8.filter(ImageFilter.MinFilter(7))) > 0
        dilated = np.asarray(solid_u8.filter(ImageFilter.MaxFilter(3))) > 0
        edge_band = dilated & ~eroded
        bg_known = bg_outer | holes
        premul = rgb * bg_known[..., None]

        def blur(a: np.ndarray, radius: float) -> np.ndarray:
            return np.asarray(
                Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius)),
                dtype=np.float32,
            )

        known = bg_known.astype(np.float32) * 255.0
        bg_est = np.stack([blur(premul[..., c], 5) for c in range(3)], -1) / np.maximum(
            blur(known, 5) / 255.0, 1e-3
        )[..., None]
        l_bg = 0.299 * bg_est[..., 0] + 0.587 * bg_est[..., 1] + 0.114 * bg_est[..., 2]

        alpha = solid.astype(np.float32)
        ink = 32.0
        coverage = np.clip((l_bg - yy) / np.maximum(l_bg - ink, 1.0), 0.0, 1.0)
        alpha[edge_band] = np.where(solid[edge_band], coverage[edge_band], 0.0)
        outer = dilated & ~solid
        alpha[outer] = np.clip((l_bg[outer] - yy[outer]) / np.maximum(l_bg[outer] - ink, 1.0) - 0.18, 0.0, 1.0)
        alpha = np.clip(alpha, 0.0, 1.0)

        rgb_out = self.layer.copy()
        part = (alpha > 0.02) & (alpha < 0.98)
        a3 = alpha[..., None]
        rgb_out[part] = np.clip((self.layer[part] - (1 - a3[part]) * (bg_est[part] / 255.0)) / a3[part], 0.0, 1.0)
        rgba = np.dstack([rgb_out, alpha])
        self.cutout = rgba

    # -- twintails ---------------------------------------------------------
    def _build_tails(self) -> None:
        rgb = self.rgb.astype(np.int16)
        r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        teal = ((g - r) > 22) & ((b - r) > 12) & (g > 90) & (g < 245)
        cut = self.cutout[..., 3] > 8 / 255.0
        # Cream highlight strokes sit on top of the teal paint; they have G at
        # least as high as R, unlike the warm skin and the grey clothes.
        paint = cut & (teal | ((g >= r - 16) & (g >= b - 6) & (g > 140)))
        near_bg = morph(~cut, 13, True)
        outline_zone = morph(cut & (self.lum < 160), 9, True)
        yy, xx = np.mgrid[0:SRC, 0:SRC]
        masks = {}
        for name, seed in (("left", (600, 800)), ("right", (1500, 800))):
            closed = flood(paint, seed)
            # Ink lines drawn inside the tail are not paint-coloured; enclose
            # and adopt them with the surrounding fill.
            inv = Image.fromarray((~closed).astype(np.uint8) * 255, "L").copy()
            ImageDraw.floodfill(inv, (0, 0), 128, thresh=0)
            closed |= ~closed & ~(np.asarray(inv) == 128)
            if name == "right":
                # The enclosed background pocket splits the thin tip of the
                # outer curl from the main fill; this pocket neighbourhood is
                # all tail, so keep its lip in the moving layer.
                zone = (xx > 1730) & (xx < 1940) & (yy > 1430) & (yy < 1590)
                closed |= cut & zone & ~closed
            ring = morph(closed, 33, True) & cut & ~closed & near_bg & outline_zone
            masks[name] = closed | ring
        self.tail_mask_left = masks["left"]
        self.tail_mask_right = masks["right"]
        self.tail_all = self.tail_mask_left | self.tail_mask_right

    def _build_masks(self) -> None:
        rgb = self.rgb.astype(np.float32)
        r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        lum = 0.299 * r + 0.587 * g + 0.114 * b
        yy, xx = np.mgrid[0:SRC, 0:SRC]
        skin_like = (r > 200) & (g > 160) & (b > 140) & (r - b > 8) & (r - g < 50) & (lum > 170)
        self.skin_like = skin_like
        # Smooth skin tone for painting over closed eyelids and redrawing the mouth.
        good = skin_like & (xx > 820) & (xx < 1320) & (yy > 500) & (yy < 830)
        def soft(a):
            return np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "L")
                              .filter(ImageFilter.GaussianBlur(28)), dtype=np.float32)
        numerator = np.stack([soft(rgb[..., c] * good) for c in range(3)], -1)
        denominator = soft(good.astype(np.float32) * 255.0) / 255.0
        self.skin_est = numerator / np.maximum(denominator[..., None], 1e-4)
        warm_brow = (r - g > 5) & (r - b > 15) & (g - b > 0) & (r > 70) & (lum < 248)
        hair_bright = (g - r > 22) & (g > 150) & (b - r > 12)
        self.eye_masks = {}
        for name, (cx, cy, rx, ry) in EYE_BOXES.items():
            ellipse = ellipse_mask(cx, cy, rx, ry)
            if name == "left":
                brow_region = (xx > 900) & (xx < 1010) & (yy > 535) & (yy < 579)
                seed = (950, 640)
            else:
                brow_region = (xx > 1120) & (xx < 1228) & (yy > 530) & (yy < 576)
                seed = (1170, 635)
            brow_protect = brow_region & warm_brow
            material = (~skin_like) & (~brow_protect)
            material &= ellipse
            if not material[seed[1], seed[0]]:
                candidates = np.argwhere(material[seed[1] - 20:seed[1] + 20, seed[0] - 20:seed[0] + 20])
                if not len(candidates):
                    raise RuntimeError(f"no eye material near {seed}")
                dy, dx = candidates[len(candidates) // 2]
                seed = (seed[0] - 20 + int(dx), seed[1] - 20 + int(dy))
            core = flood(material, seed)
            grown = core | (morph(core, 9, True) & ellipse & ~brow_protect & ~hair_bright)
            self.eye_masks[name] = {"ellipse": ellipse, "brow": brow_protect, "fill": grown}
        self.mouth_ellipse = ellipse_mask(*MOUTH_BOX)
        self.mouth_fill = self.mouth_ellipse
        self.body_alpha = 255.0 * self.cutout[..., 3][..., None] * (~self.tail_all)[..., None].astype(np.float32)

    def _premultiply_tail(self):
        rgba = self.cutout
        def pack(mask):
            a = rgba[..., 3] * mask
            return np.dstack([rgba[..., :3] * a[..., None], a]).astype(np.float32)
        return pack(self.tail_mask_left), pack(self.tail_mask_right)

    # -- expression variants ------------------------------------------------
    def variant(self, eyes: str, mouth: str) -> np.ndarray:
        key = (eyes, mouth)
        cached = self._variant_cache.get(key)
        if cached is not None:
            return cached
        rgb = self.rgb.copy()
        for name in ("left", "right"):
            if name == "left" and eyes == "wink":
                continue
            spec = self.eye_masks[name]
            fill = spec["fill"]
            ellipse = spec["ellipse"]
            if eyes in ("closed", "happy", "sleep", "blink", "wink"):
                mask = fill.copy()
            elif eyes == "focus":
                cut = 622 if name == "left" else 619
                mask = fill & (np.mgrid[0:SRC, 0:SRC][0] < cut)
            elif eyes == "half":
                cut = 650 if name == "left" else 647
                mask = fill & (np.mgrid[0:SRC, 0:SRC][0] < cut)
            elif eyes == "sad":
                cut = 638 if name == "left" else 635
                mask = fill & (np.mgrid[0:SRC, 0:SRC][0] < cut)
            else:
                continue
            rgb = self._fill_skin(rgb, mask)
        if mouth != "original":
            rgb = self._fill_skin(rgb, self.mouth_fill)
        marks = make_face_marks(eyes, mouth)
        if marks is not None:
            overlay, (x0, y0) = marks
            arr = np.asarray(overlay).astype(np.float32)
            h, w = arr.shape[:2]
            base = rgb[y0:y0 + h, x0:x0 + w].astype(np.float32)
            a = arr[..., 3:4] / 255.0
            base = base * (1 - a) + arr[..., :3] * a
            rgb[y0:y0 + h, x0:x0 + w] = np.clip(base, 0, 255).astype(np.uint8)
        rgba = np.dstack([rgb, (self.body_alpha[..., 0])]).astype(np.uint8)
        self._variant_cache[key] = rgba
        return rgba

    def _fill_skin(self, rgb: np.ndarray, mask: np.ndarray) -> np.ndarray:
        """Paint the erased eyelid/mouth pixels with the smooth skin estimate."""
        out = rgb.copy()
        out[mask] = np.clip(self.skin_est[mask], 0, 255).astype(np.uint8)
        return out


# ---------------------------------------------------------------------------
# Drawn facial marks
# ---------------------------------------------------------------------------
def _bezier(p0, p1, p2, n=40):
    ts = np.linspace(0.0, 1.0, n)[:, None]
    p0, p1, p2 = (np.asarray(p, np.float32) for p in (p0, p1, p2))
    return (1 - ts) ** 2 * p0 + 2 * (1 - ts) * ts * p1 + ts ** 2 * p2


def _stroke(draw: ImageDraw.ImageDraw, pts, width: float, fill, scale: int):
    pp = [(float(x) * scale, float(y) * scale) for x, y in pts]
    w = max(1, int(round(width * scale)))
    draw.line(pp, fill=fill, width=w, joint="curve")
    rad = w / 2.0
    for x, y in (pp[0], pp[-1]):
        draw.ellipse((x - rad, y - rad, x + rad, y + rad), fill=fill)


INK = (31, 36, 35, 255)
LASH = (18, 24, 24, 255)
MOUTH_INK = (63, 37, 33, 255)
MOUTH_PINK = (241, 164, 153, 255)


def make_face_marks(eyes: str, mouth: str):
    box = (820, 520, 1280, 815)
    x0, y0, x1, y1 = box
    scale = 4
    w, h = (x1 - x0) * scale, (y1 - y0) * scale
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    local = ImageDraw.Draw(overlay)

    if eyes in ("closed", "happy", "sleep", "blink", "wink"):
        style = "happy" if eyes == "happy" else "sleep" if eyes == "sleep" else "blink"
        if eyes == "wink":
            _draw_eye_closed_local(local, "right", "happy", scale, x0, y0)
        else:
            _draw_eye_closed_local(local, "left", style, scale, x0, y0)
            _draw_eye_closed_local(local, "right", style, scale, x0, y0)
    elif eyes in ("focus", "half", "sad"):
        _draw_eyelid_local(local, "left", eyes, scale, x0, y0)
        _draw_eyelid_local(local, "right", eyes, scale, x0, y0)

    if mouth != "original":
        _draw_mouth_local(local, mouth, scale, x0, y0)
    return overlay.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0)


def _shift_pts(pts, x0, y0):
    return [(float(x - x0), float(y - y0)) for x, y in pts]


def _draw_eye_closed_local(draw, name, style, scale, x0, y0):
    if name == "left":
        if style == "happy":
            pts = _bezier((889, 641), (942, 560), (997, 641), 48)
            _stroke(draw, _shift_pts(pts, x0, y0), 12.5, LASH, scale)
            _stroke(draw, _shift_pts([(902, 635), (886, 626)], x0, y0), 6.5, LASH, scale)
        else:
            pts = _bezier((891, 618), (942, 674), (995, 619), 48)
            _stroke(draw, _shift_pts(pts, x0, y0), 10.0, LASH, scale)
            _stroke(draw, _shift_pts([(899, 631), (887, 643)], x0, y0), 5.5, LASH, scale)
    else:
        if style == "happy":
            pts = _bezier((1121, 638), (1174, 557), (1228, 638), 48)
            _stroke(draw, _shift_pts(pts, x0, y0), 12.5, LASH, scale)
            _stroke(draw, _shift_pts([(1216, 632), (1232, 623)], x0, y0), 6.5, LASH, scale)
        else:
            pts = _bezier((1122, 615), (1174, 670), (1227, 616), 48)
            _stroke(draw, _shift_pts(pts, x0, y0), 10.0, LASH, scale)
            _stroke(draw, _shift_pts([(1219, 628), (1229, 639)], x0, y0), 5.5, LASH, scale)


def _draw_eyelid_local(draw, name, style, scale, x0, y0):
    if name == "left":
        if style == "focus":
            pts = _bezier((892, 628), (942, 613), (994, 626), 32)
        elif style == "sad":
            pts = _bezier((894, 639), (940, 634), (992, 642), 32)
        else:
            pts = _bezier((902, 651), (944, 642), (987, 647), 32)
        _stroke(draw, _shift_pts(pts, x0, y0), 9.0, LASH, scale)
        if style == "sad":
            _stroke(draw, _shift_pts([(895, 640), (885, 650)], x0, y0), 5.0, LASH, scale)
    else:
        if style == "focus":
            pts = _bezier((1124, 625), (1173, 610), (1228, 623), 32)
        elif style == "sad":
            pts = _bezier((1126, 637), (1172, 631), (1225, 638), 32)
        else:
            pts = _bezier((1136, 648), (1176, 639), (1220, 645), 32)
        _stroke(draw, _shift_pts(pts, x0, y0), 9.0, LASH, scale)


def _draw_mouth_local(draw, mouth, scale, x0, y0):
    cx, cy = 1061.0 - x0, 735.0 - y0
    ox, oy = 1061.0, 735.0
    if mouth == "smile_small":
        pts = _bezier((1030, 728), (1061, 751), (1092, 728), 32)
        _stroke(draw, _shift_pts(pts, x0, y0), 7.0, MOUTH_INK, scale)
    elif mouth == "think":
        pts = _bezier((1039, 739), (1061, 745), (1084, 735), 24)
        _stroke(draw, _shift_pts(pts, x0, y0), 6.5, MOUTH_INK, scale)
    elif mouth == "frown":
        pts = _bezier((1033, 746), (1061, 724), (1089, 746), 32)
        _stroke(draw, _shift_pts(pts, x0, y0), 7.0, MOUTH_INK, scale)
    elif mouth in ("o", "hum", "sleep"):
        rx, ry = {"o": (18.0, 22.0), "hum": (15.0, 15.0), "sleep": (11.0, 12.0)}[mouth]
        box = ((cx - rx) * scale, (cy - ry) * scale, (cx + rx) * scale, (cy + ry) * scale)
        draw.ellipse(box, fill=MOUTH_PINK, outline=MOUTH_INK, width=int(6 * scale))
        hl = ((cx - rx * 0.45) * scale, (cy - ry * 0.55) * scale, (cx - rx * 0.05) * scale, (cy - ry * 0.18) * scale)
        draw.ellipse(hl, fill=(255, 224, 213, 170))
    elif mouth in ("laugh", "laugh_big"):
        wide = 44.0 if mouth == "laugh" else 50.0
        top = 711.0
        bottom = 776.0 if mouth == "laugh" else 783.0
        top_curve = _bezier((ox - wide, top + 7), (ox, top - 9), (ox + wide, top + 7), 32)
        bottom_curve = _bezier((ox + wide, top + 7), (ox + wide * 0.86, bottom), (ox, bottom), 32)
        bottom_curve2 = _bezier((ox, bottom), (ox - wide * 0.86, bottom), (ox - wide, top + 7), 32)
        poly = [tuple(map(float, p)) for p in np.vstack([top_curve, bottom_curve, bottom_curve2[1:]])]
        draw.polygon([((x - x0) * scale, (y - y0) * scale) for x, y in poly], fill=MOUTH_PINK)
        tbox = ((cx - wide * 0.58) * scale, (cy + (bottom - 735) - 21) * scale, (cx + wide * 0.58) * scale, (cy + (bottom - 735) + 8) * scale)
        draw.ellipse(tbox, fill=(232, 140, 138, 255))
        _stroke(draw, _shift_pts([(ox - wide * 0.72, top + 8), (ox, top + 2), (ox + wide * 0.72, top + 8)], x0, y0),
                4.0, (255, 246, 235, 235), scale)
        outline = poly + [poly[0]]
        _stroke(draw, _shift_pts(outline, x0, y0), 6.5, MOUTH_INK, scale)
    else:
        raise ValueError(f"unknown mouth {mouth}")


# ---------------------------------------------------------------------------
# Rig motion
# ---------------------------------------------------------------------------
def _head_weight(y: np.ndarray) -> np.ndarray:
    x = np.clip((y - 820.0) / (1000.0 - 820.0), 0.0, 1.0)
    return 1.0 - x * x * (3.0 - 2.0 * x)


def _tail_disp(sx: np.ndarray, sy: np.ndarray, side: str, pose: dict) -> np.ndarray:
    amp = pose.get(f"tail{side}Amp", 0.0)
    if abs(amp) < 1e-9:
        return np.zeros_like(sx)
    phase = pose.get(f"tail{side}Phase", 0.0)
    cycles = pose.get("tailCycles", 1.0)
    k = pose.get("tailK", 0.0026)
    progress = pose.get("progress", 0.0)
    t = np.clip((sy - TAIL_Y0) / (TAIL_Y1 - TAIL_Y0), 0.0, 1.0)
    w = t ** 1.25
    lag = phase - k * (sy - TAIL_Y0)
    theta = TAU * cycles * progress + lag
    return amp * w * (np.sin(theta) - np.sin(lag))


class Renderer:
    def __init__(self, rig: Rig):
        self.rig = rig
        # Render at twice the pack frame, then downsample with Lanczos. The rig
        # transforms live in model-sheet pixels, so the sample grid is mapped
        # back into that space before the inverse transform runs.
        self.render_side = FRAME * 2
        # Working layers live at 1024 px: that is already twice the final
        # frame size, and sampling them onto a 960 px grid avoids aliasing the
        # thin ink outlines when they shift by sub-pixel distances.
        self.view = 1024
        self.src_scale = self.view / SRC
        self.tail_layers = {
            "L": self._downscale_premultiplied(rig.tail_left, self.view),
            "R": self._downscale_premultiplied(rig.tail_right, self.view),
        }
        self.body_layers: dict[tuple[str, str], np.ndarray] = {}
        coords = (np.arange(self.render_side, dtype=np.float32) + 0.5) * (SRC / self.render_side) - 0.5
        self.qy, self.qx = np.meshgrid(coords, coords, indexing="ij")

    @staticmethod
    def _downscale_premultiplied(premul: np.ndarray, size: int) -> np.ndarray:
        alpha = np.clip(premul[..., 3:4], 1e-6, 1.0)
        rgb = np.clip(premul[..., :3] / alpha, 0.0, 1.0)
        rgba = np.dstack([rgb * 255.0, premul[..., 3] * 255.0]).round().astype(np.uint8)
        small = Image.fromarray(rgba, "RGBA").convert("RGBa").resize((size, size), Image.LANCZOS).convert("RGBA")
        arr = np.asarray(small).astype(np.float32) / 255.0
        return np.dstack([arr[..., :3] * arr[..., 3:4], arr[..., 3:4]]).astype(np.float32)

    def _inverse_body(self, pose: dict):
        qx = self.qx - pose.get("dx", 0.0)
        qy = self.qy - pose.get("dy", 0.0)
        lean = pose.get("lean", 0.0)
        if abs(lean) > 1e-8:
            ca, sa = math.cos(-lean), math.sin(-lean)
            rx, ry = qx - FOOT_X, qy - FOOT_Y
            qx, qy = FOOT_X + ca * rx - sa * ry, FOOT_Y + sa * rx + ca * ry
        tilt = pose.get("tilt", 0.0)
        hdx, hdy = pose.get("hdx", 0.0), pose.get("hdy", 0.0)
        if abs(tilt) > 1e-8 or abs(hdx) > 1e-8 or abs(hdy) > 1e-8:
            px, py = qx, qy
            for _ in range(2):
                w = _head_weight(py)
                ang = -tilt * w
                ca, sa = np.cos(ang), np.sin(ang)
                rx, ry = px - NECK_X, py - NECK_Y
                px, py = NECK_X + ca * rx - sa * ry - w * hdx, NECK_Y + sa * rx + ca * ry - w * hdy
            qx, qy = px, py
        breath = pose.get("breath", 0.0)
        if abs(breath) > 1e-9:
            qx = NECK_X + (qx - NECK_X) / (1.0 + breath * 0.16)
            qy = FOOT_Y + (qy - FOOT_Y) / (1.0 + breath)
        return qx, qy

    @staticmethod
    def _sample(premul: np.ndarray, sx: np.ndarray, sy: np.ndarray) -> np.ndarray:
        h, w = premul.shape[:2]
        x = np.clip(sx, 0.0, w - 1.001)
        y = np.clip(sy, 0.0, h - 1.001)
        x0 = x.astype(np.int32)
        y0 = y.astype(np.int32)
        fx = (x - x0)[..., None].astype(np.float32)
        fy = (y - y0)[..., None].astype(np.float32)
        a = premul[y0, x0]
        b = premul[y0, x0 + 1]
        c = premul[y0 + 1, x0]
        d = premul[y0 + 1, x0 + 1]
        return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy

    def render(self, pose: dict, eyes: str, mouth: str, decor=None, frame_index: int = 0) -> Image.Image:
        key = (eyes, mouth)
        body = self.body_layers.get(key)
        if body is None:
            body_rgba = self.rig.variant(eyes, mouth)
            alpha = body_rgba[..., 3].astype(np.float32) / 255.0
            premul = np.empty((SRC, SRC, 4), np.float32)
            premul[..., :3] = body_rgba[..., :3].astype(np.float32) / 255.0 * alpha[..., None]
            premul[..., 3] = alpha
            body = self._downscale_premultiplied(premul, self.view)
            self.body_layers[key] = body
        sx, sy = self._inverse_body(pose)
        sx_s, sy_s = sx * self.src_scale, sy * self.src_scale
        body_sy = sy_s
        if pose.get("handL") or pose.get("handR"):
            # A smooth bump moves the fingers down for one tap. Because the
            # weight fades to zero at the hand's edge the warp stays continuous
            # and leaves no hole in the palm or the cuff.
            for key, (cx, cy, rx, ry) in HAND_AREAS.items():
                amount = pose.get(key, 0.0)
                if abs(amount) < 1e-9:
                    continue
                d = ((sx - cx) / rx) ** 2 + ((sy - cy) / ry) ** 2
                w = np.clip(1.0 - d, 0.0, 1.0)
                body_sy = body_sy - (w * w * (3.0 - 2.0 * w) * amount) * self.src_scale
        out = self._sample(body, sx_s, body_sy)
        for side, layer in self.tail_layers.items():
            disp = _tail_disp(sx, sy, side, pose) * self.src_scale
            ts = self._sample(layer, sx_s - disp, sy_s)
            out = out + ts * (1.0 - out[..., 3:4])
        a = np.clip(out[..., 3], 0.0, 1.0)
        rgb = np.zeros_like(out[..., :3])
        nz = a > 1e-5
        rgb[nz] = out[..., :3][nz] / a[nz, None]
        rgba = np.dstack([np.clip(rgb, 0.0, 1.0) * 255.0, a * 255.0]).round().astype(np.uint8)
        frame = Image.fromarray(rgba, "RGBA").convert("RGBa").resize((FRAME, FRAME), Image.LANCZOS).convert("RGBA")
        if decor is not None and (frame_index != 0 or decor.get("first")):
            overlay = draw_decor(decor)
            if overlay is not None:
                frame = Image.alpha_composite(frame, overlay)
        return frame


# ---------------------------------------------------------------------------
# Floating decorations, drawn in 480 px frame space
# ---------------------------------------------------------------------------
DECOR_SCALE = 2


def _decor_canvas():
    return Image.new("RGBA", (FRAME * DECOR_SCALE, FRAME * DECOR_SCALE), (0, 0, 0, 0))


def _finish_decor(img: Image.Image) -> Image.Image:
    return img.resize((FRAME, FRAME), Image.LANCZOS)


def _decor_rgba(color, alpha: float):
    return (color[0], color[1], color[2], int(max(0.0, min(1.0, alpha)) * 255))


def _note(draw: ImageDraw.ImageDraw, x: float, y: float, size: float, color, alpha: float):
    s = size
    k = DECOR_SCALE
    # head
    draw.ellipse(((x - 0.62 * s) * k, (y - 0.30 * s) * k, (x + 0.52 * s) * k, (y + 0.36 * s) * k),
                 fill=_decor_rgba(color, alpha))
    # stem + flag
    x1, y1 = (x + 0.42 * s) * k, (y - 2.25 * s) * k
    x2, y2 = (x + 0.42 * s) * k, (y - 0.05 * s) * k
    draw.line([(x1, y1), (x2, y2)], fill=_decor_rgba(color, alpha), width=max(1, int(0.22 * s * k)))
    flag = [(x + 0.42 * s, y - 2.25 * s), (x + 1.15 * s, y - 1.85 * s),
            (x + 0.88 * s, y - 1.22 * s), (x + 0.42 * s, y - 1.15 * s)]
    draw.polygon([(px * k, py * k) for px, py in flag], fill=_decor_rgba(color, alpha))
    draw.ellipse(((x - 0.45 * s) * k, (y - 0.22 * s) * k, (x - 0.16 * s) * k, (y + 0.06 * s) * k),
                 fill=_decor_rgba((255, 245, 235), alpha * 0.65))


def _heart(draw: ImageDraw.ImageDraw, x: float, y: float, s: float, color, alpha: float):
    k = DECOR_SCALE
    r = s * 0.48
    draw.ellipse(((x - 2 * r) * k, (y - r) * k, (x) * k, (y + r) * k), fill=_decor_rgba(color, alpha))
    draw.ellipse(((x) * k, (y - r) * k, (x + 2 * r) * k, (y + r) * k), fill=_decor_rgba(color, alpha))
    draw.polygon([((x - 1.92 * r) * k, (y + 0.22 * r) * k), ((x + 1.92 * r) * k, (y + 0.22 * r) * k),
                  (x * k, (y + 2.15 * r) * k)], fill=_decor_rgba(color, alpha))


def _sparkle(draw: ImageDraw.ImageDraw, x: float, y: float, s: float, color, alpha: float):
    k = DECOR_SCALE
    pts = []
    for i in range(8):
        ang = -math.pi / 2 + i * math.pi / 4
        rad = s if i % 2 == 0 else s * 0.24
        pts.append(((x + math.cos(ang) * rad) * k, (y + math.sin(ang) * rad) * k))
    draw.polygon(pts, fill=_decor_rgba(color, alpha))


def draw_decor(decor: dict) -> Image.Image | None:
    kind = decor.get("kind")
    phase = decor.get("phase", 0.0)
    img = _decor_canvas()
    d = ImageDraw.Draw(img, "RGBA")
    k = DECOR_SCALE
    pink = (240, 110, 165)
    teal = (77, 196, 186)
    gold = (245, 205, 105)
    if kind == "notes":
        specs = [(62, 50, 0.00, 10.0, pink, 22.0),
                 (116, 44, 0.34, 8.0, teal, 19.0),
                 (398, 48, 0.64, 9.0, teal, 21.0),
                 (437, 39, 0.16, 7.0, pink, 17.0)]
        for x, y, off, size, color, rise in specs:
            p = (phase + off) % 1.0
            alpha = math.sin(math.pi * p) ** 0.7
            if alpha < 0.03:
                continue
            _note(d, x + 5 * math.sin(TAU * p + x), y - rise * p, size, color, alpha)
    elif kind == "hearts":
        items = [(66, 55, 7.0, pink, 0.0), (112, 34, 5.2, gold, 0.35), (407, 46, 6.4, pink, 0.62),
                 (442, 27, 4.6, teal, 0.22), (150, 24, 4.4, teal, 0.8)]
        for x, y, s, col, off in items:
            p = (phase + off) % 1.0
            alpha = math.sin(math.pi * p) ** 0.8
            if alpha < 0.04:
                continue
            yy = y - 20 * p
            if (int(x) + int(off * 100)) % 2 == 0:
                _heart(d, x, yy, s * (0.85 + 0.3 * p), col, alpha)
            else:
                _sparkle(d, x, yy, s * 1.2, col, alpha)
    elif kind == "zzz":
        glyphs = [(370, 66, 15.0, 0.0), (392, 44, 11.0, 0.33), (410, 26, 8.0, 0.66)]
        for x, y, s, off in glyphs:
            p = (phase + off) % 1.0
            alpha = math.sin(math.pi * p) ** 0.8
            if alpha < 0.04:
                continue
            yy = y - 13 * p
            pts = [((x) * k, (yy) * k), ((x + s) * k, (yy) * k), ((x + s * 0.15) * k, (yy + s) * k), ((x + s * 1.15) * k, (yy + s) * k)]
            d.line(pts, fill=_decor_rgba((22, 54, 58), alpha * 0.9), width=int(4.2 * k), joint="curve")
            d.line(pts, fill=_decor_rgba((116, 225, 214), alpha), width=int(2.2 * k), joint="curve")
    elif kind == "dots":
        for i, (x, y, s) in enumerate([(383, 46, 6.4), (402, 38, 5.0), (418, 31, 4.0)]):
            p = (phase * 1.0 + i * 0.18) % 1.0
            alpha = 0.35 + 0.55 * (0.5 + 0.5 * math.sin(TAU * phase * 2 + i * 0.9))
            _sparkle(d, x, y - 3 * math.sin(TAU * phase + i), s, teal, alpha * min(1.0, phase * 8, (1 - phase) * 8))
    elif kind == "sweat":
        # A single blue drop sliding down the right temple.
        p = max(0.0, min(1.0, phase))
        xy = (297.0, 103.0 + 23.0 * (p ** 0.8))
        alpha = min(1.0, phase * 6.0) * (1.0 - max(0.0, (phase - 0.8) / 0.2))
        if alpha > 0.03:
            x, y = xy
            outline = (32, 95, 108, int(alpha * 230))
            fillc = (135, 228, 238, int(alpha * 240))
            d.polygon([((x) * k, (y - 11) * k), ((x + 7) * k, (y + 2) * k), ((x - 7) * k, (y + 2) * k)], fill=outline)
            d.ellipse(((x - 8.4) * k, (y - 2) * k, (x + 8.4) * k, (y + 14) * k), fill=outline)
            d.polygon([((x) * k, (y - 7) * k), ((x + 4.8) * k, (y + 3) * k), ((x - 4.8) * k, (y + 3) * k)], fill=fillc)
            d.ellipse(((x - 6) * k, (y - 0.5) * k, (x + 6) * k, (y + 11.5) * k), fill=fillc)
            d.ellipse(((x - 3.3) * k, (y + 0.8) * k, (x - 0.5) * k, (y + 4.2) * k), fill=(255, 255, 255, int(alpha * 210)))
    elif kind == "exclaim":
        alpha = max(0.0, min(1.0, 1.0 - abs(phase - 0.28) / 0.42))
        if alpha > 0.03:
            x, y = 414.0, 34.0
            col = (240, 104, 153, int(alpha * 245))
            d.rounded_rectangle(((x - 3.6) * k, (y - 4) * k, (x + 3.6) * k, (y + 20) * k), radius=4 * k, fill=col)
            d.ellipse(((x - 4.2) * k, (y + 26) * k, (x + 4.2) * k, (y + 34.4) * k), fill=col)
    elif kind == "holo-pads":
        index = int(decor.get("index", 0))
        press_l = max(0.0, math.cos(TAU * index / 4.0))
        press_r = max(0.0, math.cos(TAU * (index - 2) / 4.0))
        _holo_pad(d, 111.0, 296.0, 72.0, 34.0, press_l, (index // 4) % 4, "L")
        _holo_pad(d, 318.0, 296.0, 72.0, 34.0, press_r, ((index - 2) // 4) % 4, "R")
    else:
        return None
    return _finish_decor(img)


def _holo_pad(draw: ImageDraw.ImageDraw, x: float, y: float, w: float, h: float,
              press: float, tap_index: int, side: str):
    """A split holographic keyboard half glowing under one hand."""
    k = DECOR_SCALE
    # Outer halo, glass body and rim.
    draw.rounded_rectangle(((x - 3) * k, (y - 3) * k, (x + w + 3) * k, (y + h + 3) * k),
                           radius=9 * k, fill=_decor_rgba((108, 236, 222), 0.16 + 0.20 * press))
    draw.rounded_rectangle((x * k, y * k, (x + w) * k, (y + h) * k),
                           radius=6 * k, fill=_decor_rgba((9, 40, 46), 0.78),
                           outline=_decor_rgba((123, 238, 226), 0.90), width=max(1, int(1.3 * k)))
    # Small cyan status LEDs at the top corners of the pad.
    for lx in (x + 5.0, x + w - 5.0):
        draw.ellipse(((lx - 1.1) * k, (y + 2.3) * k, (lx + 1.1) * k, (y + 4.5) * k),
                     fill=_decor_rgba((152, 248, 236), 0.85))
    cols, rows = 4, 2
    gap_x, gap_y = 3.0, 3.0
    key_w = (w - 12.0 - gap_x * (cols - 1)) / cols
    key_h = 8.0
    top = y + 8.0
    left = x + 6.0
    if side == "L":
        active_col = (1, 2, 0, 3)[tap_index % 4]
        active_row = tap_index % 2
    else:
        active_col = (2, 0, 3, 1)[tap_index % 4]
        active_row = (tap_index + 1) % 2
    for row in range(rows):
        for col in range(cols):
            kx = left + col * (key_w + gap_x)
            ky = top + row * (key_h + gap_y)
            active = press > 0.5 and row == active_row and col == active_col
            if active:
                draw.rounded_rectangle(((kx - 1.5) * k, (ky - 1.5) * k, (kx + key_w + 1.5) * k, (ky + key_h + 1.5) * k),
                                       radius=3.5 * k, fill=_decor_rgba((255, 140, 190), 0.48))
                draw.rounded_rectangle((kx * k, ky * k, (kx + key_w) * k, (ky + key_h) * k),
                                       radius=2 * k, fill=_decor_rgba((255, 159, 199), 0.98),
                                       outline=_decor_rgba((255, 238, 243), 0.96), width=max(1, int(0.8 * k)))
                # A tiny four-point glint above the struck key.
                _sparkle(draw, kx + key_w / 2.0, ky - 2.6, 3.4, (255, 190, 214), 0.88)
            else:
                shade = 0.58 if row == 0 else 0.48
                draw.rounded_rectangle((kx * k, ky * k, (kx + key_w) * k, (ky + key_h) * k),
                                       radius=2 * k, fill=_decor_rgba((74, 183, 176), shade),
                                       outline=_decor_rgba((166, 245, 234), 0.62), width=max(1, int(0.6 * k)))
    # Two short light ticks above the pad tie it visually to the hovering palm.
    if press > 0.5:
        for dx in (-16.0, 16.0):
            draw.line([((x + w / 2.0 + dx) * k, (y - 5.5) * k), ((x + w / 2.0 + dx * 0.82) * k, (y - 9.0) * k)],
                      fill=_decor_rgba((255, 180, 210), 0.85), width=max(1, int(0.9 * k)))


# ---------------------------------------------------------------------------
# Actions
# ---------------------------------------------------------------------------
def _blink(i: int, start: int, length: int = 4) -> bool:
    return start <= i < start + length


def _tail_pose(progress: float, amp_l: float, amp_r: float, phase_l: float = 0.25, phase_r: float = 0.95,
               cycles: float = 1.0, k: float = 0.0026) -> dict:
    return {"progress": progress, "tailLAmp": amp_l, "tailRAmp": amp_r, "tailLPhase": phase_l,
            "tailRPhase": phase_r, "tailCycles": cycles, "tailK": k}


def build_specs() -> dict[str, dict]:
    """Every action's metadata and its per-frame pose/expression/decor parameters."""
    actions: dict[str, dict] = {}

    def add(name, title, category, mode, fps, frames):
        actions[name] = {"id": name, "name": title, "category": category, "mode": mode, "fps": fps, "frames": frames}

    # -- idle: breathing, head micro-sway, tail sway, one blink per breath -----
    frames = []
    n = 40
    for i in range(n):
        t = i / n
        breath = 0.0055 * (0.5 - 0.5 * math.cos(TAU * t))
        tilt = 0.012 * math.sin(TAU * t)
        pose = {"progress": t, "breath": breath, "tilt": tilt, "hdx": 4.0 * math.sin(TAU * t),
                "lean": 0.0012 * math.sin(TAU * t), **_tail_pose(t, 38.0, 35.0, 0.25, 0.75, 1.0)}
        eyes = "half" if i in (28, 31) else "closed" if i in (29, 30) else "open"
        frames.append({"pose": pose, "eyes": eyes, "mouth": "original", "decor": None})
    add("idle", "待机 · 悠然呼吸", "MIKU · 待机", "loop", 10, frames)

    # -- idle-hum: a little humming sway -------------------------------------
    frames = []
    n = 32
    for i in range(n):
        t = i / n
        breath = 0.0036 * (0.5 - 0.5 * math.cos(TAU * 2 * t))
        tilt = 0.022 * math.sin(TAU * 2 * t)
        pose = {"progress": t, "breath": breath, "tilt": tilt, "lean": 0.0032 * math.sin(TAU * 2 * t),
                "hdx": 4.5 * math.sin(TAU * 2 * t), **_tail_pose(t, 58.0, 52.0, 0.4, 1.2, 2.0)}
        if i == 0:
            eyes, mouth = "open", "original"
        elif 12 <= i <= 19:
            eyes, mouth = "wink", "hum"
        elif _blink(i, 24):
            eyes, mouth = ("half" if i in (24, 27) else "closed"), "smile_small"
        else:
            eyes, mouth = "open", "hum" if i >= 4 else "original"
        frames.append({"pose": pose, "eyes": eyes, "mouth": mouth, "decor": {"kind": "notes", "phase": t}})
    add("idle-hum", "待机 · 轻哼小曲", "MIKU · 待机", "loop", 12, frames)

    # -- idle-look: curious head tilt ----------------------------------------
    frames = []
    n = 32
    for i in range(n):
        t = i / n
        sway = 0.5 - 0.5 * math.cos(TAU * t)
        pose = {"progress": t, "breath": 0.004 * sway, "tilt": 0.046 * math.sin(TAU * t),
                "hdx": -5.0 * math.sin(TAU * t), "lean": 0.0028 * math.sin(TAU * t),
                **_tail_pose(t, 31.0, 29.0, 1.7, 2.5, 1.0)}
        if i == 0:
            eyes, mouth = "open", "original"
        elif _blink(i, 18):
            eyes, mouth = ("half" if i in (18, 21) else "closed"), "hum" if i < 20 else "smile_small"
        elif 5 <= i <= 23:
            eyes, mouth = "open", "o" if i >= 8 else "hum"
        else:
            eyes, mouth = "open", "original" if i < 5 else "smile_small"
        frames.append({"pose": pose, "eyes": eyes, "mouth": mouth, "decor": None})
    add("idle-look", "待机 · 歪头好奇", "MIKU · 待机", "loop", 10, frames)

    # -- thinking -----------------------------------------------------------
    frames = []
    n = 24
    for i in range(n):
        t = i / n
        e = 0.5 - 0.5 * math.cos(TAU * t)
        pose = {"progress": t, "breath": 0.003 * e, "tilt": 0.043 * e, "hdx": -5.0 * e,
                "hdy": 2.0 * e, "lean": -0.0025 * e, **_tail_pose(t, 32.0, 29.0, 0.6, 1.5, 1.0)}
        eyes, mouth = "focus", "think"
        decor = None if i == 0 or i == n - 1 else {"kind": "dots", "phase": t}
        frames.append({"pose": pose, "eyes": eyes, "mouth": mouth, "decor": decor})
    add("thinking", "思考 · 托腮琢磨", "MIKU · 工作", "loop", 10, frames)

    # -- typing: alternating finger taps on a split holographic keyboard ------
    frames = []
    n = 16
    for i in range(n):
        t = i / n
        # Left hand strikes on frames 0, 4, 8, 12; right hand answers two
        # frames later. Each strike also lights one key on its own half-pad.
        press_l = max(0.0, math.cos(TAU * i / 4.0))
        press_r = max(0.0, math.cos(TAU * (i - 2) / 4.0))
        pose = {"progress": t, "breath": 0.0035 * (0.5 - 0.5 * math.cos(TAU * 4 * t)),
                "dy": 2.4 * math.sin(TAU * 4 * t), "tilt": 0.010 * math.sin(TAU * 2 * t),
                "lean": 0.0016 * math.sin(TAU * 4 * t), "hdx": 1.6 * math.sin(TAU * 2 * t),
                "handL": 20.0 * press_l, "handR": 20.0 * press_r,
                **_tail_pose(t, 31.0, 28.0, 0.5, 1.3, 2.0)}
        if i == 8:
            eyes, mouth = "closed", "smile_small"
        else:
            eyes, mouth = "focus", "smile_small"
        frames.append({"pose": pose, "eyes": eyes, "mouth": mouth,
                       "decor": {"kind": "holo-pads", "phase": t, "index": i, "first": True}})
    add("typing", "工作 · 噼啪打字", "MIKU · 工作", "loop", 12, frames)

    # -- music: grooving, singing and floating notes -------------------------
    frames = []
    n = 32
    for i in range(n):
        t = i / n
        pose = {"progress": t, "breath": 0.005 * (0.5 - 0.5 * math.cos(TAU * 2 * t)),
                "dy": 4.5 * math.sin(TAU * 4 * t), "tilt": 0.03 * math.sin(TAU * 2 * t),
                "lean": 0.0055 * math.sin(TAU * 2 * t), "hdx": 4.0 * math.sin(TAU * 2 * t),
                **_tail_pose(t, 82.0, 76.0, 0.2, 1.1, 2.0)}
        if i == 0:
            eyes, mouth = "open", "original"
        elif i == 8 or i == 9 or i == 10:
            eyes = ("half" if i == 8 else "closed" if i == 9 else "half")
            mouth = "hum"
        elif 13 <= i <= 16:
            eyes, mouth = "wink", "laugh"
        elif 22 <= i <= 25:
            eyes, mouth = "happy", "laugh"
        else:
            eyes, mouth = "open", "hum"
        frames.append({"pose": pose, "eyes": eyes, "mouth": mouth, "decor": {"kind": "notes", "phase": t}})
    add("music", "音乐 · 歌声与节拍", "MIKU · 舞台", "loop", 12, frames)

    # -- happy: bouncing joy -------------------------------------------------
    frames = []
    n = 24
    for i in range(n):
        t = i / n
        hop = abs(math.sin(TAU * 2 * t))
        pose = {"progress": t, "breath": 0.004 * (0.5 - 0.5 * math.cos(TAU * 2 * t)),
                "dy": -32.0 * hop, "tilt": 0.034 * math.sin(TAU * 2 * t),
                "lean": 0.010 * math.sin(TAU * t), "hdx": 5.0 * math.sin(TAU * 2 * t),
                **_tail_pose(t, 78.0, 72.0, 0.2, 1.0, 2.0)}
        if i == 0:
            eyes, mouth = "open", "original"
        else:
            eyes, mouth = "happy", "laugh"
        frames.append({"pose": pose, "eyes": eyes, "mouth": mouth, "decor": {"kind": "hearts", "phase": t}})
    add("happy", "开心 · 雀跃星星", "MIKU · 反应", "loop", 12, frames)

    # -- error: drooped head, sad eyes, sweat drop ---------------------------
    frames = []
    n = 24
    for i in range(n):
        t = i / n
        e = 0.5 - 0.5 * math.cos(TAU * t)
        pose = {"progress": t, "breath": 0.003 * e, "tilt": -0.03 * e + 0.013 * math.sin(TAU * 3 * t),
                "hdy": 4.0 * e, "lean": 0.013 * math.sin(TAU * 3 * t) * e,
                **_tail_pose(t, 22.0, 20.0, 1.5, 2.3, 1.0)}
        eyes, mouth = "sad", "frown"
        decor = {"kind": "sweat", "phase": max(0.0, (t - 0.08) / 0.84)}
        frames.append({"pose": pose, "eyes": eyes, "mouth": mouth, "decor": decor if i else None})
    add("error", "委屈 · 垂头冒汗", "MIKU · 反应", "loop", 10, frames)

    # -- sleeping: slow breath, closed eyes, drifting Zs ---------------------
    frames = []
    n = 24
    for i in range(n):
        t = i / n
        e = 0.5 - 0.5 * math.cos(TAU * t)
        pose = {"progress": t, "breath": 0.006 * e, "tilt": -0.035 * e, "hdy": 5.0 * e,
                "lean": -0.006 * e, **_tail_pose(t, 13.0, 12.0, 0.5, 1.3, 1.0)}
        frames.append({"pose": pose, "eyes": "sleep", "mouth": "sleep",
                       "decor": {"kind": "zzz", "phase": t} if i else None})
    add("sleeping", "小憩 · 安稳入睡", "MIKU · 状态", "loop", 8, frames)

    # -- waking: eyes open, stretch up then settle ---------------------------
    frames = []
    n = 14
    for i in range(n):
        u = i / (n - 1)
        s = math.sin(math.pi * u)
        pose = {"progress": u, "breath": 0.012 * s, "dy": -16.0 * s, "tilt": 0.022 * s,
                "lean": 0.008 * s, **_tail_pose(u, 44.0, 40.0, 0.4, 1.2, 1.0)}
        if i == 0:
            eyes, mouth = "sleep", "sleep"
        elif i <= 3:
            eyes, mouth = "half", "o"
        elif i <= 8:
            eyes, mouth = "open", "o"
        else:
            eyes, mouth = "open", "smile_small"
        frames.append({"pose": pose, "eyes": eyes, "mouth": mouth, "decor": None})
    add("waking", "醒来 · 伸个懒腰", "MIKU · 状态", "once", 12, frames)

    # -- poke: startled one-shot recoil --------------------------------------
    frames = []
    n = 14
    for i in range(n):
        u = i / (n - 1)
        osc = math.sin(TAU * 1.8 * u) * math.exp(-2.5 * u)
        hop = abs(math.sin(math.pi * min(1.0, u * 2.2))) * math.exp(-1.8 * u)
        pose = {"progress": u, "breath": 0.004 * math.sin(math.pi * u),
                "dy": -16.0 * hop, "lean": -0.038 * osc, "tilt": 0.046 * osc,
                "hdx": 6.0 * osc, "hdy": -2.0 * hop, **_tail_pose(u, 58.0, 54.0, 0.2, 1.1, 1.4)}
        if i == 0:
            eyes, mouth = "open", "original"
        elif i <= 7:
            eyes, mouth = "open", "o"
        elif i <= 10:
            eyes, mouth = "half", "o"
        else:
            eyes, mouth = "open", "smile_small"
        decor = {"kind": "exclaim", "phase": u} if 1 <= i <= 6 else None
        frames.append({"pose": pose, "eyes": eyes, "mouth": mouth, "decor": decor})
    add("poke", "被戳 · 惊了一下", "MIKU · 反应", "once", 14, frames)

    # -- tickle: giggling wiggle --------------------------------------------
    frames = []
    n = 20
    for i in range(n):
        u = i / (n - 1)
        hop = abs(math.sin(TAU * 2.2 * u))
        pose = {"progress": u, "breath": 0.004 * (0.5 - 0.5 * math.cos(TAU * 2.2 * u)),
                "dy": -22.0 * hop, "tilt": 0.04 * math.sin(TAU * 2.8 * u),
                "lean": 0.012 * math.sin(TAU * 2.4 * u), "hdx": 5.0 * math.sin(TAU * 3.0 * u),
                **_tail_pose(u, 80.0, 76.0, 0.3, 1.2, 2.0)}
        if i == 0:
            eyes, mouth = "open", "original"
        else:
            eyes, mouth = "happy", "laugh"
        frames.append({"pose": pose, "eyes": eyes, "mouth": mouth, "decor": {"kind": "hearts", "phase": u}})
    add("tickle", "咯吱 · 咯咯笑不停", "MIKU · 反应", "once", 14, frames)

    # -- drag: swaying while held -------------------------------------------
    frames = []
    n = 16
    for i in range(n):
        t = i / n
        pose = {"progress": t, "breath": 0.003 * (0.5 - 0.5 * math.cos(TAU * 2 * t)),
                "dy": -14.0 * (0.5 - 0.5 * math.cos(TAU * 2 * t)),
                "dx": 9.0 * math.sin(TAU * 2 * t), "lean": 0.026 * math.sin(TAU * 2 * t),
                "tilt": 0.018 * math.sin(TAU * 2 * t), **_tail_pose(t, 66.0, 62.0, 0.5, 1.3, 2.0)}
        if i == 0:
            eyes, mouth = "open", "original"
        elif i in (7,):
            eyes, mouth = "closed", "hum"
        elif i in (6, 8):
            eyes, mouth = "half", "hum"
        else:
            eyes, mouth = "open", "hum"
        frames.append({"pose": pose, "eyes": eyes, "mouth": mouth, "decor": None})
    add("drag", "悬空 · 晃来晃去", "MIKU · 互动", "loop", 12, frames)

    return actions


MAPPINGS = {
    "idle": ["idle"],
    "extra": ["idle-hum", "idle-look"],
    "waiting": ["idle-look"],
    "thinking": ["thinking"],
    "writing": ["typing"],
    "preparing": ["idle"],
    "read": ["typing"],
    "write": ["typing"],
    "edit": ["typing"],
    "terminal": ["typing"],
    "search": ["thinking"],
    "web": ["idle-look"],
    "tool": ["typing"],
    "typing": ["typing"],
    "music": ["music"],
    "building": ["typing"],
    "assisting": ["idle-hum"],
    "conducting": ["music"],
    "compacting": ["thinking"],
    "notification": ["happy"],
    "happy": ["happy"],
    "error": ["error"],
    "sleeping": ["sleeping"],
    "waking": ["waking"],
    "poke-left": ["poke"],
    "poke-right": ["poke"],
    "tickle": ["tickle"],
    "drag": ["drag"],
    "landing": ["waking"],
    "input": ["idle-look"],
}


# ---------------------------------------------------------------------------
# Pack output
# ---------------------------------------------------------------------------
def build_avatar(rig: Rig) -> None:
    """A 512 px head portrait with a soft teal gradient for the settings card."""
    rgba = np.dstack([rig.rgb, np.clip(rig.cutout[..., 3] * 255.0, 0, 255).round().astype(np.uint8)])
    patch = Image.fromarray(rgba, "RGBA").crop((700, 205, 1400, 905)).resize((460, 460), Image.LANCZOS)
    bd = np.zeros((512, 512, 4), np.float32)
    yy, xx = np.mgrid[0:512, 0:512].astype(np.float32)
    t = np.clip((xx + yy) / 1024.0, 0, 1)
    bd[..., 0] = 208 + (247 - 208) * (1 - t)
    bd[..., 1] = 247 + (221 - 247) * t
    bd[..., 2] = 242 + (232 - 242) * t
    bd[..., 3] = 255
    avatar = Image.fromarray(bd.astype(np.uint8), "RGBA")
    avatar.alpha_composite(patch, (26, 26))
    avatar.save(PACK / "avatar.webp", "WEBP", quality=88, method=6)


def write_pack(actions: dict[str, dict], renderer: Renderer, only: set[str] | None, no_sheets: bool):
    (PACK / "spritesheet").mkdir(parents=True, exist_ok=True)
    DEBUG.mkdir(parents=True, exist_ok=True)
    for stale in (PACK / "spritesheet").glob("*.webp"):
        if stale.stem == "miku-reference":
            stale.unlink()
    rows_meta = []
    for name, action in actions.items():
        frames = action["frames"]
        n = len(frames)
        rows = math.ceil(n / COLUMNS)
        sheet_path = PACK / "spritesheet" / f"{name}.webp"
        dump_dir = DEBUG / "frames" / name
        dump_dir.mkdir(parents=True, exist_ok=True)
        if only is not None and name not in only:
            # Keep the previous sheet metadata when only rebuilding a subset.
            if sheet_path.exists():
                rows_meta.append(_action_meta(action, rows))
            continue
        sheet = Image.new("RGBA", (FRAME * COLUMNS, FRAME * rows), (0, 0, 0, 0))
        for i, spec in enumerate(frames):
            frame = renderer.render(spec["pose"], spec["eyes"], spec["mouth"], spec["decor"], i)
            if spec.get("save", True):
                frame.save(dump_dir / f"{i:03d}.png")
            sheet.alpha_composite(frame, ((i % COLUMNS) * FRAME, (i // COLUMNS) * FRAME))
            if i == 0:
                edge = np.asarray(frame)[..., 3] > 55
                yy, xx = np.where(edge)
                action["first_bounds"] = (int(xx.min()), int(yy.min()), int(xx.max()), int(yy.max()))
        if not no_sheets:
            quality = action.get("quality", 84)
            sheet.save(sheet_path, "WEBP", quality=quality, method=6, exact=False)
            size_mb = sheet_path.stat().st_size / (1024 * 1024)
            print(f"{name}: {n} frames, sheet {sheet.size}, {size_mb:.2f} MiB, transparent bounds {action.get('first_bounds')}")
            if size_mb > 11.5:
                raise RuntimeError(f"{name} sheet is too large for the 12 MiB import limit ({size_mb:.2f} MiB)")
        rows_meta.append(_action_meta(action, rows))
    if only is None:
        doc = {"schemaVersion": 1, "animations": rows_meta}
        (PACK / "actions.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (PACK / "mappings.json").write_text(json.dumps(MAPPINGS, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        # Touch metadata already written by hand-maintained pack files only when they are absent.
    else:
        # Rebuild actions.json from metadata for all actions, using existing rows for the skipped ones.
        if (PACK / "actions.json").exists():
            old = json.loads((PACK / "actions.json").read_text(encoding="utf-8"))
            by_id = {row["id"]: row for row in old.get("animations", [])}
            merged = []
            for row in rows_meta:
                if row["id"] not in only and row["id"] in by_id:
                    merged.append(by_id[row["id"]])
                else:
                    merged.append(row)
            (PACK / "actions.json").write_text(json.dumps({"schemaVersion": 1, "animations": merged}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _action_meta(action: dict, rows: int) -> dict:
    n = len(action["frames"])
    return {
        "id": action["id"],
        "name": action["name"],
        "category": action["category"],
        "mode": action["mode"],
        "sources": {"webp": f"spritesheet/{action['id']}.webp"},
        "spritesheet": {
            "frameWidth": FRAME,
            "frameHeight": FRAME,
            "columns": COLUMNS,
            "rows": rows,
            "frameCount": n,
            "fps": action["fps"],
        },
        "still": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", help="comma-separated action ids to render")
    parser.add_argument("--no-sheets", action="store_true", help="render frame PNGs only")
    parser.add_argument("--debug-rig", action="store_true", help="write rig check images")
    parser.add_argument("--debug-only", action="store_true", help="stop after writing rig check images")
    parser.add_argument("--avatar-only", action="store_true", help="only rebuild the avatar from the rig cut-out")
    args = parser.parse_args()
    DEBUG.mkdir(parents=True, exist_ok=True)
    print("Building cut-out, twintail masks and expression variants ...", flush=True)
    rig = Rig(REFERENCE)
    if args.avatar_only:
        build_avatar(rig)
        print("Avatar rebuilt.")
        return
    if args.debug_rig:
        Image.fromarray((rig.cutout[..., 3] * 255).astype(np.uint8), "L").save(DEBUG / "alpha.png")
        for color in ("open", "focus", "half", "closed", "happy", "sleep", "wink", "sad"):
            rgba = rig.variant(color, "original")
            Image.fromarray(rgba[..., :3]).crop((840, 530, 1280, 800)).save(DEBUG / f"face-{color}.png")
        for m in ("smile_small", "think", "frown", "o", "hum", "sleep", "laugh", "laugh_big"):
            rgba = rig.variant("open", m)
            Image.fromarray(rgba[..., :3]).crop((980, 670, 1150, 800)).save(DEBUG / f"mouth-{m}.png")
    if args.debug_only:
        return
    renderer = Renderer(rig)
    actions = build_specs()
    only = set(args.only.split(",")) if args.only else None
    write_pack(actions, renderer, only, args.no_sheets)
    if only is None and not args.no_sheets:
        build_avatar(rig)
    print("Done.")


if __name__ == "__main__":
    main()
