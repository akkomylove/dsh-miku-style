#!/usr/bin/env python3
"""Draw the walk, desk-work, stage-song and success-cheer actions from the user's pose references.

Each supplied 1536 px sheet is cut out from its white page (removing ground
shadows and enclosed background pockets), its twintails are split from the
body for a delayed sway, and the pose is animated with body bounce, tilts and
pose-specific secondary motion: mirrored stride legs for walking, a scribbling
pen hand for desk work and floating notes/hearts for the stage poses.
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
REFS = ROOT / "docs" / "miku" / "reference-poses"
PACK = ROOT / "miku-pack"
DEBUG = ROOT / ".debug" / "miku"
POSE_FRAMES = DEBUG / "pose-frames"
SRC = 1536
FRAME = 480
COLUMNS = 8
TAU = math.tau

# Background pockets enclosed inside twintail loops, as bounding boxes in the 1536 px references.
HOLE_BOXES = {
    "walk": [(483, 485, 724, 761), (1334, 790, 1393, 1020), (894, 944, 927, 967)],
    "sing": [(411, 522, 645, 1158), (832, 389, 1092, 743), (1365, 870, 1413, 1096), (982, 975, 1019, 999)],
    "cheer": [(1369, 852, 1435, 1095), (970, 336, 1010, 460)],
    "write": [(956, 412, 1128, 644), (1137, 882, 1200, 1171), (738, 556, 853, 684),
              (1332, 1035, 1411, 1227), (1106, 857, 1148, 961)],
}
TAIL_SEEDS = {
    "walk": {"left": (300, 900), "right": (1200, 900)},
    "sing": {"left": (250, 800), "right": (1200, 600)},
    "cheer": {"left": (250, 900), "right": (1250, 700)},
    "write": {},  # the desk and chair interrupt the tails; the writing pose keeps them in the body layer
}
HEAD_RIG = {
    "write": {"top": 1.0, "y1": 540.0, "y2": 690.0, "nx": 805.0, "ny": 600.0},
    "thinking": {"top": 1.0, "y1": 600.0, "y2": 716.0, "nx": 790.0, "ny": 620.0},
    "exclaim": {"top": 1.0, "y1": 620.0, "y2": 716.0, "nx": 790.0, "ny": 620.0},
}
# The tablet and desk at the left must stay planted while the character's head and
# hands move; these boxes are excluded from the head-weight field.
PROP_BOXES = {
    "write": [(0, 520, 420, 1536)],
    "thinking": [(0, 500, 430, 1536)],
    "exclaim": [(0, 500, 430, 1536)],
}


def flood(mask: np.ndarray, seed: tuple[int, int]) -> np.ndarray:
    m = Image.fromarray(mask.astype(np.uint8) * 255, "L").copy()
    if m.getpixel(seed) != 255:
        raise ValueError(f"flood seed {seed} is outside its mask")
    ImageDraw.floodfill(m, seed, 128, thresh=0)
    return np.asarray(m) == 128


def morph(mask: np.ndarray, size: int, grow: bool) -> np.ndarray:
    img = Image.fromarray(mask.astype(np.uint8) * 255, "L")
    out = img.filter(ImageFilter.MaxFilter(size) if grow else ImageFilter.MinFilter(size))
    return np.asarray(out) > 0


def load_base():
    spec = importlib.util.spec_from_file_location("draw_miku_base", ROOT / "scripts" / "art" / "draw-miku.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class PoseRig:
    def __init__(self, name: str):
        self.name = name
        img = Image.open(REFS / f"{name}.png").convert("RGB")
        if img.size != (SRC, SRC):
            raise ValueError("pose reference must be 1536 x 1536")
        self.rgb = np.asarray(img).astype(np.int16)
        rgb = self.rgb.astype(np.float32)
        r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        lum = 0.299 * r + 0.587 * g + 0.114 * b
        sat = rgb.max(2) - rgb.min(2)
        self.lum = lum
        removed = np.zeros((SRC, SRC), dtype=bool)
        if name in ("thinking", "exclaim"):
            # These two desk scenes have white desk tops and paper. Only near-white cool
            # pixels are passable; then enclosed white background pockets are removed
            # component-wise while the desk/tablet/notebook box is protected.
            bgish = (sat < 22) & (lum > 225) & (rgb[..., 2] >= rgb[..., 0] - 4)
            m = Image.fromarray((bgish * 255).astype(np.uint8), "L").copy()
            ImageDraw.floodfill(m, (0, 0), 128, thresh=0)
            outer = np.asarray(m) == 128
            solid = ~outer
            yy, xx = np.mgrid[0:SRC, 0:SRC]
            shadow = (yy > 1250) & (sat < 50) & (lum > 145) & (rgb[..., 2] >= rgb[..., 0] - 4)
            for seed in [(10, 1530), (1520, 1530), (768, 1530), (10, 1251), (1520, 1251)]:
                if shadow[seed[1], seed[0]]:
                    comp = flood(shadow, seed)
                    solid &= ~comp
                    removed |= comp
            white = solid & (sat < 25) & (lum > 210) & (rgb[..., 2] >= rgb[..., 0] - 10)
            protect = (xx > 40) & (xx < 850) & (yy > 540) & (yy < 960)
            work = white.copy()
            while True:
                ys, xs = np.where(work)
                if not len(xs):
                    break
                seed = (int(xs[0]), int(ys[0]))
                comp = flood(work, seed)
                work[comp] = False
                if int(comp.sum()) < 180 or protect[comp].mean() > 0.5:
                    continue
                mcol = rgb[comp].mean(0)
                if mcol.mean() >= 247.5 and mcol.max() - mcol.min() <= 7:
                    solid &= ~comp
                    removed |= comp
            self.solid = solid
        else:
            bgish = (sat < 60) & (lum > 120)
            m = Image.fromarray((bgish * 255).astype(np.uint8), "L").copy()
            ImageDraw.floodfill(m, (0, 0), 128, thresh=0)
            outer = np.asarray(m) == 128
            solid = ~outer
            removed = np.zeros_like(solid)
        for (x0, y0, x1, y1) in HOLE_BOXES.get(name, []):
            region = bgish & solid
            sub = region[y0:y1 + 1, x0:x1 + 1]
            ys, xs = np.where(sub)
            if not len(xs):
                continue
            i = len(xs) // 2
            seed = (x0 + int(xs[i]), y0 + int(ys[i]))
            comp = flood(region, seed)
            solid &= ~comp
            removed |= comp
        if name != "write" and name not in ("thinking", "exclaim"):
            solid = flood(solid, (768, 500))
        self.solid = solid

        # Edge matte against the local (white/bench/shadow) backdrop.
        solid_u8 = Image.fromarray((solid * 255).astype(np.uint8), "L")
        eroded = np.asarray(solid_u8.filter(ImageFilter.MinFilter(7))) > 0
        dilated = np.asarray(solid_u8.filter(ImageFilter.MaxFilter(3))) > 0
        edge_band = dilated & ~eroded
        bg_known = outer | removed
        premul = rgb * bg_known[..., None]

        def blur(a, radius):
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
        ys, xs = np.where(alpha > 55 / 255.0)
        self.bounds = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
        self.center_x = (self.bounds[0] + self.bounds[2]) / 2.0
        self.bottom_y = float(self.bounds[3])
        self.height = float(self.bounds[3] - self.bounds[1])

        self.tails = {}
        self.tail_y = {}
        if TAIL_SEEDS.get(name):
            self._build_tails()
        self.tail_all = self._union_tails()
        self.body_alpha = self.cutout[..., 3] * (~self.tail_all)
        self.body_rgba = self._make_rgba(self.cutout[..., :3], self.body_alpha)
        self.tail_layers = {side: self._tail_premul(mask) for side, mask in self.tails.items()}
        self.leg_rect = None
        self.leg_variant = None
        if name == "walk":
            self._build_leg_variant()

    @staticmethod
    def _make_rgba(rgb: np.ndarray, alpha: np.ndarray) -> np.ndarray:
        return np.dstack([np.clip(rgb * 255.0, 0, 255).round(), np.clip(alpha * 255.0, 0, 255).round()]).astype(np.uint8)

    def _union_tails(self):
        if not self.tails:
            return np.zeros((SRC, SRC), bool)
        out = np.zeros((SRC, SRC), bool)
        for m in self.tails.values():
            out |= m
        return out

    def _build_tails(self):
        r, g, b = self.rgb[..., 0], self.rgb[..., 1], self.rgb[..., 2]
        cut = self.cut_bool
        teal = (g - r > 22) & (b - r > 12) & (g > 90) & (g < 245)
        paint = cut & (teal | ((g >= r - 16) & (g >= b - 6) & (g > 140)))
        near_bg = morph(~cut, 13, True)
        outline = morph(cut & (self.lum < 160), 9, True)
        for side, seed in TAIL_SEEDS[self.name].items():
            closed = flood(paint, seed)
            inv = Image.fromarray((~closed).astype(np.uint8) * 255, "L").copy()
            ImageDraw.floodfill(inv, (0, 0), 128, thresh=0)
            outside = np.asarray(inv) == 128
            closed |= ~closed & ~outside
            ring = morph(closed, 21, True) & cut & ~closed & near_bg & outline
            mask = closed | ring
            self.tails[side] = mask
            ys, xs = np.where(closed)
            self.tail_y[side] = (float(ys.min()) + 24.0, float(ys.max()) - 8.0)

    def _tail_premul(self, mask):
        a = self.cutout[..., 3] * mask
        return np.dstack([self.cutout[..., :3] * a[..., None], a]).astype(np.float32)

    def _build_leg_variant(self):
        # Opposite stride: extract the legs along the skirt hem, mirror that leg-only
        # layer around the hip centre, and keep the original skirt above it untouched.
        rgb = self.rgb.astype(np.int32)
        r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        mx, mn = rgb.max(2), rgb.min(2)
        skin = (r > 170) & (r - g > 12) & (r - b > 20) & (r > g) & (g > b - 10)
        bg = ((mx - mn) < 22) & (mn > 224)
        body = self.body_rgba
        body_alpha = body[..., 3] > 8
        xs = np.arange(500, 1041)
        hy = np.full(len(xs), 930.0)
        for i, x in enumerate(xs):
            found = None
            col_skin = skin[:, x]
            for y in range(930, 1061):
                if col_skin[y] and col_skin[y + 1] and col_skin[y + 2] and col_skin[y + 3]:
                    found = y
                    break
            if found is not None:
                hy[i] = found
                continue
            ys = np.flatnonzero(body_alpha[930:1061, x] & ~bg[930:1061, x])
            if len(ys):
                hy[i] = 930 + float(ys.max()) + 1.0
        hy = np.convolve(np.pad(hy, (3, 3), mode="edge"), np.ones(7) / 7.0, mode="valid")
        yy, _ = np.mgrid[0:SRC, 0:SRC]
        leg_mask = np.zeros((SRC, SRC), dtype=bool)
        for i, x in enumerate(xs):
            leg_mask[:, x] = yy[:, x] >= hy[i]
        leg_mask &= body_alpha
        work = leg_mask.copy()
        clean = np.zeros_like(leg_mask)
        while True:
            ys, xs_left = np.where(work)
            if not len(xs_left):
                break
            comp = flood(work, (int(xs_left[0]), int(ys[0])))
            work &= ~comp
            if int(comp.sum()) >= 400:
                clean |= comp
        leg_arr = body.copy()
        leg_arr[~clean] = 0
        leg_img = Image.fromarray(leg_arr, "RGBA")
        mirror = Image.new("RGBA", (SRC, SRC), (0, 0, 0, 0))
        self.leg_rect = (470, 850, 1010, SRC)
        x0, y0, x1, y1 = self.leg_rect
        mirror.paste(leg_img.crop(self.leg_rect).transpose(Image.Transpose.FLIP_LEFT_RIGHT), (x0, y0))
        nonleg = body.copy()
        nonleg[clean] = 0
        self.leg_variant = np.asarray(Image.alpha_composite(mirror, Image.fromarray(nonleg, "RGBA"))).astype(np.uint8)


class PoseRenderer:
    def __init__(self, rig: PoseRig):
        self.rig = rig
        self.view = 1024
        self.src_scale = self.view / SRC
        self.render_side = 960
        coords = (np.arange(self.render_side, dtype=np.float32) + 0.5) * (SRC / self.render_side) - 0.5
        self.qy, self.qx = np.meshgrid(coords, coords, indexing="ij")
        self.tail_layers = {side: self._downscale(layer, self.view) for side, layer in rig.tail_layers.items()}
        self.body_base = self._downscale_body(rig.body_rgba)
        self.body_step = self._downscale_body(rig.leg_variant) if rig.leg_variant is not None else None
        self.head = HEAD_RIG.get(rig.name)
        self.protect = np.zeros((self.render_side, self.render_side), dtype=bool)
        for (x0, y0, x1, y1) in PROP_BOXES.get(rig.name, []):
            self.protect |= (self.qx >= x0) & (self.qx <= x1) & (self.qy >= y0) & (self.qy <= y1)

    @staticmethod
    def _downscale(premul: np.ndarray, size: int) -> np.ndarray:
        alpha = np.clip(premul[..., 3:4], 1e-6, 1.0)
        rgb = np.clip(premul[..., :3] / alpha, 0.0, 1.0)
        rgba = np.dstack([rgb * 255.0, premul[..., 3] * 255.0]).round().astype(np.uint8)
        small = Image.fromarray(rgba, "RGBA").convert("RGBa").resize((size, size), Image.LANCZOS).convert("RGBA")
        arr = np.asarray(small).astype(np.float32) / 255.0
        return np.dstack([arr[..., :3] * arr[..., 3:4], arr[..., 3:4]]).astype(np.float32)

    @staticmethod
    def _downscale_body(rgba: np.ndarray) -> np.ndarray:
        arr = rgba.astype(np.float32) / 255.0
        small = Image.fromarray(rgba, "RGBA").convert("RGBa").resize((1024, 1024), Image.LANCZOS).convert("RGBA")
        arr = np.asarray(small).astype(np.float32) / 255.0
        return np.dstack([arr[..., :3] * arr[..., 3:4], arr[..., 3:4]]).astype(np.float32)

    @staticmethod
    def _sample(premul: np.ndarray, sx: np.ndarray, sy: np.ndarray) -> np.ndarray:
        h, w = premul.shape[:2]
        x = np.clip(sx, 0.0, w - 1.001)
        y = np.clip(sy, 0.0, h - 1.001)
        x0 = x.astype(np.int32); y0 = y.astype(np.int32)
        fx = (x - x0)[..., None].astype(np.float32); fy = (y - y0)[..., None].astype(np.float32)
        a = premul[y0, x0]; b = premul[y0, x0 + 1]; c = premul[y0 + 1, x0]; d = premul[y0 + 1, x0 + 1]
        return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy

    def _inverse(self, pose: dict):
        rig = self.rig
        qx = self.qx - pose.get("dx", 0.0)
        qy = self.qy - pose.get("dy", 0.0)
        lean = pose.get("lean", 0.0)
        if abs(lean) > 1e-8:
            ca, sa = math.cos(-lean), math.sin(-lean)
            rx, ry = qx - rig.center_x, qy - rig.bottom_y
            qx, qy = rig.center_x + ca * rx - sa * ry, rig.bottom_y + sa * rx + ca * ry
        if self.head is not None:
            tilt = pose.get("tilt", 0.0)
            hdy = pose.get("hdy", 0.0)
            if abs(tilt) > 1e-8 or abs(hdy) > 1e-8:
                h = self.head
                for _ in range(2):
                    w = 1.0 - np.clip((qy - h["y1"]) / (h["y2"] - h["y1"]), 0.0, 1.0)
                    w = w * w * (3.0 - 2.0 * w)
                    w = np.where(self.protect, 0.0, w)
                    ang = -tilt * w
                    ca, sa = np.cos(ang), np.sin(ang)
                    rx, ry = qx - h["nx"], qy - h["ny"]
                    qx = h["nx"] + ca * rx - sa * ry
                    qy = h["ny"] + sa * rx + ca * ry - w * hdy
        return qx, qy

    def _tail_disp(self, sx, sy, side, pose):
        amp = pose.get(f"tail{side}Amp", 0.0)
        if abs(amp) < 1e-9:
            return np.zeros_like(sx)
        y0, y1 = self.rig.tail_y[side]
        t = np.clip((sy - y0) / max(y1 - y0, 1.0), 0.0, 1.0)
        w = t ** 1.25
        k = pose.get("tailK", 0.0034)
        phase = pose.get(f"tail{side}Phase", 0.0)
        cycles = pose.get("tailCycles", 1.0)
        progress = pose.get("progress", 0.0)
        lag = phase - k * (sy - y0)
        return amp * w * (np.sin(TAU * cycles * progress + lag) - np.sin(lag))

    def render(self, pose: dict, decor: dict | None = None, frame_index: int = 0) -> Image.Image:
        rig = self.rig
        body = self.body_step if (pose.get("step") and self.body_step is not None) else self.body_base
        sx, sy = self._inverse(pose)
        sx_s, sy_s = sx * self.src_scale, sy * self.src_scale
        # Desk-work: a soft bump drags the pen hand in small writing strokes.
        if self.head is not None and (pose.get("handDx") or pose.get("handDy")):
            if rig.name == "write":
                cx, cy, rx, ry = 588.0, 700.0, 78.0, 98.0
                d = ((sx - cx) / rx) ** 2 + ((sy - cy) / ry) ** 2
                w = np.clip(1.0 - d, 0.0, 1.0)
                w = w * w * (3.0 - 2.0 * w)
                sx_s = sx_s - w * pose.get("handDx", 0.0) * self.src_scale
                sy_s = sy_s - w * pose.get("handDy", 0.0) * self.src_scale
        out = self._sample(body, sx_s, sy_s)
        for side, layer in self.tail_layers.items():
            disp = self._tail_disp(sx, sy, side, pose) * self.src_scale
            ts = self._sample(layer, sx_s - disp, sy_s)
            out = out + ts * (1.0 - out[..., 3:4])
        a = np.clip(out[..., 3], 0.0, 1.0)
        rgb = np.zeros_like(out[..., :3])
        nz = a > 1e-5
        rgb[nz] = out[..., :3][nz] / a[nz, None]
        rgba8 = np.dstack([np.clip(rgb, 0.0, 1.0) * 255.0, a * 255.0]).round().astype(np.uint8)
        frame = Image.fromarray(rgba8, "RGBA").convert("RGBa").resize((FRAME, FRAME), Image.LANCZOS).convert("RGBA")
        if decor is not None and frame_index != 0:
            overlay = load_base().draw_decor(decor)
            if overlay is not None:
                frame = Image.alpha_composite(frame, overlay)
        return frame


# ---------------------------------------------------------------------------
# Actions
# ---------------------------------------------------------------------------
def action_frames(name: str):
    out = []
    if name == "walk":
        n = 24
        for i in range(n):
            t = i / n
            half = i >= n // 2
            # Two foot-falls per cycle: the mirrored leg-only layer supplies the
            # opposite contact stride while the skirt and torso stay intact.
            bounce = abs(math.sin(TAU * t))
            pose = {"progress": t, "step": half,
                    "dy": -11.0 * bounce,
                    "dx": 8.0 * math.sin(TAU * t),
                    "lean": 0.022 * math.sin(TAU * t + 0.45) - 0.022 * math.sin(0.45),
                    "tailLAmp": 54.0, "tailRAmp": 50.0, "tailLPhase": 0.3, "tailRPhase": 1.0,
                    "tailCycles": 2.0, "tailK": 0.0034}
            out.append({"pose": pose, "decor": None})
        return out, 12
    if name == "write":
        n = 24
        for i in range(n):
            t = i / n
            pose = {"progress": t,
                    "tilt": 0.011 * math.sin(TAU * 2 * t),
                    "hdy": 2.2 * math.sin(TAU * 2 * t + 0.6) - 2.2 * math.sin(0.6),
                    "handDx": 7.0 * math.sin(TAU * 5 * t),
                    "handDy": 3.4 * math.sin(TAU * 10 * t + 0.4)}
            # A small nod lifts the quill between strokes.
            out.append({"pose": pose, "decor": None})
        return out, 12
    if name == "thinking":
        # Chin on hand at the desk: the head tilts and lifts slightly, thought sparkles gather.
        n = 24
        for i in range(n):
            t = i / n
            e = 0.5 - 0.5 * math.cos(TAU * t)
            pose = {"progress": t,
                    "tilt": 0.018 * math.sin(TAU * t),
                    "hdy": -3.8 * e}
            out.append({"pose": pose, "decor": {"kind": "dots", "phase": t} if i else None})
        return out, 10
    if name == "exclaim":
        # Startled at the desk: raised hands and head bounce with quick pulses, an exclamation mark pops.
        n = 20
        for i in range(n):
            t = i / n
            pulse = abs(math.sin(TAU * 2 * t))
            pose = {"progress": t,
                    "tilt": 0.015 * math.sin(TAU * 4 * t),
                    "hdy": -9.0 * pulse}
            out.append({"pose": pose, "decor": {"kind": "exclaim", "phase": t} if i else None})
        return out, 12
    if name == "desk-error":
        # At the desk: shoulders sink, head hangs and wiggles, a sweat drop forms at the temple.
        n = 24
        for i in range(n):
            t = i / n
            e = 0.5 - 0.5 * math.cos(TAU * t)
            pose = {"progress": t,
                    "tilt": -0.026 * e + 0.011 * math.sin(TAU * 3 * t),
                    "hdy": 4.6 * e,
                    "handDx": 1.2 * math.sin(TAU * 3 * t) * e,
                    "handDy": 2.4 * e}
            out.append({"pose": pose, "decor": {"kind": "sweat", "phase": max(0.0, (t - 0.08) / 0.84)} if i else None})
        return out, 10
    if name == "sing":
        n = 32
        for i in range(n):
            t = i / n
            pose = {"progress": t,
                    "dy": 3.2 * math.sin(TAU * 4 * t),
                    "dx": 6.0 * math.sin(TAU * 2 * t),
                    "lean": 0.014 * math.sin(TAU * 2 * t),
                    "tailLAmp": 72.0, "tailRAmp": 68.0, "tailLPhase": 0.2, "tailRPhase": 1.1,
                    "tailCycles": 2.0, "tailK": 0.0034}
            out.append({"pose": pose, "decor": {"kind": "notes", "phase": t}})
        return out, 12
    if name == "cheer":
        n = 24
        for i in range(n):
            t = i / n
            hop = abs(math.sin(TAU * t))
            pose = {"progress": t,
                    "dy": -20.0 * hop,
                    "lean": 0.016 * math.sin(TAU * 2 * t),
                    "dx": 4.0 * math.sin(TAU * 2 * t),
                    "tailLAmp": 62.0, "tailRAmp": 58.0, "tailLPhase": 0.2, "tailRPhase": 1.0,
                    "tailCycles": 2.0, "tailK": 0.0034}
            out.append({"pose": pose, "decor": {"kind": "hearts", "phase": t}})
        return out, 12
    raise ValueError(name)


def write_actions(only: set[str] | None):
    docs = json.loads((PACK / "actions.json").read_text(encoding="utf-8"))
    by_id = {a["id"]: a for a in docs["animations"]}
    specs = [
        ("walk", "walk", "走路 · 轻快巡游", "MIKU · 移动", "loop"),
        ("write", "working", "工作 · 伏案书写", "MIKU · 工作", "loop"),
        ("thinking", "thinking", "思考 · 托腮出神", "MIKU · 工作", "loop"),
        ("exclaim", "error", "惊叹 · 睁大双眼", "MIKU · 反应", "loop"),
        ("sing", "music", "音乐 · 舞台演唱", "MIKU · 舞台", "loop"),
        ("cheer", "happy", "成功 · 收尾欢呼", "MIKU · 庆祝", "loop"),
    ]
    for rig_name, action_id, title, category, mode in specs:
        if only is not None and rig_name not in only and action_id not in only:
            continue
        rig = PoseRig("write" if rig_name.startswith("desk-") else rig_name)
        renderer = PoseRenderer(rig)
        frames, fps = action_frames(rig_name)
        n = len(frames)
        rows = math.ceil(n / COLUMNS)
        sheet = Image.new("RGBA", (FRAME * COLUMNS, FRAME * rows), (0, 0, 0, 0))
        out_dir = POSE_FRAMES / rig_name
        out_dir.mkdir(parents=True, exist_ok=True)
        first_bounds = None
        for i, fs in enumerate(frames):
            frame = renderer.render(fs["pose"], fs["decor"], i)
            frame.save(out_dir / f"{i:03d}.png")
            sheet.alpha_composite(frame, ((i % COLUMNS) * FRAME, (i // COLUMNS) * FRAME))
            if i == 0:
                arr = np.asarray(frame); yy, xx = np.where(arr[..., 3] > 55)
                first_bounds = (int(xx.min()), int(yy.min()), int(xx.max()), int(yy.max()))
        target = PACK / "spritesheet" / f"{action_id}.webp"
        sheet.save(target, "WEBP", quality=84, method=6, exact=False)
        print(f"{rig_name} -> {action_id}: {n} frames, sheet {sheet.size}, {target.stat().st_size / 1048576:.2f} MiB, first bounds {first_bounds}", flush=True)
        row = by_id.get(action_id)
        if row is None:
            row = {"id": action_id, "sources": {"webp": f"spritesheet/{action_id}.webp"}}
            docs["animations"].append(row)
            by_id[action_id] = row
        row["name"] = title
        row["category"] = category
        row["mode"] = mode
        row["sources"] = {"webp": f"spritesheet/{action_id}.webp"}
        row["spritesheet"] = {"frameWidth": FRAME, "frameHeight": FRAME, "columns": COLUMNS, "rows": rows, "frameCount": n, "fps": fps}
        row["still"] = 0
    docs["animations"] = [by_id[a["id"]] for a in docs["animations"]]
    # The hand-lettered desk replaces the old standing thinking/error and the floating holographic keyboard.
    docs["animations"] = [a for a in docs["animations"] if a["id"] != "typing"]
    retired = PACK / "spritesheet" / "typing.webp"
    if retired.exists():
        retired.unlink()
    (PACK / "actions.json").write_text(json.dumps(docs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    mappings = json.loads((PACK / "mappings.json").read_text(encoding="utf-8"))
    mappings.update({
        "extra": ["idle"], "waiting": ["idle"],
        "writing": ["working"], "write": ["working"], "edit": ["working"], "terminal": ["working"],
        "tool": ["working"], "building": ["working"], "read": ["working"],
        "typing": ["working"], "music": ["music"], "conducting": ["music"],
        "happy": ["happy"], "notification": ["error"],
        "input": ["idle"], "web": ["idle"], "assisting": ["idle"], "preparing": ["idle"],
        "thinking": ["thinking"], "error": ["error"],
        "idle": ["idle"], "sleeping": ["sleeping"], "waking": ["waking"], "landing": ["waking"],
        "poke-left": ["poke"], "poke-right": ["poke"], "tickle": ["tickle"], "drag": ["drag"],
        "compacting": ["thinking"], "search": ["thinking"],
    })
    (PACK / "mappings.json").write_text(json.dumps(mappings, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", help="comma-separated: walk,write,sing,cheer")
    args = parser.parse_args()
    only = set(args.only.split(",")) if args.only else None
    write_actions(only)
    print("Done.")


if __name__ == "__main__":
    main()
