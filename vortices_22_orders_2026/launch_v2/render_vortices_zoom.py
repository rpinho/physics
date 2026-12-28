#!/usr/bin/env python3
"""Powers of Ten continuous 31-order vortex zoom-out renderer (9:16 and 16:9).

100% procedural Python (numpy + matplotlib Agg + PIL + ffmpeg). Zero AI b-roll.
Renders both native 9:16 (1080x1920, IG/TikTok safe zones) and native 16:9
(1920x1080, X mute-proof layout) synced to vo_charon_master.wav silencedetect beats.
"""

import argparse
import math
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "vortices_zoom_mpl"))

import numpy as np
from matplotlib.backends.backend_agg import RendererAgg
from matplotlib.colors import to_rgba
from matplotlib.path import Path as MplPath
from matplotlib.transforms import Affine2D
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
AUDIO_PATH = HERE / "vo_charon_v2_master.wav"
QC_DIR = HERE / "qc_kf"

FPS = 30
DURATION = 28.50
N_FRAMES = int(round(DURATION * FPS))

BG_DARK = "#0B1120"
BG_CARD = "#111A2E"
BG_CARD_BORDER = "#243554"
TEXT_WHITE = "#F8FAFC"
TEXT_MUTED = "#94A3B8"
TEXT_DIM = "#64748B"
CYAN = "#38BDF8"
MINT = "#34D399"
AMBER = "#FBBF24"
CORAL = "#FB7185"
VIOLET = "#A78BFA"
INDIGO = "#818CF8"

# Exact measured regimes from vortices_summary.json (Zenodo v2 DOI 10.5281/zenodo.25722797)
# Beat times aligned directly to ffmpeg silencedetect on vo_charon_master.wav
REGIMES = [
    {
        "idx": 0,
        "t_start": 0.00,
        "t_mid": 11.00,
        "t_end": 14.31,
        "log_r": -9.89,
        "log_gamma": -7.00,
        "exp_label": "10^-10 m",
        "name": "QUANTUM SUPERFLUID He-4",
        "short": "He-4 Core",
        "plain_size": "1.28 Angstroms (atomic core)",
        "speed_str": "124 m/s (277 mph)",
        "turn_str": "6.5 picoseconds",
        "extra_label": "QUANTUM ANOMALY",
        "extra_val": "+4.7 dex above classical",
        "callout": "+4.7 DEX QUANTUM JUMP",
        "mute_hook": "1 atom wide: +4.7 dex jump at 277 mph",
        "color": "#38BDF8",
        "color2": "#A78BFA",
        "morph": "quantum",
    },
    {
        "idx": 1,
        "t_start": 14.31,
        "t_mid": 14.75,
        "t_end": 15.20,
        "log_r": -4.40,
        "log_gamma": -8.50,
        "exp_label": "10^-5 m",
        "name": "BACTERIA SWARM",
        "short": "B. subtilis",
        "plain_size": "40 micrometers (hair width)",
        "speed_str": "12.5 um/s",
        "turn_str": "20.1 seconds",
        "extra_label": "PHYSICS",
        "extra_val": "Active matter (B. subtilis)",
        "callout": "LIVING ACTIVE VORTICES",
        "mute_hook": "Swimming bacteria form micro-swirls",
        "color": "#34D399",
        "color2": "#22D3EE",
        "morph": "bacteria",
    },
    {
        "idx": 2,
        "t_start": 15.20,
        "t_mid": 15.65,
        "t_end": 16.10,
        "log_r": -1.49,
        "log_gamma": -1.32,
        "exp_label": "10^-1 m",
        "name": "BATHTUB DRAIN",
        "short": "Bathtub",
        "plain_size": "3.3 cm (1.3 inches)",
        "speed_str": "0.16 m/s (0.4 mph)",
        "turn_str": "2.3 seconds",
        "extra_label": "ROSSBY NUMBER",
        "extra_val": "Ro > 10,000 (Coriolis = 0)",
        "callout": "EARTH'S SPIN BARELY REGISTERS",
        "mute_hook": "Drain myth busted: Ro > 10,000",
        "color": "#60A5FA",
        "color2": "#E0F2FE",
        "morph": "drain",
    },
    {
        "idx": 3,
        "t_start": 16.10,
        "t_mid": 16.75,
        "t_end": 17.39,
        "log_r": 1.36,
        "log_gamma": 3.68,
        "exp_label": "10^2 m",
        "name": "TORNADO FUNNEL",
        "short": "Tornado",
        "plain_size": "23 m median (up to 1.3 mi)",
        "speed_str": "44 m/s (98 mph med)",
        "turn_str": "3.3 seconds",
        "extra_label": "NOAA SPC ARCHIVE",
        "extra_val": "71,439 tornadoes (1950-2025)",
        "callout": "71,439 NOAA TORNADOES",
        "mute_hook": "71,439 tornadoes: 3.3 s per turn",
        "color": "#FB923C",
        "color2": "#FDE68A",
        "morph": "tornado",
    },
    {
        "idx": 4,
        "t_start": 17.39,
        "t_mid": 19.30,
        "t_end": 21.29,
        "log_r": 4.62,
        "log_gamma": 6.92,
        "exp_label": "10^5 m",
        "name": "HURRICANE vs OCEAN EDDY",
        "short": "Cyclone/Eddy",
        "plain_size": "~40 km (25 miles wide)",
        "speed_str": "75 mph vs 0.27 mph",
        "turn_str": "1.8 hrs vs 29 days",
        "extra_label": "CORIOLIS SPLIT",
        "extra_val": "4,746 cyclones vs 6,497 eddies",
        "callout": "634x ROSSBY CLIFF",
        "mute_hook": "Same 25-mi size: 634x Rossby cliff",
        "color": "#FB7185",
        "color2": "#2DD4BF",
        "morph": "hurricane_eddy",
    },
    {
        "idx": 5,
        "t_start": 21.29,
        "t_mid": 21.67,
        "t_end": 22.05,
        "log_r": 6.79,
        "log_gamma": 9.59,
        "exp_label": "10^7 m",
        "name": "JUPITER GREAT RED SPOT",
        "short": "Jupiter GRS",
        "plain_size": "6,205 km (3,855 mi radius)",
        "speed_str": "99 m/s (221 mph)",
        "turn_str": "4.6 days",
        "extra_label": "PLANETARY BALANCE",
        "extra_val": "Ro = 0.12 (geostrophic)",
        "callout": "PLANETARY GEOSTROPHIC GIANT",
        "mute_hook": "Jupiter GRS: 221 mph, Ro = 0.12",
        "color": "#F97316",
        "color2": "#FBBF24",
        "morph": "jupiter",
    },
    {
        "idx": 6,
        "t_start": 22.05,
        "t_mid": 22.45,
        "t_end": 22.85,
        "log_r": 13.10,
        "log_gamma": 17.40,
        "exp_label": "10^13 m",
        "name": "ALMA PROTOPLANETARY DISK",
        "short": "ALMA Disk",
        "plain_size": "84 AU (7.8 billion miles)",
        "speed_str": "2.8 km/s (6,200 mph)",
        "turn_str": "~900 years",
        "extra_label": "DSHARP ARCHIVE",
        "extra_val": "18 newborn planet disks",
        "callout": "18 ALMA PLANET-FORMING DISKS",
        "mute_hook": "18 ALMA disks: ~900-year orbit",
        "color": "#FACC15",
        "color2": "#F472B6",
        "morph": "disk",
    },
    {
        "idx": 7,
        "t_start": 22.85,
        "t_mid": 25.50,
        "t_end": 28.55,
        "log_r": 20.39,
        "log_gamma": 26.30,
        "exp_label": "10^21 m",
        "name": "SPIRAL GALAXY",
        "short": "Galaxy",
        "plain_size": "Up to 145,492 light-years",
        "speed_str": "113 km/s (253,000 mph)",
        "turn_str": "~405 million years",
        "extra_label": "GALAXY ZOO + SPARC",
        "extra_val": "135 SPARC + 667,944 spirals",
        "callout": "50/50 SPIN ISOTROPY",
        "mute_hook": "667,944 galaxies: 50/50 spin isotropy",
        "color": "#818CF8",
        "color2": "#38BDF8",
        "morph": "galaxy",
    },
]

