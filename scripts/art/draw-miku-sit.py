#!/usr/bin/env python3
"""Draw the seated Miku idle / doze / wake actions from the user-supplied sitting reference.

The supplied sitting sheet has a bench and a soft ground shadow. This script
cuts the character out, drops the bench, splits the two twintails from the
body, blinks with repainted eyelids and animates breathing, head tilt, tail
sway and gently swinging boots. The seated sheet is 480 x 640 per frame so the
boots can hang below the 120 px mascot box; pack.css re-seats its origin.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = ROOT / "docs" / "miku" / "reference-poses" / "sit.png"
PACK = ROOT / "miku-pack"
DEBUG = ROOT / ".debug" / "miku"
SIT_FRAMES = DEBUG / "sit-frames"

SRC = 1536
FRAME_W = 480
FRAME_H = 640
COLUMNS = 8
TAU = math.tau

# Seated rig geometry in the 1536 px reference space.
NECK_X, NECK_Y = 780.0, 632.0
SEAT_Y = 1000.0
TAIL_Y0, TAIL_Y1 = 218.0, 1285.0
LEG_Y0, LEG_Y1 = 1035.0, 1410.0

EYES = {
    "left": (676.5, 484.0, 47.0, 45.0),
    "right": (862.5, 473.0, 49.0, 45.0),
}


def flood(mask: np.ndarray, seed: tuple[int, int]) -> np.ndarray:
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


def load_draw_module():
    spec = importlib.util.spec_from_file_location("draw_miku_base", ROOT / "scripts" / "art" / "draw-miku.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------------------
# Cut-out and layers
# ---------------------------------------------------------------------------
class SitRig:
    def __init__(self, reference: Path):
        img = Image.open(reference).convert("RGB")
        if img.size != (SRC, SRC):
            raise ValueError("the sitting reference must be 1536 x 1536")
        self.rgb = np.asarray(img).astype(np.int16)
        rgb = self.rgb.astype(np.float32)
        r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        lum = 0.299 * r + 0.587 * g + 0.114 * b
        sat = rgb.max(2) - rgb.min(2)
        self.lum = lum

        # White page, pale bench surfaces and the soft ground shadow are all
        # low-saturation light areas reachable from the page border.
        bgish = (sat < 60) & (lum > 120)
        arr = Image.fromarray((bgish.astype(np.uint8) * 255), "L").copy()
        ImageDraw.floodfill(arr, (0, 0), 128, thresh=0)
        outer = np.asarray(arr) == 128
        solid = ~outer

        removed = np.zeros_like(solid)
        blue = solid & (self.rgb[..., 2] > self.rgb[..., 1] + 2) & (self.rgb[..., 1] > self.rgb[..., 0] + 2) & (sat < 60) & (lum > 120) & (lum < 235)
        for seed in [(160, 1035), (1390, 1050)]:
            if blue[seed[1], seed[0]]:
                removed |= flood(blue, seed) & solid
        light = bgish & solid
        for seed in [(1115, 911), (457, 919), (874, 831), (1002, 407)]:
            if light[seed[1], seed[0]]:
                removed |= flood(light, seed)
        solid &= ~removed
        # Keep only the character component.
        solid = flood(solid, (700, 520))
        self.solid = solid

        # Anti-aliased ink edge matte, using the actual local backdrop.
        solid_u8 = Image.fromarray((solid * 255).astype(np.uint8), "L")
        eroded = np.asarray(solid_u8.filter(ImageFilter.MinFilter(7))) > 0
        dilated = np.asarray(solid_u8.filter(ImageFilter.MaxFilter(3))) > 0
        edge_band = dilated & ~eroded
        bg_known = outer | removed
        premul = rgb * bg_known[..., None]

        def blur(a: np.ndarray, radius: float) -> np.ndarray:
            return np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32)

        known = bg_known.astype(np.float32) * 255.0
        bg_est = np.stack([blur(premul[..., c], 5) for c in range(3)], -1) / np.maximum(blur(known, 5) / 255.0, 1e-3)[..., None]
        l_bg = 0.299 * bg_est[..., 0] + 0.587 * bg_est[..., 1] + 0.114 * bg_est[..., 2]
        alpha = solid.astype(np.float32)
        ink = 32.0
        coverage = np.clip((l_bg - lum) / np.maximum(l_bg - ink, 1.0), 0.0, 1.0)
        alpha[edge_band] = np.where(solid[edge_band], coverage[edge_band], 0.0)
        outer_ring = dilated & ~solid
        alpha[outer_ring] = np.clip((l_bg[outer_ring] - lum[outer_ring]) / np.maximum(l_bg[outer_ring] - ink, 1.0) - 0.18, 0.0, 1.0)
        alpha = np.clip(alpha, 0.0, 1.0)
        rgb_out = rgb / 255.0
        part = (alpha > 0.02) & (alpha < 0.98)
        a3 = alpha[..., None]
        rgb_out[part] = np.clip((rgb_out[part] - (1 - a3[part]) * (bg_est[part] / 255.0)) / a3[part], 0.0, 1.0)
        self.cutout = np.dstack([rgb_out, alpha])
        self.cut_bool = self.cutout[..., 3] > 8 / 255.0

        self._build_tails()
        self._build_face()
        self.body_alpha = self.cutout[..., 3] * (~self.tail_all)
        self.tail_layers = {"L": self._tail_premul(self.tail_left), "R": self._tail_premul(self.tail_right)}
        self.variants: dict[str, np.ndarray] = {}

    def _build_tails(self) -> None:
        r, g, b = self.rgb[..., 0], self.rgb[..., 1], self.rgb[..., 2]
        cut = self.cut_bool
        teal = (g - r > 22) & (b - r > 12) & (g > 90) & (g < 245)
        paint = cut & (teal | ((g >= r - 16) & (g >= b - 6) & (g > 140)))
        near_bg = morph(~cut, 13, True)
        outline_zone = morph(cut & (self.lum < 160), 9, True)
        self.tail_masks = {}
        for name, seed in (("left", (250, 1050)), ("right", (1300, 1050))):
            closed = flood(paint, seed)
            # Interior ink lines enclosed by paint belong to the moving tail.
            inv = Image.fromarray((~closed).astype(np.uint8) * 255, "L").copy()
            ImageDraw.floodfill(inv, (0, 0), 128, thresh=0)
            outside = np.asarray(inv) == 128
            closed |= ~closed & ~outside
            ring = morph(closed, 21, True) & cut & ~closed & near_bg & outline_zone
            self.tail_masks[name] = closed | ring
        self.tail_left = self.tail_masks["left"]
        self.tail_right = self.tail_masks["right"]
        self.tail_all = self.tail_left | self.tail_right

    def _build_face(self) -> None:
        rgb = self.rgb.astype(np.float32)
        r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        lum = self.lum
        yy, xx = np.mgrid[0:SRC, 0:SRC]

        def blur(a: np.ndarray, radius: float) -> np.ndarray:
            return np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32)

        skin_like = (r > 180) & (g > 135) & (b > 115) & (r - b > 8) & (r - g < 55) & (lum > 145)
        good = skin_like & (xx > 600) & (xx < 950) & (yy > 395) & (yy < 650)
        numerator = np.stack([blur(rgb[..., c] * good, 20) for c in range(3)], -1)
        denominator = blur(good.astype(np.float32) * 255.0, 20) / 255.0
        mean_skin = np.array([247.0, 228.0, 212.0], np.float32)
        est = numerator / np.maximum(denominator[..., None], 1e-4)
        est[denominator < 2e-3] = mean_skin
        self.skin_est = np.clip(est, 0, 255)
        hair_bright = (g - r > 22) & (g > 150) & (b - r > 12)
        self.eye_masks = {}
        for name, (cx, cy, rx, ry) in EYES.items():
            ellipse = ellipse_mask(cx, cy, rx, ry)
            seed = (int(cx), int(cy + 4))
            material = ellipse & ~skin_like
            if not material[seed[1], seed[0]]:
                ys, xs = np.where(material)
                if not len(xs):
                    raise RuntimeError(f"no eye material in {name}")
                order = np.argsort((xs - cx) ** 2 + (ys - cy) ** 2)
                seed = (int(xs[order[0]]), int(ys[order[0]]))
            core = flood(material, seed)
            grown = core | (morph(core, 11, True) & ellipse & ~hair_bright)
            self.eye_masks[name] = {"fill": grown, "ellipse": ellipse}
        self._ccache: dict[str, np.ndarray] = {}

    def _tail_premul(self, mask: np.ndarray) -> np.ndarray:
        rgba = self.cutout
        a = rgba[..., 3] * mask
        return np.dstack([rgba[..., :3] * a[..., None], a]).astype(np.float32)

    def variant(self, eyes: str) -> np.ndarray:
        if eyes in self._ccache:
            return self._ccache[eyes]
        rgb = self.rgb.astype(np.uint8).copy()
        yy = np.mgrid[0:SRC, 0:SRC][0]
        if eyes in ("half", "closed"):
            for name in ("left", "right"):
                mask = self.eye_masks[name]["fill"]
                if eyes == "half":
                    cut_y = 493 if name == "left" else 482
                    mask = mask & (yy < cut_y)
                rgb[mask] = np.clip(self.skin_est[mask], 0, 255).astype(np.uint8)
            marks = sit_marks(eyes)
            if marks is not None:
                overlay, (x0, y0) = marks
                arr = np.asarray(overlay).astype(np.float32)
                h, w = arr.shape[:2]
                base = rgb[y0:y0 + h, x0:x0 + w].astype(np.float32)
                a = arr[..., 3:4] / 255.0
                rgb[y0:y0 + h, x0:x0 + w] = np.clip(base * (1 - a) + arr[..., :3] * a, 0, 255).astype(np.uint8)
        rgba = np.dstack([rgb, np.clip(self.body_alpha * 255.0, 0, 255).round().astype(np.uint8)])
        self._ccache[eyes] = rgba
        return rgba


# ---------------------------------------------------------------------------
# Blink drawings (1536 px reference space)
# ---------------------------------------------------------------------------
INK = (18, 24, 24, 255)
MARK_BOX = (600, 395, 950, 625)


def _bezier(p0, p1, p2, n=40):
    ts = np.linspace(0.0, 1.0, n)[:, None]
    p0, p1, p2 = (np.asarray(p, np.float32) for p in (p0, p1, p2))
    return (1 - ts) ** 2 * p0 + 2 * (1 - ts) * ts * p1 + ts ** 2 * p2


def _stroke(draw, pts, width, fill, scale, x0, y0):
    pp = [((float(x) - x0) * scale, (float(y) - y0) * scale) for x, y in pts]
    w = max(1, int(round(width * scale)))
    draw.line(pp, fill=fill, width=w, joint="curve")
    rad = w / 2.0
    for x, y in (pp[0], pp[-1]):
        draw.ellipse((x - rad, y - rad, x + rad, y + rad), fill=fill)


def sit_marks(eyes: str):
    x0, y0, x1, y1 = MARK_BOX
    scale = 4
    overlay = Image.new("RGBA", ((x1 - x0) * scale, (y1 - y0) * scale), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    if eyes == "closed":
        pts = _bezier((632, 494), (678, 536), (723, 489), 52)
        _stroke(draw, pts, 9.0, INK, scale, x0, y0)
        _stroke(draw, [(636, 500), (624, 508)], 5.5, INK, scale, x0, y0)
        pts = _bezier((815, 484), (863, 525), (911, 479), 52)
        _stroke(draw, pts, 9.0, INK, scale, x0, y0)
        _stroke(draw, [(904, 489), (916, 496)], 5.5, INK, scale, x0, y0)
    elif eyes == "half":
        pts = _bezier((633, 494), (678, 482), (723, 488), 40)
        _stroke(draw, pts, 8.0, INK, scale, x0, y0)
        pts = _bezier((815, 482), (863, 470), (910, 478), 40)
        _stroke(draw, pts, 8.0, INK, scale, x0, y0)
    else:
        return None
    return overlay.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0)


# ---------------------------------------------------------------------------
# Rig renderer
# ---------------------------------------------------------------------------
def _head_weight(y: np.ndarray) -> np.ndarray:
    x = np.clip((y - 595.0) / (735.0 - 595.0), 0.0, 1.0)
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
    return amp * w * (np.sin(TAU * cycles * progress + lag) - np.sin(lag))


class SitRenderer:
    def __init__(self, rig: SitRig):
        self.rig = rig
        self.view = 1024
        self.src_scale = self.view / SRC
        self.render_side = 960
        coords = (np.arange(self.render_side, dtype=np.float32) + 0.5) * (SRC / self.render_side) - 0.5
        self.qy, self.qx = np.meshgrid(coords, coords, indexing="ij")
        self.tail_layers = {side: self._downscale(layer) for side, layer in rig.tail_layers.items()}
        self.body_layers: dict[str, np.ndarray] = {}

    @staticmethod
    def _downscale(premul: np.ndarray) -> np.ndarray:
        alpha = np.clip(premul[..., 3:4], 1e-6, 1.0)
        rgb = np.clip(premul[..., :3] / alpha, 0.0, 1.0)
        rgba = np.dstack([rgb * 255.0, premul[..., 3] * 255.0]).round().astype(np.uint8)
        small = Image.fromarray(rgba, "RGBA").convert("RGBa").resize((1024, 1024), Image.LANCZOS).convert("RGBA")
        arr = np.asarray(small).astype(np.float32) / 255.0
        return np.dstack([arr[..., :3] * arr[..., 3:4], arr[..., 3:4]]).astype(np.float32)

    @staticmethod
    def _sample(premul: np.ndarray, sx: np.ndarray, sy: np.ndarray) -> np.ndarray:
        h, w = premul.shape[:2]
        x = np.clip(sx, 0.0, w - 1.001)
        y = np.clip(sy, 0.0, h - 1.001)
        x0 = x.astype(np.int32)
        y0 = y.astype(np.int32)
        fx = (x - x0)[..., None].astype(np.float32)
        fy = (y - y0)[..., None].astype(np.float32)
        a = premul[y0, x0]; b = premul[y0, x0 + 1]; c = premul[y0 + 1, x0]; d = premul[y0 + 1, x0 + 1]
        return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy

    def _inverse_body(self, pose: dict):
        qx = self.qx - pose.get("dx", 0.0)
        qy = self.qy - pose.get("dy", 0.0)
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
            qx = 780.0 + (qx - 780.0) / (1.0 + breath * 0.12)
            qy = SEAT_Y + (qy - SEAT_Y) / (1.0 + breath)
        return qx, qy

    def render(self, pose: dict, eyes: str, decor=None, frame_index: int = 0) -> Image.Image:
        body = self.body_layers.get(eyes)
        if body is None:
            rgba = self.rig.variant(eyes)
            alpha = rgba[..., 3].astype(np.float32) / 255.0
            premul = np.dstack([rgba[..., :3].astype(np.float32) / 255.0 * alpha[..., None], alpha])
            body = self._downscale(premul)
            self.body_layers[eyes] = body
        sx, sy = self._inverse_body(pose)
        sx_s, sy_s = sx * self.src_scale, sy * self.src_scale
        # Legs swing below the seat like a pendulum; the field fades to zero at the hips.
        leg_amp = pose.get("legAmp", 0.0)
        if abs(leg_amp) > 1e-9:
            t = np.clip((sy - LEG_Y0) / (LEG_Y1 - LEG_Y0), 0.0, 1.0)
            w = t * t * (3.0 - 2.0 * t)
            leg_dx = leg_amp * w * math.sin(pose.get("legPhase", 0.0))
        else:
            leg_dx = np.zeros_like(sx)
        out = self._sample(body, sx_s - leg_dx * self.src_scale, sy_s)
        for side, layer in self.tail_layers.items():
            disp = _tail_disp(sx, sy, side, pose) * self.src_scale
            ts = self._sample(layer, sx_s - disp, sy_s)
            out = out + ts * (1.0 - out[..., 3:4])
        a = np.clip(out[..., 3], 0.0, 1.0)
        rgb = np.zeros_like(out[..., :3])
        nz = a > 1e-5
        rgb[nz] = out[..., :3][nz] / a[nz, None]
        rgba8 = np.dstack([np.clip(rgb, 0.0, 1.0) * 255.0, a * 255.0]).round().astype(np.uint8)
        frame = Image.fromarray(rgba8, "RGBA").convert("RGBa").resize((FRAME_W, FRAME_W), Image.LANCZOS).convert("RGBA")
        if decor is not None and frame_index != 0:
            overlay = self.draw_decor(decor)
            if overlay is not None:
                frame = Image.alpha_composite(frame, overlay)
        canvas = Image.new("RGBA", (FRAME_W, FRAME_H), (0, 0, 0, 0))
        canvas.alpha_composite(frame, (0, 0))
        return canvas

    @staticmethod
    def draw_decor(decor: dict) -> Image.Image | None:
        module = load_draw_module()
        return module.draw_decor(decor)


# ---------------------------------------------------------------------------
# Actions
# ---------------------------------------------------------------------------
def action_specs() -> dict[str, dict]:
    actions: dict[str, dict] = {}

    # idle: gentle seated breathing, optical head tilt, twintails sway, swinging boots, one blink.
    frames = []
    n = 40
    for i in range(n):
        t = i / n
        breath = 0.0065 * (0.5 - 0.5 * math.cos(TAU * t))
        pose = {
            "progress": t, "breath": breath,
            "tilt": 0.016 * math.sin(TAU * t),
            "hdx": 3.0 * math.sin(TAU * t),
            "tailLAmp": 33.0, "tailRAmp": 30.0, "tailLPhase": 0.25, "tailRPhase": 0.75,
            "tailCycles": 1.0, "tailK": 0.0026,
            "legAmp": 19.0, "legPhase": TAU * t,
        }
        eyes = "half" if i in (28, 31) else "closed" if i in (29, 30) else "open"
        frames.append({"pose": pose, "eyes": eyes, "decor": None})
    actions["idle"] = {"name": "待机 · 坐姿悠然呼吸", "category": "MIKU · 待机", "mode": "loop", "fps": 10, "frames": frames}

    # sleeping: seated doze with slow breath, head droop, small tail sway and Zzz.
    frames = []
    n = 24
    for i in range(n):
        t = i / n
        e = 0.5 - 0.5 * math.cos(TAU * t)
        pose = {
            "progress": t, "breath": 0.006 * e,
            "tilt": -0.024 * e, "hdx": -2.0 * e, "hdy": 4.0 * e,
            "tailLAmp": 13.0, "tailRAmp": 12.0, "tailLPhase": 0.5, "tailRPhase": 1.3,
            "tailCycles": 1.0, "tailK": 0.0026,
            "legAmp": 0.0, "legPhase": 0.0,
        }
        frames.append({"pose": pose, "eyes": "closed",
                       "decor": {"kind": "zzz", "phase": t} if i else None})
    actions["sleeping"] = {"name": "小憩 · 安稳入睡", "category": "MIKU · 状态", "mode": "loop", "fps": 8, "frames": frames}

    # waking: eyes open from a doze, sit up with a quick inhale, then a small smile stays.
    frames = []
    n = 14
    for i in range(n):
        u = i / (n - 1)
        s = math.sin(math.pi * u)
        pose = {
            "progress": u, "breath": 0.012 * s, "tilt": 0.022 * s, "hdx": -1.5 * s, "hdy": -3.0 * s,
            "tailLAmp": 40.0, "tailRAmp": 36.0, "tailLPhase": 0.4, "tailRPhase": 1.2,
            "tailCycles": 1.0, "tailK": 0.0026,
            "legAmp": 16.0, "legPhase": TAU * u,
        }
        eyes = "closed" if i <= 2 else "half" if i <= 4 else "open"
        frames.append({"pose": pose, "eyes": eyes, "decor": None})
    actions["waking"] = {"name": "醒来 · 睁眼打起精神", "category": "MIKU · 状态", "mode": "once", "fps": 12, "frames": frames}
    return actions


def write_sheets(actions: dict[str, dict], renderer: SitRenderer, only: set[str] | None) -> None:
    (PACK / "spritesheet").mkdir(parents=True, exist_ok=True)
    SIT_FRAMES.mkdir(parents=True, exist_ok=True)
    actions_doc = json.loads((PACK / "actions.json").read_text(encoding="utf-8"))
    by_id = {row["id"]: row for row in actions_doc["animations"]}
    for name, spec in actions.items():
        frames = spec["frames"]
        if only is not None and name not in only:
            continue
        n = len(frames)
        rows = math.ceil(n / COLUMNS)
        sheet = Image.new("RGBA", (FRAME_W * COLUMNS, FRAME_H * rows), (0, 0, 0, 0))
        out_dir = SIT_FRAMES / name
        out_dir.mkdir(parents=True, exist_ok=True)
        first_bounds = None
        for i, fs in enumerate(frames):
            frame = renderer.render(fs["pose"], fs["eyes"], fs["decor"], i)
            frame.save(out_dir / f"{i:03d}.png")
            sheet.alpha_composite(frame, ((i % COLUMNS) * FRAME_W, (i // COLUMNS) * FRAME_H))
            if i == 0:
                arr = np.asarray(frame)
                edge = arr[..., 3] > 55
                yy, xx = np.where(edge)
                first_bounds = (int(xx.min()), int(yy.min()), int(xx.max()), int(yy.max()))
        path = PACK / "spritesheet" / f"{name}.webp"
        sheet.save(path, "WEBP", quality=84, method=6, exact=False)
        print(f"{name}: {n} frames, sheet {sheet.size}, {path.stat().st_size / 1048576:.2f} MiB, first bounds {first_bounds}", flush=True)
        row = by_id[name]
        row["name"] = spec["name"]
        row["category"] = spec["category"]
        row["mode"] = spec["mode"]
        row["sources"] = {"webp": f"spritesheet/{name}.webp"}
        row["spritesheet"] = {"frameWidth": FRAME_W, "frameHeight": FRAME_H, "columns": COLUMNS, "rows": rows,
                              "frameCount": n, "fps": spec["fps"]}
        row["still"] = 0
        if name == "idle":
            seat_frame_y = SEAT_Y * FRAME_W / SRC  # 312.5
            sit_fit = {"scale": 0.255, "translateY": round(116.0 - seat_frame_y * 0.255, 2),
                       "translateX": round(60.0 - ((first_bounds[0] + first_bounds[2]) / 2.0) * 0.255, 2)}
            print("SIT_FIT", json.dumps(sit_fit), flush=True)
    actions_doc["animations"] = [by_id[row["id"]] for row in actions_doc["animations"]]
    (PACK / "actions.json").write_text(json.dumps(actions_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    mappings = json.loads((PACK / "mappings.json").read_text(encoding="utf-8"))
    for state in ("extra", "waiting", "web", "assisting", "input"):
        mappings[state] = ["idle"]
    (PACK / "mappings.json").write_text(json.dumps(mappings, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", help="comma-separated action ids to render")
    parser.add_argument("--debug-only", action="store_true")
    args = parser.parse_args()
    DEBUG.mkdir(parents=True, exist_ok=True)
    print("Building seated cut-out, tails and blink variants ...", flush=True)
    rig = SitRig(REFERENCE)
    # Save a clean cut-out and a layer probe for inspection.
    rgba8 = np.dstack([np.clip(rig.cutout[..., :3] * 255.0, 0, 255), rig.cutout[..., 3] * 255.0]).round().astype(np.uint8)
    Image.fromarray(rgba8, "RGBA").save(DEBUG / "sit-cutout.png")
    for bgname, col in [("dark", (26, 42, 46)), ("mint", (232, 246, 242))]:
        bg = Image.new("RGBA", (SRC, SRC), col + (255,))
        bg.alpha_composite(Image.fromarray(rgba8, "RGBA"))
        bg.convert("RGB").save(DEBUG / f"sit-cutout-on-{bgname}.jpg", quality=92)
    for state in ("open", "half", "closed"):
        v = rig.variant(state)
        im = Image.fromarray(v[..., :3], "RGB").crop((600, 410, 950, 610))
        im.save(DEBUG / f"sit-face-{state}.png")
    if args.debug_only:
        return
    renderer = SitRenderer(rig)
    actions = action_specs()
    only = set(args.only.split(",")) if args.only else None
    write_sheets(actions, renderer, only)
    print("Done.", flush=True)


if __name__ == "__main__":
    main()
