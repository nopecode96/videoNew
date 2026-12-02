#!/usr/bin/env python3
"""
02_capture_assets.py
1) Generates clean synthetic SFX WAV files (whoosh.wav, pop.wav, ding.wav) into studio/public/sfx/.
2) Captures clean mobile viewport (390x844 @2x) screenshot via Playwright -> 03_assets/mockup.png.
3) Extracts the hero/product image from the page (or crops hero section of mockup.png) and removes
   its background locally via rembg + onnxruntime -> 03_assets/product_cutout.png (Rp 0 cost!).
4) Optionally fetches AI scene backgrounds from Cloudflare Worker if configured in .env.
"""

from __future__ import annotations

import argparse
import colorsys
import io
import json
import math
import os
import random
import re
import struct
import subprocess
import wave
from pathlib import Path
from urllib.parse import urlparse

import numpy as np
import requests
from dotenv import load_dotenv
from PIL import Image
from playwright.sync_api import sync_playwright
from rembg import new_session, remove
from scipy import signal

ROOT_DIR = Path(__file__).resolve().parent.parent
TRENDS_DIR = ROOT_DIR / "01_trends"
SCRIPTS_DIR = ROOT_DIR / "02_scripts"
ASSETS_DIR = ROOT_DIR / "03_assets"
RAW_PANELS_DIR = ASSETS_DIR / "raw_panels"
COMIC_PANELS_DIR = ASSETS_DIR / "comic_panels"
COMIC_META_FILE = ASSETS_DIR / "comic_meta.json"
SFX_DIR = ROOT_DIR / "studio" / "public" / "sfx"

VALID_COMIC_EXTS = (".png", ".jpg", ".jpeg", ".webp")
WEBTOON_REFERER = "https://www.webtoons.com/"

SAMPLE_RATE = 44100
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/128.0.0.0 Safari/537.36"
)


def sanitize_ref_url(raw_ref: str) -> str:
    ref = (raw_ref or "").strip()
    md_match = re.match(r"^\[[^\]]+\]\((https?://[^)]+)\)$", ref)
    if md_match:
        return md_match.group(1).strip()
    return ref


