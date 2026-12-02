#!/usr/bin/env python3
"""
01_gen_voice.py
Hybrid expressive TTS synthesizer supporting:
  1. Local VoxCPM2 (llama.cpp-omni Metal GGUF) with Voice Design + cross-scene
     reference locking and energy-aligned word timestamps.
  2. edge-tts fallback with punctuation-aware clause splitting & WordBoundary sync.

Quantizes every scene to exact 30fps frames and emits 100% synced subtitles.json.
"""

from __future__ import annotations

import argparse
import array
import asyncio
import json
import math
import re
import subprocess
import wave
from pathlib import Path

import edge_tts

try:
    from pipeline.niche_presets import get_niche_preset
except ImportError:
    from niche_presets import get_niche_preset

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "02_scripts"
ASSETS_DIR = ROOT_DIR / "03_assets"

VOXCPM2_BIN = ROOT_DIR / "tools" / "llama.cpp-omni" / "build" / "bin" / "voxcpm2-cli"
VOXCPM2_BASELM = ROOT_DIR / "models" / "voxcpm2" / "VoxCPM2-BaseLM-Q8_0.gguf"
VOXCPM2_ACOUSTIC = ROOT_DIR / "models" / "voxcpm2" / "VoxCPM2-Acoustic-F16.gguf"

F5_MLX_DIR = ROOT_DIR / "models" / "f5-tts-indo-mlx"
F5_MLX_WEIGHTS = F5_MLX_DIR / "model_v1_4b.safetensors"
F5_MLX_VOCAB = F5_MLX_DIR / "vocab.txt"
F5_MLX_REFS_DIR = F5_MLX_DIR / "refs"
F5_MLX_REFS_JSON = F5_MLX_REFS_DIR / "refs.json"

SAMPLE_RATE = 44100
CHANNELS = 2
SAMPWIDTH = 2  # 16-bit PCM
FPS = 30
MIN_SCENE_FRAMES = 90  # minimum 3.0s per scene
VALID_VOICES = ("id-ID-ArdiNeural", "id-ID-GadisNeural")
DEFAULT_VOXCPM2_DESIGN = (
    "A warm, clear young Indonesian storyteller voice, natural expressive conversational pacing"
)


def split_narration_into_clauses(text: str, audio_profile: dict) -> list[tuple[str, int]]:
    """
    Split narration by punctuation (..., . ? ! , ; :) into (spoken_text, target_pause_ms) pairs.
    """
    pause_comma = int(audio_profile.get("pause_comma_ms", 250))
    pause_period = int(audio_profile.get("pause_period_ms", 500))
    pause_ellipsis = int(audio_profile.get("pause_ellipsis_ms", 900))

    raw = re.sub(r"\s+", " ", (text or "")).strip()
    if not raw:
        return []

    # Tokenize keeping delimiters: ellipsis first, then sentence enders, then commas
    parts = re.split(r"(\.\.\.|…|[.?!]+|[,;:])", raw)
    clauses: list[tuple[str, int]] = []

    i = 0
    while i < len(parts):
        seg = parts[i].strip()
        delim = parts[i + 1].strip() if i + 1 < len(parts) else ""
        i += 2

        if not seg or not re.search(r"[A-Za-z0-9]", seg):
            continue

        if delim in ("...", "…"):
            spoken = seg
            pause_ms = pause_ellipsis
        elif delim and delim[0] in ".?!":
            spoken = f"{seg}{delim[0]}"
            pause_ms = pause_period
        elif delim in (",", ";", ":"):
            spoken = f"{seg},"
            pause_ms = pause_comma
        else:
            spoken = seg
            pause_ms = pause_period

        clauses.append((spoken, pause_ms))

    if not clauses:
        clauses.append((raw, pause_period))

    return clauses


