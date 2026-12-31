#!/usr/bin/env python3
"""
《方寸之間 自有光明》— 2027 新年賀歲直式 YouTube Shorts (9:16, 1080x1920 @ 24fps, 40s)

特色：
- 原生 9:16 直式手繪水彩繪本構圖（3 幕無縫轉場＋次像素平滑運鏡）
- 擷取原曲終章高潮至大提琴尾韻（04:05.8 – 04:45.8），自然銜接柔和立體聲遠景煙火
- 專為 YouTube Shorts / Reels / LINE 轉傳設計的雙行安全區思源宋體排版
- 壓軸 14 波直式沖天光暈流線花火＋海面倒影＋「2027 新年新氣象・祝各位前賢 聖凡如意」祝福字卡
"""

import math
import os
import subprocess
import time
import wave
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ---------------------------------------------------------------------------
# Paths & Constants
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent
AUDIO_PATH = ROOT / "方寸之間自有光明(2).mp3"
SHORTS_DIR = ROOT / "mv_assets" / "shorts"
OUTPUT_MP4 = ROOT / "方寸之間自有光明_2027新年祝賀_Shorts.mp4"
TEMP_DIR = ROOT / "mv_assets" / "_shorts_tmp"

FONT_REGULAR = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc"
FONT_BOLD = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
FONT_TC_INDEX = 3  # Noto Serif CJK TC

W, H = 1080, 1920
SRC_W, SRC_H = 1296, 2304  # 1.2x supersampled 9:16
FPS = 24
AUDIO_OFFSET = 245.80  # 04:05.8 in original MP3 (natural cello ends at 292.39s = 46.59s!)
DURATION = 46.50
TOTAL_FRAMES = int(round(DURATION * FPS))
XFADE_SEC = 2.0

# 3 Vertical Scenes: (start_sec, filename, z0, z1, px0, px1, py0, py1, night_tint)
SCENES = [
    (0.0,  "01_sails_sunrise_9x16.jpg",    1.00, 1.09, -0.10,  0.10,  0.10, -0.10, 0.0),
    (14.8, "02_luminous_window_9x16.jpg",  1.08, 1.00,  0.10, -0.05, -0.05,  0.05, 0.0),
    (28.8, "03_newyear_bay_sky_9x16.jpg",  1.06, 1.00,  0.00,  0.00,  0.15, -0.05, 1.0),
]

# Synchronized 2-line vertical lyrics (relative to AUDIO_OFFSET = 245.80s)
LYRICS = [
    (0.7,  7.4,  "看盡千帆過盡", "猶原保有赤子純真", "climax"),
    (7.7,  14.2, "這一份篤定",   "陪咱走過歲月每一程", "climax"),
    (15.0, 19.4, "心塵落盡",     "方見本明",         "outro"),
    (19.6, 28.4, "方寸之間",     "自有光明",         "outro"),
]

# 16 Vertical Fireworks framing the 2027 blessing & gentle lingering sparks into the 11:30 Premiere teaser
# (t_burst, bx, by, scale, primary_rgb, secondary_rgb)
FIREWORKS_SPEC = [
    (28.9, 250, 420, 0.98, (255, 224, 128), (255, 250, 226)),  # Imperial Gold (left)
    (29.6, 830, 390, 1.02, (255, 172, 144), (255, 236, 192)),  # Coral Rose-Gold (right)
    (30.4, 540, 260, 1.15, (255, 230, 138), (255, 252, 236)),  # Grand Crown Gold (top center)
    (31.2, 210, 620, 0.88, (246, 236, 210), (255, 214, 128)),  # Champagne Pearl (mid-left)
    (31.9, 875, 590, 0.92, (196, 238, 226), (255, 236, 178)),  # Celadon Starlight (mid-right)
    (32.7, 360, 310, 1.05, (255, 152, 130), (255, 228, 154)),  # Lantern Vermilion-Gold (upper-left)
    (33.4, 730, 320, 1.08, (255, 212, 122), (255, 246, 214)),  # Golden Willow (upper-right)
    (34.2, 540, 430, 1.16, (255, 226, 134), (255, 250, 230)),  # Radiant Center Gold
    (34.9, 225, 480, 0.96, (255, 174, 146), (255, 238, 196)),  # Rose Peony (left)
    (35.6, 855, 465, 1.00, (255, 218, 126), (255, 248, 220)),  # Amber Gold (right)
    (36.3, 410, 255, 0.94, (206, 236, 248), (255, 236, 180)),  # Moonlit Pearl-Gold (top-left)
    (36.9, 680, 270, 0.96, (255, 206, 136), (255, 246, 226)),  # Warm Apricot (top-right)
    (37.5, 270, 370, 0.95, (255, 224, 132), (255, 182, 148)),  # Left Gold-Coral
    (38.0, 810, 355, 0.98, (255, 230, 142), (255, 252, 232)),  # Right Golden Willow
    (40.2, 215, 260, 0.85, (255, 224, 136), (255, 248, 224)),  # Soft Teaser Spark (top-left)
    (41.8, 865, 250, 0.88, (255, 188, 148), (255, 242, 206)),  # Soft Teaser Spark (top-right)
]


