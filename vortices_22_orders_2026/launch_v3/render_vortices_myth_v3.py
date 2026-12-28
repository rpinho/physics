#!/usr/bin/env python3
"""Vortices Myth-Buster v3 renderer (9:16 full-bleed Reels/TikTok & 16:9 X).

100% procedural Python (numpy + matplotlib Agg + PIL + ffmpeg). Zero AI b-roll.
Zero academic jargon (no Ro, Gamma, dex, or p-values). Plain-English verdict
scorecard synced to vo_charon_v3_master.wav silencedetect beats.
"""

import argparse
import math
import os
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "vortices_v3_mpl"))

import numpy as np
from matplotlib.backends.backend_agg import RendererAgg
from matplotlib.colors import to_rgba
from matplotlib.path import Path as MplPath
from matplotlib.transforms import Affine2D
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
AUDIO_PATH = HERE / "vo_charon_v3_master.wav"
QC_DIR = HERE / "qc_kf"

FPS = 30
DURATION = 28.50
N_FRAMES = int(round(DURATION * FPS))

BG_DARK = "#0B1120"
BG_CARD = "#111B30"
BG_BORDER = "#243554"
WHITE = "#F8FAFC"
MUTED = "#94A3B8"
DIM = "#64748B"
CYAN = "#38BDF8"
RED = "#F43F5E"
RED_BG = "#3B1220"
GREEN = "#10B981"
GREEN_BG = "#0D2F26"
AMBER = "#F59E0B"
AMBER_BG = "#33220A"
TEAL = "#2DD4BF"
INDIGO = "#818CF8"

# Beat intervals aligned directly to ffmpeg silencedetect on vo_charon_v3_master.wav
BEATS = [
    {
        "idx": 0,
        "t0": 0.00,
        "t1": 9.58,
        "eyebrow": "ORIGINAL AUDIT  |  750,000+ REAL VORTICES",
        "headline": "DO WE LIVE INSIDE A SPINNING BLACK HOLE?",
        "sub": "Testing viral spin myths from bathtubs to 667,944 galaxies",
        "badge_txt": "TESTING 4 VIRAL SPIN MYTHS",
        "badge_fg": CYAN,
        "badge_bg": "#0F2942",
        "morph": "hook_galaxy",
        "c1": "#818CF8",
        "c2": "#38BDF8",
        "kpi_title": "750,000+ REAL VORTICES CHECKED",
        "kpi_sub": "NOAA tornadoes, hurricanes, ocean eddies & Galaxy Zoo",
    },
    {
        "idx": 1,
        "t0": 9.58,
        "t1": 12.42,
        "eyebrow": "TEST 01 / 04  |  EVERYDAY DRAIN",
        "headline": "BATHTUB DRAINS",
        "sub": "Does Earth's rotation decide which way your drain spins?",
        "badge_txt": "MYTH  |  10,000x TOO WEAK",
        "badge_fg": RED,
        "badge_bg": RED_BG,
        "morph": "drain",
        "c1": "#60A5FA",
        "c2": "#E0F2FE",
        "kpi_title": "EARTH'S SPIN = 10,000x TOO WEAK",
        "kpi_sub": "Basin shape & leftover water motion control the swirl",
    },
    {
        "idx": 2,
        "t0": 12.42,
        "t1": 15.21,
        "eyebrow": "TEST 02 / 04  |  71,439 NOAA TORNADOES",
        "headline": "TORNADO FUNNELS",
        "sub": "Does Earth's spin steer tornadoes?",
        "badge_txt": "MYTH  |  TOO SMALL & FAST",
        "badge_fg": RED,
        "badge_bg": RED_BG,
        "morph": "tornado",
        "c1": "#FB923C",
        "c2": "#FDE68A",
        "kpi_title": "71,439 TORNADOES: 3.3 SEC PER TURN",
        "kpi_sub": "Way too fast for Earth's 24-hour spin to steer directly",
    },
    {
        "idx": 3,
        "t0": 15.21,
        "t1": 22.33,
        "eyebrow": "TEST 03 / 04  |  SAME 25-MILE SIZE",
        "headline": "HURRICANES vs OCEAN EDDIES",
        "sub": "4,746 tropical cyclones vs 6,497 ocean eddies",
        "badge_txt": "634x CLIFF  |  98.7% EDDIES LOCKED",
        "badge_fg": GREEN,
        "badge_bg": GREEN_BG,
        "morph": "hurricane_eddy",
        "c1": "#FB7185",
        "c2": "#2DD4BF",
        "kpi_title": "634x SPLIT AT 25 MILES WIDE",
        "kpi_sub": "Hurricane cores ignore Earth's spin; 98.7% of eddies obey it",
    },
    {
        "idx": 4,
        "t0": 22.33,
        "t1": 28.55,
        "eyebrow": "TEST 04 / 04  |  667,944 SPIRAL GALAXIES",
        "headline": "BLACK HOLE UNIVERSE?",
        "sub": "Do galaxies favor one spin direction across the sky?",
        "badge_txt": "MYTH  |  50/50 SPIN (ZERO BIAS)",
        "badge_fg": RED,
        "badge_bg": RED_BG,
        "morph": "galaxy",
        "c1": "#818CF8",
        "c2": "#38BDF8",
        "kpi_title": "50.75% vs 49.25%  (DEAD EVEN 50/50)",
        "kpi_sub": "667,944 Galaxy Zoo spirals: zero cosmic spin bias",
    },
]

