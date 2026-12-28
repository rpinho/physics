#!/usr/bin/env python3
"""Render phone-first 4:3 (1200x900) lossless pal256 Myth Scorecard PNG."""
import os
import subprocess
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT_PNG = HERE / "card1_vortices_myth_scorecard_card_pal256.png"

W, H = 1200, 900
BG = (11, 17, 32)
CARD = (17, 27, 48)
BORDER = (36, 53, 84)
WHITE = (248, 250, 252)
MUTED = (148, 163, 184)
CYAN = (56, 189, 248)
RED = (244, 63, 94)
RED_BG = (59, 18, 32)
GREEN = (16, 185, 129)
GREEN_BG = (13, 47, 38)


def font(style, size):
    m = {
        "display": ("Avenir Next Condensed.ttc", 8),
        "bold": ("Avenir Next.ttc", 0),
        "med": ("Avenir Next.ttc", 5),
        "mono": ("Menlo.ttc", 1),
    }
    fn, idx = m[style]
    return ImageFont.truetype(f"/System/Library/Fonts/{fn}", size, index=idx)


def main():
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # Top accent bar
    d.rectangle([0, 0, W, 8], fill=CYAN)

    # Header
    d.text((44, 28), "750,000+ REAL VORTICES AUDITED  |  PLAIN-ENGLISH SCORECARD", font=font("mono", 20), fill=CYAN)
    d.text((44, 62), "DOES SPIN RULE BATHTUBS, STORMS & THE UNIVERSE?", font=font("display", 46), fill=WHITE)
    d.text((44, 122), "Testing viral black-hole universe & Coriolis myths against public archives", font=font("med", 24), fill=MUTED)

    rows = [
        ("BATHTUB DRAINS", "MYTH", "10,000x TOO WEAK", "Earth's spin is negligible vs basin shape & leftover motion", RED, RED_BG),
        ("71,439 TORNADOES", "MYTH", "3.3 SEC / TURN", "NOAA archive (1950-2025): way too small & fast for Earth's spin", RED, RED_BG),
        ("HURRICANES vs EDDIES", "YES (634x)", "98.7% LOCKED", "At 25 mi wide, hurricane cores ignore Earth's spin; ocean eddies obey it", GREEN, GREEN_BG),
        ("667,944 GALAXIES", "MYTH", "50.75% vs 49.25%", "Black-hole universe claim fails: 50/50 dead-even spin across the sky", RED, RED_BG),
    ]

    y = 176
    row_h = 152
    gap = 14
    for title, badge, kpi, desc, fg, bg_b in rows:
        # Row card
        d.rounded_rectangle([44, y, W - 44, y + row_h], radius=14, fill=CARD, outline=BORDER, width=2)
        # Left colored accent bar
        d.rounded_rectangle([44, y, 54, y + row_h], radius=4, fill=fg)

        # Giant Verdict Badge on left-center
        bx0, by0, bx1, by1 = 74, y + 26, 290, y + row_h - 26
        d.rounded_rectangle([bx0, by0, bx1, by1], radius=12, fill=bg_b, outline=fg, width=3)
        d.text(((bx0 + bx1) // 2, (by0 + by1) // 2), badge, font=font("mono", 28), fill=fg, anchor="mm")

        # Middle title + plain-English explanation
        d.text((316, y + 28), title, font=font("display", 38), fill=WHITE)
        d.text((316, y + 86), desc, font=font("med", 22), fill=MUTED)

        # Right big KPI callout
        d.text((W - 68, y + 52), kpi, font=font("mono", 28), fill=fg, anchor="rm")

        y += row_h + gap

    # Footer
    d.text((44, H - 36), "Data: NOAA SPC, IBTrACS, AVISO+, SPARC, Galaxy Zoo 1  |  DOI: 10.5281/zenodo.25722797", font=font("mono", 17), fill=MUTED, anchor="lm")
    d.text((W - 44, H - 36), "@rpinho_sci", font=font("mono", 22), fill=(203, 213, 225), anchor="rm")

    with tempfile.TemporaryDirectory() as td:
        raw_png = Path(td) / "raw.png"
        pal_png = Path(td) / "pal.png"
        jpg_q85 = Path(td) / "q85.jpg"
        img.save(raw_png)
        subprocess.run(["ffmpeg", "-y", "-i", str(raw_png), "-vf", "palettegen=max_colors=256:stats_mode=single", str(pal_png)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["ffmpeg", "-y", "-i", str(raw_png), "-i", str(pal_png), "-lavfi", "paletteuse=dither=none", str(OUT_PNG)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "85", str(raw_png), "--out", str(jpg_q85)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        png_b = OUT_PNG.stat().st_size
        jpg_b = jpg_q85.stat().st_size
        ratio = png_b / jpg_b
        print(f"Wrote {OUT_PNG}: pal256={png_b:,} B vs Q85_JPG={jpg_b:,} B (ratio={ratio:.3f}, pass={ratio < 0.50})")


if __name__ == "__main__":
    main()
