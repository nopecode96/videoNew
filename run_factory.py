#!/usr/bin/env python3
"""
run_factory.py
Universal Multi-Format & Multi-Niche Video Engine orchestrator for MacBook Air M1 (arm64).
Supports --mode, --niche (11 presets), --format (tiktok|youtube), --ref / --url, --topic, --theme, --output.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from pipeline.content_filters import (
    CONTENT_TYPES,
    ORIENTATION_TO_FORMAT,
    VOICE_GENDERS,
    resolve_filter,
)
from pipeline.niche_presets import NICHE_IDS

ROOT_DIR = Path(__file__).resolve().parent
PIPELINE_DIR = ROOT_DIR / "pipeline"
STUDIO_DIR = ROOT_DIR / "studio"
SCRIPTS_DIR = ROOT_DIR / "02_scripts"
FINAL_DIR = ROOT_DIR / "04_final_video"


def sanitize_ref_url(raw_ref: str) -> str:
    ref = (raw_ref or "").strip()
    md_match = re.match(r"^\[[^\]]+\]\((https?://[^)]+)\)$", ref)
    if md_match:
        return md_match.group(1).strip()
    return ref


def export_social_caption(output_mp4: Path) -> Path | None:
    """Export ready-to-paste _caption.txt and _caption.json alongside final MP4."""
    sb_path = SCRIPTS_DIR / "storyboard.json"
    if not sb_path.exists():
        return None

    storyboard = json.loads(sb_path.read_text(encoding="utf-8"))
    meta = storyboard.get("social_metadata")
    if not isinstance(meta, dict):
        return None

    hook = str(meta.get("hook_caption", "")).strip()
    body = str(meta.get("body_caption", "")).strip()
    cta = str(meta.get("cta", "")).strip()
    hashtags = " ".join(str(t).strip() for t in (meta.get("hashtags") or []) if str(t).strip())
    seo_keywords = ", ".join(
        str(k).strip() for k in (meta.get("seo_keywords") or []) if str(k).strip()
    )

    caption_text = (
        f"{hook}\n\n"
        f"{body}\n\n"
        f"{cta}\n\n"
        f".\n"
        f".\n"
        f"{hashtags}\n\n"
        f"---\n"
        f"SEO Keywords: {seo_keywords}\n"
    )

    txt_path = output_mp4.with_name(f"{output_mp4.stem}_caption.txt")
    json_path = output_mp4.with_name(f"{output_mp4.stem}_caption.json")

    txt_path.write_text(caption_text, encoding="utf-8")
    json_payload = {
        "video_file": output_mp4.name,
        "mode": storyboard.get("mode", "promosi"),
        "niche": storyboard.get("niche", "umum"),
        "format": storyboard.get("format", "tiktok"),
        "title": storyboard.get("title", ""),
        "source_url": storyboard.get("source_url", ""),
        "brand_name": storyboard.get("brand_name", ""),
        "social_metadata": meta,
    }
    json_path.write_text(json.dumps(json_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\n[CAPTION] Saved ready-to-upload caption -> {txt_path}")
    print(f"[CAPTION] Saved caption JSON metadata  -> {json_path}")
    print(f"\n{'=' * 60}\nREADY-TO-PASTE CAPTION ({txt_path.name})\n{'=' * 60}")
    print(caption_text.rstrip())
    print("=" * 60)
    return txt_path


def run_step(cmd: list[str], cwd: Path, step_name: str) -> None:
    print(f"\n{'=' * 60}\n[STEP] {step_name}\n$ {' '.join(cmd)}\n{'=' * 60}")
    env = os.environ.copy()
    subprocess.run(cmd, cwd=str(cwd), env=env, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Faceless Video Factory v2 - Universal Multi-Format & Multi-Niche Video Engine"
    )
    parser.add_argument(
        "--mode",
        type=str,
        default="promosi",
        choices=["promosi", "storytelling", "comic_story"],
        help="Content mode: promosi, storytelling, or comic_story (default: promosi)",
    )
    parser.add_argument(
        "--niche",
        type=str,
        default="umum",
        choices=list(NICHE_IDS),
        help="Niche preset from 11 supported niches (default: umum)",
    )
    parser.add_argument(
        "--format",
        dest="video_format",
        type=str,
        default="tiktok",
        choices=["tiktok", "youtube"],
        help="Output format: tiktok (1080x1920) or youtube (1920x1080)",
    )
    parser.add_argument("--ref", type=str, default="", help="Reference URL (website, Shopee, or TikTok)")
    parser.add_argument("--url", type=str, default="", help="Backward-compatible alias for --ref")
    parser.add_argument("--comic-url", type=str, default="", help="Webtoon/comic episode URL (for --mode comic_story)")
    parser.add_argument("--comic-dir", type=str, default="", help="Local comic panels directory (for --mode comic_story)")
    parser.add_argument("--topic", type=str, default="", help="Optional topic/idea if not using --ref")
    parser.add_argument("--image", type=str, default="", help="Optional product image file path or URL")
    parser.add_argument("--price", type=str, default="", help="Optional promo price badge (e.g. 'Rp 2.899.000')")
    parser.add_argument("--promo", type=str, default="", help="Optional promo tag (e.g. 'Diskon 30%%')")
    parser.add_argument("--usp", type=str, default="", help="Optional selling points separated by ';'")
    parser.add_argument(
        "--theme",
        type=str,
        default="auto",
        choices=[
            "auto",
            "midnight_gold",
            "warm_story_2d",
            "clean_saas_light",
            "neon_pulse",
            "terracotta_warm",
        ],
        help="Design theme preset or 'auto' for angle-aware rotation",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="",
        help="Output MP4 path (default: 04_final_video/<niche>_<format>_<timestamp>.mp4)",
    )
    parser.add_argument(
        "--tts-engine",
        choices=("auto", "f5", "voxcpm2", "edge"),
        default="auto",
        help="TTS engine: auto (F5-TTS MLX 4-bit -> VoxCPM2 -> edge-tts), f5, voxcpm2, or edge",
    )
    parser.add_argument(
        "--timesteps",
        type=int,
        default=6,
        help="Diffusion/CFM timesteps (VoxCPM2 default: 6; F5-TTS uses 10)",
    )
    parser.add_argument(
        "--skip-render",
        action="store_true",
        help="Prepare assets & sync to studio without running Remotion CLI render",
    )
    # --- Filter generator video animasi (Rp 0, lokal) ---
    parser.add_argument(
        "--type",
        dest="content_type",
        type=str,
        default="",
        choices=["", *CONTENT_TYPES],
        help="Tipe konten: storytelling | tips | promosi (mengatur --mode & --niche otomatis)",
    )
    parser.add_argument(
        "--subtype",
        type=str,
        default="",
        help=(
            "storytelling: horor|pria_pria|wanita_wanita; tips: affiliate|umkm|ai; "
            "promosi: locallytrip|etalase|sistemforwarding|produk"
        ),
    )
    parser.add_argument(
        "--voice",
        dest="voice_gender",
        type=str,
        default="auto",
        choices=list(VOICE_GENDERS),
        help="Suara narator: pria | wanita | auto (default per subtipe)",
    )
    parser.add_argument(
        "--orientation",
        type=str,
        default="",
        choices=["", *ORIENTATION_TO_FORMAT],
        help="Ukuran video: portrait (1080x1920) | landscape (1920x1080); menimpa --format",
    )
    parser.add_argument(
        "--brand",
        type=str,
        default="",
        help="Khusus --type tips: brand yang disebut di video (kosong = tips netral tanpa brand)",
    )
    args = parser.parse_args()

    if args.orientation:
        args.video_format = ORIENTATION_TO_FORMAT[args.orientation]
    if args.content_type:
        if not args.subtype:
            parser.error(f"--subtype wajib diisi untuk --type {args.content_type}: {', '.join(CONTENT_TYPES[args.content_type])}")
        try:
            spec = resolve_filter(args.content_type, args.subtype)
        except ValueError as exc:
            parser.error(str(exc))
        args.mode = spec["mode"]
        args.niche = spec["niche"]
        if not (args.ref or args.url) and spec.get("ref_url"):
            args.ref = spec["ref_url"]
        if spec.get("requires_image") and not args.image:
            parser.error("--type promosi --subtype produk butuh --image <path gambar produk>")
        if not (args.ref or args.url or args.topic) and spec.get("default_topic"):
            args.topic = spec["default_topic"]

    ref_url = sanitize_ref_url(args.ref or args.url)
    comic_url = sanitize_ref_url(args.comic_url)
    if args.mode == "comic_story":
        if not comic_url and not args.comic_dir and ref_url:
            comic_url = ref_url
        if not comic_url and not args.comic_dir:
            parser.error("--mode comic_story membutuhkan --comic-url <url> atau --comic-dir <folder>")

    FINAL_DIR.mkdir(parents=True, exist_ok=True)
    if args.output:
        output_path = Path(args.output)
    else:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        stem = f"{args.content_type}_{args.subtype}" if args.content_type else args.niche
        output_path = FINAL_DIR / f"{stem}_{args.video_format}_{ts}.mp4"

    if not output_path.is_absolute():
        output_path = (ROOT_DIR / output_path).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    py = sys.executable

    if args.mode == "comic_story":
        # Step 1 (comic_story): Extract & slice comic panels + generate SFX/ambience first
        step_comic_assets = [py, str(PIPELINE_DIR / "02_capture_assets.py")]
        if comic_url:
            step_comic_assets.extend(["--comic-url", comic_url])
        if args.comic_dir:
            step_comic_assets.extend(["--comic-dir", args.comic_dir])
        run_step(step_comic_assets, ROOT_DIR, "02_capture_assets (Extract & Slice Comic Panels + SFX)")

    # Step 1/2: Fetch trends/reference or analyze comic panels via Gemini Vision -> storyboard.json
    step0_cmd = [
        py,
        str(PIPELINE_DIR / "00_fetch_trends.py"),
        "--mode",
        args.mode,
        "--niche",
        args.niche,
        "--format",
        args.video_format,
        "--theme",
        args.theme,
    ]
    if comic_url:
        step0_cmd.extend(["--comic-url", comic_url])
    if args.comic_dir:
        step0_cmd.extend(["--comic-dir", args.comic_dir])
    if ref_url:
        step0_cmd.extend(["--ref", ref_url])
    if args.topic:
        step0_cmd.extend(["--topic", args.topic])
    if args.image:
        step0_cmd.extend(["--image", args.image])
    if args.price:
        step0_cmd.extend(["--price", args.price])
    if args.promo:
        step0_cmd.extend(["--promo", args.promo])
    if args.usp:
        step0_cmd.extend(["--usp", args.usp])
    if args.content_type:
        step0_cmd.extend(
            ["--type", args.content_type, "--subtype", args.subtype, "--voice", args.voice_gender]
        )
        if args.content_type == "tips":
            step0_cmd.extend(["--brand", args.brand])
    run_step(step0_cmd, ROOT_DIR, "00_fetch_trends (Vision/Scrape & Storyboard)")

    # Step 2/3: Generate voiceover + word-level timestamps
    run_step(
        [
            py,
            str(PIPELINE_DIR / "01_gen_voice.py"),
            "--tts-engine",
            args.tts_engine,
            "--timesteps",
            str(args.timesteps),
        ],
        ROOT_DIR,
        f"01_gen_voice (TTS: {args.tts_engine} & Subtitles)",
    )

    if args.mode != "comic_story":
        # Step 3: Capture mobile mockup, rembg product cutout, & SFX
        step2_cmd = [py, str(PIPELINE_DIR / "02_capture_assets.py")]
        if ref_url:
            step2_cmd.extend(["--ref", ref_url])
        if args.image:
            step2_cmd.extend(["--image", args.image])
        run_step(step2_cmd, ROOT_DIR, "02_capture_assets (Mockup, rembg Cutout & SFX)")

    # Step 4: Sync assets and JSON data to studio/public/
    run_step([py, str(PIPELINE_DIR / "03_sync_to_studio.py")], ROOT_DIR, "03_sync_to_studio")

    if args.skip_render:
        export_social_caption(output_path)
        print("\n[DONE] Assets prepared and synced. Skipping Remotion render (--skip-render).")
        return

    # Step 5: Render MP4 via Remotion (Apple Silicon native compositor)
    render_cmd = [
        "npx",
        "remotion",
        "render",
        "MainVideo",
        str(output_path),
        "--codec=h264",
        "--concurrency=4",
    ]
    run_step(
        render_cmd,
        STUDIO_DIR,
        f"Remotion Render ({args.video_format.upper()} @ 30fps H.264)",
    )

    export_social_caption(output_path)

    print(f"\n[SUCCESS] Final MP4 rendered at: {output_path}")
    print("[PREVIEW] Run live studio preview with: cd studio && npm run dev")


if __name__ == "__main__":
    main()