async def synthesize_clause(
    text: str, out_mp3: Path, voice: str, rate: str, pitch: str
) -> list[dict]:
    """Synthesize a single clause MP3 and return relative word timings in ms."""
    communicate = edge_tts.Communicate(
        text=text,
        voice=voice,
        rate=rate,
        pitch=pitch,
        boundary="WordBoundary",
    )
    words: list[dict] = []

    with out_mp3.open("wb") as audio_file:
        async for chunk in communicate.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                audio_file.write(chunk["data"])
            elif ctype == "WordBoundary":
                offset_ms = int(round(chunk["offset"] / 10_000))
                dur_ms = int(round(chunk["duration"] / 10_000))
                word_text = str(chunk.get("text", "")).strip()
                if word_text:
                    words.append(
                        {
                            "word": word_text,
                            "start_ms": offset_ms,
                            "end_ms": offset_ms + max(dur_ms, 80),
                        }
                    )

    return words


def decode_mp3_to_pcm(mp3_path: Path, wav_path: Path) -> tuple[bytes, int]:
    """Decode MP3 to 44.1kHz stereo 16-bit PCM bytes and return (pcm_bytes, exact_duration_ms)."""
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(mp3_path),
        "-ar",
        str(SAMPLE_RATE),
        "-ac",
        str(CHANNELS),
        "-sample_fmt",
        "s16",
        str(wav_path),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with wave.open(str(wav_path), "rb") as wf:
        pcm = wf.readframes(wf.getnframes())
        dur_ms = int(round((wf.getnframes() / SAMPLE_RATE) * 1000))
    return pcm, max(dur_ms, 100)


def silence_pcm(duration_ms: int) -> bytes:
    if duration_ms <= 0:
        return b""
    num_samples = int(round((duration_ms / 1000.0) * SAMPLE_RATE))
    return b"\x00" * (num_samples * CHANNELS * SAMPWIDTH)


def write_scene_wav(pcm_bytes: bytes, out_wav: Path, target_frames: int) -> None:
    """Pad or align PCM bytes to exact target 30fps frame count and write WAV."""
    target_samples = int(round((target_frames / FPS) * SAMPLE_RATE))
    target_byte_len = target_samples * CHANNELS * SAMPWIDTH
    if len(pcm_bytes) < target_byte_len:
        pcm_bytes = pcm_bytes + (b"\x00" * (target_byte_len - len(pcm_bytes)))
    else:
        pcm_bytes = pcm_bytes[:target_byte_len]

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(SAMPWIDTH)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm_bytes)


def concat_wavs_to_mp3(wav_files: list[Path], out_mp3: Path) -> None:
    concat_list = ASSETS_DIR / "_concat_list.txt"
    lines = [f"file '{w.resolve()}'" for w in wav_files]
    concat_list.write_text("\n".join(lines), encoding="utf-8")

    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(concat_list),
        "-c:a",
        "libmp3lame",
        "-b:a",
        "192k",
        str(out_mp3),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    concat_list.unlink(missing_ok=True)


def is_voxcpm2_available() -> bool:
    return VOXCPM2_BIN.exists() and VOXCPM2_BASELM.exists() and VOXCPM2_ACOUSTIC.exists()


def is_f5_indo_available() -> bool:
    if not (F5_MLX_WEIGHTS.exists() and F5_MLX_VOCAB.exists() and F5_MLX_REFS_JSON.exists()):
        return False
    try:
        import f5_tts_mlx  # noqa: F401
        import mlx.core  # noqa: F401
        return True
    except ImportError:
        return False