# Ocean eddy point also plotted on the live Gamma-R curve alongside Hurricane
OCEAN_EDDY_PT = (4.67, 4.55)

# Power-law regression from vortices_summary.json: log10(Gamma) = 1.1783 * log10(R) + 1.3162, R^2 = 0.9793
SLOPE_GAMMA = 1.1783
INTERCEPT_GAMMA = 1.3162


def smoothstep(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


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


def lerp_hex(c1, c2, u):
    u = max(0.0, min(1.0, u))
    r1, g1, b1 = hex_to_rgb(c1)
    r2, g2, b2 = hex_to_rgb(c2)
    return (
        int(r1 + (r2 - r1) * u),
        int(g1 + (g2 - g1) * u),
        int(b1 + (b2 - b1) * u),
    )


def get_scale_state(t):
    """Return continuous log10(R), active regime index, and smooth morph blend."""
    # During intro hook (0.0 -> 8.42s), hold on quantum core scale while presenting the 750,000+ vortex audit hook
    if t < 8.42:
        log_r = -10.0 + 0.11 * smoothstep(t / 8.42)
        return log_r, 0, 0, 0.0, True  # is_hook=True

    # Strictly monotonic continuous zoom-out across all 8 regimes from t=8.42s to t=28.50s
    # Anchor knots (time, log10_R) aligned to silencedetect speech beats on vo_charon_v2_master.wav
    knots = [
        (8.42, -9.89),   # He-4 start
        (13.85, -9.89),  # He-4 hold
        (14.50, -4.40),  # Bacteria arrive
        (15.00, -4.40),  # Bacteria hold
        (15.40, -1.49),  # Bathtub arrive
        (15.90, -1.49),  # Bathtub hold
        (16.35, 1.36),   # Tornado arrive
        (17.15, 1.36),   # Tornado hold
        (17.75, 4.62),   # Hurricane/Eddy arrive
        (20.95, 4.62),   # Hurricane/Eddy hold
        (21.45, 6.79),   # Jupiter GRS arrive
        (21.85, 6.79),   # Jupiter GRS hold
        (22.25, 13.10),  # ALMA Disk arrive
        (22.65, 13.10),  # ALMA Disk hold
        (23.35, 20.39),  # Spiral Galaxy arrive
        (28.50, 21.14),  # Zoom out to full 145,492 ly (1.38e21 m) optical disk!
    ]
    log_r = knots[-1][1]
    for i in range(len(knots) - 1):
        t0, r0 = knots[i]
        t1, r1 = knots[i + 1]
        if t0 <= t <= t1:
            u = smoothstep((t - t0) / max(1e-6, t1 - t0))
            log_r = r0 + (r1 - r0) * u
            break

    # Active regime index based on exact beat intervals
    active = 0
    for r in REGIMES:
        if r["t_start"] <= t < r["t_end"]:
            active = r["idx"]
            break
    else:
        active = len(REGIMES) - 1

    # Smooth morph weight into next regime during transition window
    next_idx = active
    blend = 0.0
    if active < len(REGIMES) - 1:
        t_edge = REGIMES[active]["t_end"]
        trans_w = 0.45
        if t > t_edge - trans_w:
            next_idx = active + 1
            blend = smoothstep((t - (t_edge - trans_w)) / (trans_w * 1.4)) * 0.5
    if active > 0:
        t_edge = REGIMES[active]["t_start"]
        trans_w = 0.35
        if t < t_edge + trans_w:
            prev_idx = active - 1
            u = smoothstep((t - t_edge) / trans_w)
            return log_r, active, prev_idx, 1.0 - u, False

    return log_r, active, next_idx, blend, False


class AggCanvas:
    """Fast antialiased Agg vector renderer composited onto PIL RGB canvas."""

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
        rgba = self._rgba(color, alpha)
        self.gc.set_linewidth(width)
        self.gc.set_foreground(rgba, isRGBA=True)
        self.agg.draw_path(self.gc, MplPath(pts), self.flip, None)

    def polygon(self, pts, color, alpha=1.0, edge_color=None, edge_w=0.0):
        if len(pts) < 3:
            return
        fill_rgba = self._rgba(color, alpha)
        if edge_color and edge_w > 0:
            edge_rgba = self._rgba(edge_color, min(1.0, alpha + 0.25))
            self.gc.set_linewidth(edge_w)
            self.gc.set_foreground(edge_rgba, isRGBA=True)
        else:
            self.gc.set_linewidth(0)
            self.gc.set_foreground(fill_rgba, isRGBA=True)
        self.agg.draw_path(self.gc, MplPath(pts), self.flip, fill_rgba)

    def circle(self, cx, cy, rx, ry, color, alpha=1.0, width=0.0):
        rgba = self._rgba(color, alpha)
        self.gc.set_linewidth(width)
        self.gc.set_foreground(rgba, isRGBA=True)
        tr = Affine2D().scale(rx, ry).translate(cx, cy) + self.flip
        self.agg.draw_path(self.gc, MplPath.unit_circle(), tr, None if width > 0 else rgba)

    def glow_dot(self, cx, cy, r, color, strength=1.0):
        for mult, a in [(3.6, 0.06), (2.4, 0.13), (1.6, 0.25), (1.0, 0.92)]:
            self.circle(cx, cy, r * mult, r * mult, color, alpha=min(1.0, a * strength), width=0.0)

    def composite(self):
        buf = np.asarray(self.agg.buffer_rgba())
        overlay = Image.fromarray(buf, "RGBA")
        self.img = Image.alpha_composite(self.img.convert("RGBA"), overlay).convert("RGB")
        return self.img


def project_3d(x, y, z, cx, cy, scale, tilt_deg=54.0, yaw_rad=0.0):
    """Perspective-ish 3D wireframe projection onto (cx, cy)."""
    cyaw, syaw = math.cos(yaw_rad), math.sin(yaw_rad)
    xr = x * cyaw - y * syaw
    yr = x * syaw + y * cyaw
    zr = z

    t = math.radians(tilt_deg)
    ct, st = math.cos(t), math.sin(t)
    yp = yr * ct - zr * st
    zp = yr * st + zr * ct

    persp = 3.6 / (3.6 - yp * 0.42)
    sx = cx + xr * scale * persp
    sy = cy - zp * scale * persp
    return sx, sy, yp


def draw_powers_of_ten_rings(cv, cx, cy, radius, log_r, accent_rgb):
    """Draw expanding logarithmic concentric scale rings to convey continuous zoom-out."""
    # Radial ambient slate glow
    for k in range(10, 0, -1):
        frac = k / 10.0
        cv.circle(cx, cy, radius * 1.18 * frac, radius * 1.18 * frac, accent_rgb, alpha=0.015 * (1.1 - frac), width=0)

    # Expanding rings: each integer power of 10 expands outward as log_r increases
    base_k = math.floor(log_r)
    for dk in range(-1, 4):
        k = base_k + dk
        # Normalized phase in [0, 1] as log_r sweeps past k
        phase = (log_r - (k - 1.0)) / 3.2
        if 0.02 < phase < 1.05:
            # Logarithmic expansion from center outward
            r_px = radius * (0.14 + 1.02 * (phase ** 1.35))
            fade = math.sin(min(1.0, phase) * math.pi)
            cv.circle(cx, cy, r_px, r_px * 0.86, "#334155", alpha=0.22 * fade, width=1.1)

    # Crosshair subtle lab reticle
    cv.polyline([(cx - radius * 1.08, cy), (cx + radius * 1.08, cy)], "#1E293B", width=1.0, alpha=0.45)
    cv.polyline([(cx, cy - radius * 0.92), (cx, cy + radius * 0.92)], "#1E293B", width=1.0, alpha=0.45)


def draw_vortex_wireframe(cv, cx, cy, radius, t, morph, c1, c2, alpha_scale=1.0):
    """Draw high-craft glowing 3D wireframe vortex for each physical regime."""
    if alpha_scale <= 0.02:
        return
    a = alpha_scale

    if morph == "quantum":
        # Quantized superfluid He-4 vortex tube: tight hollow core + helical phase lines + h/m ring
        rot = t * 2.8
        n_rings = 14
        for i in range(n_rings):
            u = i / (n_rings - 1)
            z = (u - 0.5) * 1.45
            rad = 0.22 + 0.55 * (abs(u - 0.5) ** 1.6)
            theta = np.linspace(0, 2 * np.pi, 48)
            x = rad * np.cos(theta)
            y = rad * np.sin(theta)
            sx, sy, _ = project_3d(x, y, np.full_like(x, z), cx, cy, radius * 0.95, tilt_deg=26, yaw_rad=rot * 0.2)
            col = c1 if i % 2 == 0 else c2
            cv.polyline(np.column_stack([sx, sy]), col, width=1.6, alpha=0.42 * a)

        # Helical superfluid streamlines
        for k in range(8):
            phi0 = k * (2 * np.pi / 8.0) + rot
            s = np.linspace(-0.75, 0.75, 65)
            rad = 0.22 + 0.55 * (np.abs(s / 1.5) ** 1.6)
            ang = phi0 + s * 5.2
            x = rad * np.cos(ang)
            y = rad * np.sin(ang)
            sx, sy, _ = project_3d(x, y, s, cx, cy, radius * 0.95, tilt_deg=26, yaw_rad=0.15)
            cv.polyline(np.column_stack([sx, sy]), c1, width=3.8, alpha=0.16 * a)
            cv.polyline(np.column_stack([sx, sy]), c1 if k % 2 == 0 else "#E0F2FE", width=1.5, alpha=0.82 * a)

        # Bright quantized core filament
        s = np.linspace(-0.82, 0.82, 30)
        sx, sy, _ = project_3d(np.zeros_like(s), np.zeros_like(s), s, cx, cy, radius * 0.95, tilt_deg=26)
        cv.polyline(np.column_stack([sx, sy]), "#FFFFFF", width=4.0, alpha=0.85 * a)
        cv.glow_dot(cx, cy, radius * 0.10, c1, strength=1.1 * a)

    elif morph == "bacteria":
        # Living active-matter B. subtilis swarm: coherent swirling micro-vortex + rod particles
        rot = t * 1.4
        # Concentric swirling stream rings
        for r_ring in [0.28, 0.48, 0.68, 0.86]:
            theta = np.linspace(0, 2 * np.pi, 60)
            wobble = 0.04 * np.sin(4 * theta + rot * 2.0)
            x = (r_ring + wobble) * np.cos(theta)
            y = (r_ring + wobble) * np.sin(theta)
            z = 0.06 * np.sin(3 * theta - rot)
            sx, sy, _ = project_3d(x, y, z, cx, cy, radius * 0.95, tilt_deg=52, yaw_rad=rot * 0.3)
            cv.polyline(np.column_stack([sx, sy]), c2, width=1.4, alpha=0.32 * a)

        # 48 oriented bacterial rods swimming along tangential vortex flow
        rng = np.random.default_rng(42)
        r_vals = rng.uniform(0.18, 0.92, 52)
        ang0 = rng.uniform(0, 2 * np.pi, 52)
        z_vals = rng.uniform(-0.18, 0.18, 52)
        for rv, a0, zv in zip(r_vals, ang0, z_vals):
            ang = a0 + rot * (0.9 / (rv + 0.25))
            tx, ty = -math.sin(ang), math.cos(ang)
            bx, by = rv * math.cos(ang), rv * math.sin(ang)
            L = 0.085
            xs = np.array([bx - tx * L, bx + tx * L])
            ys = np.array([by - ty * L, by + ty * L])
            zs = np.array([zv, zv])
            sx, sy, _ = project_3d(xs, ys, zs, cx, cy, radius * 0.95, tilt_deg=52, yaw_rad=0.1)
            cv.polyline(np.column_stack([sx, sy]), c1, width=4.5, alpha=0.22 * a)
            cv.polyline(np.column_stack([sx, sy]), "#ECFDF5", width=2.0, alpha=0.88 * a)

    elif morph == "drain":
        # Bathtub hyperbolic Rankine funnel wireframe dipping into 3D throat
        rot = t * 2.2
        for i in range(13):
            u = i / 12.0
            rad = 0.13 + 0.85 * (u ** 1.35)
            z = 0.42 - 1.15 * ((1.0 - u) ** 2.1)
            theta = np.linspace(0, 2 * np.pi, 56)
            x = rad * np.cos(theta)
            y = rad * np.sin(theta)
            sx, sy, _ = project_3d(x, y, np.full_like(x, z), cx, cy, radius * 0.95, tilt_deg=56, yaw_rad=0.0)
            cv.polyline(np.column_stack([sx, sy]), c1, width=1.6, alpha=(0.28 + 0.48 * u) * a)

        # Inward spiral drain streamlines
        for k in range(10):
            phi0 = k * (2 * np.pi / 10.0) - rot
            u = np.linspace(0.03, 1.0, 60)
            rad = 0.13 + 0.85 * (u ** 1.35)
            z = 0.42 - 1.15 * ((1.0 - u) ** 2.1)
            ang = phi0 + 5.0 * (1.0 - u) ** 1.15
            x = rad * np.cos(ang)
            y = rad * np.sin(ang)
            sx, sy, _ = project_3d(x, y, z, cx, cy, radius * 0.95, tilt_deg=56)
            cv.polyline(np.column_stack([sx, sy]), c1, width=3.5, alpha=0.18 * a)
            cv.polyline(np.column_stack([sx, sy]), c2, width=1.5, alpha=0.78 * a)

    elif morph == "tornado":
        # Tall twisting 3D conical tornado funnel + ground debris swirl
        rot = t * 4.2
        for i in range(16):
            u = i / 15.0
            z = -0.82 + 1.64 * u
            rad = 0.11 + 0.72 * (u ** 1.75)
            sway_x = 0.10 * math.sin(u * 3.8 + t * 2.0) * (1.0 - u * 0.4)
            theta = np.linspace(0, 2 * np.pi, 50)
            x = sway_x + rad * np.cos(theta)
            y = rad * np.sin(theta)
            sx, sy, _ = project_3d(x, y, np.full_like(x, z), cx, cy, radius * 0.92, tilt_deg=18)
            cv.polyline(np.column_stack([sx, sy]), c1, width=1.7, alpha=(0.30 + 0.50 * (1.0 - abs(u - 0.5))) * a)

        # Rapid helical wall filaments
        for k in range(7):
            phi0 = k * (2 * np.pi / 7.0) + rot
            u = np.linspace(0.0, 1.0, 70)
            z = -0.82 + 1.64 * u
            rad = 0.11 + 0.72 * (u ** 1.75)
            sway_x = 0.10 * np.sin(u * 3.8 + t * 2.0) * (1.0 - u * 0.4)
            ang = phi0 + u * 8.5
            x = sway_x + rad * np.cos(ang)
            y = rad * np.sin(ang)
            sx, sy, _ = project_3d(x, y, z, cx, cy, radius * 0.92, tilt_deg=18)
            cv.polyline(np.column_stack([sx, sy]), c1, width=4.2, alpha=0.20 * a)
            cv.polyline(np.column_stack([sx, sy]), c2, width=1.7, alpha=0.88 * a)

    elif morph == "hurricane_eddy":
        # Dual contrast: Left = intense tight Hurricane eyewall (Coral), Right = slow Ocean Eddy (Teal)
        rot_h = t * 3.2
        rot_e = t * 0.35
        # Left hurricane spiral
        h_cx = cx - radius * 0.44
        for arm in range(6):
            phi0 = arm * (2 * np.pi / 6.0) + rot_h
            u = np.linspace(0.16, 1.0, 60)
            rad = u * 0.56
            ang = phi0 - 4.8 * np.log(u + 0.08)
            x = rad * np.cos(ang)
            y = rad * np.sin(ang)
            z = 0.12 * np.exp(-((u - 0.22) ** 2) / 0.02)
            sx, sy, _ = project_3d(x, y, z, h_cx, cy, radius * 0.85, tilt_deg=44)
            cv.polyline(np.column_stack([sx, sy]), c1, width=4.5, alpha=0.22 * a)
            cv.polyline(np.column_stack([sx, sy]), "#FFE4E6", width=1.8, alpha=0.88 * a)
        # Exact 3D-projected eyewall ring at u=0.16 matching the spiral arms' exact center & elevation
        theta_eye = np.linspace(0, 2 * np.pi, 64)
        r_eye = 0.16 * 0.56
        z_eye = 0.12 * math.exp(-((0.16 - 0.22) ** 2) / 0.02)
        ex, ey, _ = project_3d(
            r_eye * np.cos(theta_eye),
            r_eye * np.sin(theta_eye),
            np.full_like(theta_eye, z_eye),
            h_cx, cy, radius * 0.85, tilt_deg=44,
        )
        cv.polyline(np.column_stack([ex, ey]), c1, width=5.0, alpha=0.30 * a)
        cv.polyline(np.column_stack([ex, ey]), c1, width=2.4, alpha=0.96 * a)

        # Right slow ocean eddy rings
        e_cx = cx + radius * 0.46
        for r_ring in [0.18, 0.30, 0.42, 0.54]:
            theta = np.linspace(0, 2 * np.pi, 56) + rot_e
            x = r_ring * np.cos(theta)
            y = r_ring * np.sin(theta)
            z = -0.08 * np.exp(-(r_ring ** 2) / 0.08)
            sx, sy, _ = project_3d(x, y, np.full_like(x, z), e_cx, cy, radius * 0.85, tilt_deg=44)
            cv.polyline(np.column_stack([sx, sy]), c2, width=4.0, alpha=0.16 * a)
            cv.polyline(np.column_stack([sx, sy]), c2, width=1.8, alpha=0.80 * a)

        # Center vertical divider
        cv.polyline([(cx, cy - radius * 0.55), (cx, cy + radius * 0.55)], "#475569", width=1.2, alpha=0.55 * a)

    elif morph == "jupiter":
        # Jupiter Great Red Spot: elliptical anticyclonic nested rings + horizontal zonal jet bands
        rot = t * 1.8
        for jb in [-0.62, -0.42, 0.42, 0.62]:
            xs = np.linspace(-1.05, 1.05, 60)
            ys = np.full_like(xs, jb) + 0.09 * np.exp(-(xs ** 2) / 0.28) * (1 if jb > 0 else -1)
            sx, sy, _ = project_3d(xs, ys, np.zeros_like(xs), cx, cy, radius * 0.95, tilt_deg=36)
            cv.polyline(np.column_stack([sx, sy]), c2, width=1.8, alpha=0.42 * a)

        for k in range(8):
            u = (k + 1) / 8.0
            theta = np.linspace(0, 2 * np.pi, 64) - rot * (1.2 - 0.5 * u)
            rx, ry = 0.72 * u, 0.44 * u
            x = rx * np.cos(theta)
            y = ry * np.sin(theta)
            z = 0.08 * (1.0 - u)
            sx, sy, _ = project_3d(x, y, np.full_like(x, z), cx, cy, radius * 0.95, tilt_deg=36)
            cv.polyline(np.column_stack([sx, sy]), c1, width=4.2, alpha=0.18 * a)
            cv.polyline(np.column_stack([sx, sy]), c1 if k % 2 == 0 else c2, width=1.9, alpha=0.86 * a)

    elif morph == "disk":
        # ALMA DSHARP Protoplanetary Disk: concentric tilted Keplerian dust rings with carved planet gaps
        rot = t * 1.2
        ring_radii = [0.22, 0.31, 0.36, 0.52, 0.58, 0.76, 0.84, 0.96]
        for idx, rr in enumerate(ring_radii):
            theta = np.linspace(0, 2 * np.pi, 72) + rot / (rr ** 0.8 + 0.15)
            x = rr * np.cos(theta)
            y = rr * np.sin(theta)
            sx, sy, _ = project_3d(x, y, np.zeros_like(x), cx, cy, radius * 0.98, tilt_deg=58, yaw_rad=0.35)
            col = c1 if idx % 2 == 0 else c2
            cv.polyline(np.column_stack([sx, sy]), col, width=4.8, alpha=0.18 * a)
            cv.polyline(np.column_stack([sx, sy]), col, width=2.0, alpha=0.86 * a)
        # Central protostar glow
        cv.glow_dot(cx, cy, radius * 0.11, "#FEF08A", strength=1.25 * a)
        cv.circle(cx, cy, radius * 0.045, radius * 0.045, "#FFFFFF", alpha=0.98 * a)

    elif morph == "galaxy":
        # Grand-design 3D logarithmic spiral galaxy wireframe + starfield halo
        rot = t * 0.55
        # 2 primary + 2 secondary logarithmic spiral arms
        for arm in range(4):
            phi0 = arm * (np.pi / 2.0) + rot
            u = np.linspace(0.08, 1.0, 95)
            rad = u * 1.02
            ang = phi0 + 3.6 * np.log(u + 0.12)
            x = rad * np.cos(ang)
            y = rad * np.sin(ang)
            z = 0.05 * np.sin(u * np.pi * 2) * (1.0 - u)
            sx, sy, _ = project_3d(x, y, z, cx, cy, radius * 0.96, tilt_deg=54, yaw_rad=0.22)
            col = c1 if arm % 2 == 0 else c2
            w_main = 2.4 if arm % 2 == 0 else 1.4
            cv.polyline(np.column_stack([sx, sy]), col, width=6.5, alpha=0.18 * a)
            cv.polyline(np.column_stack([sx, sy]), "#F8FAFC" if arm % 2 == 0 else col, width=w_main, alpha=0.90 * a)

        # Starfield dots along arms & halo
        rng = np.random.default_rng(2026)
        n_stars = 90
        u_s = rng.uniform(0.10, 1.02, n_stars)
        arm_s = rng.integers(0, 4, n_stars)
        jitter = rng.normal(0, 0.28, n_stars)
        ang_s = arm_s * (np.pi / 2.0) + rot + 3.6 * np.log(u_s + 0.12) + jitter
        xs = u_s * np.cos(ang_s)
        ys = u_s * np.sin(ang_s)
        zs = rng.normal(0, 0.06, n_stars)
        sx, sy, _ = project_3d(xs, ys, zs, cx, cy, radius * 0.96, tilt_deg=54, yaw_rad=0.22)
        for px, py, u_i in zip(sx, sy, u_s):
            cv.circle(px, py, 2.2, 2.2, "#F8FAFC", alpha=0.72 * a * (1.1 - 0.5 * u_i))

        # Galactic bulge
        cv.glow_dot(cx, cy, radius * 0.14, "#E0E7FF", strength=1.25 * a)
        cv.circle(cx, cy, radius * 0.055, radius * 0.055, "#FFFFFF", alpha=0.98 * a)


def draw_power_law_plot(cv, draw_cmds, x0, y0, pw, ph, log_r_now, active_idx):
    """Draw live-building Gamma ~ R^1.18 (R^2 = 0.98) log-log plot inside (x0, y0, pw, ph)."""
    # Card background
    pts = [(x0, y0), (x0 + pw, y0), (x0 + pw, y0 + ph), (x0, y0 + ph), (x0, y0)]
    cv.polygon(pts, BG_CARD, alpha=0.92, edge_color=BG_CARD_BORDER, edge_w=1.5)

    # Inner plot margins
    ml, mr, mt, mb = 56, 20, 40, 34
    ix0, iy0 = x0 + ml, y0 + mt
    iw, ih = pw - ml - mr, ph - mt - mb

    # Axis bounds: log10(R) in [-11.5, 22.0], log10(Gamma) in [-10.0, 28.5]
    rx_min, rx_max = -11.5, 22.0
    gy_min, gy_max = -10.5, 29.0

    def to_px(lr, lg):
        px = ix0 + ((lr - rx_min) / (rx_max - rx_min)) * iw
        py = iy0 + ih - ((lg - gy_min) / (gy_max - gy_min)) * ih
        return px, py

    # Subtle gridlines
    for tick_r in [-10, 0, 10, 20]:
        px, _ = to_px(tick_r, gy_min)
        cv.polyline([(px, iy0), (px, iy0 + ih)], "#1E293B", width=1.0, alpha=0.75)
        draw_cmds.append(("text", px, iy0 + ih + 6, f"10^{tick_r}", 15, "mono_reg", TEXT_MUTED, "mt"))

    for tick_g in [-5, 5, 15, 25]:
        _, py = to_px(rx_min, tick_g)
        cv.polyline([(ix0, py), (ix0 + iw, py)], "#1E293B", width=1.0, alpha=0.75)
        draw_cmds.append(("text", ix0 - 8, py, f"{tick_g:+d}" if tick_g != 0 else "0", 14, "mono_reg", TEXT_MUTED, "rm"))

    # Axes frame
    cv.polyline([(ix0, iy0), (ix0, iy0 + ih), (ix0 + iw, iy0 + ih)], "#475569", width=1.5, alpha=0.9)

    # Progressive power-law regression line up to current log_r_now
    r_line_end = max(-10.0, min(21.2, log_r_now))
    p_start = to_px(-10.5, SLOPE_GAMMA * (-10.5) + INTERCEPT_GAMMA)
    p_end = to_px(r_line_end, SLOPE_GAMMA * r_line_end + INTERCEPT_GAMMA)
    cv.polyline([p_start, p_end], CYAN, width=5.0, alpha=0.18)
    cv.polyline([p_start, p_end], CYAN, width=2.2, alpha=0.90)

    # Plot each regime node as camera reaches it
    for reg in REGIMES:
        reached = log_r_now >= reg["log_r"] - 0.35 or reg["idx"] <= active_idx
        px, py = to_px(reg["log_r"], reg["log_gamma"])
        if reached:
            is_curr = reg["idx"] == active_idx
            r_dot = 7.5 if is_curr else 5.0
            cv.glow_dot(px, py, r_dot, reg["color"], strength=1.2 if is_curr else 0.7)
            if is_curr:
                cv.circle(px, py, 13.0, 13.0, "#FFFFFF", alpha=0.9, width=1.8)
        else:
            cv.circle(px, py, 3.2, 3.2, "#334155", alpha=0.65)

    # Also plot Ocean Eddy point once we hit Hurricane/Eddy regime
    if active_idx >= 4:
        ex, ey = to_px(OCEAN_EDDY_PT[0], OCEAN_EDDY_PT[1])
        cv.glow_dot(ex, ey, 5.2, "#2DD4BF", strength=0.9)

    # Header inside plot box
    draw_cmds.append(("text", x0 + 18, y0 + 11, "LIVE SCALING:  Gamma ~ R^1.18   (R^2 = 0.98)", 19, "mono", TEXT_WHITE, "lt"))
    draw_cmds.append(("text", x0 + pw - 16, y0 + 13, "log10(Gamma) vs log10(R)", 14, "mono_reg", TEXT_MUTED, "rt"))


def draw_scale_ruler(cv, draw_cmds, x0, y0, rw, log_r_now, accent_hex):
    """Draw horizontal 31-order logarithmic odometer bar (-10 to +21)."""
    cv.polyline([(x0, y0), (x0 + rw, y0)], "#334155", width=4.0, alpha=0.85)
    u = max(0.0, min(1.0, (log_r_now - (-10.0)) / 31.14))
    cx = x0 + rw * u
    cv.polyline([(x0, y0), (cx, y0)], accent_hex, width=5.0, alpha=0.95)
    cv.glow_dot(cx, y0, 7.0, accent_hex, strength=1.2)
    cv.circle(cx, y0, 4.5, 4.5, "#FFFFFF", alpha=1.0)
    for exp in [-10, -5, 0, 5, 10, 15, 21]:
        tx = x0 + rw * ((exp - (-10.0)) / 31.14)
        cv.polyline([(tx, y0 - 6), (tx, y0 + 6)], "#64748B", width=1.5, alpha=0.9)
        draw_cmds.append(("text", tx, y0 + 11, f"10^{exp}", 14, "mono_reg", TEXT_MUTED, "mt"))


def draw_card(cv, x, y, w, h, border_col=BG_CARD_BORDER):
    pts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]
    cv.polygon(pts, BG_CARD, alpha=0.90, edge_color=border_col, edge_w=1.5)


