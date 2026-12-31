#!/usr/bin/env python3
"""
《方寸之間 自有光明》— 1080p 手繪水彩繪本風動態歌詞 MV 合成腳本

特色：
- 1920x1080 @ 24fps 全高畫質輸出
- 10 幕風格一致手繪水彩插畫 + 次像素平滑 Ken Burns 運鏡（無抖動）
- 2.2 秒緩動交叉淡入淡出轉場
- 音訊響度連動之柔光微塵粒子（隨大提琴與管弦樂起伏呼吸）
- 思源宋體繁體（Noto Serif CJK TC）片頭歌名卡、電影感動態歌詞與片尾落款
- 同步匯出標準 SRT 字幕檔（方寸之間自有光明.srt）
"""

import math
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ---------------------------------------------------------------------------
# Paths & Constants
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent
AUDIO_PATH = ROOT / "方寸之間自有光明(2).mp3"
SCENES_DIR = ROOT / "mv_assets" / "scenes"
OUTPUT_MP4 = ROOT / "方寸之間自有光明_MV_1080p.mp4"
OUTPUT_SRT = ROOT / "方寸之間自有光明.srt"
TEMP_DIR = ROOT / "mv_assets" / "_render_tmp"

FONT_REGULAR = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc"
FONT_BOLD = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
FONT_TC_INDEX = 3  # Noto Serif CJK TC

W, H = 1920, 1080
SRC_W, SRC_H = 2304, 1296  # 1.2x supersampled 16:9 for crisp Ken Burns motion
FPS = 24
DURATION = 292.40
TOTAL_FRAMES = int(round(DURATION * FPS))
XFADE_SEC = 2.2

# ---------------------------------------------------------------------------
# 10-Scene Storyboard & Camera Choreography
# (start_sec, filename, zoom0, zoom1, panx0, panx1, pany0, pany1, night_tint)
# panx/pany in [-1, 1]: -1=left/top, 0=center, +1=right/bottom
# ---------------------------------------------------------------------------
SCENES = [
    # 01: Intro — Dawn tea room window
    (0.0,   "01_dawn_window.jpg",            1.00, 1.09, -0.15,  0.15,  0.00, -0.10, 0.0),
    # 02: Verse 1 Male — Steaming morning teacup by the window
    (28.5,  "02_morning_tea.jpg",            1.02, 1.11, -0.25,  0.15,  0.15, -0.05, 0.0),
    # 03: Verse 1 Female — Dusty antique mirror reflecting morning sky
    (56.8,  "03_dusty_mirror.jpg",           1.10, 1.01, -0.25,  0.20, -0.05,  0.05, 0.0),
    # 04: Pre-Chorus 1 — Ancient tree & golden falling leaves
    (85.0,  "04_falling_leaves.jpg",         1.08, 1.01, -0.20,  0.20, -0.25,  0.15, 0.0),
    # 05: Chorus 1 & Interlude — Quiet courtyard reflection pond
    (99.4,  "05_courtyard_light.jpg",        1.00, 1.12,  0.15, -0.10, -0.10,  0.15, 0.0),
    # 06: Verse 2 — Open ancient book, oil lamp & peaceful rain
    (141.8, "06_open_book_rain.jpg",         1.09, 1.02, -0.35,  0.25,  0.15, -0.05, 0.0),
    # 07: Pre-Chorus 2 & Chorus 2 — Moonlit starlight lake
    (171.0, "07_moon_starlight_lake.jpg",    1.11, 1.01,  0.20, -0.10, -0.25,  0.15, 1.0),
    # 08: Bridge — High mountain ridge above mist, golden dawn breaking
    (214.0, "08_golden_clouds_ridge.jpg",    1.02, 1.12, -0.10,  0.10,  0.30, -0.25, 0.0),
    # 09: Final Chorus — Thousand sails gliding into radiant sunrise
    (231.8, "09_thousand_sails_sunrise.jpg", 1.00, 1.11, -0.20,  0.20,  0.10, -0.15, 0.0),
    # 10: Outro — Full-circle serene return to sunlit wooden tea window
    (260.2, "10_luminous_return.jpg",        1.09, 1.00,  0.15,  0.00, -0.05,  0.00, 0.0),
]