SCORECARD_ROWS = [
    ("Bathtub Drains", "MYTH", "10,000x too weak", RED, RED_BG),
    ("71,439 Tornadoes", "MYTH", "Too small & fast", RED, RED_BG),
    ("Hurricanes vs Eddies", "634x CLIFF", "98.7% eddies locked", GREEN, GREEN_BG),
    ("667,944 Galaxies", "MYTH 50/50", "Zero cosmic bias", RED, RED_BG),
]


@lru_cache(None)
def get_font(style, size):
    mapping = {
        "display": ("Avenir Next Condensed.ttc", 8, "DejaVuSans-Bold.ttf"),
        "bold": ("Avenir Next.ttc", 0, "DejaVuSans-Bold.ttf"),
        "med": ("Avenir Next.ttc", 5, "DejaVuSans.ttf"),
        "mono": ("Menlo.ttc", 1, "DejaVuSansMono-Bold.ttf"),
        "mono_reg": ("Menlo.ttc", 0, "DejaVuSansMono.ttf"),
    }
    fname, idx, fallback = mapping[style]
    p = Path("/System/Library/Fonts") / fname
    if p.exists():
        return ImageFont.truetype(str(p), size, index=idx)
    from matplotlib import get_data_path
    return ImageFont.truetype(str(Path(get_data_path()) / "fonts/ttf" / fallback), size)


@lru_cache(512)
def fit_text(text, max_size, style, max_w, min_size=14):
    sz = max_size
    while sz > min_size:
        f = get_font(style, sz)
        l, t, r, b = f.getbbox(text)
        if (r - l) <= max_w:
            return f, l, t, r, b
        sz -= 1
    f = get_font(style, min_size)
    l, t, r, b = f.getbbox(text)
    return f, l, t, r, b


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