def render_frame_9x16(frame_idx):
    """Render single 1080x1920 vertical frame respecting IG/TikTok safe zones (top 14%, bottom 22%, right 14%)."""
    W, H = 1080, 1920
    t = frame_idx / FPS
    log_r, active, other, blend, is_hook = get_scale_state(t)
    reg = REGIMES[active]
    reg_other = REGIMES[other]
    accent = lerp_hex(reg["color"], reg_other["color"], blend)

    cv = AggCanvas(W, H, BG_DARK)
    draw_cmds = []

    # Safe content box: x in [52, 916] (right 14% = 151px clear -> x <= 928)
    # y in [272, 1492] (top 14% = 269px clear; bottom 22% = 422px clear -> y <= 1498)
    X_L, X_R = 52, 916
    CW = X_R - X_L  # 864 px

    # 1. Center 3D Vortex Stage (y = 525..1075, centered at cx=484, cy=800)
    VCX, VCY, VRAD = 484, 800, 278
    draw_powers_of_ten_rings(cv, VCX, VCY, VRAD, log_r, accent)
    draw_vortex_wireframe(cv, VCX, VCY, VRAD, t, reg["morph"], reg["color"], reg["color2"], alpha_scale=1.0 - blend * 0.7)
    if other != active and blend > 0.05:
        draw_vortex_wireframe(cv, VCX, VCY, VRAD, t, reg_other["morph"], reg_other["color"], reg_other["color2"], alpha_scale=blend * 0.7)

    # 2. Top-Right Safe-Corner Subtle Watermark (just inside top 14% / right 14% boundary)
    draw_cmds.append(("text", X_R, 276, "@rpinho_sci", 22, "mono", "#94A3B8", "rt"))

    # 3. Upper HUD Header (y = 276..505)
    if is_hook:
        draw_cmds.append(("text", X_L, 276, "ORIGINAL AUDIT  |  31.03 ORDERS OF MAGNITUDE", 21, "mono", CYAN, "lt"))
        draw_cmds.append(("text_fit", X_L, 314, "750,000+ REAL VORTICES AUDITED", 54, "display", TEXT_WHITE, CW, "lt"))
        draw_cmds.append(("text_fit", X_L, 382, "TESTING IF ONE SCALING LAW RULES THEM ALL", 25, "bold", TEXT_MUTED, CW, "lt"))
    else:
        draw_cmds.append(("text", X_L, 276, f"REGIME 0{active + 1} / 08   |   POWERS OF TEN", 22, "mono", reg["color"], "lt"))
        draw_cmds.append(("text_fit", X_L, 312, reg["name"], 54, "display", TEXT_WHITE, CW, "lt"))
        draw_cmds.append(("text", X_L, 378, reg["plain_size"], 26, "med", TEXT_MUTED, "lt"))

    # Live Logarithmic Odometer + 31-Order Ruler (y = 422..498)
    exp_sign = "+" if log_r >= 0 else ""
    odo_str = f"R = 10^({exp_sign}{log_r:.1f}) m"
    draw_cmds.append(("text", X_L, 422, odo_str, 34, "mono", reg["color"], "lt"))
    draw_cmds.append(("text", X_R, 432, reg["exp_label"], 24, "mono", TEXT_WHITE, "rt"))
    draw_scale_ruler(cv, draw_cmds, X_L, 474, CW, log_r, reg["color"])

    # 4. Crisp Callout Pill below 3D Vortex (y = 1054..1106)
    pill_txt = "QUANTUM HELIUM -> 667,944 GALAXIES" if is_hook else reg["callout"]
    pw_box = 620
    px_box = VCX - pw_box // 2
    draw_card(cv, px_box, 1052, pw_box, 50, border_col=reg["color"])
    draw_cmds.append(("text_fit", VCX, 1077, pill_txt, 25, "mono", reg["color"], pw_box - 28, "mm"))

    # 5. 3-Column Live Telemetry Strip (y = 1118..1224)
    gap = 12
    cw3 = (CW - 2 * gap) // 3
    cards = [
        ("SPEED", reg["speed_str"]),
        ("TURNOVER", reg["turn_str"]),
        (reg["extra_label"], reg["extra_val"]),
    ]
    for i, (lbl, val) in enumerate(cards):
        cx0 = X_L + i * (cw3 + gap)
        draw_card(cv, cx0, 1118, cw3, 104, border_col=BG_CARD_BORDER)
        draw_cmds.append(("text_fit", cx0 + 14, 1134, lbl, 16, "mono", TEXT_MUTED, cw3 - 24, "lt"))
        draw_cmds.append(("text_fit", cx0 + 14, 1168, val, 24, "bold", TEXT_WHITE, cw3 - 24, "lt"))

    # 6. Live-Building Power-Law Plot (y = 1236..1482 — safely above 22% bottom cutoff y=1498!)
    draw_power_law_plot(cv, draw_cmds, X_L, 1236, CW, 246, log_r, active)

    # Final DOI footer cleanly inside upper-left empty quadrant of plot on final regime
    if active == 7:
        draw_cmds.append(("text", X_L + 72, 1296, "DOI: 10.5281/zenodo.25722797", 16, "mono_reg", TEXT_MUTED, "lt"))

    # Hurricane vs Eddy labels on stage during Regime 5 (guaranteed 48px center gap)
    if active == 4 and not is_hook:
        draw_cmds.append(("text", VCX - 24, VCY + VRAD * 0.62, "HURRICANE (Ro = 20.3)", 19, "mono", "#FB7185", "rt"))
        draw_cmds.append(("text", VCX + 24, VCY + VRAD * 0.62, "OCEAN EDDY (Ro = 0.032)", 19, "mono", "#2DD4BF", "lt"))

    img = cv.composite()
    draw = ImageDraw.Draw(img)
    _execute_draw_cmds(draw, draw_cmds)
    return img