def smoothstep(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def draw_spaced_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont,
                     cx: int, cy: int, fill, tracking: int = 0):
    if tracking == 0:
        bbox = draw.textbbox((0, 0), text, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text((cx - tw / 2 - bbox[0], cy - th / 2 - bbox[1]), text, font=font, fill=fill)
        return
    widths = [draw.textbbox((0, 0), ch, font=font)[2] - draw.textbbox((0, 0), ch, font=font)[0] for ch in text]
    total_w = sum(widths) + tracking * max(0, len(text) - 1)
    sample_bb = draw.textbbox((0, 0), text, font=font)
    th = sample_bb[3] - sample_bb[1]
    x = cx - total_w / 2.0
    y = cy - th / 2.0 - sample_bb[1]
    for ch, cw in zip(text, widths):
        bb = draw.textbbox((0, 0), ch, font=font)
        draw.text((x - bb[0], y), ch, font=font, fill=fill)
        x += cw + tracking


def overlay_plate(frame: np.ndarray, rgb: np.ndarray, alpha: np.ndarray,
                  x0: int, y0: int, opacity: float):
    if opacity <= 0.002:
        return
    ph, pw = rgb.shape[:2]
    fx0, fy0 = max(0, x0), max(0, y0)
    fx1, fy1 = min(W, x0 + pw), min(H, y0 + ph)
    if fx1 <= fx0 or fy1 <= fy0:
        return
    sx0, sy0 = fx0 - x0, fy0 - y0
    sx1, sy1 = sx0 + (fx1 - fx0), sy0 + (fy1 - fy0)
    a = alpha[sy0:sy1, sx0:sx1] * opacity
    bg = frame[fy0:fy1, fx0:fx1].astype(np.float32)
    fg = rgb[sy0:sy1, sx0:sx1].astype(np.float32)
    frame[fy0:fy1, fx0:fx1] = np.clip(bg * (1.0 - a) + fg * a, 0, 255).astype(np.uint8)


def make_top_header() -> tuple[np.ndarray, np.ndarray]:
    """Top festive song badge (+20% enlarged) cleanly positioned below mobile top status bar."""
    cw, ch = W, 280
    yy = np.linspace(-1.0, 1.0, ch, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, cw, dtype=np.float32)[None, :]
    r = np.sqrt((xx / 0.78) ** 2 + (yy / 0.85) ** 2)
    ha = np.clip(1.0 - r, 0.0, 1.0)
    ha = (ha * ha * (3.0 - 2.0 * ha)) ** 1.4 * 0.36
    arr = np.zeros((ch, cw, 4), dtype=np.uint8)
    arr[:, :, :3] = (20, 16, 12)
    arr[:, :, 3] = np.round(ha * 255.0).astype(np.uint8)
    canvas = Image.fromarray(arr, mode="RGBA")

    f1 = ImageFont.truetype(FONT_BOLD, 36, index=FONT_TC_INDEX)
    f2 = ImageFont.truetype(FONT_BOLD, 50, index=FONT_TC_INDEX)
    t1 = "2027 新年賀歲"
    t2 = "方寸之間　自有光明"

    sh = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    draw_spaced_text(ds, t1, f1, cw // 2, 82, (14, 10, 8, 215), tracking=7)
    draw_spaced_text(ds, t2, f2, cw // 2, 166, (14, 10, 8, 230), tracking=6)
    sh = sh.filter(ImageFilter.GaussianBlur(radius=6))
    canvas = Image.alpha_composite(canvas, sh)

    rule = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    dr = ImageDraw.Draw(rule)
    rh = 165
    for dx in range(-rh, rh + 1):
        a = int(205 * ((1.0 - abs(dx) / rh) ** 1.4))
        dr.line([(cw // 2 + dx, 120), (cw // 2 + dx, 121)], fill=(250, 226, 168, a))
    canvas = Image.alpha_composite(canvas, rule)

    fg = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    df = ImageDraw.Draw(fg)
    draw_spaced_text(df, t1, f1, cw // 2, 80, (252, 234, 186, 248), tracking=7)
    draw_spaced_text(df, t2, f2, cw // 2, 164, (255, 251, 242, 255), tracking=6)
    canvas = Image.alpha_composite(canvas, fg)

    out = np.array(canvas, dtype=np.uint8)
    return out[:, :, :3], out[:, :, 3:4].astype(np.float32) / 255.0


def make_vertical_lyric_plate(line1: str, line2: str, style: str) -> tuple[np.ndarray, np.ndarray]:
    """Pre-render a poetic 2-line centered lyric card (+20% enlarged) safely above Shorts UI bottom zone."""
    cw, ch = W, 370
    yy = np.linspace(-1.0, 1.0, ch, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, cw, dtype=np.float32)[None, :]
    r = np.sqrt((xx / 0.88) ** 2 + (yy / 0.84) ** 2)
    ha = np.clip(1.0 - r, 0.0, 1.0)
    ha = (ha * ha * (3.0 - 2.0 * ha)) ** 1.4 * 0.44
    arr = np.zeros((ch, cw, 4), dtype=np.uint8)
    arr[:, :, :3] = (18, 14, 10)
    arr[:, :, 3] = np.round(ha * 255.0).astype(np.uint8)
    canvas = Image.fromarray(arr, mode="RGBA")

    size = 68 if style == "climax" else 65
    font = ImageFont.truetype(FONT_BOLD, size, index=FONT_TC_INDEX)
    fill = (255, 250, 236, 255) if style == "climax" else (255, 252, 244, 255)
    glow = (255, 212, 126, 115)

    sh = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    draw_spaced_text(ds, line1, font, cw // 2, 134, (12, 9, 6, 238), tracking=5)
    draw_spaced_text(ds, line2, font, cw // 2, 238, (12, 9, 6, 238), tracking=5)
    sh = sh.filter(ImageFilter.GaussianBlur(radius=9))
    canvas = Image.alpha_composite(canvas, sh)

    gl = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    dg = ImageDraw.Draw(gl)
    draw_spaced_text(dg, line1, font, cw // 2, 131, glow, tracking=5)
    draw_spaced_text(dg, line2, font, cw // 2, 235, glow, tracking=5)
    gl = gl.filter(ImageFilter.GaussianBlur(radius=8))
    canvas = Image.alpha_composite(canvas, gl)

    fg = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    df = ImageDraw.Draw(fg)
    draw_spaced_text(df, line1, font, cw // 2, 131, fill, tracking=5)
    draw_spaced_text(df, line2, font, cw // 2, 235, fill, tracking=5)
    canvas = Image.alpha_composite(canvas, fg)

    out = np.array(canvas, dtype=np.uint8)
    return out[:, :, :3], out[:, :, 3:4].astype(np.float32) / 255.0


def make_vertical_newyear_card() -> tuple[np.ndarray, np.ndarray]:
    """
    Pre-render grand 9:16 vertical 2027 New Year Blessing Card (1080x1020, +20% enlarged)
    signed by '天合/天儀 大事紀 謹賀'.
    """
    cw, ch = W, 1020
    yy = np.linspace(-1.0, 1.0, ch, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, cw, dtype=np.float32)[None, :]
    r = np.sqrt((xx / 0.90) ** 2 + (yy / 0.86) ** 2)
    ha = np.clip(1.0 - r, 0.0, 1.0)
    ha = (ha * ha * (3.0 - 2.0 * ha)) ** 1.35 * 0.60
    arr = np.zeros((ch, cw, 4), dtype=np.uint8)
    arr[:, :, :3] = (10, 14, 26)
    arr[:, :, 3] = np.round(ha * 255.0).astype(np.uint8)
    canvas = Image.fromarray(arr, mode="RGBA")

    f_year = ImageFont.truetype(FONT_BOLD, 154, index=FONT_TC_INDEX)
    f_h1 = ImageFont.truetype(FONT_BOLD, 88, index=FONT_TC_INDEX)
    f_b1 = ImageFont.truetype(FONT_BOLD, 68, index=FONT_TC_INDEX)
    f_b2 = ImageFont.truetype(FONT_BOLD, 94, index=FONT_TC_INDEX)
    f_ft = ImageFont.truetype(FONT_BOLD, 38, index=FONT_TC_INDEX)

    y_year = 215
    y_h1 = 368
    y_line = 462
    y_b1 = 554
    y_b2 = 676
    y_ft = 812

    # Deep drop shadow
    sh = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    draw_spaced_text(ds, "2027", f_year, cw // 2, y_year + 5, (6, 8, 16, 245), tracking=14)
    draw_spaced_text(ds, "新年新氣象", f_h1, cw // 2, y_h1 + 4, (6, 8, 16, 240), tracking=10)
    draw_spaced_text(ds, "祝各位前賢", f_b1, cw // 2, y_b1 + 3, (6, 8, 16, 238), tracking=9)
    draw_spaced_text(ds, "聖凡如意", f_b2, cw // 2, y_b2 + 4, (6, 8, 16, 245), tracking=14)
    draw_spaced_text(ds, "天合/天儀 大事紀 謹賀", f_ft, cw // 2, y_ft + 3, (6, 8, 16, 235), tracking=4)
    sh = sh.filter(ImageFilter.GaussianBlur(radius=10))
    canvas = Image.alpha_composite(canvas, sh)

    # Rich festive golden bloom
    gl = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    dg = ImageDraw.Draw(gl)
    draw_spaced_text(dg, "2027", f_year, cw // 2, y_year, (255, 198, 86, 155), tracking=14)
    draw_spaced_text(dg, "新年新氣象", f_h1, cw // 2, y_h1, (255, 204, 100, 125), tracking=10)
    draw_spaced_text(dg, "聖凡如意", f_b2, cw // 2, y_b2, (255, 200, 94, 135), tracking=14)
    gl = gl.filter(ImageFilter.GaussianBlur(radius=14))
    canvas = Image.alpha_composite(canvas, gl)

    # Tapered gold ornament rule
    rule = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    dr = ImageDraw.Draw(rule)
    rh = 270
    for dx in range(-rh, rh + 1):
        a = int(238 * ((1.0 - abs(dx) / rh) ** 1.3))
        dr.line([(cw // 2 + dx, y_line), (cw // 2 + dx, y_line + 2)], fill=(254, 224, 150, a))
    dr.polygon([
        (cw // 2, y_line - 6), (cw // 2 + 8, y_line + 1),
        (cw // 2, y_line + 8), (cw // 2 - 8, y_line + 1),
    ], fill=(255, 240, 188, 250))
    canvas = Image.alpha_composite(canvas, rule)

    # Crisp foreground lettering
    fg = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    df = ImageDraw.Draw(fg)
    draw_spaced_text(df, "2027", f_year, cw // 2, y_year, (255, 236, 178, 255), tracking=14)
    draw_spaced_text(df, "新年新氣象", f_h1, cw // 2, y_h1, (255, 248, 224, 255), tracking=10)
    draw_spaced_text(df, "祝各位前賢", f_b1, cw // 2, y_b1, (252, 248, 238, 252), tracking=9)
    draw_spaced_text(df, "聖凡如意", f_b2, cw // 2, y_b2, (255, 242, 198, 255), tracking=14)
    draw_spaced_text(df, "天合/天儀 大事紀 謹賀", f_ft, cw // 2, y_ft, (248, 234, 200, 248), tracking=4)
    canvas = Image.alpha_composite(canvas, fg)

    out = np.array(canvas, dtype=np.uint8)
    return out[:, :, :3], out[:, :, 3:4].astype(np.float32) / 255.0


def make_premiere_teaser_card() -> tuple[np.ndarray, np.ndarray]:
    """
    Pre-render the 11:30 MV Premiere Teaser Card (1080x1240, +20% enlarged text) featuring:
    - '✦ 完整版 MV 首播預告 ✦' golden badge
    - Rounded miniature 16:9 MV thumbnail with gold frame & translucent play icon
    - '《方寸之間 自有光明》' + '今晚 11:30 溫馨首播'
    - Actionable Shorts CTA guiding viewers to the Related Video button below
    """
    cw, ch = W, 1240
    yy = np.linspace(-1.0, 1.0, ch, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, cw, dtype=np.float32)[None, :]
    r = np.sqrt((xx / 0.94) ** 2 + (yy / 0.90) ** 2)
    ha = np.clip(1.0 - r, 0.0, 1.0)
    ha = (ha * ha * (3.0 - 2.0 * ha)) ** 1.3 * 0.70
    arr = np.zeros((ch, cw, 4), dtype=np.uint8)
    arr[:, :, :3] = (10, 14, 26)
    arr[:, :, 3] = np.round(ha * 255.0).astype(np.uint8)
    canvas = Image.fromarray(arr, mode="RGBA")

    f_badge = ImageFont.truetype(FONT_BOLD, 41, index=FONT_TC_INDEX)
    f_title = ImageFont.truetype(FONT_BOLD, 67, index=FONT_TC_INDEX)
    f_time = ImageFont.truetype(FONT_BOLD, 78, index=FONT_TC_INDEX)
    f_cta1 = ImageFont.truetype(FONT_BOLD, 44, index=FONT_TC_INDEX)
    f_cta2 = ImageFont.truetype(FONT_REGULAR, 36, index=FONT_TC_INDEX)

    # 1. Top golden pill badge (widened cleanly for 41px text + vector gold diamond ornaments)
    pill_layer = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    dp = ImageDraw.Draw(pill_layer)
    dp.rounded_rectangle((220, 96, cw - 220, 174), radius=39,
                         fill=(32, 26, 18, 185), outline=(248, 214, 138, 230), width=2)
    for dcx in (272, cw - 272):
        dp.polygon([
            (dcx, 125), (dcx + 10, 135),
            (dcx, 145), (dcx - 10, 135),
        ], fill=(255, 230, 162, 248))
    canvas = Image.alpha_composite(canvas, pill_layer)

    # 2. Miniature 16:9 MV thumbnail card (752 x 423) with golden glow border & play icon
    tw, th = 752, 423
    tx0 = (cw - tw) // 2
    ty0 = 208
    thumb_path = ROOT / "mv_assets" / "youtube_thumbnail_2027.jpg"
    thumb = Image.open(thumb_path).convert("RGBA").resize((tw, th), Image.Resampling.LANCZOS)

    tglow = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    dtg = ImageDraw.Draw(tglow)
    dtg.rounded_rectangle((tx0 - 6, ty0 - 6, tx0 + tw + 6, ty0 + th + 6), radius=26, fill=(255, 212, 120, 125))
    tglow = tglow.filter(ImageFilter.GaussianBlur(radius=18))
    canvas = Image.alpha_composite(canvas, tglow)

    mask = Image.new("L", (tw, th), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, tw - 1, th - 1), radius=22, fill=255)
    t_layer = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    t_layer.paste(thumb, (tx0, ty0), mask)
    dtf = ImageDraw.Draw(t_layer)
    dtf.rounded_rectangle((tx0, ty0, tx0 + tw - 1, ty0 + th - 1), radius=22,
                          outline=(252, 224, 152, 235), width=3)
    pcx, pcy = tx0 + tw - 62, ty0 + th - 54
    dtf.ellipse((pcx - 34, pcy - 34, pcx + 34, pcy + 34),
                fill=(18, 16, 20, 175), outline=(255, 232, 172, 235), width=2)
    dtf.polygon([(pcx - 10, pcy - 14), (pcx - 10, pcy + 14), (pcx + 15, pcy)],
                fill=(255, 246, 218, 250))
    canvas = Image.alpha_composite(canvas, t_layer)

    y_badge = 135
    y_title = 708
    y_time = 816
    y_line = 894
    y_cta1 = 968
    y_cta2 = 1040

    sh = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    draw_spaced_text(ds, "完整版 MV 首播預告", f_badge, cw // 2, y_badge + 2, (6, 8, 16, 230), tracking=5)
    draw_spaced_text(ds, "《方寸之間 自有光明》", f_title, cw // 2, y_title + 4, (6, 8, 16, 240), tracking=3)
    draw_spaced_text(ds, "今晚 11:30 溫馨首播", f_time, cw // 2, y_time + 4, (6, 8, 16, 245), tracking=4)
    draw_spaced_text(ds, "點擊下方「相關影片」預約首播", f_cta1, cw // 2, y_cta1 + 3, (6, 8, 16, 242), tracking=2)
    draw_spaced_text(ds, "與您一同點亮 2027 的第一道光", f_cta2, cw // 2, y_cta2 + 2, (6, 8, 16, 235), tracking=3)
    sh = sh.filter(ImageFilter.GaussianBlur(radius=9))
    canvas = Image.alpha_composite(canvas, sh)

    gl = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    dg = ImageDraw.Draw(gl)
    draw_spaced_text(dg, "今晚 11:30 溫馨首播", f_time, cw // 2, y_time, (255, 196, 82, 150), tracking=4)
    gl = gl.filter(ImageFilter.GaussianBlur(radius=13))
    canvas = Image.alpha_composite(canvas, gl)

    rule = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    dr = ImageDraw.Draw(rule)
    rh = 275
    for dx in range(-rh, rh + 1):
        a = int(230 * ((1.0 - abs(dx) / rh) ** 1.35))
        dr.line([(cw // 2 + dx, y_line), (cw // 2 + dx, y_line + 2)], fill=(252, 222, 150, a))
    dr.polygon([
        (cw // 2, y_line - 6), (cw // 2 + 8, y_line + 1),
        (cw // 2, y_line + 8), (cw // 2 - 8, y_line + 1),
    ], fill=(255, 238, 184, 245))
    canvas = Image.alpha_composite(canvas, rule)

    fg = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    df = ImageDraw.Draw(fg)
    draw_spaced_text(df, "完整版 MV 首播預告", f_badge, cw // 2, y_badge, (255, 234, 178, 252), tracking=5)
    draw_spaced_text(df, "《方寸之間 自有光明》", f_title, cw // 2, y_title, (255, 251, 242, 255), tracking=3)
    draw_spaced_text(df, "今晚 11:30 溫馨首播", f_time, cw // 2, y_time, (255, 234, 168, 255), tracking=4)
    draw_spaced_text(df, "點擊下方「相關影片」預約首播", f_cta1, cw // 2, y_cta1, (255, 246, 222, 255), tracking=2)
    draw_spaced_text(df, "與您一同點亮 2027 的第一道光", f_cta2, cw // 2, y_cta2, (242, 232, 210, 245), tracking=3)
    canvas = Image.alpha_composite(canvas, fg)

    out = np.array(canvas, dtype=np.uint8)
    return out[:, :, :3], out[:, :, 3:4].astype(np.float32) / 255.0


def make_down_arrow_plate() -> tuple[np.ndarray, np.ndarray]:
    """Delicate golden double-chevron arrow guiding eyes toward YouTube Shorts Related Video link."""
    cw, ch = 120, 90
    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    glow = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glow)
    for dy_off in (20, 44):
        dg.line([(36, dy_off), (60, dy_off + 20), (84, dy_off)], fill=(255, 210, 110, 180), width=7, joint="curve")
    glow = glow.filter(ImageFilter.GaussianBlur(radius=6))
    canvas = Image.alpha_composite(canvas, glow)

    fg = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    df = ImageDraw.Draw(fg)
    df.line([(36, 20), (60, 40), (84, 20)], fill=(255, 238, 184, 210), width=4, joint="curve")
    df.line([(36, 44), (60, 64), (84, 44)], fill=(255, 248, 220, 255), width=5, joint="curve")
    canvas = Image.alpha_composite(canvas, fg)

    out = np.array(canvas, dtype=np.uint8)
    return out[:, :, :3], out[:, :, 3:4].astype(np.float32) / 255.0


def build_vignette_u16() -> np.ndarray:
    yy = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    r2 = (xx * 0.95) ** 2 + (yy * 0.90) ** 2
    vig = 1.0 - 0.16 * np.clip((r2 - 0.55) / 1.25, 0.0, 1.0) ** 1.6
    return np.round(np.clip(vig, 0.65, 1.0) * 256.0).astype(np.uint16)[:, :, None]


def build_dust_sprites():
    sprites = []
    for rad in (5, 8, 12, 16):
        y, x = np.ogrid[-rad:rad + 1, -rad:rad + 1]
        d = np.sqrt(x * x + y * y) / float(rad)
        g = np.clip(1.0 - d, 0.0, 1.0)
        sprites.append(np.clip((g ** 2.4) * 0.85 + (g ** 5.5) * 0.35, 0.0, 1.0).astype(np.float32))
    return sprites


def init_particles(n: int = 44):
    rng = np.random.default_rng(20270916)
    return {
        "x0": rng.uniform(0.0, W, n).astype(np.float32),
        "y0": rng.uniform(0.0, H, n).astype(np.float32),
        "vx": rng.uniform(-7.0, 9.0, n).astype(np.float32),
        "vy": rng.uniform(-20.0, -6.0, n).astype(np.float32),
        "phase": rng.uniform(0.0, 2.0 * math.pi, n).astype(np.float32),
        "freq": rng.uniform(0.28, 0.8, n).astype(np.float32),
        "amp": rng.uniform(10.0, 28.0, n).astype(np.float32),
        "twinkle_freq": rng.uniform(0.4, 1.2, n).astype(np.float32),
        "base_alpha": rng.uniform(0.16, 0.44, n).astype(np.float32),
        "sprite_idx": rng.integers(0, 4, n),
    }


def build_firework_sprites():
    sparks = []
    for rad in (3, 5, 8):
        y, x = np.ogrid[-rad:rad + 1, -rad:rad + 1]
        d = np.sqrt(x * x + y * y) / float(rad)
        g = np.clip(1.0 - d, 0.0, 1.0)
        sparks.append(np.clip((g ** 4.0) * 0.95 + (g ** 1.9) * 0.65, 0.0, 1.0).astype(np.float32))

    fr = 155
    fy, fx = np.ogrid[-fr:fr + 1, -fr:fr + 1]
    fd = np.sqrt(fx * fx + fy * fy) / float(fr)
    flash = (np.clip(1.0 - fd, 0.0, 1.0) ** 2.5).astype(np.float32)

    rw, rh = 115, 42
    ry, rx = np.ogrid[-rh:rh + 1, -rw:rw + 1]
    rd = np.sqrt((rx / float(rw)) ** 2 + (ry / float(rh)) ** 2)
    rg = np.clip(1.0 - rd, 0.0, 1.0)
    refl = ((rg ** 2.0) * (0.72 + 0.28 * np.sin(ry * 0.85))).astype(np.float32)
    return sparks, flash, refl


def init_fireworks():
    rng = np.random.default_rng(20270202)
    bursts = []
    for tb, bx, by, sc, c1, c2 in FIREWORKS_SPEC:
        n_outer, n_inner = 56, 26
        ang_o = np.linspace(0, 2 * math.pi, n_outer, endpoint=False) + rng.uniform(-0.04, 0.04, n_outer)
        spd_o = rng.uniform(135.0, 200.0, n_outer) * sc
        ang_i = np.linspace(0, 2 * math.pi, n_inner, endpoint=False) + rng.uniform(-0.06, 0.06, n_inner)
        spd_i = rng.uniform(68.0, 112.0, n_inner) * sc

        vx = np.concatenate([np.cos(ang_o) * spd_o, np.cos(ang_i) * spd_i]).astype(np.float32)
        vy = np.concatenate([np.sin(ang_o) * spd_o, np.sin(ang_i) * spd_i]).astype(np.float32)
        life = np.concatenate([
            rng.uniform(2.5, 3.3, n_outer),
            rng.uniform(2.0, 2.7, n_inner),
        ]).astype(np.float32)
        is_inner = np.concatenate([np.zeros(n_outer, dtype=bool), np.ones(n_inner, dtype=bool)])
        tw_phase = rng.uniform(0.0, 2 * math.pi, n_outer + n_inner).astype(np.float32)
        launch_x0 = float(bx) + float(rng.uniform(-40.0, 40.0))
        bursts.append({
            "tb": tb, "bx": float(bx), "by": float(by), "sc": sc,
            "lx0": launch_x0,
            "c1": np.array(c1, dtype=np.float32),
            "c2": np.array(c2, dtype=np.float32),
            "vx": vx, "vy": vy, "life": life,
            "is_inner": is_inner, "tw_phase": tw_phase,
        })
    return bursts


def _stamp_add(frame: np.ndarray, sprite: np.ndarray, cx: int, cy: int, color_scale: np.ndarray):
    sh, sw = sprite.shape
    ry, rx = sh // 2, sw // 2
    x0, y0 = cx - rx, cy - ry
    x1, y1 = x0 + sw, y0 + sh
    fx0, fy0 = max(0, x0), max(0, y0)
    fx1, fy1 = min(W, x1), min(H, y1)
    if fx1 <= fx0 or fy1 <= fy0:
        return
    sx0, sy0 = fx0 - x0, fy0 - y0
    sx1, sy1 = sx0 + (fx1 - fx0), sy0 + (fy1 - fy0)
    patch = sprite[sy0:sy1, sx0:sx1, None] * color_scale
    region = frame[fy0:fy1, fx0:fx1].astype(np.float32) + patch
    frame[fy0:fy1, fx0:fx1] = np.clip(region, 0, 255).astype(np.uint8)


def render_fireworks(frame: np.ndarray, t: float, bursts, fw_sprites):
    sparks, flash_sp, refl_sp = fw_sprites
    drag = 1.32
    grav = 54.0
    launch_dur = 0.78
    white_hot = np.array([255.0, 253.0, 242.0], dtype=np.float32)

    sky_h = 1520
    ribbon_img = Image.new("RGB", (W, sky_h), (0, 0, 0))
    draw = ImageDraw.Draw(ribbon_img)
    has_ribbons = False

    for b in bursts:
        dt = t - b["tb"]

        # 1. Ascending golden launch streak from coastal harbor horizon
        if -launch_dur <= dt < 0.0:
            has_ribbons = True
            u = 1.0 + dt / launch_dur
            pts = []
            for step in range(9):
                us = max(0.0, u - step * 0.024)
                ease = 1.0 - (1.0 - us) ** 2.1
                px = b["lx0"] + (b["bx"] - b["lx0"]) * us
                py = 1480.0 + (b["by"] - 1480.0) * ease
                pts.append((px, py))
            for s in range(len(pts) - 1):
                fade = ((1.0 - s / (len(pts) - 1)) ** 1.4) * (0.4 + 0.6 * u)
                col = tuple(int(min(255, c * fade * 1.15)) for c in b["c1"])
                draw.line([pts[s], pts[s + 1]], fill=col, width=4 if s < 2 else 2)
            _stamp_add(frame, sparks[2], int(pts[0][0]), int(pts[0][1]), white_hot * (0.95 * u))
            continue

        if dt < 0.0 or dt > 3.6:
            continue

        # 2. Sky illumination bloom
        if dt < 0.70:
            fl_a = (1.0 - dt / 0.70) ** 1.7 * 0.34 * b["sc"]
            _stamp_add(frame, flash_sp, int(b["bx"]), int(b["by"]), b["c1"] * fl_a)

        # 3. Shimmering bay water reflection in lower third
        if dt < 2.8:
            rf_env = min(1.0, dt / 0.16) * ((1.0 - dt / 2.8) ** 1.4)
            rf_a = rf_env * 0.25 * b["sc"]
            ry_pos = int(1640 + (b["by"] - 300) * 0.18)
            _stamp_add(frame, refl_sp, int(b["bx"]), ry_pos, b["c1"] * rf_a)

        # 4. Double-ring luminous curved ribbon streaks
        has_ribbons = True
        trail_lags = (0.0, 0.055, 0.115, 0.185, 0.265, 0.355)
        for k in range(len(b["vx"])):
            lf = float(b["life"][k])
            if dt > lf:
                continue
            age_frac = dt / lf
            bright = min(1.0, dt / 0.07) * ((1.0 - age_frac) ** 1.18)
            if age_frac > 0.58:
                bright *= 0.55 + 0.45 * math.sin(dt * 21.0 + float(b["tw_phase"][k]))
            if bright <= 0.03:
                continue

            base_col = b["c2"] if b["is_inner"][k] else b["c1"]
            hot_mix = max(0.0, 1.0 - dt / 0.42) * 0.55
            col_vec = base_col * (1.0 - hot_mix) + white_hot * hot_mix

            vx_k = float(b["vx"][k])
            vy_k = float(b["vy"][k])
            pts = []
            for lag in trail_lags:
                t_eff = dt - lag
                if t_eff <= 0.0:
                    pts.append((b["bx"], b["by"]))
                else:
                    d_fac = (1.0 - math.exp(-drag * t_eff)) / drag
                    px = b["bx"] + vx_k * d_fac
                    py = b["by"] + vy_k * d_fac + 0.5 * grav * (t_eff * t_eff)
                    pts.append((px, py))

            for s in range(len(pts) - 1):
                seg_fade = ((1.0 - s / (len(pts) - 1)) ** 1.45) * bright
                if seg_fade <= 0.02:
                    continue
                rgb = tuple(int(min(255, c * seg_fade)) for c in col_vec)
                lw = 3 if (s == 0 and not b["is_inner"][k]) else (2 if s < 3 else 1)
                draw.line([pts[s], pts[s + 1]], fill=rgb, width=lw)

            hx, hy = int(pts[0][0]), int(pts[0][1])
            if 0 <= hx < W and 0 <= hy < sky_h:
                sp = sparks[1] if not b["is_inner"][k] else sparks[0]
                _stamp_add(frame, sp, hx, hy, (col_vec * 0.5 + white_hot * 0.5) * (bright * 0.95))

    if has_ribbons:
        bloom_img = ribbon_img.filter(ImageFilter.GaussianBlur(radius=6.5))
        r_arr = np.asarray(ribbon_img, dtype=np.float32)
        b_arr = np.asarray(bloom_img, dtype=np.float32)
        sky_region = frame[:sky_h].astype(np.float32) + r_arr * 0.92 + b_arr * 1.15
        frame[:sky_h] = np.clip(sky_region, 0, 255).astype(np.uint8)


def render_scene_frame(img: Image.Image, progress: float, sc) -> np.ndarray:
    _, _, z0, z1, px0, px1, py0, py1, _ = sc
    p = max(0.0, min(1.0, progress))
    pe = 0.65 * p + 0.35 * smoothstep(p)
    z = z0 + (z1 - z0) * pe
    px = px0 + (px1 - px0) * pe
    py = py0 + (py1 - py0) * pe
    vw, vh = SRC_W / z, SRC_H / z
    mx, my = (SRC_W - vw) * 0.5, (SRC_H - vh) * 0.5
    matrix = (vw / W, 0.0, mx * (1.0 + px), 0.0, vh / H, my * (1.0 + py))
    out = img.transform((W, H), Image.Transform.AFFINE, matrix, resample=Image.Resampling.BILINEAR)
    return np.array(out, dtype=np.uint8, copy=True)


def build_shorts_audio_wav(out_wav: Path) -> np.ndarray:
    """Extract 40s climax+outro audio clip, apply fades, mix stereo fireworks, return per-frame RMS."""
    sr = 48000
    cmd = [
        "ffmpeg", "-v", "error",
        "-ss", f"{AUDIO_OFFSET:.3f}", "-t", f"{DURATION:.3f}",
        "-i", str(AUDIO_PATH),
        "-ac", "2", "-ar", str(sr), "-f", "f32le", "-",
    ]
    raw = subprocess.check_output(cmd)
    orig = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2)

    n_total = int(round(DURATION * sr))
    mix = np.zeros((n_total, 2), dtype=np.float32)
    n_copy = min(len(orig), n_total)
    mix[:n_copy] = orig[:n_copy]

    # Gentle 0.8s fade-in at start of Shorts
    fi = int(0.8 * sr)
    mix[:fi] *= (np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None] ** 1.4)

    # Mix gentle stereo-panned distant fireworks synced to FIREWORKS_SPEC
    rng = np.random.default_rng(20270202)
    for tb, bx, _, sc, _, _ in FIREWORKS_SPEC:
        i0 = int(round(tb * sr))
        dur_s = 1.6
        ns = min(int(round(dur_s * sr)), n_total - i0)
        if ns <= 0:
            continue
        tt = np.arange(ns, dtype=np.float32) / sr
        freq_sweep = 78.0 * np.exp(-tt * 4.5) + 40.0
        phase = 2.0 * math.pi * np.cumsum(freq_sweep) / sr
        thump = np.sin(phase) * np.exp(-tt * 7.2) * (1.0 - np.exp(-tt * 140.0)) * 0.08 * sc

        noise = rng.standard_normal(ns).astype(np.float32)
        puff = np.convolve(noise, np.ones(45, dtype=np.float32) / 45.0, mode="same") * np.exp(-tt * 4.2) * 0.085 * sc

        sparkle = np.zeros(ns, dtype=np.float32)
        for ct in rng.uniform(0.16, min(1.3, dur_s - 0.05), int(26 * sc)):
            ci = int(ct * sr)
            clen = min(210, ns - ci)
            if clen > 10:
                ct_arr = np.arange(clen, dtype=np.float32) / sr
                cr_n = rng.standard_normal(clen).astype(np.float32)
                cr_n = cr_n - np.convolve(cr_n, np.ones(9, dtype=np.float32) / 9.0, mode="same")
                sparkle[ci:ci + clen] += cr_n * np.exp(-ct_arr * 55.0) * 0.030 * sc

        mono = thump + puff + sparkle
        pan = ((bx / float(W)) * 2.0 - 1.0) * 0.55
        mix[i0:i0 + ns, 0] += mono * math.sqrt(0.5 * (1.0 - pan))
        mix[i0:i0 + ns, 1] += mono * math.sqrt(0.5 * (1.0 + pan))

    # Smooth 2.4s fade-out at end
    fo = int(2.4 * sr)
    mix[-fo:] *= (np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None] ** 1.6)
    mix = np.clip(mix, -0.98, 0.98)

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(np.round(mix * 32767.0).astype(np.int16).tobytes())

    # Compute smoothed per-frame RMS curve
    mono_all = 0.5 * (mix[:, 0] + mix[:, 1])
    spf = sr / FPS
    rms = np.zeros(TOTAL_FRAMES, dtype=np.float32)
    for f in range(TOTAL_FRAMES):
        a0, a1 = int(f * spf), min(len(mono_all), int((f + 1) * spf))
        if a1 > a0:
            rms[f] = math.sqrt(float(np.mean(mono_all[a0:a1] ** 2)))
    rms = np.convolve(rms, np.ones(9, dtype=np.float32) / 9.0, mode="same")
    pk = float(np.percentile(rms, 98)) or 1.0
    return np.clip(rms / pk, 0.0, 1.2)


def render_chunk(args):
    chunk_idx, f_start, f_end, rms_curve = args
    chunk_mp4 = TEMP_DIR / f"shorts_chunk_{chunk_idx:02d}.mp4"
    scene_ends = [SCENES[i + 1][0] for i in range(len(SCENES) - 1)] + [DURATION]

    scene_imgs = {}
    for i, sc in enumerate(SCENES):
        im = Image.open(SHORTS_DIR / sc[1]).convert("RGB")
        scene_imgs[i] = im.resize((SRC_W, SRC_H), Image.Resampling.LANCZOS)

    top_header = make_top_header()
    lyric_plates = [(t0, t1, *make_vertical_lyric_plate(l1, l2, st)) for t0, t1, l1, l2, st in LYRICS]
    ny_card = make_vertical_newyear_card()
    teaser_card = make_premiere_teaser_card()
    down_arrow = make_down_arrow_plate()

    vignette_u16 = build_vignette_u16()
    sprites = build_dust_sprites()
    parts = init_particles(44)
    fw_bursts = init_fireworks()
    fw_sprites = build_firework_sprites()

    ffmpeg_cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-pix_fmt", "yuv420p",
        str(chunk_mp4),
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)

    half_xf = XFADE_SEC * 0.5
    n_scenes = len(SCENES)

    for f in range(f_start, f_end):
        t = f / FPS
        si = 0
        for i in range(n_scenes):
            if t >= SCENES[i][0]:
                si = i
            else:
                break

        s_start, s_end = SCENES[si][0], scene_ends[si]
        prog = (t - s_start) / max(1.0, s_end - s_start)
        frame = render_scene_frame(scene_imgs[si], prog, SCENES[si])
        night_mix = SCENES[si][8]

        if si + 1 < n_scenes:
            b = SCENES[si + 1][0]
            if t >= b - half_xf:
                w_n = smoothstep((t - (b - half_xf)) / XFADE_SEC)
                fn = render_scene_frame(scene_imgs[si + 1], (t - b) / max(1.0, scene_ends[si + 1] - b), SCENES[si + 1])
                frame = (frame.astype(np.float32) * (1.0 - w_n) + fn.astype(np.float32) * w_n).astype(np.uint8)
                night_mix = night_mix * (1.0 - w_n) + SCENES[si + 1][8] * w_n

        if si > 0:
            b = SCENES[si][0]
            if t < b + half_xf:
                w_c = smoothstep((t - (b - half_xf)) / XFADE_SEC)
                fp = render_scene_frame(scene_imgs[si - 1], (t - SCENES[si - 1][0]) / max(1.0, b - SCENES[si - 1][0]), SCENES[si - 1])
                frame = (fp.astype(np.float32) * (1.0 - w_c) + frame.astype(np.float32) * w_c).astype(np.uint8)
                night_mix = SCENES[si - 1][8] * (1.0 - w_c) + SCENES[si][8] * w_c

        # Audio-reactive floating golden / starlight dust motes
        energy = float(rms_curve[f]) if f < len(rms_curve) else 0.0
        g_boost = 0.70 + 0.55 * energy
        p_col = np.array([255.0, 236.0, 186.0], dtype=np.float32) * (1.0 - night_mix) + \
                np.array([224.0, 236.0, 255.0], dtype=np.float32) * night_mix

        for k in range(len(parts["x0"])):
            px = (parts["x0"][k] + parts["vx"][k] * t +
                  parts["amp"][k] * math.sin(parts["freq"][k] * t + parts["phase"][k])) % W
            py = (parts["y0"][k] + parts["vy"][k] * t) % H
            tw = 0.55 + 0.45 * math.sin(parts["twinkle_freq"][k] * t + parts["phase"][k] * 1.7)
            pa = float(parts["base_alpha"][k]) * tw * g_boost
            if pa > 0.03:
                _stamp_add(frame, sprites[int(parts["sprite_idx"][k])], int(px), int(py), p_col * pa)

        frame = ((frame.astype(np.uint16) * vignette_u16) >> 8).astype(np.uint8)

        # Soaring vertical fireworks during New Year finale & teaser (28.0s -> 46.5s)
        if t >= 28.0:
            render_fireworks(frame, t, fw_bursts, fw_sprites)

        # Subtle top header during lyric scenes (0.6s -> 28.6s)
        if 0.6 <= t <= 28.6:
            if t < 1.8:
                op = smoothstep((t - 0.6) / 1.2)
            elif t > 27.2:
                op = smoothstep((28.6 - t) / 1.4)
            else:
                op = 1.0
            overlay_plate(frame, top_header[0], top_header[1], 0, 132, op)

        # 2-line centered vertical lyrics safely above Shorts bottom UI zone
        fade_s = 0.50
        for t0, t1, rgb, alpha in lyric_plates:
            if t0 <= t <= t1:
                if t < t0 + fade_s:
                    u = smoothstep((t - t0) / fade_s)
                    op, dy = u, int(round((1.0 - u) * 10.0))
                elif t > t1 - fade_s:
                    op, dy = smoothstep((t1 - t) / fade_s), 0
                else:
                    op, dy = 1.0, 0
                overlay_plate(frame, rgb, alpha, 0, 1065 + dy, op)

        # Grand 2027 New Year Blessing Card (29.4s -> 38.6s)
        if 29.4 <= t <= 38.6:
            if t < 31.2:
                u = smoothstep((t - 29.4) / 1.8)
                op, dy = u, int(round((1.0 - u) * 20.0))
            elif t > 37.2:
                op, dy = smoothstep((38.6 - t) / 1.4), 0
            else:
                op, dy = 1.0, 0
            overlay_plate(frame, ny_card[0], ny_card[1], 0, 505 + dy, op)

        # Tonight 11:30 MV Premiere Teaser Card (38.4s -> 46.0s)
        if 38.4 <= t <= 46.0:
            if t < 39.8:
                u = smoothstep((t - 38.4) / 1.4)
                op, dy = u, int(round((1.0 - u) * 24.0))
            elif t > 44.6:
                op, dy = smoothstep((46.0 - t) / 1.4), 0
            else:
                op, dy = 1.0, 0
            overlay_plate(frame, teaser_card[0], teaser_card[1], 0, 285 + dy, op)
            # Gentle pulsing downward guide arrow toward YouTube Shorts Related Video link
            bounce = int(round(math.sin((t - 38.4) * 4.2) * 10.0))
            pulse_op = op * (0.65 + 0.35 * math.sin((t - 38.4) * 4.2))
            overlay_plate(frame, down_arrow[0], down_arrow[1], (W - 120) // 2, 1380 + dy + bounce, pulse_op)

        # Global opening fade-in (0.0 -> 1.0s) & ending fade-out (44.3 -> 46.5s)
        gf = 1.0
        if t < 1.0:
            gf = smoothstep(t / 1.0)
        elif t > DURATION - 2.2:
            gf = smoothstep((DURATION - t) / 2.2)
        if gf < 0.999:
            bg_b = np.array([10.0, 9.0, 8.0], dtype=np.float32)
            frame = (frame.astype(np.float32) * gf + bg_b * (1.0 - gf)).astype(np.uint8)

        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"ffmpeg shorts chunk {chunk_idx} failed: {ret}")
    return str(chunk_mp4)


def main():
    t0 = time.time()
    TEMP_DIR.mkdir(parents=True, exist_ok=True)

    print("1/3 Building 40s Shorts stereo audio with fireworks...")
    wav_path = TEMP_DIR / "shorts_audio.wav"
    rms_curve = build_shorts_audio_wav(wav_path)

    n_workers = min(4, os.cpu_count() or 2)
    step = math.ceil(TOTAL_FRAMES / n_workers)
    tasks = []
    for i in range(n_workers):
        f0 = i * step
        f1 = min(TOTAL_FRAMES, (i + 1) * step)
        if f0 < f1:
            tasks.append((i, f0, f1, rms_curve))

    print(f"2/3 Rendering {TOTAL_FRAMES} vertical frames ({W}x{H} @ {FPS}fps) across {len(tasks)} workers...")
    with ProcessPoolExecutor(max_workers=len(tasks)) as pool:
        chunks = list(pool.map(render_chunk, tasks))

    cl = TEMP_DIR / "concat.txt"
    cl.write_text("\n".join(f"file '{p}'" for p in chunks) + "\n", encoding="utf-8")

    print("3/3 Muxing final 9:16 Shorts MP4...")
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error",
        "-f", "concat", "-safe", "0", "-i", str(cl),
        "-i", str(wav_path),
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
        "-movflags", "+faststart",
        "-shortest",
        str(OUTPUT_MP4),
    ])

    for p in chunks:
        Path(p).unlink(missing_ok=True)
    cl.unlink(missing_ok=True)
    wav_path.unlink(missing_ok=True)
    try:
        TEMP_DIR.rmdir()
    except OSError:
        pass

    size_mb = OUTPUT_MP4.stat().st_size / (1024 * 1024)
    print(f"DONE in {time.time() - t0:.1f}s -> {OUTPUT_MP4.name} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