# ---------------------------------------------------------------------------
# Synchronized Lyrics (Polished Literary Traditional Chinese / Hokkien)
# (start_sec, end_sec, text, style)  style: "verse" | "chorus" | "climax" | "outro"
# ---------------------------------------------------------------------------
LYRICS = [
    # Verse 1 — Male
    (29.2,  35.7,  "窗仔邊的微光　照入猶未冷的提心茶", "verse"),
    (36.0,  42.6,  "昨暝紛擾的聲響　猶原佇心頭輕輕搖", "verse"),
    (42.9,  49.4,  "咱人總是一直追　追尋遠方的答案", "verse"),
    (49.8,  56.6,  "煞毋識停落腳步　聽看覓靈魂聲音", "verse"),

    # Verse 1 — Female & Soft Duet
    (57.4,  63.8,  "鏡面覆了一層灰　遮住原本的清澈", "verse"),
    (64.2,  70.8,  "佇得失之間徘徊　心也綴咧起皺褶", "verse"),
    (71.2,  77.8,  "無急欲辯解啥物　也免向誰來證明", "verse"),
    (78.1,  85.0,  "干焦佇一喘一息之間　將喧嘩慢慢放輕", "verse"),

    # Pre-Chorus 1
    (85.6,  92.4,  "風吹過樹尾　落葉歸根毋識驚惶", "verse"),
    (92.7,  99.6,  "世間萬物　攏有家己的方向", "verse"),

    # Chorus 1
    (99.8,  106.8, "知止而後有定　定而後能靜", "chorus"),
    (107.1, 113.8, "佇方寸之間　守住起初的清明", "chorus"),
    (114.2, 120.8, "拭去昨暝的心塵　無染世事的喧騰", "chorus"),
    (121.0, 127.8, "原來彼道光　一直攏佇心肝底深處等", "chorus"),

    # Verse 2 — Female then Male
    (142.4, 149.2, "桌頂掀開的書頁　寫著古老的箴言", "verse"),
    (149.6, 156.2, "格去多餘的執念　才看見真實的世界", "verse"),
    (156.6, 163.5, "代誌有終始的次序　心有安頓的疆界", "verse"),
    (163.9, 171.1, "當內在不再搖動　風雨也變做和諧", "verse"),

    # Pre-Chorus 2
    (171.6, 178.4, "雲散見月明　水靜才會當映照星辰", "verse"),
    (178.8, 185.5, "一步一念　攏是修行", "chorus"),

    # Chorus 2
    (185.8, 192.8, "知止而後有定　定而後能靜", "chorus"),
    (193.1, 199.8, "佇方寸之間　守住起初的清明", "chorus"),
    (200.1, 206.8, "拭去昨暝的心塵　無染世事的喧騰", "chorus"),
    (207.1, 214.2, "原來彼道光　一直攏佇心肝底深處等", "chorus"),

    # Bridge
    (214.6, 218.2, "無為外物所役　無為浮名所困", "chorus"),
    (218.3, 224.0, "將繁華還予世界　將寧靜留予家己", "chorus"),
    (224.2, 232.1, "明德本自具足　何必向外苦苦追尋", "climax"),

    # Final Chorus
    (232.4, 239.2, "知止而後有定　定而後能靜", "climax"),
    (239.5, 246.2, "佇方寸之間　照見本自具足的明德", "climax"),
    (246.5, 253.2, "看盡千帆過盡　猶原保有赤子純真", "climax"),
    (253.5, 260.0, "這一份篤定　陪咱走過歲月每一程", "climax"),

    # Outro
    (260.8, 265.2, "心塵落盡　方見本明", "outro"),
    (265.4, 275.4, "方寸之間　自有光明", "outro"),
]