def render_frame_16x9(frame_idx):
    """Render single 1920x1080 horizontal frame (X mute-proof split layout + bottom-right watermark)."""
    W, H = 1920, 1080
    t = frame_idx / FPS
    log_r, active, other, blend, is_hook = get_scale_state(t)
    reg = REGIMES[active]
    reg_other = REGIMES[other]
    accent = lerp_hex(reg["color"], reg_other["color"], blend)

    cv = AggCanvas(W, H, BG_DARK)
    draw_cmds = []

    # Left Stage (x = 54..1100): Powers of Ten 3D Wireframe + Odometer
    VCX, VCY, VRAD = 575, 575, 310
    draw_powers_of_ten_rings(cv, VCX, VCY, VRAD, log_r, accent)
    draw_vortex_wireframe(cv, VCX, VCY, VRAD, t, reg["morph"], reg["color"], reg["color2"], alpha_scale=1.0 - blend * 0.7)
    if other != active and blend > 0.05:
        draw_vortex_wireframe(cv, VCX, VCY, VRAD, t, reg_other["morph"], reg_other["color"], reg_other["color2"], alpha_scale=blend * 0.7)

    # Top-Left Header
    if is_hook:
        draw_cmds.append(("text", 56, 44, "ORIGINAL AUDIT   |   31.03 ORDERS OF MAGNITUDE", 22, "mono", CYAN, "lt"))
        draw_cmds.append(("text_fit", 56, 78, "750,000+ REAL VORTICES AUDITED", 54, "display", TEXT_WHITE, 1020, "lt"))
    else:
        draw_cmds.append(("text", 56, 44, f"REGIME 0{active + 1} / 08   |   POWERS OF TEN ZOOM-OUT", 22, "mono", reg["color"], "lt"))
        draw_cmds.append(("text_fit", 56, 78, reg["name"], 54, "display", TEXT_WHITE, 1020, "lt"))

    # Bottom-Left Scale Odometer + Ruler
    exp_sign = "+" if log_r >= 0 else ""
    draw_cmds.append(("text", 56, 922, f"R = 10^({exp_sign}{log_r:.1f}) m", 36, "mono", reg["color"], "lt"))
    draw_cmds.append(("text", 1076, 932, reg["plain_size"], 24, "med", TEXT_MUTED, "rt"))
    draw_scale_ruler(cv, draw_cmds, 56, 982, 1020, log_r, reg["color"])

    if active == 4 and not is_hook:
        draw_cmds.append(("text", VCX - 28, VCY + VRAD * 0.66, "HURRICANE (Ro = 20.3)", 20, "mono", "#FB7185", "rt"))
        draw_cmds.append(("text", VCX + 28, VCY + VRAD * 0.66, "OCEAN EDDY (Ro = 0.032)", 20, "mono", "#2DD4BF", "lt"))

    # Right Telemetry HUD Column (x = 1136..1864, w = 728)
    RX, RW = 1136, 728

    # Mute-Proof Headline Banner Card (y = 44..172)
    draw_card(cv, RX, 44, RW, 128, border_col=reg["color"])
    top_pill = "ORIGINAL RESEARCH: 5 ARCHIVES + 12 BENCHMARKS" if is_hook else reg["callout"]
    main_mute = "Does one scaling law rule 31 orders of size?" if is_hook else reg["mute_hook"]
    draw_cmds.append(("text", RX + 22, 62, top_pill, 22, "mono", reg["color"], "lt"))
    draw_cmds.append(("text_fit", RX + 22, 104, main_mute, 36, "bold", TEXT_WHITE, RW - 44, "lt"))

    # 2x2 Crisp Telemetry Cards (y = 192..460)
    cw2 = (RW - 16) // 2
    ch2 = 124
    grid_items = [
        ("SCALE RADIUS", reg["exp_label"], reg["plain_size"]),
        ("TYPICAL SPEED", reg["speed_str"], "measured / catalog median"),
        ("TURNOVER PERIOD", reg["turn_str"], "one full 360-deg rotation"),
        (reg["extra_label"], reg["extra_val"], "refereed v2 archive"),
    ]
    for idx, (lbl, val, sub) in enumerate(grid_items):
        gx = RX + (idx % 2) * (cw2 + 16)
        gy = 192 + (idx // 2) * (ch2 + 16)
        draw_card(cv, gx, gy, cw2, ch2, border_col=BG_CARD_BORDER)
        draw_cmds.append(("text_fit", gx + 18, gy + 16, lbl, 16, "mono", TEXT_MUTED, cw2 - 32, "lt"))
        draw_cmds.append(("text_fit", gx + 18, gy + 48, val, 29, "bold", TEXT_WHITE, cw2 - 32, "lt"))
        draw_cmds.append(("text_fit", gx + 18, gy + 90, sub, 16, "med", TEXT_DIM, cw2 - 32, "lt"))

    # Live Power-Law Plot (y = 480..985)
    draw_power_law_plot(cv, draw_cmds, RX, 480, RW, 505, log_r, active)

    # Bottom-Right Watermark + DOI (16:9 standard, generous gap before @rpinho_sci)
    draw_cmds.append(("text", RX, 1018, "DOI: 10.5281/zenodo.25722797  |  82,146 archive vortices", 16, "mono_reg", TEXT_MUTED, "lt"))
    draw_cmds.append(("text", 1864, 1016, "@rpinho_sci", 24, "mono", "#CBD5E1", "rt"))

    img = cv.composite()
    draw = ImageDraw.Draw(img)
    _execute_draw_cmds(draw, draw_cmds)
    return img


def _execute_draw_cmds(draw, draw_cmds):
    for cmd in draw_cmds:
        kind = cmd[0]
        if kind == "text":
            _, x, y, txt, sz, style, col, anchor = cmd
            f = get_font(style, sz)
            draw.text((x, y), txt, font=f, fill=col, anchor=anchor)
        elif kind == "text_fit":
            _, x, y, txt, max_sz, style, col, max_w, anchor = cmd
            f, *_ = fit_text(txt, max_sz, style, max_w)
            draw.text((x, y), txt, font=f, fill=col, anchor=anchor)


def _render_chunk(args):
    aspect, indices, out_dir = args
    fn = render_frame_9x16 if aspect == "9x16" else render_frame_16x9
    for idx in indices:
        img = fn(idx)
        img.save(os.path.join(out_dir, f"f_{idx:05d}.jpg"), quality=95)
    return len(indices)


def render_video(aspect, out_mp4):
    W, H = (1080, 1920) if aspect == "9x16" else (1920, 1080)
    n_workers = min(8, os.cpu_count() or 4)
    with tempfile.TemporaryDirectory(prefix=f"vortices_{aspect}_") as tmpdir:
        chunks = [list(range(i, N_FRAMES, n_workers)) for i in range(n_workers)]
        with ProcessPoolExecutor(max_workers=n_workers) as ex:
            list(ex.map(_render_chunk, [(aspect, ch, tmpdir) for ch in chunks]))
        cmd = [
            "ffmpeg", "-y",
            "-framerate", str(FPS),
            "-i", os.path.join(tmpdir, "f_%05d.jpg"),
            "-i", str(AUDIO_PATH),
            "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart",
            "-shortest",
            str(out_mp4),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    print(f"Rendered {aspect} ({W}x{H}, {N_FRAMES} frames) -> {out_mp4}")


def render_keyframes():
    QC_DIR.mkdir(parents=True, exist_ok=True)
    # 5 representative keyframes spanning the full 31-order zoom-out (aligned to v2 beats)
    times = [2.0, 11.0, 16.75, 19.3, 25.5]
    labels = ["kf1_hook", "kf2_quantum_he4", "kf3_tornado", "kf4_hurricane_eddy", "kf5_galaxy"]
    for aspect, fn in [("9x16", render_frame_9x16), ("16x9", render_frame_16x9)]:
        for t, lbl in zip(times, labels):
            idx = min(N_FRAMES - 1, int(round(t * FPS)))
            img = fn(idx)
            out = QC_DIR / f"{aspect}_{lbl}.png"
            img.save(out)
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
        render_video("9x16", HERE / "vortices_31_orders_zoom_v2_9x16.mp4")
    if args.aspect in ("16x9", "both"):
        render_video("16x9", HERE / "vortices_31_orders_zoom_v2_16x9.mp4")


if __name__ == "__main__":
    main()
