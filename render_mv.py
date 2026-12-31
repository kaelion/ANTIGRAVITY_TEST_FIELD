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
DURATION = 302.50
TOTAL_FRAMES = int(round(DURATION * FPS))
XFADE_SEC = 2.2

# ---------------------------------------------------------------------------
# 11-Scene Storyboard & Camera Choreography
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
    # 11: 2027 New Year Epilogue — Serene Taiwanese coastal twilight sky for fireworks
    (287.5, "11_new_year_sky.jpg",           1.07, 1.00,  0.05, -0.05, -0.05,  0.00, 1.0),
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
# 2027 New Year Blessing Card & Physics-Based Watercolor-Glow Fireworks
# ---------------------------------------------------------------------------
def make_new_year_card(line1: str, line2: str) -> tuple[np.ndarray, np.ndarray]:
    """
    Pre-render the festive 2027 New Year blessing card (1680x700) with a
    zero-edge radial indigo-warm halo, luminous gold-ivory Noto Serif CJK TC
    typography, and a delicate tapered golden ornament rule.
    """
    cw, ch = 1680, 700
    yy = np.linspace(-1.0, 1.0, ch, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, cw, dtype=np.float32)[None, :]
    r = np.sqrt((xx / 0.88) ** 2 + (yy / 0.78) ** 2)
    halo_a = np.clip(1.0 - r, 0.0, 1.0)
    halo_a = (halo_a * halo_a * (3.0 - 2.0 * halo_a)) ** 1.35 * 0.56
    halo_arr = np.zeros((ch, cw, 4), dtype=np.uint8)
    halo_arr[:, :, 0] = 12
    halo_arr[:, :, 1] = 16
    halo_arr[:, :, 2] = 28
    halo_arr[:, :, 3] = np.round(halo_a * 255.0).astype(np.uint8)
    canvas = Image.fromarray(halo_arr, mode="RGBA")

    f_main = ImageFont.truetype(FONT_BOLD, 74, index=FONT_TC_INDEX)
    f_bless = ImageFont.truetype(FONT_BOLD, 44, index=FONT_TC_INDEX)

    y_main = 278
    y_line = 358
    y_bless = 424

    # Deep atmospheric shadow
    sh1 = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(sh1)
    draw_spaced_text(d1, line1, f_main, cw // 2, y_main + 4, (8, 10, 18, 235), tracking=10)
    draw_spaced_text(d1, line2, f_bless, cw // 2, y_bless + 3, (8, 10, 18, 235), tracking=9)
    sh1 = sh1.filter(ImageFilter.GaussianBlur(radius=9))
    canvas = Image.alpha_composite(canvas, sh1)

    # Warm festive golden bloom behind lettering
    gl = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    dg = ImageDraw.Draw(gl)
    draw_spaced_text(dg, line1, f_main, cw // 2, y_main, (255, 198, 92, 130), tracking=10)
    draw_spaced_text(dg, line2, f_bless, cw // 2, y_bless, (255, 212, 128, 95), tracking=9)
    gl = gl.filter(ImageFilter.GaussianBlur(radius=12))
    canvas = Image.alpha_composite(canvas, gl)

    # Tapered golden rule with center diamond ornament
    rule = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    dr = ImageDraw.Draw(rule)
    rule_half = 230
    for dx in range(-rule_half, rule_half + 1):
        u = 1.0 - abs(dx) / rule_half
        a = int(230 * (u ** 1.35))
        dr.line([(cw // 2 + dx, y_line), (cw // 2 + dx, y_line + 2)], fill=(252, 222, 152, a))
    dr.polygon([
        (cw // 2, y_line - 5), (cw // 2 + 6, y_line + 1),
        (cw // 2, y_line + 7), (cw // 2 - 6, y_line + 1),
    ], fill=(255, 236, 184, 245))
    canvas = Image.alpha_composite(canvas, rule)

    # Crisp main typography
    fg = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    df = ImageDraw.Draw(fg)
    draw_spaced_text(df, line1, f_main, cw // 2, y_main, (255, 245, 212, 255), tracking=10)
    draw_spaced_text(df, line2, f_bless, cw // 2, y_bless, (255, 252, 244, 255), tracking=9)
    canvas = Image.alpha_composite(canvas, fg)

    arr = np.array(canvas, dtype=np.uint8)
    return arr[:, :, :3], arr[:, :, 3:4].astype(np.float32) / 255.0


# Choreographed New Year firework bursts:
# (t_burst, bx, by, scale, primary_rgb, secondary_rgb)
FIREWORKS_SPEC = [
    (288.2,  350, 245, 1.05, (255, 222, 128), (255, 248, 222)),  # Imperial Gold (left)
    (289.1, 1560, 230, 1.10, (255, 174, 146), (255, 232, 186)),  # Coral Rose-Gold (right)
    (290.2,  580, 165, 0.95, (248, 236, 206), (255, 210, 120)),  # Champagne Pearl (upper-left)
    (291.0, 1340, 175, 1.00, (255, 200, 112), (255, 244, 210)),  # Amber Willow (upper-right)
    (291.9,  245, 360, 0.90, (192, 236, 224), (255, 236, 176)),  # Celadon Starlight (far-left)
    (292.7, 1665, 355, 0.95, (255, 150, 128), (255, 228, 152)),  # Lantern Vermilion-Gold (far-right)
    (293.6,  960, 155, 1.22, (255, 226, 132), (255, 250, 232)),  # Grand Center Gold Crown
    (294.4,  430, 260, 1.12, (255, 168, 142), (255, 236, 194)),  # Rose-Gold Peony (left)
    (295.1, 1500, 255, 1.15, (255, 216, 124), (255, 246, 214)),  # Golden Willow (right)
    (296.0,  700, 170, 0.92, (255, 206, 136), (255, 246, 226)),  # Warm Apricot Star (upper-left)
    (296.7, 1240, 168, 0.96, (206, 236, 248), (255, 236, 180)),  # Moonlit Pearl-Gold (upper-right)
    (297.5,  310, 290, 1.02, (255, 220, 128), (255, 180, 148)),  # Dual Gold-Coral (left)
    (298.1, 1600, 285, 1.04, (255, 228, 140), (255, 250, 230)),  # Closing Gold Willow (right)
]


def build_firework_sprites():
    """Pre-compute radial spark sprites, sky-flash bloom, and bay water reflection."""
    sparks = []
    for rad in (3, 5, 8):
        y, x = np.ogrid[-rad:rad + 1, -rad:rad + 1]
        d = np.sqrt(x * x + y * y) / float(rad)
        g = np.clip(1.0 - d, 0.0, 1.0)
        core = np.clip((g ** 4.0) * 0.95 + (g ** 1.9) * 0.65, 0.0, 1.0).astype(np.float32)
        sparks.append(core)

    # Large soft sky flash bloom (radius 160)
    fr = 160
    fy, fx = np.ogrid[-fr:fr + 1, -fr:fr + 1]
    fd = np.sqrt(fx * fx + fy * fy) / float(fr)
    fg = np.clip(1.0 - fd, 0.0, 1.0)
    flash = (fg ** 2.6).astype(np.float32)

    # Horizontally stretched soft water reflection shimmer (260x80)
    rw, rh = 130, 40
    ry, rx = np.ogrid[-rh:rh + 1, -rw:rw + 1]
    rd = np.sqrt((rx / float(rw)) ** 2 + (ry / float(rh)) ** 2)
    rg = np.clip(1.0 - rd, 0.0, 1.0)
    # Subtle horizontal ripple modulation
    ripple = 0.72 + 0.28 * np.sin(ry * 0.85)
    refl = ((rg ** 2.0) * ripple).astype(np.float32)
    return sparks, flash, refl


def init_fireworks():
    """Pre-generate deterministic double-ring spark velocities for all bursts."""
    rng = np.random.default_rng(20270101)
    bursts = []
    for idx, (tb, bx, by, sc, c1, c2) in enumerate(FIREWORKS_SPEC):
        # Outer ring (58 sparks) + inner contrasting ring (28 sparks)
        n_outer, n_inner = 58, 28
        ang_o = np.linspace(0, 2 * math.pi, n_outer, endpoint=False) + rng.uniform(-0.04, 0.04, n_outer)
        spd_o = rng.uniform(145.0, 215.0, n_outer) * sc
        ang_i = np.linspace(0, 2 * math.pi, n_inner, endpoint=False) + rng.uniform(-0.06, 0.06, n_inner)
        spd_i = rng.uniform(75.0, 122.0, n_inner) * sc

        vx = np.concatenate([np.cos(ang_o) * spd_o, np.cos(ang_i) * spd_i]).astype(np.float32)
        vy = np.concatenate([np.sin(ang_o) * spd_o, np.sin(ang_i) * spd_i]).astype(np.float32)
        life = np.concatenate([
            rng.uniform(2.5, 3.4, n_outer),
            rng.uniform(2.0, 2.7, n_inner),
        ]).astype(np.float32)
        is_inner = np.concatenate([np.zeros(n_outer, dtype=bool), np.ones(n_inner, dtype=bool)])
        tw_phase = rng.uniform(0.0, 2 * math.pi, n_outer + n_inner).astype(np.float32)
        launch_x0 = float(bx) + float(rng.uniform(-45.0, 45.0))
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
    """
    Render cinema-grade watercolor-harmonious hanabi fireworks:
    - Continuous glowing curved ribbon trails (long-exposure light streaks)
    - Soft additive Gaussian bloom halo illuminating surrounding night clouds
    - Bright white-gold spark heads & gentle twinkling willow glitter
    - Warm shimmering reflections across the calm coastal bay below
    """
    sparks, flash_sp, refl_sp = fw_sprites
    drag = 1.32
    grav = 52.0
    launch_dur = 0.78
    white_hot = np.array([255.0, 253.0, 242.0], dtype=np.float32)

    sky_h = 760
    ribbon_img = Image.new("RGB", (W, sky_h), (0, 0, 0))
    draw = ImageDraw.Draw(ribbon_img)
    has_ribbons = False

    for b in bursts:
        dt = t - b["tb"]

        # 1. Ascending golden comet launch streak
        if -launch_dur <= dt < 0.0:
            has_ribbons = True
            u = 1.0 + dt / launch_dur
            pts = []
            for step in range(9):
                us = max(0.0, u - step * 0.024)
                ease = 1.0 - (1.0 - us) ** 2.1
                px = b["lx0"] + (b["bx"] - b["lx0"]) * us
                py = 710.0 + (b["by"] - 710.0) * ease
                pts.append((px, py))
            for s in range(len(pts) - 1):
                fade = ((1.0 - s / (len(pts) - 1)) ** 1.4) * (0.4 + 0.6 * u)
                col = tuple(int(min(255, c * fade * 1.15)) for c in b["c1"])
                w_line = 4 if s < 2 else 2
                draw.line([pts[s], pts[s + 1]], fill=col, width=w_line)
            _stamp_add(frame, sparks[2], int(pts[0][0]), int(pts[0][1]), white_hot * (0.95 * u))
            continue

        if dt < 0.0 or dt > 3.6:
            continue

        # 2. Soft sky illumination bloom right at burst
        if dt < 0.70:
            fl_a = (1.0 - dt / 0.70) ** 1.7 * 0.34 * b["sc"]
            _stamp_add(frame, flash_sp, int(b["bx"]), int(b["by"]), b["c1"] * fl_a)

        # 3. Warm shimmering reflection on the coastal bay water below
        if dt < 2.8:
            rf_env = min(1.0, dt / 0.16) * ((1.0 - dt / 2.8) ** 1.4)
            rf_a = rf_env * 0.24 * b["sc"]
            ry_pos = int(755 + (b["by"] - 200) * 0.22)
            _stamp_add(frame, refl_sp, int(b["bx"]), ry_pos, b["c1"] * rf_a)

        # 4. Double-ring continuous luminous curved willow/chrysanthemum streaks
        has_ribbons = True
        trail_lags = (0.0, 0.055, 0.115, 0.185, 0.265, 0.355)
        n = len(b["vx"])
        for k in range(n):
            lf = float(b["life"][k])
            if dt > lf:
                continue
            age_frac = dt / lf
            bright = min(1.0, dt / 0.07) * ((1.0 - age_frac) ** 1.18)
            if age_frac > 0.58:
                glit = 0.55 + 0.45 * math.sin(dt * 21.0 + float(b["tw_phase"][k]))
                bright *= glit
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

            # Draw tapered curved streak segments from head to tail
            for s in range(len(pts) - 1):
                seg_fade = ((1.0 - s / (len(pts) - 1)) ** 1.45) * bright
                if seg_fade <= 0.02:
                    continue
                rgb = tuple(int(min(255, c * seg_fade)) for c in col_vec)
                lw = 3 if (s == 0 and not b["is_inner"][k]) else (2 if s < 3 else 1)
                draw.line([pts[s], pts[s + 1]], fill=rgb, width=lw)

            # Bright glowing spark tip
            hx, hy = int(pts[0][0]), int(pts[0][1])
            if 0 <= hx < W and 0 <= hy < sky_h:
                sp = sparks[1] if not b["is_inner"][k] else sparks[0]
                _stamp_add(frame, sp, hx, hy, (col_vec * 0.5 + white_hot * 0.5) * (bright * 0.95))

    # Composite crisp ribbon layer + soft luminous Gaussian bloom additively onto sky
    if has_ribbons:
        bloom_img = ribbon_img.filter(ImageFilter.GaussianBlur(radius=6.5))
        r_arr = np.asarray(ribbon_img, dtype=np.float32)
        b_arr = np.asarray(bloom_img, dtype=np.float32)
        sky_region = frame[:sky_h].astype(np.float32) + r_arr * 0.92 + b_arr * 1.15
        frame[:sky_h] = np.clip(sky_region, 0, 255).astype(np.uint8)


def build_final_audio_wav(out_wav: Path):
    """
    Build final 48kHz stereo WAV:
    - Preserves original MP3 bit-for-bit up to its end (~292.39s)
    - Pads cleanly to DURATION (302.50s)
    - Mixes subtle, cinema-distant stereo-panned firework bursts & delicate
      D-major warm harmonic chime shimmer synced to the 2027 New Year finale.
    """
    sr = 48000
    cmd = [
        "ffmpeg", "-v", "error", "-i", str(AUDIO_PATH),
        "-ac", "2", "-ar", str(sr), "-f", "f32le", "-",
    ]
    raw = subprocess.check_output(cmd)
    orig = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2)

    n_total = int(round(DURATION * sr))
    mix = np.zeros((n_total, 2), dtype=np.float32)
    n_copy = min(len(orig), n_total)
    mix[:n_copy] = orig[:n_copy]

    rng = np.random.default_rng(20270101)

    # 1. Soft stereo-panned distant firework booms & delicate sparkling crackle
    for tb, bx, _, sc, _, _ in FIREWORKS_SPEC:
        i0 = int(round(tb * sr))
        dur_s = 1.65
        ns = int(round(dur_s * sr))
        if i0 >= n_total:
            continue
        ns = min(ns, n_total - i0)
        tt = np.arange(ns, dtype=np.float32) / sr

        # Warm muffled distant thump (70Hz -> 42Hz pitch drop, soft amplitude)
        freq_sweep = 78.0 * np.exp(-tt * 4.5) + 40.0
        phase = 2.0 * math.pi * np.cumsum(freq_sweep) / sr
        thump = np.sin(phase) * np.exp(-tt * 7.2) * (1.0 - np.exp(-tt * 140.0)) * 0.085 * sc

        # Soft filtered distant air-burst whoosh + sparkle crackle
        noise = rng.standard_normal(ns).astype(np.float32)
        # Moving-average smooth for warm distant low-mid air puff
        k_puff = np.ones(45, dtype=np.float32) / 45.0
        puff = np.convolve(noise, k_puff, mode="same") * np.exp(-tt * 4.2) * 0.095 * sc

        # Delicate sparse sparkling crackles (0.18s .. 1.4s after burst)
        sparkle = np.zeros(ns, dtype=np.float32)
        n_cr = int(28 * sc)
        cr_times = rng.uniform(0.16, min(1.35, dur_s - 0.05), n_cr)
        for ct in cr_times:
            ci = int(ct * sr)
            clen = min(220, ns - ci)
            if clen > 10:
                ct_arr = np.arange(clen, dtype=np.float32) / sr
                cr_n = rng.standard_normal(clen).astype(np.float32)
                # Gentle high-mid shimmer tick
                cr_n = cr_n - np.convolve(cr_n, np.ones(9, dtype=np.float32) / 9.0, mode="same")
                sparkle[ci:ci + clen] += cr_n * np.exp(-ct_arr * 55.0) * 0.032 * sc

        mono = thump + puff + sparkle
        pan = ((bx / float(W)) * 2.0 - 1.0) * 0.52  # gentle stereo width
        gain_l = math.sqrt(0.5 * (1.0 - pan))
        gain_r = math.sqrt(0.5 * (1.0 + pan))
        mix[i0:i0 + ns, 0] += mono * gain_l
        mix[i0:i0 + ns, 1] += mono * gain_r

    # 2. Whisper-soft warm acoustic resonant pad / chime cradling 290.5s -> 302.0s
    p_start = int(290.5 * sr)
    p_end = min(n_total, int(302.2 * sr))
    pn = p_end - p_start
    if pn > 0:
        pt = np.arange(pn, dtype=np.float32) / sr
        env = np.clip(pt / 2.2, 0.0, 1.0) ** 1.6 * np.clip((11.7 - pt) / 4.2, 0.0, 1.0) ** 1.8
        # Warm tranquil open fifths & octave shimmer (D4, A4, D5, F#5)
        pad_l = (
            0.35 * np.sin(2 * math.pi * 293.66 * pt)
            + 0.30 * np.sin(2 * math.pi * 440.00 * pt + 0.4)
            + 0.20 * np.sin(2 * math.pi * 587.33 * pt + 1.1)
            + 0.12 * np.sin(2 * math.pi * 739.99 * pt + 2.0)
        ) * env * 0.034
        pad_r = (
            0.35 * np.sin(2 * math.pi * 293.66 * pt + 0.2)
            + 0.30 * np.sin(2 * math.pi * 440.00 * pt + 0.9)
            + 0.20 * np.sin(2 * math.pi * 587.33 * pt + 1.8)
            + 0.12 * np.sin(2 * math.pi * 739.99 * pt + 2.6)
        ) * env * 0.034
        mix[p_start:p_end, 0] += pad_l.astype(np.float32)
        mix[p_start:p_end, 1] += pad_r.astype(np.float32)

    # Smooth final master fade-out over the last 2.2 seconds
    fade_n = int(2.2 * sr)
    fade_curve = np.linspace(1.0, 0.0, fade_n, dtype=np.float32)[:, None] ** 1.6
    mix[-fade_n:] *= fade_curve

    mix = np.clip(mix, -0.98, 0.98)
    pcm16 = np.round(mix * 32767.0).astype(np.int16)

    import wave
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())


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
    if t_max >= 274.5 and t_min <= 288.0:
        end_card = make_title_card("方寸之間　自有光明", "心塵落盡 · 方見本明")

    new_year_card = None
    fw_bursts = None
    fw_sprites = None
    if t_max >= 286.5:
        new_year_card = make_new_year_card("2027 新年新氣象", "祝各位前賢　聖凡如意")
        fw_bursts = init_fireworks()
        fw_sprites = build_firework_sprites()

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

        # Animated 2027 New Year Fireworks over twilight coastal sky (287.2s -> 302.5s)
        if fw_bursts is not None and t >= 287.2:
            render_fireworks(frame, t, fw_bursts, fw_sprites)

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

        # Closing Song End Card (275.8s -> 286.6s)
        if end_card is not None and 275.8 <= t <= 286.6:
            if t < 278.2:
                u = smoothstep((t - 275.8) / 2.4)
                op = u
                dy = int(round((1.0 - u) * 12.0))
            elif t > 284.4:
                op = smoothstep((286.6 - t) / 2.2)
                dy = 0
            else:
                op = 1.0
                dy = 0
            overlay_plate(frame, end_card[0], end_card[1], (W - 1680) // 2, 120 + dy, op)

        # 2027 New Year Blessing Card (289.2s -> 300.8s)
        if new_year_card is not None and 289.2 <= t <= 300.8:
            if t < 291.6:
                u = smoothstep((t - 289.2) / 2.4)
                op = u
                dy = int(round((1.0 - u) * 16.0))
            elif t > 299.0:
                op = smoothstep((300.8 - t) / 1.8)
                dy = 0
            else:
                op = 1.0
                dy = 0
            overlay_plate(frame, new_year_card[0], new_year_card[1], (W - 1680) // 2, 140 + dy, op)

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

        # Global Opening Fade-In (0.0 -> 2.8s) & Ending Fade-Out (299.5 -> 302.5s)
        global_fade = 1.0
        if t < 2.8:
            global_fade = smoothstep(t / 2.8)
        elif t > DURATION - 3.0:
            global_fade = smoothstep((DURATION - t) / 3.0)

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

    print("1/5 Exporting SRT subtitles...")
    export_srt()

    print("2/5 Computing audio energy envelope...")
    rms_curve = compute_audio_rms_per_frame()

    print("3/5 Synthesizing stereo firework finale audio track...")
    final_wav = TEMP_DIR / "final_audio.wav"
    build_final_audio_wav(final_wav)

    n_workers = min(4, os.cpu_count() or 2)
    step = math.ceil(TOTAL_FRAMES / n_workers)
    tasks = []
    for i in range(n_workers):
        f0 = i * step
        f1 = min(TOTAL_FRAMES, (i + 1) * step)
        if f0 < f1:
            tasks.append((i, f0, f1, rms_curve))

    print(f"4/5 Rendering {TOTAL_FRAMES} frames ({DURATION:.2f}s @ {FPS}fps) across {len(tasks)} parallel workers...")
    with ProcessPoolExecutor(max_workers=len(tasks)) as pool:
        chunk_paths = list(pool.map(render_chunk, tasks))

    concat_list = TEMP_DIR / "concat.txt"
    concat_list.write_text(
        "\n".join(f"file '{p}'" for p in chunk_paths) + "\n",
        encoding="utf-8",
    )

    print("5/5 Concatenating video chunks & muxing 48kHz stereo audio...")
    mux_cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_list),
        "-i", str(final_wav),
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
    final_wav.unlink(missing_ok=True)
    try:
        TEMP_DIR.rmdir()
    except OSError:
        pass

    elapsed = time.time() - t_start
    size_mb = OUTPUT_MP4.stat().st_size / (1024 * 1024)
    print(f"DONE in {elapsed:.1f}s -> {OUTPUT_MP4.name} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