def write_wav_mono(path: Path, samples: list[float]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        frames = bytearray()
        for s in samples:
            clamped = max(-0.98, min(0.98, s))
            frames.extend(struct.pack("<h", int(clamped * 32767)))
        wf.writeframes(bytes(frames))


def generate_sfx_pack() -> None:
    """Synthesize whoosh.wav, pop.wav, and ding.wav cleanly using Python stdlib."""
    whoosh_len = int(SAMPLE_RATE * 0.32)
    rng = random.Random(42)
    lp = 0.0
    whoosh_samples: list[float] = []
    for i in range(whoosh_len):
        t = i / whoosh_len
        env = math.sin(math.pi * t) ** 1.6
        cutoff = 0.04 + 0.22 * math.sin(math.pi * t)
        white = rng.uniform(-1.0, 1.0)
        lp = lp + cutoff * (white - lp)
        whoosh_samples.append(lp * env * 0.55)
    write_wav_mono(SFX_DIR / "whoosh.wav", whoosh_samples)

    pop_len = int(SAMPLE_RATE * 0.11)
    pop_samples: list[float] = []
    phase = 0.0
    for i in range(pop_len):
        norm = i / pop_len
        freq = 320.0 + 780.0 * (norm ** 0.7)
        phase += 2.0 * math.pi * freq / SAMPLE_RATE
        env = math.exp(-norm * 6.5) * min(1.0, i / (SAMPLE_RATE * 0.004))
        pop_samples.append(math.sin(phase) * env * 0.65)
    write_wav_mono(SFX_DIR / "pop.wav", pop_samples)

    ding_len = int(SAMPLE_RATE * 0.55)
    ding_samples: list[float] = []
    for i in range(ding_len):
        t = i / SAMPLE_RATE
        attack = min(1.0, t / 0.006)
        env = attack * math.exp(-t * 6.0)
        tone = (
            0.65 * math.sin(2.0 * math.pi * 1046.5 * t)
            + 0.25 * math.sin(2.0 * math.pi * 1567.98 * t)
            + 0.10 * math.sin(2.0 * math.pi * 2093.0 * t)
        )
        ding_samples.append(tone * env * 0.55)
    write_wav_mono(SFX_DIR / "ding.wav", ding_samples)
    print(f"[02_capture_assets] Generated synthetic SFX pack -> {SFX_DIR}")


def _write_stereo_and_process_ffmpeg(
    left: np.ndarray,
    right: np.ndarray,
    out_wav: Path,
    ffmpeg_filter: str,
) -> None:
    """Write numpy stereo signal [-1, 1] and apply FFmpeg reverb/EQ/fade into final 44.1kHz stereo WAV."""
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    raw_tmp = out_wav.with_name(f"_raw_{out_wav.name}")
    stereo = np.stack([left, right], axis=1)
    peak = float(np.max(np.abs(stereo))) or 1.0
    if peak > 0.85:
        stereo = stereo * (0.85 / peak)
    pcm16 = np.clip(stereo * 32767.0, -32767, 32767).astype("<i2")

    with wave.open(str(raw_tmp), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm16.tobytes())

    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(raw_tmp),
        "-af",
        ffmpeg_filter,
        "-ac",
        "2",
        "-ar",
        str(SAMPLE_RATE),
        str(out_wav),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    raw_tmp.unlink(missing_ok=True)


def _synth_pad_progression(
    chords: list[list[float]], chord_dur_s: float, detune_hz: float = 0.65
) -> tuple[np.ndarray, np.ndarray]:
    """Synthesize warm stereo pad chord progression using numpy."""
    sr = SAMPLE_RATE
    n_chord = int(round(chord_dur_s * sr))
    t_chord = np.arange(n_chord, dtype=np.float64) / sr
    atk = min(int(0.55 * sr), n_chord // 4)
    rel = min(int(0.85 * sr), n_chord // 3)
    env = np.ones(n_chord, dtype=np.float64)
    env[:atk] = np.linspace(0.0, 1.0, atk) ** 1.4
    env[-rel:] = np.linspace(1.0, 0.0, rel) ** 1.2

    left_parts: list[np.ndarray] = []
    right_parts: list[np.ndarray] = []

    for freqs in chords:
        l_sig = np.zeros(n_chord, dtype=np.float64)
        r_sig = np.zeros(n_chord, dtype=np.float64)
        for idx, f in enumerate(freqs):
            # Fundamental + warm octave-below root + gentle 2nd harmonic
            l_sig += 0.55 * np.sin(2.0 * np.pi * (f - detune_hz) * t_chord)
            r_sig += 0.55 * np.sin(2.0 * np.pi * (f + detune_hz) * t_chord)
            l_sig += 0.14 * np.sin(2.0 * np.pi * (f * 2.0) * t_chord)
            r_sig += 0.14 * np.sin(2.0 * np.pi * (f * 2.0) * t_chord)
            if idx == 0:
                l_sig += 0.30 * np.sin(2.0 * np.pi * (f * 0.5) * t_chord)
                r_sig += 0.30 * np.sin(2.0 * np.pi * (f * 0.5) * t_chord)
        left_parts.append((l_sig / max(len(freqs), 1)) * env)
        right_parts.append((r_sig / max(len(freqs), 1)) * env)

    return np.concatenate(left_parts), np.concatenate(right_parts)


def generate_ambient_soundscapes() -> None:
    """
    Generate 4 stereo (44100Hz) cinematic background/ambience tracks using numpy + scipy + FFmpeg:
    1. romantic_warm.wav: Cmaj7 - Am7 - Fmaj7 - G6 warm pad progression + wide hall reverb
    2. horror_cinematic.wav: 55-65Hz pulsing sub-bass drone + night wind + eerie dissonant chimes
    3. melancholy_rain.wav: Am9 - Fmaj7 - Dm7 - E7sus4 soft minor pad + warm low-pass rain
    4. modern_upbeat.wav: clean 120 BPM pentatonic pluck pulse + warm ambient pad
    """
    SFX_DIR.mkdir(parents=True, exist_ok=True)
    sr = SAMPLE_RATE
    rng = np.random.default_rng(2026)

    # 1. romantic_warm.wav (Cmaj7 - Am7 - Fmaj7 - G6, 16s)
    romantic_chords = [
        [261.63, 329.63, 392.00, 493.88],  # Cmaj7
        [220.00, 261.63, 329.63, 392.00],  # Am7
        [174.61, 220.00, 261.63, 329.63],  # Fmaj7
        [196.00, 246.94, 293.66, 329.63],  # G6
    ]
    rl, rr = _synth_pad_progression(romantic_chords, chord_dur_s=4.0, detune_hz=0.7)
    _write_stereo_and_process_ffmpeg(
        rl,
        rr,
        SFX_DIR / "romantic_warm.wav",
        "lowpass=f=2400,aecho=0.8:0.88:65|110:0.38|0.26,afade=t=in:st=0:d=0.6,afade=t=out:st=15.2:d=0.8,volume=0.82",
    )

    # 2. horror_cinematic.wav (16s pulsing 55Hz-65Hz sub drone + wind + sparse dissonant chimes)
    dur_h = 16.0
    t_h = np.arange(int(dur_h * sr), dtype=np.float64) / sr
    pulse = 0.65 + 0.35 * np.sin(2.0 * np.pi * 0.28 * t_h)
    drone_l = (
        0.55 * np.sin(2.0 * np.pi * 55.0 * t_h)
        + 0.35 * np.sin(2.0 * np.pi * 58.5 * t_h)
        + 0.25 * np.sin(2.0 * np.pi * 64.8 * t_h)
    ) * pulse
    drone_r = (
        0.55 * np.sin(2.0 * np.pi * 55.4 * t_h)
        + 0.35 * np.sin(2.0 * np.pi * 57.9 * t_h)
        + 0.25 * np.sin(2.0 * np.pi * 65.2 * t_h)
    ) * pulse

    wind_white = rng.normal(0.0, 1.0, len(t_h))
    sos_wind = signal.butter(4, [120, 520], btype="bandpass", fs=sr, output="sos")
    wind = signal.sosfilt(sos_wind, wind_white) * 0.35

    chimes_l = np.zeros_like(t_h)
    chimes_r = np.zeros_like(t_h)
    for onset_s, freq, pan in [(2.2, 740.0, 0.25), (6.8, 783.99, 0.78), (11.6, 1108.73, 0.35)]:
        idx0 = int(onset_s * sr)
        n_dec = int(2.6 * sr)
        tt = np.arange(n_dec, dtype=np.float64) / sr
        ring = np.sin(2.0 * np.pi * freq * tt) * np.exp(-tt * 2.1) * (1.0 - np.exp(-tt * 40.0))
        end_idx = min(idx0 + n_dec, len(t_h))
        seg = ring[: end_idx - idx0] * 0.22
        chimes_l[idx0:end_idx] += seg * (1.0 - pan)
        chimes_r[idx0:end_idx] += seg * pan

    _write_stereo_and_process_ffmpeg(
        drone_l + wind + chimes_l,
        drone_r + wind + chimes_r,
        SFX_DIR / "horror_cinematic.wav",
        "aecho=0.8:0.9:110|190:0.45|0.34,afade=t=in:st=0:d=0.8,afade=t=out:st=15.0:d=1.0,volume=0.85",
    )

    # 3. melancholy_rain.wav (Am9 - Fmaj7 - Dm7 - E7sus4 + warm low-pass rain, 16s)
    mel_chords = [
        [220.00, 261.63, 329.63, 493.88],  # Am9
        [174.61, 220.00, 261.63, 329.63],  # Fmaj7
        [146.83, 220.00, 261.63, 349.23],  # Dm7
        [164.81, 220.00, 246.94, 293.66],  # E7sus4
    ]
    ml, mr = _synth_pad_progression(mel_chords, chord_dur_s=4.0, detune_hz=0.55)
    rain_raw_l = rng.normal(0.0, 1.0, len(ml))
    rain_raw_r = rng.normal(0.0, 1.0, len(mr))
    sos_rain = signal.butter(4, [280, 1750], btype="bandpass", fs=sr, output="sos")
    rain_l = signal.sosfilt(sos_rain, rain_raw_l) * 0.26
    rain_r = signal.sosfilt(sos_rain, rain_raw_r) * 0.26
    _write_stereo_and_process_ffmpeg(
        ml * 0.72 + rain_l,
        mr * 0.72 + rain_r,
        SFX_DIR / "melancholy_rain.wav",
        "lowpass=f=2100,aecho=0.8:0.85:60|95:0.32|0.22,afade=t=in:st=0:d=0.7,afade=t=out:st=15.2:d=0.8,volume=0.85",
    )

    # 4. modern_upbeat.wav (12s clean 120 BPM pentatonic pulse + warm pad)
    upbeat_chords = [
        [261.63, 329.63, 392.00],  # C
        [196.00, 246.94, 293.66],  # G
        [220.00, 261.63, 329.63],  # Am
        [174.61, 220.00, 261.63],  # F
    ]
    ul, ur = _synth_pad_progression(upbeat_chords, chord_dur_s=3.0, detune_hz=0.5)
    t_u = np.arange(len(ul), dtype=np.float64) / sr
    arp_notes = [523.25, 659.25, 783.99, 880.00, 783.99, 659.25]  # C5 E5 G5 A5 G5 E5
    step_s = 0.25  # 120 BPM 8th-note pulse
    n_steps = int(12.0 / step_s)
    plucks_l = np.zeros_like(t_u)
    plucks_r = np.zeros_like(t_u)
    for k in range(n_steps):
        idx0 = int(k * step_s * sr)
        n_p = int(0.22 * sr)
        tt = np.arange(n_p, dtype=np.float64) / sr
        f = arp_notes[k % len(arp_notes)]
        pluck = np.sin(2.0 * np.pi * f * tt) * np.exp(-tt * 14.0) * (1.0 - np.exp(-tt * 120.0))
        end_idx = min(idx0 + n_p, len(t_u))
        seg = pluck[: end_idx - idx0] * 0.24
        pan = 0.35 if k % 2 == 0 else 0.65
        plucks_l[idx0:end_idx] += seg * (1.0 - pan)
        plucks_r[idx0:end_idx] += seg * pan

    _write_stereo_and_process_ffmpeg(
        ul * 0.55 + plucks_l,
        ur * 0.55 + plucks_r,
        SFX_DIR / "modern_upbeat.wav",
        "lowpass=f=3200,aecho=0.8:0.82:45|85:0.25|0.18,afade=t=in:st=0:d=0.4,afade=t=out:st=11.5:d=0.5,volume=0.85",
    )

    print(
        f"[02_capture_assets] Generated 4 cinematic stereo ambience tracks -> {SFX_DIR}"
    )


COOKIE_HIDE_CSS = """
[id*="cookie" i], [class*="cookie" i],
[id*="consent" i], [class*="consent" i],
[id*="gdpr" i], [class*="gdpr" i],
[aria-label*="cookie" i],
.modal-backdrop, .popup-overlay {
  display: none !important;
  visibility: hidden !important;
  opacity: 0 !important;
  pointer-events: none !important;
}
"""


def capture_mobile_mockup(url: str, out_path: Path) -> list[str]:
    """
    Capture clean mobile viewport (390x844 @2x) web screenshot via Playwright
    and also return largest rendered <img> URLs from the live DOM for product cutout.
    """
    print(f"[02_capture_assets] Capturing mobile screenshot: {url}")
    dom_images: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 390, "height": 844},
            device_scale_factor=2,
            locale="id-ID",
        )
        page = context.new_page()
        page.goto(url, wait_until="networkidle", timeout=45000)
        page.wait_for_timeout(1200)

        page.evaluate(
            """() => {
                const labels = ['terima', 'setuju', 'accept', 'agree', 'ok', 'tutup', 'close'];
                const buttons = Array.from(document.querySelectorAll('button, a[role="button"]'));
                for (const btn of buttons) {
                    const txt = (btn.innerText || '').trim().toLowerCase();
                    const cls = (btn.className || '').toString().toLowerCase();
                    if ((cls.includes('cookie') || cls.includes('consent')) ||
                        labels.some(l => txt === l || txt.startsWith(l + ' '))) {
                        try { btn.click(); } catch (_) {}
                    }
                }
            }"""
        )
        page.add_style_tag(content=COOKIE_HIDE_CSS)
        page.wait_for_timeout(400)

        page.evaluate(
            """async () => {
                const h = Math.min(document.body.scrollHeight, 2600);
                for (let y = 0; y <= h; y += 400) {
                    window.scrollTo(0, y);
                    await new Promise(r => setTimeout(r, 150));
                }
                window.scrollTo(0, 0);
            }"""
        )
        page.wait_for_timeout(600)

        # Collect prominent rendered images sorted by visible pixel area
        dom_images = page.evaluate(
            """() => {
                return Array.from(document.querySelectorAll('img'))
                    .map(img => {
                        const rect = img.getBoundingClientRect();
                        return {
                            src: img.currentSrc || img.src || '',
                            area: rect.width * rect.height,
                            w: rect.width,
                            h: rect.height
                        };
                    })
                    .filter(x => x.src && !x.src.startsWith('data:') && !x.src.toLowerCase().endsWith('.svg') && x.w >= 140 && x.h >= 120)
                    .sort((a, b) => b.area - a.area)
                    .slice(0, 6)
                    .map(x => x.src);
            }"""
        )

        doc_height = page.evaluate("() => Math.min(document.body.scrollHeight || 1688, 2800)")
        page.screenshot(
            path=str(out_path),
            clip={"x": 0, "y": 0, "width": 390, "height": max(844, int(doc_height))},
        )
        browser.close()

    with Image.open(out_path) as img:
        img.verify()
    print(f"[02_capture_assets] Saved verified mockup screenshot -> {out_path}")
    return dom_images


def _download_valid_image(url_or_path: str) -> Image.Image | None:
    try:
        local = Path(url_or_path)
        if local.exists() and local.is_file():
            img = Image.open(local).convert("RGBA")
        else:
            resp = requests.get(url_or_path, headers={"User-Agent": USER_AGENT}, timeout=15)
            if resp.status_code != 200:
                return None
            img = Image.open(io.BytesIO(resp.content)).convert("RGBA")
        if img.width < 180 or img.height < 140:
            return None
        return img
    except Exception:
        return None


def _crop_hero_from_mockup(mockup_path: Path) -> Image.Image | None:
    if not mockup_path.exists():
        return None
    with Image.open(mockup_path) as full_img:
        w, h = full_img.size
        # Crop prominent upper hero card/area below navbar
        top = min(int(h * 0.08), 140)
        bottom = min(top + int(w * 1.05), h)
        return full_img.crop((24, top, max(w - 24, 100), bottom)).convert("RGBA")


def generate_product_cutout(
    candidate_urls: list[str],
    mockup_path: Path,
    out_cutout_path: Path,
) -> bool:
    """
    Create transparent PNG cutout (03_assets/product_cutout.png) using rembg on Apple Silicon CPU.
    Uses downloaded hero/product image if available, otherwise crops the website hero view.
    """
    source_img: Image.Image | None = None
    source_label = ""

    for url in candidate_urls:
        img = _download_valid_image(url)
        if img is not None:
            source_img = img
            source_label = url
            break

    if source_img is None:
        source_img = _crop_hero_from_mockup(mockup_path)
        source_label = "mockup_hero_crop"

    if source_img is None:
        out_cutout_path.unlink(missing_ok=True)
        print("[02_capture_assets] No product/hero image available; skipping product_cutout.png.")
        return False

    print(f"[02_capture_assets] Running local rembg cutout on {source_label}...")
    session = new_session("u2net", providers=["CPUExecutionProvider"])
    cutout_img = remove(source_img, session=session).convert("RGBA")

    # Trim transparent margins and verify non-empty alpha content
    bbox = cutout_img.getbbox()
    if bbox:
        cropped = cutout_img.crop(bbox)
        if cropped.width >= 80 and cropped.height >= 80:
            cutout_img = cropped
        else:
            cutout_img = source_img
    else:
        cutout_img = source_img

    cutout_img.save(out_cutout_path, format="PNG")
    with Image.open(out_cutout_path) as check_img:
        check_img.verify()
    print(f"[02_capture_assets] Saved verified cutout -> {out_cutout_path}")

    # Extract dominant vibrant hue to build adaptive product studio palette
    palette_path = out_cutout_path.parent / "product_palette.json"
    try:
        small = cutout_img.copy()
        small.thumbnail((96, 96))
        pixels = [
            (r, g, b)
            for r, g, b, a in small.getdata()
            if a > 180 and not (r > 235 and g > 235 and b > 235) and not (r < 25 and g < 25 and b < 25)
        ]
        if pixels:
            best_score = -1.0
            best_rgb = (234, 88, 12)
            # Sample quantized color buckets by saturation * presence
            buckets: dict[tuple[int, int, int], list[tuple[int, int, int]]] = {}
            for r, g, b in pixels:
                key = (r // 24, g // 24, b // 24)
                buckets.setdefault(key, []).append((r, g, b))
            for grp in buckets.values():
                ar = sum(p[0] for p in grp) / len(grp)
                ag = sum(p[1] for p in grp) / len(grp)
                ab = sum(p[2] for p in grp) / len(grp)
                _, l_val, s_val = colorsys.rgb_to_hls(ar / 255.0, ag / 255.0, ab / 255.0)
                score = len(grp) * (0.35 + s_val * 2.2) * (1.0 - abs(l_val - 0.55))
                if score > best_score:
                    best_score = score
                    best_rgb = (int(ar), int(ag), int(ab))

            h_val, l_val, s_val = colorsys.rgb_to_hls(
                best_rgb[0] / 255.0, best_rgb[1] / 255.0, best_rgb[2] / 255.0
            )
            accent_rgb = colorsys.hls_to_rgb(h_val, min(max(l_val, 0.44), 0.56), max(s_val, 0.55))
            sec_rgb = colorsys.hls_to_rgb((h_val + 0.08) % 1.0, 0.52, max(s_val, 0.5))
            bg1 = colorsys.hls_to_rgb(h_val, 0.96, min(max(s_val * 0.45, 0.16), 0.42))
            bg2 = colorsys.hls_to_rgb(h_val, 0.90, min(max(s_val * 0.55, 0.22), 0.50))

            def _hex(rgb_f: tuple[float, float, float]) -> str:
                return "#{:02X}{:02X}{:02X}".format(
                    int(rgb_f[0] * 255), int(rgb_f[1] * 255), int(rgb_f[2] * 255)
                )

            def _hex_int(rgb_i: tuple[int, int, int]) -> str:
                return "#{:02X}{:02X}{:02X}".format(*rgb_i)

            accent_hex = _hex(accent_rgb)
            sec_hex = _hex(sec_rgb)
            bg1_hex = _hex(bg1)
            bg2_hex = _hex(bg2)
            palette_payload = {
                "isLight": True,
                "bgGradient": f"radial-gradient(circle at 50% 38%, #FFFFFF 0%, {bg1_hex} 52%, {bg2_hex} 100%)",
                "patternType": "dots",
                "patternColor": f"rgba({int(accent_rgb[0]*255)}, {int(accent_rgb[1]*255)}, {int(accent_rgb[2]*255)}, 0.14)",
                "cardBg": "rgba(255, 255, 255, 0.90)",
                "cardBorder": f"rgba({int(accent_rgb[0]*255)}, {int(accent_rgb[1]*255)}, {int(accent_rgb[2]*255)}, 0.26)",
                "primaryText": "#18181B",
                "secondaryText": "#52525B",
                "accentColor": accent_hex,
                "secondaryAccent": sec_hex,
                "subtitleStyle": "highlight_box",
                "detected_rgb_hex": _hex_int(best_rgb),
            }
            palette_path.write_text(json.dumps(palette_payload, indent=2), encoding="utf-8")
            print(f"[02_capture_assets] Extracted adaptive product palette ({palette_payload['accentColor']}) -> {palette_path}")
    except Exception:
        palette_path.unlink(missing_ok=True)
    return True


def generate_cf_backgrounds(storyboard: dict) -> None:
    worker_url = os.getenv("CF_IMAGE_WORKER_URL", "").strip()
    api_key = os.getenv("CF_IMAGE_API_KEY", "").strip()

    if not worker_url or not api_key:
        print(
            "[02_capture_assets] CF_IMAGE_WORKER_URL/CF_IMAGE_API_KEY not set in .env; "
            "skipping AI image fetch and using 100% local 2D SVG animations."
        )
        return

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    for scene in storyboard.get("scenes", []):
        prompt = (scene.get("bg_prompt") or "").strip()
        if not prompt:
            continue

        out_img = ASSETS_DIR / f"bg_{scene['id']}.png"
        print(f"[02_capture_assets] Fetching CF AI background for {scene['id']}...")
        resp = requests.post(
            worker_url,
            headers=headers,
            json={
                "prompt": prompt,
                "width": storyboard.get("width", 1080),
                "height": storyboard.get("height", 1920),
            },
            timeout=60,
        )
        if resp.status_code != 200:
            raise RuntimeError(
                f"CF Image Worker returned HTTP {resp.status_code} for {scene['id']}: {resp.text[:300]}"
            )
        out_img.write_bytes(resp.content)
        with Image.open(out_img) as img:
            img.verify()
        print(f"[02_capture_assets] Verified AI background -> {out_img}")


def _natural_sort_key(path: Path) -> list[int | str]:
    return [int(tok) if tok.isdigit() else tok.lower() for tok in re.split(r"(\d+)", path.name)]


def _clear_dir_files(target_dir: Path) -> None:
    target_dir.mkdir(parents=True, exist_ok=True)
    for item in target_dir.iterdir():
        if item.name == ".gitkeep":
            continue
        if item.is_file():
            item.unlink()


def _print_comic_copyright_notice(source_label: str) -> None:
    print(
        "\n" + "=" * 62 + "\n"
        "[PERINGATAN HAK CIPTA & KREDIT SUMBER KOMIK]\n"
        f"Sumber panel : {source_label}\n"
        "Pengingat    : Cantumkan kredit kreator, judul komik, & platform\n"
        "               asli (mis. LINE Webtoon) di deskripsi/caption,\n"
        "               serta pastikan penggunaan sesuai ketentuan fair use / izin.\n"
        + "=" * 62
    )


def _find_content_segments_by_gutter(
    arr_rgb: np.ndarray,
    strict_solid: bool = True,
    min_gutter_px: int = 16,
    min_panel_height: int = 180,
) -> list[tuple[int, int]]:
    """Detect solid white/black (or uniform) horizontal dividers and return [y0, y1) content bands."""
    h, w, _ = arr_rgb.shape
    margin_x = max(1, int(w * 0.02))
    mid = arr_rgb[:, margin_x : max(margin_x + 1, w - margin_x), :].astype(np.float32)

    row_mean = mid.mean(axis=(1, 2))
    row_std = mid.std(axis=(1, 2))

    if strict_solid:
        is_gutter = ((row_mean >= 238.0) | (row_mean <= 20.0)) & (row_std <= 9.0)
    else:
        is_gutter = row_std <= 6.0

    # Walk rows to build non-gutter segments separated by gutter bands >= min_gutter_px
    segments: list[tuple[int, int]] = []
    in_seg = False
    seg_start = 0
    gutter_run = 0

    for y in range(h):
        if not is_gutter[y]:
            if not in_seg:
                seg_start = y
                in_seg = True
            gutter_run = 0
        else:
            if in_seg:
                gutter_run += 1
                if gutter_run >= min_gutter_px:
                    seg_end = y - gutter_run + 1
                    if seg_end - seg_start >= min_panel_height:
                        segments.append((seg_start, seg_end))
                    in_seg = False
                    gutter_run = 0

    if in_seg:
        seg_end = h - gutter_run
        if seg_end - seg_start >= min_panel_height:
            segments.append((seg_start, seg_end))

    return segments


def slice_comic_panels(
    raw_paths: list[Path],
    out_dir: Path,
    max_panels: int = 12,
) -> list[dict]:
    """
    Use Pillow + NumPy to detect solid white/black dividers in tall vertical Webtoon strips
    and slice them into proportional individual comic panels (`panel_01.png`, ...).
    """
    _clear_dir_files(out_dir)
    panels_meta: list[dict] = []
    panel_idx = 0

    for raw_path in raw_paths:
        if panel_idx >= max_panels:
            break
        with Image.open(raw_path) as im:
            rgb_img = im.convert("RGB")
        w, h = rgb_img.size
        arr = np.asarray(rgb_img)

        min_h = max(160, int(w * 0.25))
        segments = _find_content_segments_by_gutter(arr, strict_solid=True, min_gutter_px=16, min_panel_height=min_h)
        if not segments:
            # Whole strip has no solid border; keep intact if visually rich
            if float(arr.std()) >= 12.0 and h >= min_h:
                segments = [(0, h)]

        # Second pass: subdivide ultra-tall segments using gentler uniform bands or aspect cap
        refined_segments: list[tuple[int, int]] = []
        for y0, y1 in segments:
            seg_h = y1 - y0
            if seg_h > w * 2.15:
                sub_arr = arr[y0:y1]
                sub_segs = _find_content_segments_by_gutter(
                    sub_arr, strict_solid=False, min_gutter_px=20, min_panel_height=max(200, int(w * 0.38))
                )
                if len(sub_segs) > 1:
                    for sy0, sy1 in sub_segs:
                        refined_segments.append((y0 + sy0, y0 + sy1))
                    continue
                # Fallback proportional split if still excessively tall (>2.6x width)
                if seg_h > w * 2.6:
                    target_h = int(w * 1.45)
                    cur = y0
                    while cur < y1:
                        nxt = min(y1, cur + target_h)
                        if y1 - nxt < int(w * 0.45):
                            nxt = y1
                        refined_segments.append((cur, nxt))
                        cur = nxt
                    continue
            refined_segments.append((y0, y1))

        for y0, y1 in refined_segments:
            if panel_idx >= max_panels:
                break
            crop_arr = arr[y0:y1]
            # Skip solid blank/single-color transition frames
            if float(crop_arr.std()) < 11.0 or (y1 - y0) < min_h:
                continue

            panel_idx += 1
            out_path = out_dir / f"panel_{panel_idx:02d}.png"
            cropped = rgb_img.crop((0, y0, w, y1))
            cropped.save(out_path, format="PNG")
            panels_meta.append(
                {
                    "filename": out_path.name,
                    "source_raw": raw_path.name,
                    "width": cropped.width,
                    "height": cropped.height,
                }
            )

    if not panels_meta and raw_paths:
        # Safety fallback: copy raw images verbatim as numbered panels
        for idx, rp in enumerate(raw_paths[:max_panels], start=1):
            with Image.open(rp) as im:
                rgb_img = im.convert("RGB")
                out_path = out_dir / f"panel_{idx:02d}.png"
                rgb_img.save(out_path, format="PNG")
                panels_meta.append(
                    {
                        "filename": out_path.name,
                        "source_raw": rp.name,
                        "width": rgb_img.width,
                        "height": rgb_img.height,
                    }
                )

    return panels_meta


def select_story_panels(candidates: list[dict], k: int) -> list[dict]:
    """
    Pick ``k`` panels spread evenly across the whole episode (always keeping the first and last
    panel) so a recap/summary covers the beginning, middle, and ending instead of only the opening.
    """
    n = len(candidates)
    if k <= 0:
        return []
    if n <= k:
        return list(candidates)
    if k == 1:
        return [candidates[0]]
    picked: list[int] = []
    for i in range(k):
        idx = round(i * (n - 1) / (k - 1))
        if idx not in picked:
            picked.append(idx)
    return [candidates[i] for i in picked]


def extract_webtoon_panels(
    comic_url: str,
    max_raw: int = 12,
    max_panels: int = 12,
    max_strips: int = 90,
) -> dict:
    """
    Use Playwright with normal browser User-Agent + Webtoon Referer to scroll through an episode,
    hydrate lazy-loaded panel images, and download the episode strips. All strips are sliced into
    candidate panels, then ``max_panels`` (8-12) story panels spread across the WHOLE episode are kept
    in 03_assets/comic_panels/ (so a recap covers start -> ending), and only the raw strips those
    panels came from (max ``max_raw``) are kept in 03_assets/raw_panels/.
    """
    clean_url = sanitize_ref_url(comic_url)
    parsed_u = urlparse(clean_url)
    referer = WEBTOON_REFERER if "webtoons.com" in parsed_u.netloc.lower() else f"{parsed_u.scheme}://{parsed_u.netloc}/"
    _print_comic_copyright_notice(clean_url)

    _clear_dir_files(RAW_PANELS_DIR)
    _clear_dir_files(COMIC_PANELS_DIR)

    print(f"[02_capture_assets][comic] Membuka URL episode komik via Playwright: {clean_url}")
    raw_paths: list[Path] = []
    meta_info = {"series_title": "", "episode_title": "", "author": ""}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent=USER_AGENT,
            viewport={"width": 1280, "height": 900},
            locale="id-ID",
            extra_http_headers={"Referer": referer},
        )
        page = context.new_page()
        page.goto(clean_url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(1500)

        # Hydrate lazy images and smoothly scroll through episode
        page.evaluate(
            """async () => {
                document.querySelectorAll('img[data-url]').forEach(img => {
                    const du = img.getAttribute('data-url');
                    if (du && (!img.src || img.src.includes('bg_transparency') || img.src.includes('blank'))) {
                        img.src = du;
                    }
                });
                const totalH = Math.min(document.body.scrollHeight || 18000, 140000);
                for (let y = 0; y <= totalH; y += 900) {
                    window.scrollTo(0, y);
                    await new Promise(r => setTimeout(r, 120));
                }
                window.scrollTo(0, 0);
            }"""
        )
        page.wait_for_timeout(1200)

        meta_info = page.evaluate(
            """() => {
                const txt = (sel) => {
                    const el = document.querySelector(sel);
                    return el ? (el.innerText || el.content || '').trim() : '';
                };
                const ogTitle = document.querySelector('meta[property="og:title"]')?.getAttribute('content') || '';
                const series = txt('.subj_info .subj') || ogTitle.split('|')[0]?.trim() || '';
                const ep = txt('.subj_info h1') || txt('h1.subj_episode') || txt('h1') || document.title || '';
                const author = txt('.author_area') || txt('.ly_creator .name') || '';
                return { series_title: series, episode_title: ep, author };
            }"""
        )

        img_urls: list[str] = page.evaluate(
            """() => {
                const priority = Array.from(document.querySelectorAll('#_imageList img, .viewer_lst img, .viewer_img img'));
                const list = priority.length > 0 ? priority : Array.from(document.querySelectorAll('img'));
                const seen = new Set();
                const out = [];
                for (const img of list) {
                    const cand = (img.getAttribute('data-url') || img.currentSrc || img.src || '').trim();
                    if (!cand || cand.startsWith('data:')) continue;
                    const lower = cand.toLowerCase();
                    if (lower.endsWith('.svg') || lower.includes('blank.gif') || lower.includes('bg_transparency')) continue;
                    const rect = img.getBoundingClientRect();
                    const nw = img.naturalWidth || rect.width || 0;
                    const nh = img.naturalHeight || rect.height || 0;
                    if (priority.length === 0 && (nw < 280 || nh < 120)) continue;
                    if (seen.has(cand)) continue;
                    seen.add(cand);
                    out.push(cand);
                }
                return out;
            }"""
        )

        selected_urls = img_urls[:max_strips]
        print(
            f"[02_capture_assets][comic] Menemukan {len(img_urls)} gambar, mengunduh {len(selected_urls)} strip "
            "untuk dipilih panel ceritanya..."
        )

        for idx, img_url in enumerate(selected_urls, start=1):
            raw_bytes: bytes | None = None
            try:
                api_resp = context.request.get(
                    img_url,
                    headers={"Referer": referer, "User-Agent": USER_AGENT},
                    timeout=20000,
                )
                if api_resp.ok:
                    raw_bytes = api_resp.body()
            except Exception:
                raw_bytes = None

            if not raw_bytes:
                try:
                    req_resp = requests.get(
                        img_url,
                        headers={"Referer": referer, "User-Agent": USER_AGENT},
                        timeout=20,
                    )
                    if req_resp.status_code == 200:
                        raw_bytes = req_resp.content
                except Exception:
                    raw_bytes = None

            if not raw_bytes:
                continue

            try:
                with Image.open(io.BytesIO(raw_bytes)) as im:
                    rgb = im.convert("RGB")
                    if rgb.width < 220 or rgb.height < 100:
                        continue
                    raw_out = RAW_PANELS_DIR / f"raw_{idx:02d}.png"
                    rgb.save(raw_out, format="PNG")
                    raw_paths.append(raw_out)
            except Exception:
                continue

        browser.close()

    if not raw_paths:
        raise RuntimeError(
            f"Gagal mengekstrak panel gambar komik dari {clean_url}. "
            "Coba unduh manual panelnya ke folder dan gunakan --comic-dir <folder>."
        )

    max_panels = max(8, min(12, max_panels))
    candidates_dir = ASSETS_DIR / ".comic_candidates"
    candidates = slice_comic_panels(raw_paths, candidates_dir, max_panels=400)
    chosen = select_story_panels(candidates, max_panels)

    _clear_dir_files(COMIC_PANELS_DIR)
    panels_meta: list[dict] = []
    for idx, cand in enumerate(chosen, start=1):
        out_name = f"panel_{idx:02d}.png"
        (candidates_dir / cand["filename"]).replace(COMIC_PANELS_DIR / out_name)
        panels_meta.append({**cand, "filename": out_name, "candidate": cand["filename"]})

    # Clean temporary candidates and keep at most `max_raw` raw strips (the ones actually used)
    _clear_dir_files(candidates_dir)
    candidates_dir.rmdir()
    used_raw = {m["source_raw"] for m in panels_meta}
    kept_raw = sorted(used_raw)[: max(8, min(12, max_raw))]
    for rp in raw_paths:
        if rp.name not in kept_raw:
            rp.unlink(missing_ok=True)
    print(
        f"[02_capture_assets][comic] {len(candidates)} kandidat panel dari {len(raw_paths)} strip; "
        f"dipilih {len(panels_meta)} panel yang tersebar dari awal sampai akhir episode."
    )

    comic_meta = {
        "source_type": "webtoon_url",
        "source_url": clean_url,
        "series_title": meta_info.get("series_title", ""),
        "episode_title": meta_info.get("episode_title", ""),
        "author": meta_info.get("author", ""),
        "raw_panel_count": len(kept_raw),
        "downloaded_strip_count": len(raw_paths),
        "candidate_panel_count": len(candidates),
        "panel_count": len(panels_meta),
        "panels": panels_meta,
    }
    COMIC_META_FILE.write_text(json.dumps(comic_meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"[02_capture_assets][comic] Tersimpan {len(kept_raw)} raw strip -> {RAW_PANELS_DIR} | "
        f"{len(panels_meta)} panel proporsional -> {COMIC_PANELS_DIR}"
    )
    return comic_meta


def load_local_comic_dir(comic_dir: str, max_panels: int = 12) -> dict:
    """Read and naturally sort local .png/.jpg/.webp comic panels into 03_assets/comic_panels/."""
    src_dir = Path(comic_dir).expanduser().resolve()
    if not src_dir.exists() or not src_dir.is_dir():
        raise FileNotFoundError(f"Folder panel komik tidak ditemukan: {src_dir}")

    _print_comic_copyright_notice(str(src_dir))
    _clear_dir_files(RAW_PANELS_DIR)
    _clear_dir_files(COMIC_PANELS_DIR)

    files = sorted(
        [p for p in src_dir.iterdir() if p.is_file() and p.suffix.lower() in VALID_COMIC_EXTS],
        key=_natural_sort_key,
    )
    if not files:
        raise ValueError(f"Tidak ada file gambar (.png/.jpg/.webp) di folder komik: {src_dir}")

    if len(files) > max_panels:
        print(
            f"[02_capture_assets][comic] {len(files)} gambar ditemukan; memilih {max_panels} yang tersebar "
            "dari awal sampai akhir agar rangkuman mencakup seluruh cerita."
        )
        files = [c["path"] for c in select_story_panels([{"path": f} for f in files], max_panels)]

    panels_meta: list[dict] = []
    for idx, src_path in enumerate(files, start=1):
        with Image.open(src_path) as im:
            rgb = im.convert("RGB")
            out_path = COMIC_PANELS_DIR / f"panel_{idx:02d}.png"
            rgb.save(out_path, format="PNG")
            panels_meta.append(
                {
                    "filename": out_path.name,
                    "source_file": src_path.name,
                    "width": rgb.width,
                    "height": rgb.height,
                }
            )

    comic_meta = {
        "source_type": "local_dir",
        "source_url": str(src_dir),
        "series_title": src_dir.name,
        "episode_title": src_dir.name,
        "author": "",
        "raw_panel_count": len(panels_meta),
        "panel_count": len(panels_meta),
        "panels": panels_meta,
    }
    COMIC_META_FILE.write_text(json.dumps(comic_meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[02_capture_assets][comic] Memuat {len(panels_meta)} panel komik lokal dari {src_dir} -> {COMIC_PANELS_DIR}")
    return comic_meta


def _clean_non_comic_assets() -> None:
    for p in (ASSETS_DIR / "mockup.png", ASSETS_DIR / "product_cutout.png", ASSETS_DIR / "product_palette.json"):
        p.unlink(missing_ok=True)
    for bg_file in ASSETS_DIR.glob("bg_*.png"):
        bg_file.unlink(missing_ok=True)


def main() -> None:
    load_dotenv(ROOT_DIR / ".env")
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    parser = argparse.ArgumentParser(description="Generate SFX, mockup, rembg cutout, comic panels, and optional AI assets")
    parser.add_argument("--ref", type=str, default="", help="Reference URL (website, Shopee, or TikTok)")
    parser.add_argument("--url", type=str, default="", help="Alias for --ref")
    parser.add_argument("--image", type=str, default="", help="Optional product image file path or URL")
    parser.add_argument("--comic-url", type=str, default="", help="Webtoon/comic episode URL to extract panels")
    parser.add_argument("--comic-dir", type=str, default="", help="Local directory containing comic panel images")
    args = parser.parse_args()

    generate_sfx_pack()
    generate_ambient_soundscapes()

    if args.comic_dir:
        _clean_non_comic_assets()
        load_local_comic_dir(args.comic_dir)
        return

    if args.comic_url:
        _clean_non_comic_assets()
        extract_webtoon_panels(args.comic_url)
        return

    storyboard_path = SCRIPTS_DIR / "storyboard.json"
    storyboard = json.loads(storyboard_path.read_text(encoding="utf-8")) if storyboard_path.exists() else {}
    trend_path = TRENDS_DIR / "latest_trend.json"
    trend = json.loads(trend_path.read_text(encoding="utf-8")) if trend_path.exists() else {}

    if storyboard.get("mode") == "comic_story":
        _clean_non_comic_assets()
        print("[02_capture_assets] Mode comic_story aktif; menggunakan panel di 03_assets/comic_panels/.")
        return

    target_url = sanitize_ref_url(args.ref or args.url or storyboard.get("source_url", ""))
    mockup_path = ASSETS_DIR / "mockup.png"
    cutout_path = ASSETS_DIR / "product_cutout.png"

    dom_images: list[str] = []
    if target_url:
        host = urlparse(target_url).netloc.lower()
        if any(skip in host for skip in ("tiktok.com", "shopee.", "shp.ee", "tokopedia.com", "lazada.", "blibli.")):
            print(f"[02_capture_assets] Marketplace/social URL ({host}) detected; skipping login-gated mockup screenshot.")
            mockup_path.unlink(missing_ok=True)
        else:
            dom_images = capture_mobile_mockup(target_url, mockup_path)
    else:
        print("[02_capture_assets] No target URL provided; skipping Playwright mockup capture.")
        mockup_path.unlink(missing_ok=True)

    extra_imgs = [args.image] if args.image else []
    candidate_urls = extra_imgs + dom_images + [
        u for u in (trend.get("candidate_images") or []) if u not in dom_images and u not in extra_imgs
    ]
    generate_product_cutout(candidate_urls, mockup_path, cutout_path)
    generate_cf_backgrounds(storyboard)


if __name__ == "__main__":
    main()
