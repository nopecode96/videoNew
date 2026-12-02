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
SFX_DIR = ROOT_DIR / "studio" / "public" / "sfx"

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


def main() -> None:
    load_dotenv(ROOT_DIR / ".env")
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    parser = argparse.ArgumentParser(description="Generate SFX, mockup, rembg cutout, and optional AI assets")
    parser.add_argument("--ref", type=str, default="", help="Reference URL (website, Shopee, or TikTok)")
    parser.add_argument("--url", type=str, default="", help="Alias for --ref")
    parser.add_argument("--image", type=str, default="", help="Optional product image file path or URL")
    args = parser.parse_args()

    generate_sfx_pack()
    generate_ambient_soundscapes()

    storyboard_path = SCRIPTS_DIR / "storyboard.json"
    storyboard = json.loads(storyboard_path.read_text(encoding="utf-8")) if storyboard_path.exists() else {}
    trend_path = TRENDS_DIR / "latest_trend.json"
    trend = json.loads(trend_path.read_text(encoding="utf-8")) if trend_path.exists() else {}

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