class AggCanvas:
    def __init__(self, w, h, bg_hex=BG_DARK):
        self.w = w
        self.h = h
        self.img = Image.new("RGB", (w, h), hex_to_rgb(bg_hex))
        self.agg = RendererAgg(w, h, 72)
        self.gc = self.agg.new_gc()
        self.gc.set_capstyle("round")
        self.gc.set_joinstyle("round")
        self.gc.set_snap(False)
        self.flip = Affine2D().scale(1, -1).translate(0, h)

    def _rgba(self, col, alpha):
        if isinstance(col, str):
            r, g, b, _ = to_rgba(col)
            return (r, g, b, alpha)
        return (col[0] / 255.0, col[1] / 255.0, col[2] / 255.0, alpha)

    def polyline(self, pts, color, width=2.0, alpha=1.0):
        if len(pts) < 2:
            return
        self.gc.set_linewidth(width)
        self.gc.set_foreground(self._rgba(color, alpha), isRGBA=True)
        self.agg.draw_path(self.gc, MplPath(pts), self.flip, None)

    def polygon(self, pts, color, alpha=1.0, edge_color=None, edge_w=0.0):
        if len(pts) < 3:
            return
        fill_rgba = self._rgba(color, alpha)
        if edge_color and edge_w > 0:
            self.gc.set_linewidth(edge_w)
            self.gc.set_foreground(self._rgba(edge_color, min(1.0, alpha + 0.25)), isRGBA=True)
        else:
            self.gc.set_linewidth(0)
            self.gc.set_foreground(fill_rgba, isRGBA=True)
        self.agg.draw_path(self.gc, MplPath(pts), self.flip, fill_rgba)

    def rect(self, x, y, w, h, fill, alpha=1.0, edge=None, edge_w=0.0):
        pts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]
        self.polygon(pts, fill, alpha=alpha, edge_color=edge, edge_w=edge_w)

    def circle(self, cx, cy, rx, ry, color, alpha=1.0, width=0.0):
        rgba = self._rgba(color, alpha)
        self.gc.set_linewidth(width)
        self.gc.set_foreground(rgba, isRGBA=True)
        tr = Affine2D().scale(rx, ry).translate(cx, cy) + self.flip
        self.agg.draw_path(self.gc, MplPath.unit_circle(), tr, None if width > 0 else rgba)

    def glow_dot(self, cx, cy, r, color, strength=1.0):
        for mult, a in [(3.4, 0.06), (2.2, 0.14), (1.5, 0.26), (1.0, 0.94)]:
            self.circle(cx, cy, r * mult, r * mult, color, alpha=min(1.0, a * strength), width=0.0)

    def composite(self):
        buf = np.asarray(self.agg.buffer_rgba())
        overlay = Image.fromarray(buf, "RGBA")
        self.img = Image.alpha_composite(self.img.convert("RGBA"), overlay).convert("RGB")
        return self.img


def project_3d(x, y, z, cx, cy, scale, tilt_deg=54.0, yaw_rad=0.0):
    cyaw, syaw = math.cos(yaw_rad), math.sin(yaw_rad)
    xr = x * cyaw - y * syaw
    yr = x * syaw + y * cyaw
    zr = z
    t = math.radians(tilt_deg)
    ct, st = math.cos(t), math.sin(t)
    yp = yr * ct - zr * st
    zp = yr * st + zr * ct
    persp = 3.6 / (3.6 - yp * 0.42)
    return cx + xr * scale * persp, cy - zp * scale * persp, yp