# ---------------------------------------------------------------------------
# Helpers: Smoothstep, SRT Export, Audio RMS Envelope
# ---------------------------------------------------------------------------
def smoothstep(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def format_srt_time(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def export_srt():
    lines = []
    for idx, (t0, t1, text, _) in enumerate(LYRICS, start=1):
        lines.append(f"{idx}\n{format_srt_time(t0)} --> {format_srt_time(t1)}\n{text}\n")
    OUTPUT_SRT.write_text("\n".join(lines), encoding="utf-8")


def compute_audio_rms_per_frame() -> np.ndarray:
    """Compute smoothed per-frame RMS energy (0..1) directly from the MP3."""
    sr = 16000
    cmd = [
        "ffmpeg", "-v", "error", "-i", str(AUDIO_PATH),
        "-ac", "1", "-ar", str(sr), "-f", "s16le", "-",
    ]
    raw = subprocess.check_output(cmd)
    audio = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    samples_per_frame = sr / FPS
    rms = np.zeros(TOTAL_FRAMES, dtype=np.float32)
    for f in range(TOTAL_FRAMES):
        i0 = int(f * samples_per_frame)
        i1 = min(len(audio), int((f + 1) * samples_per_frame))
        if i1 > i0:
            rms[f] = math.sqrt(float(np.mean(audio[i0:i1] ** 2)))
    # Smooth with a ~0.4s moving average window
    win = 11
    kernel = np.ones(win, dtype=np.float32) / win
    rms = np.convolve(rms, kernel, mode="same")
    peak = float(np.percentile(rms, 98)) or 1.0
    return np.clip(rms / peak, 0.0, 1.2)


# ---------------------------------------------------------------------------
# Typography & Overlay Plate Builders
# ---------------------------------------------------------------------------
def draw_spaced_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont,
                     cx: int, cy: int, fill, tracking: int = 0):
    """Draw centered text with optional letter tracking."""
    if tracking == 0:
        bbox = draw.textbbox((0, 0), text, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text((cx - tw / 2 - bbox[0], cy - th / 2 - bbox[1]), text, font=font, fill=fill)
        return
    widths = []
    for ch in text:
        bb = draw.textbbox((0, 0), ch, font=font)
        widths.append(bb[2] - bb[0])
    total_w = sum(widths) + tracking * max(0, len(text) - 1)
    sample_bb = draw.textbbox((0, 0), text, font=font)
    th = sample_bb[3] - sample_bb[1]
    x = cx - total_w / 2.0
    y = cy - th / 2.0 - sample_bb[1]
    for ch, cw in zip(text, widths):
        bb = draw.textbbox((0, 0), ch, font=font)
        draw.text((x - bb[0], y), ch, font=font, fill=fill)
        x += cw + tracking


def make_lyric_strip(text: str, style: str) -> tuple[np.ndarray, np.ndarray]:
    """
    Pre-render one lyric line into a compact (160, 1920) RGBA strip.
    Returns (rgb_u8, alpha_f32_0_to_1).
    """
    sh = 160
    canvas = Image.new("RGBA", (W, sh), (0, 0, 0, 0))

    if style == "climax":
        font = ImageFont.truetype(FONT_BOLD, 48, index=FONT_TC_INDEX)
        fill = (255, 249, 232, 255)
        glow_col = (255, 215, 130, 115)
        tracking = 5
    elif style == "chorus":
        font = ImageFont.truetype(FONT_BOLD, 46, index=FONT_TC_INDEX)
        fill = (255, 251, 240, 255)
        glow_col = (255, 224, 160, 80)
        tracking = 4
    elif style == "outro":
        font = ImageFont.truetype(FONT_REGULAR, 44, index=FONT_TC_INDEX)
        fill = (255, 250, 238, 255)
        glow_col = (255, 225, 165, 70)
        tracking = 6
    else:  # verse
        font = ImageFont.truetype(FONT_REGULAR, 44, index=FONT_TC_INDEX)
        fill = (252, 250, 244, 255)
        glow_col = None
        tracking = 3

    # Soft wide charcoal drop shadow for effortless readability over watercolor skies
    shadow_wide = Image.new("RGBA", (W, sh), (0, 0, 0, 0))
    d_sw = ImageDraw.Draw(shadow_wide)
    draw_spaced_text(d_sw, text, font, W // 2, sh // 2 + 3, (18, 14, 10, 210), tracking=tracking)
    shadow_wide = shadow_wide.filter(ImageFilter.GaussianBlur(radius=9))

    # Tighter crisp shadow
    shadow_tight = Image.new("RGBA", (W, sh), (0, 0, 0, 0))
    d_st = ImageDraw.Draw(shadow_tight)
    draw_spaced_text(d_st, text, font, W // 2, sh // 2 + 2, (15, 11, 8, 235), tracking=tracking)
    shadow_tight = shadow_tight.filter(ImageFilter.GaussianBlur(radius=2.2))

    canvas = Image.alpha_composite(canvas, shadow_wide)
    canvas = Image.alpha_composite(canvas, shadow_tight)

    if glow_col is not None:
        glow = Image.new("RGBA", (W, sh), (0, 0, 0, 0))
        d_g = ImageDraw.Draw(glow)
        draw_spaced_text(d_g, text, font, W // 2, sh // 2, glow_col, tracking=tracking)
        glow = glow.filter(ImageFilter.GaussianBlur(radius=7))
        canvas = Image.alpha_composite(canvas, glow)

    # Crisp main lettering
    fg = Image.new("RGBA", (W, sh), (0, 0, 0, 0))
    d_fg = ImageDraw.Draw(fg)
    draw_spaced_text(d_fg, text, font, W // 2, sh // 2, fill, tracking=tracking)
    canvas = Image.alpha_composite(canvas, fg)

    arr = np.array(canvas, dtype=np.uint8)
    rgb = arr[:, :, :3]
    alpha = arr[:, :, 3:4].astype(np.float32) / 255.0
    return rgb, alpha


def make_title_card(title: str, subtitle: str, footer: str = "") -> tuple[np.ndarray, np.ndarray]:
    """
    Pre-render an atmospheric, picture-book title/closing card (1680x700).
    Uses a mathematically smooth radial falloff that reaches exact zero before
    the edges so there is never any visible bounding-box seam over bright skies.
    """
    cw, ch = 1680, 700
    # Smooth radial atmospheric backdrop (reaches exact 0.0 at r >= 1.0)
    yy = np.linspace(-1.0, 1.0, ch, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, cw, dtype=np.float32)[None, :]
    r = np.sqrt((xx / 0.88) ** 2 + (yy / 0.82) ** 2)
    halo_a = np.clip(1.0 - r, 0.0, 1.0)
    halo_a = (halo_a * halo_a * (3.0 - 2.0 * halo_a)) ** 1.35 * 0.44
    halo_arr = np.zeros((ch, cw, 4), dtype=np.uint8)
    halo_arr[:, :, 0] = 24
    halo_arr[:, :, 1] = 19
    halo_arr[:, :, 2] = 14
    halo_arr[:, :, 3] = np.round(halo_a * 255.0).astype(np.uint8)
    canvas = Image.fromarray(halo_arr, mode="RGBA")

    f_title = ImageFont.truetype(FONT_BOLD, 74, index=FONT_TC_INDEX)
    f_sub = ImageFont.truetype(FONT_REGULAR, 30, index=FONT_TC_INDEX)
    f_foot = ImageFont.truetype(FONT_REGULAR, 24, index=FONT_TC_INDEX)

    y_title = 295 if not footer else 275
    y_line = 372 if not footer else 352
    y_sub = 424 if not footer else 404
    y_foot = 476

    # Soft wide shadow layer
    sh_img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh_img)
    draw_spaced_text(ds, title, f_title, cw // 2, y_title + 3, (16, 12, 8, 220), tracking=14)
    draw_spaced_text(ds, subtitle, f_sub, cw // 2, y_sub + 2, (16, 12, 8, 225), tracking=7)
    if footer:
        draw_spaced_text(ds, footer, f_foot, cw // 2, y_foot + 2, (16, 12, 8, 220), tracking=8)
    sh_img = sh_img.filter(ImageFilter.GaussianBlur(radius=8))
    canvas = Image.alpha_composite(canvas, sh_img)

    # Tight crisp shadow for small subtitle/footer legibility
    sh2 = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ds2 = ImageDraw.Draw(sh2)
    draw_spaced_text(ds2, subtitle, f_sub, cw // 2, y_sub + 2, (14, 10, 7, 220), tracking=7)
    if footer:
        draw_spaced_text(ds2, footer, f_foot, cw // 2, y_foot + 2, (14, 10, 7, 215), tracking=8)
    sh2 = sh2.filter(ImageFilter.GaussianBlur(radius=2.5))
    canvas = Image.alpha_composite(canvas, sh2)

    # Warm gold glow behind title
    gl_img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    dg = ImageDraw.Draw(gl_img)
    draw_spaced_text(dg, title, f_title, cw // 2, y_title, (255, 220, 145, 95), tracking=14)
    gl_img = gl_img.filter(ImageFilter.GaussianBlur(radius=10))
    canvas = Image.alpha_composite(canvas, gl_img)

    # Delicate tapered gold horizontal rule
    rule = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    dr = ImageDraw.Draw(rule)
    rule_half = 175
    for dx in range(-rule_half, rule_half + 1):
        t = 1.0 - abs(dx) / rule_half
        a = int(215 * (t ** 1.4))
        dr.line([(cw // 2 + dx, y_line), (cw // 2 + dx, y_line + 1)], fill=(242, 216, 162, a))
    # Tiny diamond center ornament
    dr.polygon([
        (cw // 2, y_line - 4), (cw // 2 + 5, y_line + 1),
        (cw // 2, y_line + 6), (cw // 2 - 5, y_line + 1),
    ], fill=(248, 226, 178, 235))
    canvas = Image.alpha_composite(canvas, rule)

    # Main crisp text
    fg = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    df = ImageDraw.Draw(fg)
    draw_spaced_text(df, title, f_title, cw // 2, y_title, (255, 251, 241, 255), tracking=14)
    draw_spaced_text(df, subtitle, f_sub, cw // 2, y_sub, (252, 242, 218, 252), tracking=7)
    if footer:
        draw_spaced_text(df, footer, f_foot, cw // 2, y_foot, (246, 236, 214, 240), tracking=8)
    canvas = Image.alpha_composite(canvas, fg)

    arr = np.array(canvas, dtype=np.uint8)
    return arr[:, :, :3], arr[:, :, 3:4].astype(np.float32) / 255.0


# ---------------------------------------------------------------------------
# Precomputed Vignette + Bottom Cinema Scrim & Dust Particle Sprites
# ---------------------------------------------------------------------------
def build_vignette_u16() -> np.ndarray:
    """
    Build fixed-point (0..256) luminance multiplier (H, W, 1):
    - Gentle warm edge vignette
    - Subtle bottom cinema scrim so subtitles stay crystal-clear
    """
    yy = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    r2 = (xx * 0.92) ** 2 + (yy * 1.0) ** 2
    vig = 1.0 - 0.14 * np.clip((r2 - 0.55) / 1.25, 0.0, 1.0) ** 1.6

    # Gentle bottom gradient scrim (y from 820 to 1080)
    y_px = np.arange(H, dtype=np.float32)[:, None]
    bot = np.clip((y_px - 815.0) / 265.0, 0.0, 1.0)
    scrim = 1.0 - 0.34 * (bot ** 1.55)

    mult = np.clip(vig * scrim, 0.55, 1.0)
    return np.round(mult * 256.0).astype(np.uint16)[:, :, None]


def build_dust_sprites():
    """Create soft radial glow sprites for floating sunlit dust motes."""
    sprites = []
    for rad in (6, 9, 13, 18):
        sz = rad * 2 + 1
        y, x = np.ogrid[-rad:rad + 1, -rad:rad + 1]
        d = np.sqrt(x * x + y * y) / float(rad)
        g = np.clip(1.0 - d, 0.0, 1.0)
        # Soft core + luminous halo
        intensity = (g ** 2.4) * 0.85 + (g ** 5.5) * 0.35
        sprites.append(np.clip(intensity, 0.0, 1.0).astype(np.float32))
    return sprites


def init_particles(n: int = 52):
    rng = np.random.default_rng(20261231)
    return {
        "x0": rng.uniform(0.0, W, n).astype(np.float32),
        "y0": rng.uniform(0.0, H, n).astype(np.float32),
        "vx": rng.uniform(-7.0, 11.0, n).astype(np.float32),
        "vy": rng.uniform(-16.0, -4.5, n).astype(np.float32),
        "phase": rng.uniform(0.0, 2.0 * math.pi, n).astype(np.float32),
        "freq": rng.uniform(0.25, 0.75, n).astype(np.float32),
        "amp": rng.uniform(10.0, 32.0, n).astype(np.float32),
        "twinkle_freq": rng.uniform(0.35, 1.1, n).astype(np.float32),
        "base_alpha": rng.uniform(0.14, 0.42, n).astype(np.float32),
        "sprite_idx": rng.integers(0, 4, n),
    }


def render_scene_frame(img: Image.Image, progress: float, scene_cfg) -> np.ndarray:
    """Sub-pixel smooth Ken Burns camera evaluation using PIL AFFINE."""
    _, _, z0, z1, px0, px1, py0, py1, _ = scene_cfg
    # Gentle ease in/out blended with linear so motion feels alive from start to finish
    p = max(0.0, min(1.0, progress))
    pe = 0.65 * p + 0.35 * smoothstep(p)
    z = z0 + (z1 - z0) * pe
    px = px0 + (px1 - px0) * pe
    py = py0 + (py1 - py0) * pe

    vw = SRC_W / z
    vh = SRC_H / z
    mx = (SRC_W - vw) * 0.5
    my = (SRC_H - vh) * 0.5
    x0 = mx * (1.0 + px)
    y0 = my * (1.0 + py)
    matrix = (vw / W, 0.0, x0, 0.0, vh / H, y0)
    out = img.transform((W, H), Image.Transform.AFFINE, matrix, resample=Image.Resampling.BILINEAR)
    return np.array(out, dtype=np.uint8, copy=True)


def overlay_plate(frame: np.ndarray, rgb: np.ndarray, alpha: np.ndarray,
                  x0: int, y0: int, opacity: float):
    """Alpha-blend a pre-rendered plate onto frame in-place."""
    if opacity <= 0.002:
        return
    ph, pw = rgb.shape[:2]
    # Clip safely to canvas
    fx0 = max(0, x0)
    fy0 = max(0, y0)
    fx1 = min(W, x0 + pw)
    fy1 = min(H, y0 + ph)
    if fx1 <= fx0 or fy1 <= fy0:
        return
    sx0, sy0 = fx0 - x0, fy0 - y0
    sx1, sy1 = sx0 + (fx1 - fx0), sy0 + (fy1 - fy0)

    a = alpha[sy0:sy1, sx0:sx1] * opacity
    bg = frame[fy0:fy1, fx0:fx1].astype(np.float32)
    fg = rgb[sy0:sy1, sx0:sx1].astype(np.float32)
    blended = bg * (1.0 - a) + fg * a
    frame[fy0:fy1, fx0:fx1] = np.clip(blended, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------------------
# Worker: Render a contiguous frame chunk to an intermediate H.264 clip
# ---------------------------------------------------------------------------
def render_chunk(args):
    chunk_idx, f_start, f_end, rms_curve = args
    chunk_mp4 = TEMP_DIR / f"chunk_{chunk_idx:02d}.mp4"

    # Determine which scene indices are needed in this chunk
    t_min = max(0.0, (f_start / FPS) - XFADE_SEC)
    t_max = (f_end / FPS) + XFADE_SEC
    scene_ends = [SCENES[i + 1][0] for i in range(len(SCENES) - 1)] + [DURATION]

    needed_scenes = set()
    for i, sc in enumerate(SCENES):
        s_start = sc[0] - XFADE_SEC
        s_end = scene_ends[i] + XFADE_SEC
        if s_end >= t_min and s_start <= t_max:
            needed_scenes.add(i)

    # Load and supersample only the scenes needed by this worker
    scene_imgs = {}
    for i in needed_scenes:
        im = Image.open(SCENES_DIR / SCENES[i][1]).convert("RGB")
        scene_imgs[i] = im.resize((SRC_W, SRC_H), Image.Resampling.LANCZOS)

    # Pre-render only lyrics overlapping this chunk
    lyric_strips = []
    for t0, t1, text, style in LYRICS:
        if t1 + 1.0 >= t_min and t0 - 1.0 <= t_max:
            rgb, alpha = make_lyric_strip(text, style)
            lyric_strips.append((t0, t1, rgb, alpha))

    # Pre-render title/end cards if needed
    open_card = None
    if t_min <= 14.5 and t_max >= 2.5:
        open_card = make_title_card("方寸之間　自有光明", "知止而後有定 · 定而後能靜")

    end_card = None
    if t_max >= 274.5 and t_min <= DURATION:
        end_card = make_title_card("方寸之間　自有光明", "心塵落盡 · 方見本明", "— 完 —")

    vignette_u16 = build_vignette_u16()
    sprites = build_dust_sprites()
    parts = init_particles(52)

    ffmpeg_cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-",
        "-c:v", "libx264", "-preset", "fast", "-crf", "17",
        "-pix_fmt", "yuv420p",
        str(chunk_mp4),
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)

    half_xf = XFADE_SEC * 0.5
    n_scenes = len(SCENES)

    for f in range(f_start, f_end):
        t = f / FPS

        # Find primary scene index
        si = 0
        for i in range(n_scenes):
            if t >= SCENES[i][0]:
                si = i
            else:
                break

        # Evaluate primary scene
        s_start = SCENES[si][0]
        s_end = scene_ends[si]
        s_dur = max(1.0, s_end - s_start)
        prog_cur = (t - s_start) / s_dur
        frame = render_scene_frame(scene_imgs[si], prog_cur, SCENES[si])
        night_mix = SCENES[si][8]

        # Check crossfade with next scene (second half of transition before boundary)
        if si + 1 < n_scenes:
            b = SCENES[si + 1][0]
            if t >= b - half_xf:
                u = (t - (b - half_xf)) / XFADE_SEC
                w_next = smoothstep(u)
                next_dur = max(1.0, scene_ends[si + 1] - b)
                prog_next = (t - b) / next_dur  # slightly negative -> clamped to 0 smoothly
                frame_next = render_scene_frame(scene_imgs[si + 1], prog_next, SCENES[si + 1])
                frame = (frame.astype(np.float32) * (1.0 - w_next) +
                         frame_next.astype(np.float32) * w_next).astype(np.uint8)
                night_mix = night_mix * (1.0 - w_next) + SCENES[si + 1][8] * w_next

        # Check crossfade with previous scene (second half of transition after boundary)
        if si > 0:
            b = SCENES[si][0]
            if t < b + half_xf:
                u = (t - (b - half_xf)) / XFADE_SEC
                w_cur = smoothstep(u)
                prev_start = SCENES[si - 1][0]
                prev_dur = max(1.0, b - prev_start)
                prog_prev = (t - prev_start) / prev_dur
                frame_prev = render_scene_frame(scene_imgs[si - 1], prog_prev, SCENES[si - 1])
                frame = (frame_prev.astype(np.float32) * (1.0 - w_cur) +
                         frame.astype(np.float32) * w_cur).astype(np.uint8)
                night_mix = SCENES[si - 1][8] * (1.0 - w_cur) + SCENES[si][8] * w_cur

        # Floating sunlit / starlight dust motes (audio-reactive glow)
        energy = float(rms_curve[f]) if f < len(rms_curve) else 0.0
        glow_boost = 0.68 + 0.55 * energy
        # Warm golden tint vs soft moonlit silver-gold tint
        col_warm = np.array([255.0, 236.0, 186.0], dtype=np.float32)
        col_night = np.array([224.0, 236.0, 255.0], dtype=np.float32)
        p_col = col_warm * (1.0 - night_mix) + col_night * night_mix

        for k in range(len(parts["x0"])):
            px = (parts["x0"][k] + parts["vx"][k] * t +
                  parts["amp"][k] * math.sin(parts["freq"][k] * t + parts["phase"][k])) % W
            py = (parts["y0"][k] + parts["vy"][k] * t) % H
            twinkle = 0.55 + 0.45 * math.sin(parts["twinkle_freq"][k] * t + parts["phase"][k] * 1.7)
            pa = float(parts["base_alpha"][k]) * twinkle * glow_boost
            if pa <= 0.03:
                continue
            sp = sprites[int(parts["sprite_idx"][k])]
            r = sp.shape[0] // 2
            ix, iy = int(px), int(py)
            x0, y0 = ix - r, iy - r
            x1, y1 = ix + r + 1, iy + r + 1
            fx0, fy0 = max(0, x0), max(0, y0)
            fx1, fy1 = min(W, x1), min(H, y1)
            if fx1 <= fx0 or fy1 <= fy0:
                continue
            sx0, sy0 = fx0 - x0, fy0 - y0
            sx1, sy1 = sx0 + (fx1 - fx0), sy0 + (fy1 - fy0)
            patch = sp[sy0:sy1, sx0:sx1, None] * (pa * p_col)
            region = frame[fy0:fy1, fx0:fx1].astype(np.float32) + patch
            frame[fy0:fy1, fx0:fx1] = np.clip(region, 0, 255).astype(np.uint8)

        # Apply subtle warm vignette + bottom scrim via fast fixed-point shift
        frame = ((frame.astype(np.uint16) * vignette_u16) >> 8).astype(np.uint8)

        # Opening Title Card (3.4s -> 13.8s)
        if open_card is not None and 3.4 <= t <= 13.8:
            if t < 5.6:
                u = smoothstep((t - 3.4) / 2.2)
                op = u
                dy = int(round((1.0 - u) * 14.0))
            elif t > 11.4:
                u = smoothstep((13.8 - t) / 2.4)
                op = u
                dy = int(round((1.0 - u) * -8.0))
            else:
                op = 1.0
                dy = 0
            overlay_plate(frame, open_card[0], open_card[1], (W - 1680) // 2, 110 + dy, op)

        # Closing End Card (275.8s -> 290.6s)
        if end_card is not None and 275.8 <= t <= 290.8:
            if t < 278.4:
                u = smoothstep((t - 275.8) / 2.6)
                op = u
                dy = int(round((1.0 - u) * 12.0))
            elif t > 289.2:
                op = smoothstep((290.8 - t) / 1.6)
                dy = 0
            else:
                op = 1.0
                dy = 0
            overlay_plate(frame, end_card[0], end_card[1], (W - 1680) // 2, 120 + dy, op)

        # Lyric Subtitles (bottom cinema safe area)
        fade_s = 0.52
        for t0, t1, rgb, alpha in lyric_strips:
            if t0 <= t <= t1:
                if t < t0 + fade_s:
                    u = smoothstep((t - t0) / fade_s)
                    op = u
                    dy = int(round((1.0 - u) * 8.0))
                elif t > t1 - fade_s:
                    u = smoothstep((t1 - t) / fade_s)
                    op = u
                    dy = 0
                else:
                    op = 1.0
                    dy = 0
                overlay_plate(frame, rgb, alpha, 0, 888 + dy, op)

        # Global Opening Fade-In (0.0 -> 2.8s) & Ending Fade-Out (289.5 -> 292.4s)
        global_fade = 1.0
        if t < 2.8:
            global_fade = smoothstep(t / 2.8)
        elif t > DURATION - 2.9:
            global_fade = smoothstep((DURATION - t) / 2.9)

        if global_fade < 0.999:
            bg_black = np.array([10.0, 9.0, 8.0], dtype=np.float32)
            frame = (frame.astype(np.float32) * global_fade +
                     bg_black * (1.0 - global_fade)).astype(np.uint8)

        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"ffmpeg chunk {chunk_idx} failed with exit code {ret}")
    return str(chunk_mp4)


# ---------------------------------------------------------------------------
# Main Orchestrator
# ---------------------------------------------------------------------------
def main():
    t_start = time.time()
    TEMP_DIR.mkdir(parents=True, exist_ok=True)

    print("1/4 Exporting SRT subtitles...")
    export_srt()

    print("2/4 Computing audio energy envelope...")
    rms_curve = compute_audio_rms_per_frame()

    n_workers = min(4, os.cpu_count() or 2)
    step = math.ceil(TOTAL_FRAMES / n_workers)
    tasks = []
    for i in range(n_workers):
        f0 = i * step
        f1 = min(TOTAL_FRAMES, (i + 1) * step)
        if f0 < f1:
            tasks.append((i, f0, f1, rms_curve))

    print(f"3/4 Rendering {TOTAL_FRAMES} frames ({DURATION:.2f}s @ {FPS}fps) across {len(tasks)} parallel workers...")
    with ProcessPoolExecutor(max_workers=len(tasks)) as pool:
        chunk_paths = list(pool.map(render_chunk, tasks))

    concat_list = TEMP_DIR / "concat.txt"
    concat_list.write_text(
        "\n".join(f"file '{p}'" for p in chunk_paths) + "\n",
        encoding="utf-8",
    )

    print("4/4 Concatenating video chunks & muxing 48kHz stereo audio...")
    mux_cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_list),
        "-i", str(AUDIO_PATH),
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
        "-movflags", "+faststart",
        "-shortest",
        str(OUTPUT_MP4),
    ]
    subprocess.check_call(mux_cmd)

    # Clean temporary chunks
    for p in chunk_paths:
        Path(p).unlink(missing_ok=True)
    concat_list.unlink(missing_ok=True)
    try:
        TEMP_DIR.rmdir()
    except OSError:
        pass

    elapsed = time.time() - t_start
    size_mb = OUTPUT_MP4.stat().st_size / (1024 * 1024)
    print(f"DONE in {elapsed:.1f}s -> {OUTPUT_MP4.name} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
