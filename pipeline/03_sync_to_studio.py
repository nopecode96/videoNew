#!/usr/bin/env python3
"""
03_sync_to_studio.py
Synchronizes voiceover.mp3, mockup.png, product_cutout.png, optional bg_*.png,
storyboard.json, and subtitles.json into studio/public/assets/ and studio/public/data/.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "02_scripts"
ASSETS_DIR = ROOT_DIR / "03_assets"
STUDIO_ASSETS_DIR = ROOT_DIR / "studio" / "public" / "assets"
STUDIO_DATA_DIR = ROOT_DIR / "studio" / "public" / "data"


def clear_generated_files(target_dir: Path, keep_names: set[str] | None = None) -> None:
    keep_names = keep_names or {".gitkeep"}
    target_dir.mkdir(parents=True, exist_ok=True)
    for item in target_dir.iterdir():
        if item.name in keep_names:
            continue
        if item.is_file():
            item.unlink()
        elif item.is_dir():
            shutil.rmtree(item)


def sync_assets() -> None:
    clear_generated_files(STUDIO_ASSETS_DIR)
    clear_generated_files(STUDIO_DATA_DIR)

    synced_assets = []
    voiceover = ASSETS_DIR / "voiceover.mp3"
    if not voiceover.exists():
        raise FileNotFoundError(f"Missing required voiceover audio: {voiceover}")
    shutil.copy2(voiceover, STUDIO_ASSETS_DIR / "voiceover.mp3")
    synced_assets.append("voiceover.mp3")

    mockup = ASSETS_DIR / "mockup.png"
    if mockup.exists():
        shutil.copy2(mockup, STUDIO_ASSETS_DIR / "mockup.png")
        synced_assets.append("mockup.png")

    cutout = ASSETS_DIR / "product_cutout.png"
    if cutout.exists():
        shutil.copy2(cutout, STUDIO_ASSETS_DIR / "product_cutout.png")
        synced_assets.append("product_cutout.png")

    for bg_file in sorted(ASSETS_DIR.glob("bg_*.png")):
        shutil.copy2(bg_file, STUDIO_ASSETS_DIR / bg_file.name)
        synced_assets.append(bg_file.name)

    comic_panels_src = ASSETS_DIR / "comic_panels"
    if comic_panels_src.exists() and comic_panels_src.is_dir():
        panel_files = sorted(p for p in comic_panels_src.iterdir() if p.is_file() and p.name != ".gitkeep")
        if panel_files:
            dest_comic_dir = STUDIO_ASSETS_DIR / "comic_panels"
            dest_comic_dir.mkdir(parents=True, exist_ok=True)
            for pf in panel_files:
                shutil.copy2(pf, dest_comic_dir / pf.name)
            synced_assets.append(f"comic_panels({len(panel_files)})")

    storyboard = SCRIPTS_DIR / "storyboard.json"
    subtitles = ASSETS_DIR / "subtitles.json"
    if not storyboard.exists():
        raise FileNotFoundError(f"Missing required storyboard: {storyboard}")
    if not subtitles.exists():
        raise FileNotFoundError(f"Missing required subtitles: {subtitles}")

    sb_data = json.loads(storyboard.read_text(encoding="utf-8"))
    sb_data["has_mockup"] = mockup.exists()
    sb_data["has_product_cutout"] = cutout.exists()

    palette_file = ASSETS_DIR / "product_palette.json"
    if (
        cutout.exists()
        and palette_file.exists()
        and sb_data.get("theme_selection") in (None, "", "auto")
        and not sb_data.get("custom_palette")
    ):
        try:
            sb_data["custom_palette"] = json.loads(palette_file.read_text(encoding="utf-8"))
        except Exception:
            pass
    for scene in sb_data.get("scenes", []):
        bg_candidate = ASSETS_DIR / f"bg_{scene['id']}.png"
        if bg_candidate.exists():
            scene["bg_image"] = f"assets/{bg_candidate.name}"
        else:
            scene.pop("bg_image", None)

    (STUDIO_DATA_DIR / "storyboard.json").write_text(
        json.dumps(sb_data, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    shutil.copy2(subtitles, STUDIO_DATA_DIR / "subtitles.json")

    print(f"[03_sync_to_studio] Synced assets ({', '.join(synced_assets)}) -> {STUDIO_ASSETS_DIR}")
    print(f"[03_sync_to_studio] Synced storyboard.json & subtitles.json -> {STUDIO_DATA_DIR}")


if __name__ == "__main__":
    sync_assets()