def draw_full_bleed_backdrop(cv, w, h, t, accent_hex, is_vertical):
    """Full-bleed glowing wireframe radar grid + starfield spanning >= 92% vertical height."""
    # Subtle full-bleed blueprint grid lines from top edge to bottom edge
    step = 90 if is_vertical else 96
    for gx in range(step // 2, w, step):
        cv.polyline([(gx, 32), (gx, h - 32)], "#1E293B", width=1.1, alpha=0.55)
    for gy in range(48, h - 24, step):
        cv.polyline([(32, gy), (w - 32, gy)], "#1E293B", width=1.1, alpha=0.55)

    # Full-bleed subtle glowing accent bands at top (y=75) and bottom (y=h-75)
    if is_vertical:
        cv.polyline([(48, 88), (w - 48, 88)], accent_hex, width=2.2, alpha=0.35)
        cv.polyline([(48, h - 88), (w - 48, h - 88)], accent_hex, width=2.2, alpha=0.35)
        # Subtle animated tick marks along top & bottom edge rails
        for i in range(18):
            tx = 72 + i * ((w - 144) / 17.0)
            pulse = 0.25 + 0.35 * (0.5 + 0.5 * math.sin(t * 2.2 + i * 0.6))
            cv.polyline([(tx, 76), (tx, 100)], accent_hex, width=2.0, alpha=pulse)
            cv.polyline([(tx, h - 100), (tx, h - 76)], accent_hex, width=2.0, alpha=pulse)

    # Ambient cosmic dust / wireframe stars spanning entire canvas height
    rng = np.random.default_rng(777)
    n_pts = 85
    xs = rng.uniform(40, w - 40, n_pts)
    ys = rng.uniform(55, h - 55, n_pts)
    rs = rng.uniform(1.6, 3.6, n_pts)
    for px, py, pr in zip(xs, ys, rs):
        cv.circle(px, py, pr, pr, "#94A3B8", alpha=0.28)


def draw_vortex(cv, cx, cy, radius, t, morph, c1, c2):
    """Draw glowing 3D wireframe vortex with FIXED dead-center 3D-projected hurricane eyewall."""
    # Ambient stage glow & expanding rings
    for k in range(8, 0, -1):
        frac = k / 8.0
        cv.circle(cx, cy, radius * 1.15 * frac, radius * 1.15 * frac, c1, alpha=0.018 * (1.1 - frac))
    for k in range(3):
        phase = ((t * 0.45 + k / 3.0) % 1.0)
        rp = radius * (0.28 + 0.85 * phase)
        cv.circle(cx, cy, rp, rp * 0.86, "#334155", alpha=0.24 * math.sin(phase * math.pi), width=1.2)

    if morph in ("hook_galaxy", "galaxy"):
        rot = t * (0.85 if morph == "hook_galaxy" else 0.55)
        for arm in range(4):
            phi0 = arm * (np.pi / 2.0) + rot
            u = np.linspace(0.08, 1.0, 95)
            rad = u * 1.02
            ang = phi0 + 3.6 * np.log(u + 0.12)
            x = rad * np.cos(ang)
            y = rad * np.sin(ang)
            z = 0.05 * np.sin(u * np.pi * 2) * (1.0 - u)
            sx, sy, _ = project_3d(x, y, z, cx, cy, radius * 0.96, tilt_deg=54, yaw_rad=0.20)
            col = c1 if arm % 2 == 0 else c2
            cv.polyline(np.column_stack([sx, sy]), col, width=6.5, alpha=0.20)
            cv.polyline(np.column_stack([sx, sy]), WHITE if arm % 2 == 0 else col, width=2.4 if arm % 2 == 0 else 1.5, alpha=0.92)

        rng = np.random.default_rng(2026)
        u_s = rng.uniform(0.10, 1.02, 85)
        arm_s = rng.integers(0, 4, 85)
        ang_s = arm_s * (np.pi / 2.0) + rot + 3.6 * np.log(u_s + 0.12) + rng.normal(0, 0.28, 85)
        sx, sy, _ = project_3d(u_s * np.cos(ang_s), u_s * np.sin(ang_s), rng.normal(0, 0.05, 85), cx, cy, radius * 0.96, tilt_deg=54, yaw_rad=0.20)
        for px, py, u_i in zip(sx, sy, u_s):
            cv.circle(px, py, 2.3, 2.3, WHITE, alpha=0.72 * (1.1 - 0.5 * u_i))

        if morph == "hook_galaxy":
            # Glowing event-horizon ring in center for "Black Hole Universe?" hook
            cv.glow_dot(cx, cy, radius * 0.17, "#F43F5E", strength=1.1)
            cv.circle(cx, cy, radius * 0.13, radius * 0.11, "#020617", alpha=1.0)
            cv.circle(cx, cy, radius * 0.135, radius * 0.115, "#FB7185", alpha=0.95, width=2.8)
        else:
            cv.glow_dot(cx, cy, radius * 0.14, "#E0E7FF", strength=1.25)
            cv.circle(cx, cy, radius * 0.055, radius * 0.055, WHITE, alpha=0.98)

    elif morph == "drain":
        rot = t * 2.4
        for i in range(13):
            u = i / 12.0
            rad = 0.13 + 0.85 * (u ** 1.35)
            z = 0.42 - 1.15 * ((1.0 - u) ** 2.1)
            theta = np.linspace(0, 2 * np.pi, 56)
            sx, sy, _ = project_3d(rad * np.cos(theta), rad * np.sin(theta), np.full_like(theta, z), cx, cy, radius * 0.95, tilt_deg=56)
            cv.polyline(np.column_stack([sx, sy]), c1, width=1.6, alpha=0.30 + 0.48 * u)
        for k in range(10):
            phi0 = k * (2 * np.pi / 10.0) - rot
            u = np.linspace(0.03, 1.0, 60)
            rad = 0.13 + 0.85 * (u ** 1.35)
            z = 0.42 - 1.15 * ((1.0 - u) ** 2.1)
            ang = phi0 + 5.0 * (1.0 - u) ** 1.15
            sx, sy, _ = project_3d(rad * np.cos(ang), rad * np.sin(ang), z, cx, cy, radius * 0.95, tilt_deg=56)
            cv.polyline(np.column_stack([sx, sy]), c1, width=3.8, alpha=0.20)
            cv.polyline(np.column_stack([sx, sy]), c2, width=1.6, alpha=0.82)

    elif morph == "tornado":
        rot = t * 4.4
        for i in range(16):
            u = i / 15.0
            z = -0.82 + 1.64 * u
            rad = 0.11 + 0.72 * (u ** 1.75)
            sway_x = 0.10 * math.sin(u * 3.8 + t * 2.0) * (1.0 - u * 0.4)
            theta = np.linspace(0, 2 * np.pi, 50)
            sx, sy, _ = project_3d(sway_x + rad * np.cos(theta), rad * np.sin(theta), np.full_like(theta, z), cx, cy, radius * 0.92, tilt_deg=18)
            cv.polyline(np.column_stack([sx, sy]), c1, width=1.8, alpha=0.32 + 0.50 * (1.0 - abs(u - 0.5)))
        for k in range(7):
            phi0 = k * (2 * np.pi / 7.0) + rot
            u = np.linspace(0.0, 1.0, 70)
            z = -0.82 + 1.64 * u
            rad = 0.11 + 0.72 * (u ** 1.75)
            sway_x = 0.10 * np.sin(u * 3.8 + t * 2.0) * (1.0 - u * 0.4)
            ang = phi0 + u * 8.5
            sx, sy, _ = project_3d(sway_x + rad * np.cos(ang), rad * np.sin(ang), z, cx, cy, radius * 0.92, tilt_deg=18)
            cv.polyline(np.column_stack([sx, sy]), c1, width=4.4, alpha=0.22)
            cv.polyline(np.column_stack([sx, sy]), c2, width=1.8, alpha=0.90)

    elif morph == "hurricane_eddy":
        rot_h = t * 3.2
        rot_e = t * 0.35
        h_cx = cx - radius * 0.45
        for arm in range(6):
            phi0 = arm * (2 * np.pi / 6.0) + rot_h
            u = np.linspace(0.16, 1.0, 60)
            rad = u * 0.56
            ang = phi0 - 4.8 * np.log(u + 0.08)
            z = 0.12 * np.exp(-((u - 0.22) ** 2) / 0.02)
            sx, sy, _ = project_3d(rad * np.cos(ang), rad * np.sin(ang), z, h_cx, cy, radius * 0.86, tilt_deg=44)
            cv.polyline(np.column_stack([sx, sy]), c1, width=4.5, alpha=0.22)
            cv.polyline(np.column_stack([sx, sy]), "#FFE4E6", width=1.8, alpha=0.90)

        # Dead-center 3D-projected hurricane eyewall ring matching exact spiral elevation & perspective
        theta_eye = np.linspace(0, 2 * np.pi, 64)
        r_eye = 0.16 * 0.56
        z_eye = 0.12 * math.exp(-((0.16 - 0.22) ** 2) / 0.02)
        ex, ey, _ = project_3d(r_eye * np.cos(theta_eye), r_eye * np.sin(theta_eye), np.full_like(theta_eye, z_eye), h_cx, cy, radius * 0.86, tilt_deg=44)
        cv.polyline(np.column_stack([ex, ey]), c1, width=5.2, alpha=0.32)
        cv.polyline(np.column_stack([ex, ey]), c1, width=2.4, alpha=0.98)

        e_cx = cx + radius * 0.46
        for r_ring in [0.18, 0.30, 0.42, 0.54]:
            theta = np.linspace(0, 2 * np.pi, 56) + rot_e
            z = -0.08 * math.exp(-(r_ring ** 2) / 0.08)
            sx, sy, _ = project_3d(r_ring * np.cos(theta), r_ring * np.sin(theta), np.full_like(theta, z), e_cx, cy, radius * 0.86, tilt_deg=44)
            cv.polyline(np.column_stack([sx, sy]), c2, width=4.0, alpha=0.18)
            cv.polyline(np.column_stack([sx, sy]), c2, width=1.8, alpha=0.84)

        cv.polyline([(cx, cy - radius * 0.55), (cx, cy + radius * 0.55)], "#475569", width=1.2, alpha=0.60)


def get_beat(t):
    for b in BEATS:
        if b["t0"] <= t < b["t1"]:
            return b
    return BEATS[-1]


def draw_live_scorecard(cv, cmds, x0, y0, w, h, active_beat_idx):
    """Plain-English 4-row Myth Scorecard lighting up row-by-row as beats land."""
    cv.rect(x0, y0, w, h, BG_CARD, alpha=0.92, edge=BG_BORDER, edge_w=1.6)
    cmds.append(("text", x0 + 18, y0 + 14, "LIVE MYTH SCORECARD  (750,000+ REAL VORTICES)", 18, "mono", CYAN, "lt"))

    row_top = y0 + 46
    row_h = (h - 56) // 4
    for i, (name, verdict, detail, vfg, vbg) in enumerate(SCORECARD_ROWS):
        ry = row_top + i * row_h
        revealed = (active_beat_idx >= i + 1)
        is_curr = (active_beat_idx == i + 1)
        if is_curr:
            cv.rect(x0 + 10, ry + 2, w - 20, row_h - 6, "#182640", alpha=0.95, edge=vfg, edge_w=1.8)
        else:
            cv.polyline([(x0 + 14, ry), (x0 + w - 14, ry)], "#1E293B", width=1.0, alpha=0.8)

        cy_row = ry + (row_h - 2) // 2
        cmds.append(("text", x0 + 22, cy_row, name, 22, "bold", WHITE if revealed else MUTED, "lm"))

        badge_w = 158
        bx = x0 + w - badge_w - 18
        if revealed:
            cv.rect(bx, ry + 7, badge_w, row_h - 16, vbg, alpha=0.98, edge=vfg, edge_w=1.6)
            cmds.append(("text_fit", bx + badge_w // 2, cy_row, verdict, 20, "mono", vfg, badge_w - 14, "mm"))
            cmds.append(("text_fit", bx - 14, cy_row, detail, 18, "med", MUTED, w - 390, "rm"))
        else:
            cv.rect(bx, ry + 7, badge_w, row_h - 16, "#0F172A", alpha=0.9, edge="#334155", edge_w=1.2)
            cmds.append(("text", bx + badge_w // 2, cy_row, "TESTING...", 17, "mono_reg", DIM, "mm"))


def render_frame_9x16(frame_idx):
    """Full-bleed native 9:16 (1080x1920) respecting IG/TikTok safe zones + >= 82% vertical fill."""
    W, H = 1080, 1920
    t = frame_idx / FPS
    b = get_beat(t)
    cv = AggCanvas(W, H, BG_DARK)
    cmds = []

    draw_full_bleed_backdrop(cv, W, H, t, b["badge_fg"], is_vertical=True)

    # Safe zone for essential readable HUD text: x in [50, 916], y in [272, 1495]
    X_L, X_R = 50, 916
    CW = X_R - X_L  # 866 px

    # Top-right safe corner subtle watermark
    cmds.append(("text", X_R, 274, "@rpinho_sci", 22, "mono", MUTED, "rt"))

    # Upper Header (y = 274..432)
    cmds.append(("text", X_L, 274, b["eyebrow"], 20, "mono", b["badge_fg"], "lt"))
    cmds.append(("text_fit", X_L, 310, b["headline"], 54, "display", WHITE, CW, "lt"))
    cmds.append(("text_fit", X_L, 378, b["sub"], 25, "med", MUTED, CW, "lt"))

    # Big Verdict Badge Pill (y = 424..486)
    cv.rect(X_L, 424, CW, 58, b["badge_bg"], alpha=0.96, edge=b["badge_fg"], edge_w=2.4)
    cmds.append(("text_fit", X_L + CW // 2, 453, b["badge_txt"], 30, "mono", b["badge_fg"], CW - 32, "mm"))

    # Center 3D Wireframe Stage (y = 510..1040)
    VCX, VCY, VRAD = 483, 770, 268
    draw_vortex(cv, VCX, VCY, VRAD, t, b["morph"], b["c1"], b["c2"])

    if b["morph"] == "hurricane_eddy":
        cmds.append(("text", VCX - 24, VCY + VRAD * 0.62, "HURRICANE CORE: NO", 19, "mono", "#FB7185", "rt"))
        cmds.append(("text", VCX + 24, VCY + VRAD * 0.62, "OCEAN EDDY: YES (98.7%)", 19, "mono", "#2DD4BF", "lt"))

    # Plain-English KPI Strip (y = 1046..1142)
    cv.rect(X_L, 1046, CW, 94, BG_CARD, alpha=0.94, edge=b["badge_fg"], edge_w=1.8)
    cmds.append(("text_fit", X_L + 20, 1062, b["kpi_title"], 28, "bold", WHITE, CW - 40, "lt"))
    cmds.append(("text_fit", X_L + 20, 1104, b["kpi_sub"], 20, "med", MUTED, CW - 40, "lt"))

    # Live 4-Row Myth Scorecard (y = 1156..1474 — safely above bottom 22% cutoff y=1498!)
    draw_live_scorecard(cv, cmds, X_L, 1156, CW, 318, b["idx"])

    # Subtle ambient footer bar near bottom (non-essential metadata)
    cmds.append(("text", W // 2, H - 122, "ZENODO DOI: 10.5281/zenodo.25722797  |  PUBLIC ARCHIVE AUDIT", 16, "mono_reg", DIM, "mm"))

    img = cv.composite()
    _run_cmds(ImageDraw.Draw(img), cmds)
    return img


def render_frame_16x9(frame_idx):
    """Native 16:9 (1920x1080) X mute-proof layout with full Charon audio."""
    W, H = 1920, 1080
    t = frame_idx / FPS
    b = get_beat(t)
    cv = AggCanvas(W, H, BG_DARK)
    cmds = []

    draw_full_bleed_backdrop(cv, W, H, t, b["badge_fg"], is_vertical=False)

    # Left Stage (x = 54..1085)
    cmds.append(("text", 56, 42, b["eyebrow"], 22, "mono", b["badge_fg"], "lt"))
    cmds.append(("text_fit", 56, 78, b["headline"], 56, "display", WHITE, 1020, "lt"))
    cmds.append(("text_fit", 56, 146, b["sub"], 25, "med", MUTED, 1020, "lt"))

    VCX, VCY, VRAD = 565, 595, 305
    draw_vortex(cv, VCX, VCY, VRAD, t, b["morph"], b["c1"], b["c2"])

    if b["morph"] == "hurricane_eddy":
        cmds.append(("text", VCX - 28, VCY + VRAD * 0.66, "HURRICANE CORE: NO", 21, "mono", "#FB7185", "rt"))
        cmds.append(("text", VCX + 28, VCY + VRAD * 0.66, "OCEAN EDDY: YES (98.7%)", 21, "mono", "#2DD4BF", "lt"))

    # Bottom-left KPI pill
    cv.rect(56, 926, 1018, 96, BG_CARD, alpha=0.94, edge=b["badge_fg"], edge_w=2.0)
    cmds.append(("text_fit", 78, 942, b["kpi_title"], 30, "bold", WHITE, 974, "lt"))
    cmds.append(("text_fit", 78, 984, b["kpi_sub"], 20, "med", MUTED, 974, "lt"))

    # Right Column (x = 1120..1864, w = 744)
    RX, RW = 1120, 744
    cv.rect(RX, 44, RW, 118, b["badge_bg"], alpha=0.96, edge=b["badge_fg"], edge_w=2.6)
    cmds.append(("text", RX + 24, 62, "PLAIN-ENGLISH VERDICT", 18, "mono", MUTED, "lt"))
    cmds.append(("text_fit", RX + 24, 96, b["badge_txt"], 36, "mono", b["badge_fg"], RW - 48, "lt"))

    # Live 4-row Myth Scorecard (y = 186..656)
    draw_live_scorecard(cv, cmds, RX, 186, RW, 470, b["idx"])

    # Galaxy 50/50 Visual Bar Card (y = 680..985)
    cv.rect(RX, 680, RW, 305, BG_CARD, alpha=0.94, edge=BG_BORDER, edge_w=1.6)
    cmds.append(("text", RX + 22, 700, "BLACK HOLE UNIVERSE CHECK  (667,944 GALAXIES)", 19, "mono", CYAN, "lt"))
    cmds.append(("text", RX + 22, 734, "Do spiral galaxies prefer one spin direction?", 22, "med", MUTED, "lt"))

    # 50/50 split bar
    bx, by, bw, bh = RX + 24, 788, RW - 48, 56
    left_w = int(bw * 0.5075)
    cv.rect(bx, by, left_w, bh, "#312E81", alpha=0.95, edge=INDIGO, edge_w=2.0)
    cv.rect(bx + left_w, by, bw - left_w, bh, "#0C4A6E", alpha=0.95, edge=CYAN, edge_w=2.0)
    cv.polyline([(bx + bw // 2, by - 10), (bx + bw // 2, by + bh + 10)], WHITE, width=2.5, alpha=0.9)
    cmds.append(("text", bx + left_w // 2, by + bh // 2, "50.75% CCW", 24, "mono", WHITE, "mm"))
    cmds.append(("text", bx + left_w + (bw - left_w) // 2, by + bh // 2, "49.25% CW", 24, "mono", WHITE, "mm"))
    cmds.append(("text", bx + bw // 2, by + bh + 24, "50/50 DEAD EVEN AFTER MIRROR-IMAGE BIAS CHECK", 19, "mono", GREEN, "mt"))
    cmds.append(("text_fit", RX + 24, 920, "Zero evidence of a one-way spinning universe", 24, "bold", WHITE, RW - 48, "lt"))

    # Bottom-right footer + watermark (generous separation)
    cmds.append(("text", RX, 1018, "DOI: 10.5281/zenodo.25722797  |  750,000+ vortices", 16, "mono_reg", MUTED, "lt"))
    cmds.append(("text", 1864, 1016, "@rpinho_sci", 24, "mono", "#CBD5E1", "rt"))

    img = cv.composite()
    _run_cmds(ImageDraw.Draw(img), cmds)
    return img


def _run_cmds(draw, cmds):
    for cmd in cmds:
        if cmd[0] == "text":
            _, x, y, txt, sz, style, col, anchor = cmd
            draw.text((x, y), txt, font=get_font(style, sz), fill=col, anchor=anchor)
        elif cmd[0] == "text_fit":
            _, x, y, txt, max_sz, style, col, max_w, anchor = cmd
            f, *_ = fit_text(txt, max_sz, style, max_w)
            draw.text((x, y), txt, font=f, fill=col, anchor=anchor)


def _render_chunk(args):
    aspect, indices, out_dir = args
    fn = render_frame_9x16 if aspect == "9x16" else render_frame_16x9
    for idx in indices:
        fn(idx).save(os.path.join(out_dir, f"f_{idx:05d}.jpg"), quality=95)
    return len(indices)


def render_video(aspect, out_mp4):
    n_workers = min(8, os.cpu_count() or 4)
    with tempfile.TemporaryDirectory(prefix=f"vortices_v3_{aspect}_") as tmpdir:
        chunks = [list(range(i, N_FRAMES, n_workers)) for i in range(n_workers)]
        with ProcessPoolExecutor(max_workers=n_workers) as ex:
            list(ex.map(_render_chunk, [(aspect, ch, tmpdir) for ch in chunks]))
        subprocess.run([
            "ffmpeg", "-y", "-framerate", str(FPS),
            "-i", os.path.join(tmpdir, "f_%05d.jpg"),
            "-i", str(AUDIO_PATH),
            "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart", "-shortest",
            str(out_mp4),
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    print(f"Rendered {aspect} -> {out_mp4}")


def render_keyframes():
    QC_DIR.mkdir(parents=True, exist_ok=True)
    times = [2.0, 11.0, 13.8, 18.8, 25.5]
    labels = ["kf1_hook", "kf2_bathtub", "kf3_tornado", "kf4_hurricane_eddy", "kf5_galaxy"]
    for aspect, fn in [("9x16", render_frame_9x16), ("16x9", render_frame_16x9)]:
        for t, lbl in zip(times, labels):
            idx = min(N_FRAMES - 1, int(round(t * FPS)))
            out = QC_DIR / f"{aspect}_{lbl}.png"
            fn(idx).save(out)
            print(f"Saved {out}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keyframes-only", action="store_true")
    ap.add_argument("--aspect", choices=["9x16", "16x9", "both"], default="both")
    args = ap.parse_args()
    render_keyframes()
    if args.keyframes_only:
        return
    if args.aspect in ("9x16", "both"):
        render_video("9x16", HERE / "vortices_blackhole_myth_v3_9x16.mp4")
    if args.aspect in ("16x9", "both"):
        render_video("16x9", HERE / "vortices_blackhole_myth_v3_16x9.mp4")


if __name__ == "__main__":
    main()