def _load_f5_indo_bundle(ref_key: str) -> tuple:
    """
    Load 4-bit quantized F5-TTS-INDO-FINETUNE-V2 on Apple MLX (~1.0 GB peak RAM)
    along with the mood-matched 24kHz speaker reference audio & transcript.
    """
    import mlx.core as mx
    import mlx.nn as nn
    import soundfile as sf
    from f5_tts_mlx.cfm import F5TTS
    from f5_tts_mlx.dit import DiT
    from f5_tts_mlx.duration import DurationPredictor, DurationTransformer
    from vocos_mlx import Vocos

    # Guard strict MLX >=0.32 Sequence[int] check inside f5_tts_mlx.cfm.sample
    if not getattr(mx.random.normal, "_safe_f5_patched", False):
        orig_normal = mx.random.normal

        def _safe_normal(shape=(), *args, **kwargs):
            if isinstance(shape, (tuple, list)):
                shape = tuple(int(s.item()) if hasattr(s, "item") else int(s) for s in shape)
            return orig_normal(shape, *args, **kwargs)

        _safe_normal._safe_f5_patched = True
        mx.random.normal = _safe_normal

    vocab = {v: i for i, v in enumerate(F5_MLX_VOCAB.read_text(encoding="utf-8").split("\n"))}
    dur_pred = None
    dur_path = F5_MLX_DIR / "duration_v2.safetensors"
    if dur_path.exists():
        dur_pred = DurationPredictor(
            transformer=DurationTransformer(
                dim=512,
                depth=8,
                heads=8,
                text_dim=512,
                ff_mult=2,
                conv_layers=2,
                text_num_embeds=len(vocab) - 1,
            ),
            vocab_char_map=vocab,
        )
        dur_pred.load_weights(list(mx.load(str(dur_path), format="safetensors").items()))

    vocos = Vocos.from_pretrained("lucasnewman/vocos-mel-24khz")
    f5tts = F5TTS(
        transformer=DiT(
            dim=1024,
            depth=22,
            heads=16,
            ff_mult=2,
            text_dim=512,
            conv_layers=4,
            text_num_embeds=len(vocab) - 1,
            text_mask_padding=True,
        ),
        vocab_char_map=vocab,
        vocoder=vocos.decode,
        duration_predictor=dur_pred,
    )
    nn.quantize(
        f5tts,
        bits=4,
        class_predicate=lambda p, m: (isinstance(m, nn.Linear) and m.weight.shape[1] % 64 == 0),
    )
    f5tts.load_weights(list(mx.load(str(F5_MLX_WEIGHTS), format="safetensors").items()))
    mx.eval(f5tts.parameters())

    refs_meta = json.loads(F5_MLX_REFS_JSON.read_text(encoding="utf-8"))
    chosen = refs_meta.get(ref_key) or refs_meta.get("reflective_calm") or next(iter(refs_meta.values()))
    ref_wav_path = F5_MLX_REFS_DIR / chosen["wav"]
    ref_audio_np, sr = sf.read(str(ref_wav_path))
    if sr != 24000:
        raise ValueError(f"Expected 24kHz ref audio for F5-TTS MLX, got {sr}Hz at {ref_wav_path}")

    ref_audio = mx.array(ref_audio_np)
    rms = mx.sqrt(mx.mean(mx.square(ref_audio)))
    if float(rms.item()) < 0.1 and float(rms.item()) > 1e-6:
        ref_audio = ref_audio * (0.1 / rms)

    return f5tts, ref_audio, str(chosen["ref_text"]), float(chosen.get("speed", 1.0))


def _split_for_f5_chunks(text: str, max_words: int = 24) -> list[str]:
    clean = re.sub(r"\s+", " ", (text or "")).strip()
    clean = re.sub(r"\s*&\s*", " dan ", clean)
    # F5-TTS duration predictor can vocalize filler sounds on "..." gaps; use comma pauses instead.
    clean = re.sub(r"\s*(?:\.{3,}|…|\s[—–-]{1,2}\s)", ", ", clean)
    clean = re.sub(r",\s*,+", ",", clean)
    clean = re.sub(r"\s+,", ",", clean).strip()
    if not clean or len(clean.split()) <= max_words:
        return [clean] if clean else []

    sentences = [s.strip() for s in re.split(r"(?<=[.?!])\s+", clean) if s.strip()]
    chunks: list[str] = []
    buf = ""
    for sent in sentences:
        candidate = f"{buf} {sent}".strip() if buf else sent
        if len(candidate.split()) <= max_words or not buf:
            buf = candidate
        else:
            chunks.append(buf)
            buf = sent
    if buf:
        chunks.append(buf)
    return chunks


def synthesize_scene_f5_mlx(
    f5_bundle: tuple,
    narration: str,
    norm_wav: Path,
    steps: int = 10,
    seed: int = 42,
) -> tuple[bytes, int]:
    """Synthesize a scene using already-loaded 4-bit F5-TTS MLX model and normalize to 44.1kHz stereo PCM."""
    import mlx.core as mx
    import numpy as np
    import soundfile as sf
    from f5_tts_mlx.utils import convert_char_to_pinyin

    f5tts, ref_audio, ref_text, ref_speed = f5_bundle
    chunks = _split_for_f5_chunks(narration, max_words=24)
    pause_samples = int(0.18 * 24000)
    wave_parts: list[np.ndarray] = []

    for idx, chunk in enumerate(chunks):
        full_text = convert_char_to_pinyin([f"{ref_text} {chunk}"])
        gen_wave, _ = f5tts.sample(
            mx.expand_dims(ref_audio, axis=0),
            text=full_text,
            steps=steps,
            method="midpoint",
            cfg_strength=2.0,
            speed=ref_speed,
            sway_sampling_coef=-1.0,
            seed=seed,
        )
        gen_wave = gen_wave[ref_audio.shape[0] :]
        mx.eval(gen_wave)
        wave_parts.append(np.array(gen_wave, dtype=np.float32))
        if idx < len(chunks) - 1:
            wave_parts.append(np.zeros(pause_samples, dtype=np.float32))

    raw24_wav = norm_wav.with_suffix(".raw24.wav")
    merged = np.concatenate(wave_parts) if wave_parts else np.zeros(2400, dtype=np.float32)
    sf.write(str(raw24_wav), merged, 24000)

    norm_cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(raw24_wav),
        "-af",
        "highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11",
        "-ar",
        str(SAMPLE_RATE),
        "-ac",
        str(CHANNELS),
        "-sample_fmt",
        "s16",
        str(norm_wav),
    ]
    subprocess.run(norm_cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    raw24_wav.unlink(missing_ok=True)

    with wave.open(str(norm_wav), "rb") as wf:
        pcm = wf.readframes(wf.getnframes())
        dur_ms = int(round((wf.getnframes() / SAMPLE_RATE) * 1000))
    return pcm, max(dur_ms, 100)


def _detect_voiced_intervals(pcm_bytes: bytes, frame_ms: int = 20) -> list[tuple[int, int]]:
    """Return active speech (start_ms, end_ms) intervals via short-time RMS energy."""
    samples = array.array("h")
    samples.frombytes(pcm_bytes)
    left = samples[::CHANNELS]
    step = int(SAMPLE_RATE * (frame_ms / 1000.0))
    total_frames = len(left) // step
    if total_frames == 0:
        return []

    rms_vals: list[float] = []
    for i in range(total_frames):
        chunk = left[i * step : (i + 1) * step]
        mean_sq = sum(s * s for s in chunk) / max(len(chunk), 1)
        rms_vals.append(math.sqrt(mean_sq))

    # 3-frame moving average for smooth envelope
    smooth: list[float] = []
    for i in range(total_frames):
        lo = max(0, i - 1)
        hi = min(total_frames, i + 2)
        smooth.append(sum(rms_vals[lo:hi]) / (hi - lo))

    sorted_rms = sorted(smooth)
    noise_floor = sorted_rms[max(0, int(0.15 * len(sorted_rms)))]
    peak_rms = sorted_rms[-1]
    threshold = max(noise_floor * 2.5, peak_rms * 0.06, 120.0)

    raw_intervals: list[tuple[int, int]] = []
    in_speech = False
    start_idx = 0
    for i, val in enumerate(smooth):
        if val >= threshold and not in_speech:
            in_speech = True
            start_idx = i
        elif val < threshold and in_speech:
            in_speech = False
            raw_intervals.append((start_idx * frame_ms, i * frame_ms))
    if in_speech:
        raw_intervals.append((start_idx * frame_ms, total_frames * frame_ms))

    # Bridge brief intra-word / inter-syllable dips < 140 ms
    merged: list[tuple[int, int]] = []
    for s_ms, e_ms in raw_intervals:
        if merged and s_ms - merged[-1][1] < 140:
            merged[-1] = (merged[-1][0], e_ms)
        else:
            merged.append((s_ms, e_ms))

    return [(s, e) for s, e in merged if (e - s) >= 60]


def align_words_by_energy(text: str, pcm_bytes: bytes, base_offset_ms: int = 0) -> list[dict]:
    """
    Align narration tokens onto detected active speech segments by character weight
    so karaoke subtitles pause during acoustic silences.
    """
    tokens = re.findall(r"\S+", text)
    if not tokens:
        return []

    total_audio_ms = int(round((len(pcm_bytes) / (SAMPLE_RATE * CHANNELS * SAMPWIDTH)) * 1000))
    intervals = _detect_voiced_intervals(pcm_bytes)
    if not intervals:
        intervals = [(40, max(total_audio_ms - 60, 200))]

    total_voiced_ms = sum(e - s for s, e in intervals)
    weights = [max(len(re.sub(r"[^\w]", "", tok)), 1) + 0.5 for tok in tokens]
    total_weight = sum(weights)

    def voiced_pos_to_audio_ms(pos: float) -> int:
        rem = pos
        for s_ms, e_ms in intervals:
            span = e_ms - s_ms
            if rem <= span or (s_ms, e_ms) == intervals[-1]:
                return int(round(s_ms + min(max(rem, 0.0), span)))
            rem -= span
        return intervals[-1][1]

    words: list[dict] = []
    cursor_voiced = 0.0
    for tok, w in zip(tokens, weights):
        dur_voiced = total_voiced_ms * (w / total_weight)
        s_audio = voiced_pos_to_audio_ms(cursor_voiced)
        e_audio = voiced_pos_to_audio_ms(cursor_voiced + dur_voiced)
        if e_audio <= s_audio:
            e_audio = min(s_audio + 80, total_audio_ms)
        words.append(
            {
                "word": tok,
                "start_ms": base_offset_ms + s_audio,
                "end_ms": base_offset_ms + e_audio,
            }
        )
        cursor_voiced += dur_voiced

    return words


def prepare_voxcpm2_reference(raw_wav: Path, ref_wav: Path, max_sec: float = 5.0) -> bool:
    """Trim leading silence from Scene 1 48kHz mono WAV to lock speaker identity across scenes."""
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(raw_wav),
        "-af",
        f"silenceremove=start_periods=1:start_duration=0.05:start_threshold=-40dB,atrim=0:{max_sec}",
        "-ar",
        "48000",
        "-ac",
        "1",
        str(ref_wav),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return ref_wav.exists() and ref_wav.stat().st_size > 8000


def synthesize_scene_voxcpm2(
    narration: str,
    norm_wav: Path,
    voxcpm2_design: str,
    ref_wav_path: Path | None = None,
    seed: int = 42,
    timesteps: int = 6,
) -> tuple[bytes, int]:
    """
    Synthesize a full scene narration via local VoxCPM2 Metal CLI and normalize
    to 44.1kHz stereo 16-bit PCM. Keep raw 48kHz file alongside as *.raw48.wav
    so callers can extract a clean voice-cloning reference if needed.
    """
    raw_vox_wav = norm_wav.with_suffix(".raw48.wav")
    clean_text = re.sub(r"\s+", " ", narration).strip()
    word_count = len(clean_text.split())
    max_steps = max(45, min(200, word_count * 4 + 25))

    if ref_wav_path and ref_wav_path.exists():
        text_arg = clean_text
        cmd = [
            str(VOXCPM2_BIN),
            "-t",
            text_arg,
            "-r",
            str(ref_wav_path),
            "--steps",
            str(max_steps),
            "--timesteps",
            str(timesteps),
            "--seed",
            str(seed),
            "-o",
            str(raw_vox_wav),
            str(VOXCPM2_BASELM),
            str(VOXCPM2_ACOUSTIC),
        ]
    else:
        design = (voxcpm2_design or DEFAULT_VOXCPM2_DESIGN).strip().strip("()")
        text_arg = f"({design}){clean_text}"
        cmd = [
            str(VOXCPM2_BIN),
            "-t",
            text_arg,
            "--timesteps",
            str(timesteps),
            "--seed",
            str(seed),
            "-o",
            str(raw_vox_wav),
            str(VOXCPM2_BASELM),
            str(VOXCPM2_ACOUSTIC),
        ]

    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    norm_cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(raw_vox_wav),
        "-af",
        "highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11",
        "-ar",
        str(SAMPLE_RATE),
        "-ac",
        str(CHANNELS),
        "-sample_fmt",
        "s16",
        str(norm_wav),
    ]
    subprocess.run(norm_cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    with wave.open(str(norm_wav), "rb") as wf:
        pcm = wf.readframes(wf.getnframes())
        dur_ms = int(round((wf.getnframes() / SAMPLE_RATE) * 1000))
    return pcm, max(dur_ms, 100)


async def synthesize_scene_edge(
    scene: dict,
    s_idx: int,
    profile: dict,
    voice: str,
    rate: str,
    pitch: str,
    temp_files: list[Path],
) -> tuple[bytes, int, list[dict]]:
    narration = scene["narration"].strip()
    clauses = split_narration_into_clauses(narration, profile)
    print(f"[01_gen_voice][edge] Synthesizing {scene['id']} ({len(clauses)} clause(s))...")

    scene_pcm = bytearray()
    local_cursor_ms = 0
    scene_words_rel: list[dict] = []

    for c_idx, (clause_text, pause_after_ms) in enumerate(clauses, start=1):
        raw_mp3 = ASSETS_DIR / f"_tmp_s{s_idx:02d}_c{c_idx:02d}.mp3"
        raw_wav = ASSETS_DIR / f"_tmp_s{s_idx:02d}_c{c_idx:02d}.wav"
        temp_files.extend([raw_mp3, raw_wav])

        clause_words = await synthesize_clause(clause_text, raw_mp3, voice, rate, pitch)
        pcm_bytes, wav_ms = decode_mp3_to_pcm(raw_mp3, raw_wav)

        # Fallback proportional word timing if WordBoundary events were empty
        if not clause_words:
            clause_words = align_words_by_energy(clause_text, pcm_bytes, base_offset_ms=0)

        for w in clause_words:
            scene_words_rel.append(
                {
                    "word": w["word"],
                    "start_ms": local_cursor_ms + w["start_ms"],
                    "end_ms": local_cursor_ms + min(w["end_ms"], wav_ms),
                }
            )

        scene_pcm.extend(pcm_bytes)
        local_cursor_ms += wav_ms

        last_end = clause_words[-1]["end_ms"] if clause_words else wav_ms
        tail_silence = max(0, wav_ms - last_end)
        is_last_clause = c_idx == len(clauses)
        target_gap = 280 if is_last_clause else pause_after_ms
        extra_silence_ms = max(0, target_gap - tail_silence)
        if extra_silence_ms > 0:
            scene_pcm.extend(silence_pcm(extra_silence_ms))
            local_cursor_ms += extra_silence_ms

    return bytes(scene_pcm), local_cursor_ms, scene_words_rel


async def run(tts_engine: str = "auto", timesteps: int = 6) -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    storyboard_path = SCRIPTS_DIR / "storyboard.json"
    storyboard = json.loads(storyboard_path.read_text(encoding="utf-8"))

    preset = get_niche_preset(storyboard.get("niche", "umum"))
    profile = dict(preset["audio_profile"])
    if isinstance(storyboard.get("audio_profile"), dict):
        profile.update(storyboard["audio_profile"])

    voice = str(profile.get("voice") or storyboard.get("voice_id") or "id-ID-ArdiNeural")
    if voice not in VALID_VOICES:
        voice = "id-ID-ArdiNeural"
    rate = str(profile.get("rate") or storyboard.get("voice_rate") or "+6%")
    pitch = str(profile.get("pitch") or "+0Hz")
    vox_design = str(profile.get("voxcpm2_design") or DEFAULT_VOXCPM2_DESIGN)
    f5_ref_key = str(profile.get("f5_ref") or "reflective_calm")

    f5_ready = is_f5_indo_available()
    vox_ready = is_voxcpm2_available()
    if tts_engine == "f5" and not f5_ready:
        raise FileNotFoundError(
            "F5-TTS MLX requested (--tts-engine f5), but models/f5-tts-indo-mlx assets or f5_tts_mlx package were not found."
        )
    if tts_engine == "voxcpm2" and not vox_ready:
        raise FileNotFoundError(
            "VoxCPM2 requested (--tts-engine voxcpm2), but binary or GGUF models were not found."
        )

    if tts_engine == "auto":
        if f5_ready:
            selected_engine = "f5"
        elif vox_ready:
            selected_engine = "voxcpm2"
        else:
            selected_engine = "edge"
    else:
        selected_engine = tts_engine

    f5_bundle = None
    f5_steps = timesteps if timesteps > 6 else 10
    if selected_engine == "f5":
        print(
            f"[01_gen_voice] Engine=f5 (F5-TTS-INDO-V2 4-bit MLX, steps={f5_steps}) | "
            f"mood_ref={f5_ref_key}"
        )
        f5_bundle = _load_f5_indo_bundle(f5_ref_key)
    elif selected_engine == "voxcpm2":
        print(
            f"[01_gen_voice] Engine=voxcpm2 (Metal GPU, timesteps={timesteps}) | "
            f"Voice Design=\"{vox_design}\""
        )
    else:
        print(
            f"[01_gen_voice] Engine=edge (fallback) | voice={voice}, rate={rate}, pitch={pitch}, "
            f"pauses=({profile.get('pause_comma_ms')}/{profile.get('pause_period_ms')}/{profile.get('pause_ellipsis_ms')}ms)"
        )

    all_words: list[dict] = []
    scene_wavs: list[Path] = []
    temp_files: list[Path] = []
    current_frame = 0

    ref_wav_path = ASSETS_DIR / "_tmp_vox_ref.wav"
    temp_files.append(ref_wav_path)
    has_ref_voice = False

    for s_idx, scene in enumerate(storyboard["scenes"], start=1):
        narration = scene["narration"].strip()

        if selected_engine == "f5":
            print(f"[01_gen_voice][f5] Synthesizing {scene['id']} (ref={f5_ref_key})...")
            norm_wav = ASSETS_DIR / f"_tmp_f5_s{s_idx:02d}.wav"
            temp_files.append(norm_wav)

            pcm_speech, speech_ms = synthesize_scene_f5_mlx(
                f5_bundle=f5_bundle,
                narration=narration,
                norm_wav=norm_wav,
                steps=f5_steps,
                seed=42,
            )
            lead_ms = 60
            tail_ms = 280
            scene_pcm = silence_pcm(lead_ms) + pcm_speech + silence_pcm(tail_ms)
            local_cursor_ms = lead_ms + speech_ms + tail_ms
            scene_words_rel = align_words_by_energy(narration, pcm_speech, base_offset_ms=lead_ms)
        elif selected_engine == "voxcpm2":
            print(
                f"[01_gen_voice][voxcpm2] Synthesizing {scene['id']} "
                f"({'ref-locked' if has_ref_voice else 'voice-design'})..."
            )
            norm_wav = ASSETS_DIR / f"_tmp_vox_s{s_idx:02d}.wav"
            raw48_wav = norm_wav.with_suffix(".raw48.wav")
            temp_files.extend([norm_wav, raw48_wav])

            pcm_speech, speech_ms = synthesize_scene_voxcpm2(
                narration=narration,
                norm_wav=norm_wav,
                voxcpm2_design=vox_design,
                ref_wav_path=ref_wav_path if has_ref_voice else None,
                seed=42,
                timesteps=timesteps,
            )

            if not has_ref_voice and raw48_wav.exists():
                has_ref_voice = prepare_voxcpm2_reference(raw48_wav, ref_wav_path, max_sec=5.0)
                if has_ref_voice:
                    print(f"[01_gen_voice][voxcpm2] Locked speaker reference from {scene['id']}")

            lead_ms = 60
            tail_ms = 280
            scene_pcm = silence_pcm(lead_ms) + pcm_speech + silence_pcm(tail_ms)
            local_cursor_ms = lead_ms + speech_ms + tail_ms
            scene_words_rel = align_words_by_energy(narration, pcm_speech, base_offset_ms=lead_ms)
        else:
            scene_pcm, local_cursor_ms, scene_words_rel = await synthesize_scene_edge(
                scene=scene,
                s_idx=s_idx,
                profile=profile,
                voice=voice,
                rate=rate,
                pitch=pitch,
                temp_files=temp_files,
            )

        frames_needed = max(MIN_SCENE_FRAMES, math.ceil(local_cursor_ms / (1000 / FPS)))
        exact_scene_ms = int(round((frames_needed / FPS) * 1000))
        scene_start_ms = int(round((current_frame / FPS) * 1000))

        scene_wav = ASSETS_DIR / f"_tmp_scene_{s_idx:02d}.wav"
        temp_files.append(scene_wav)
        write_scene_wav(scene_pcm, scene_wav, frames_needed)
        scene_wavs.append(scene_wav)

        for w in scene_words_rel:
            all_words.append(
                {
                    "word": w["word"],
                    "start_ms": scene_start_ms + w["start_ms"],
                    "end_ms": min(scene_start_ms + w["end_ms"], scene_start_ms + exact_scene_ms),
                    "scene_id": scene["id"],
                }
            )

        scene["start_frame"] = current_frame
        scene["duration_frames"] = frames_needed
        scene["audio_duration_ms"] = local_cursor_ms
        current_frame += frames_needed

    voiceover_path = ASSETS_DIR / "voiceover.mp3"
    concat_wavs_to_mp3(scene_wavs, voiceover_path)

    for tf in temp_files:
        tf.unlink(missing_ok=True)

    storyboard["fps"] = FPS
    storyboard["tts_engine"] = selected_engine
    if selected_engine == "f5":
        storyboard["voice_id"] = f"f5_indo_4b:{f5_ref_key}"
        storyboard["voice_rate"] = "natural"
    elif selected_engine == "voxcpm2":
        storyboard["voice_id"] = f"voxcpm2:{vox_design[:48]}"
        storyboard["voice_rate"] = "natural"
    else:
        storyboard["voice_id"] = voice
        storyboard["voice_rate"] = rate
    storyboard["total_duration_frames"] = current_frame
    storyboard_path.write_text(json.dumps(storyboard, indent=2, ensure_ascii=False), encoding="utf-8")

    subtitles_path = ASSETS_DIR / "subtitles.json"
    subtitles_payload = {
        "tts_engine": selected_engine,
        "voice": storyboard["voice_id"],
        "rate": storyboard["voice_rate"],
        "pitch": pitch if selected_engine == "edge" else "natural",
        "fps": FPS,
        "total_duration_ms": int(round((current_frame / FPS) * 1000)),
        "words": all_words,
    }
    subtitles_path.write_text(json.dumps(subtitles_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    print(
        f"[01_gen_voice] Saved voiceover ({selected_engine}) -> {voiceover_path} "
        f"({current_frame} frames / {current_frame / FPS:.2f}s)"
    )
    print(f"[01_gen_voice] Saved {len(all_words)} word timestamps -> {subtitles_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate voiceover & synced subtitles.json")
    parser.add_argument(
        "--tts-engine",
        choices=("auto", "f5", "voxcpm2", "edge"),
        default="auto",
        help="TTS backend: auto (F5-TTS MLX 4-bit -> VoxCPM2 -> edge-tts), f5, voxcpm2, or edge",
    )
    parser.add_argument(
        "--timesteps",
        type=int,
        default=6,
        help="Diffusion/CFM timesteps (VoxCPM2 default: 6; F5-TTS defaults to 10 when <=6)",
    )
    args = parser.parse_args()
    asyncio.run(run(tts_engine=args.tts_engine, timesteps=args.timesteps))


if __name__ == "__main__":
    main()
