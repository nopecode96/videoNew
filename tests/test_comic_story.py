"""Run: .venv/bin/python -m unittest discover -s tests"""
import importlib.util
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Heavy optional deps of 02_capture_assets (rembg/scipy) are not needed for these tests;
# stub them when missing so the suite also runs in a light CI/container environment.
for _name, _attrs in (("rembg", ("new_session", "remove")), ("scipy", ("signal",))):
    try:
        __import__(_name)
    except ImportError:
        _stub = types.ModuleType(_name)
        for _attr in _attrs:
            setattr(_stub, _attr, None)
        sys.modules[_name] = _stub


def _load_module(name: str, rel_path: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


capture_mod = _load_module("capture_assets_mod", "pipeline/02_capture_assets.py")
trends_mod = _load_module("fetch_trends_mod", "pipeline/00_fetch_trends.py")


def _draw_strip_with_gutters(path: Path) -> None:
    """Create a tall vertical comic strip with 3 rich art panels separated by white & black gutters."""
    w, h = 600, 1600
    img = Image.new("RGB", (w, h), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    # Panel A (y: 40..420)
    draw.rectangle([20, 40, w - 20, 420], fill=(35, 58, 102))
    draw.ellipse([160, 100, 440, 360], fill=(248, 196, 150))
    draw.rectangle([80, 320, 520, 410], fill=(235, 95, 110))

    # Pure white gutter y: 420..520, followed by black band y: 520..560
    draw.rectangle([0, 520, w, 560], fill=(0, 0, 0))

    # Panel B (y: 570..980)
    draw.rectangle([20, 570, w - 20, 980], fill=(92, 44, 88))
    draw.polygon([(120, 920), (300, 620), (480, 920)], fill=(250, 210, 120))

    # Black gutter y: 980..1080
    draw.rectangle([0, 980, w, 1080], fill=(0, 0, 0))

    # Panel C (y: 1090..1540)
    draw.rectangle([20, 1090, w - 20, 1540], fill=(24, 96, 82))
    draw.ellipse([100, 1140, 340, 1380], fill=(255, 160, 122))
    draw.rectangle([320, 1220, 540, 1490], fill=(245, 245, 220))

    img.save(path, format="PNG")


class ComicStoryTests(unittest.TestCase):
    def test_slice_comic_panels_splits_white_and_black_gutters(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            raw_path = tmp_dir / "raw_01.png"
            out_dir = tmp_dir / "panels"
            _draw_strip_with_gutters(raw_path)

            meta = capture_mod.slice_comic_panels([raw_path], out_dir, max_panels=12)
            self.assertEqual(len(meta), 3)
            self.assertEqual([m["filename"] for m in meta], ["panel_01.png", "panel_02.png", "panel_03.png"])
            for m in meta:
                self.assertTrue((out_dir / m["filename"]).exists())
                self.assertGreater(m["height"], 250)

    def test_load_local_comic_dir_natural_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            src_dir = tmp_dir / "src_comic"
            src_dir.mkdir()
            for name in ("page_10.jpg", "page_2.png", "page_1.webp"):
                img = Image.new("RGB", (400, 500), (40, 80, 140))
                ImageDraw.Draw(img).rectangle([50, 50, 350, 450], fill=(230, 140, 90))
                img.save(src_dir / name)

            orig_raw = capture_mod.RAW_PANELS_DIR
            orig_panels = capture_mod.COMIC_PANELS_DIR
            orig_meta = capture_mod.COMIC_META_FILE
            try:
                capture_mod.RAW_PANELS_DIR = tmp_dir / "raw"
                capture_mod.COMIC_PANELS_DIR = tmp_dir / "out"
                capture_mod.COMIC_META_FILE = tmp_dir / "comic_meta.json"
                meta = capture_mod.load_local_comic_dir(str(src_dir))
                self.assertEqual(meta["panel_count"], 3)
                self.assertEqual(
                    [p["source_file"] for p in meta["panels"]],
                    ["page_1.webp", "page_2.png", "page_10.jpg"],
                )
            finally:
                capture_mod.RAW_PANELS_DIR = orig_raw
                capture_mod.COMIC_PANELS_DIR = orig_panels
                capture_mod.COMIC_META_FILE = orig_meta

    def test_comic_fallback_and_gemini_normalization(self):
        with tempfile.TemporaryDirectory() as tmp:
            pdir = Path(tmp)
            panel_paths = []
            for i in range(1, 5):
                p = pdir / f"panel_{i:02d}.png"
                Image.new("RGB", (800, 1100 if i == 2 else 780), (60, 90, 130)).save(p)
                panel_paths.append(p)

            comic_meta = {
                "series_title": "Part-Time Couple",
                "episode_title": "Episode 1",
                "author": "Webtoon Creator",
                "source_url": "https://www.webtoons.com/id/romance/part-time-couple/ep-1/viewer",
            }
            trend = trends_mod.build_comic_fallback_storyboard(
                panel_paths,
                comic_meta,
                {"source_url": comic_meta["source_url"]},
                topic=None,
                niche="cerita_percintaan",
                video_format="tiktok",
            )
            self.assertEqual(trend["mode"], "comic_story")
            self.assertEqual(len(trend["scenes"]), 4)
            self.assertEqual(trend["ambient_sound"], "romantic_warm.wav")
            self.assertTrue(all(s["scene_type"] == "comic_motion" for s in trend["scenes"]))
            self.assertEqual(trend["scenes"][1]["camera_focus"], "pan_down")
            self.assertIn("Part-Time Couple", trend["social_metadata"]["body_caption"])

            fake_gemini = {
                "title": "Pertemuan Tak Terduga",
                "theme_id": "warm_story_2d",
                "voice_id": "id-ID-GadisNeural",
                "story_mood": "romantic_sunset",
                "ambience_track": "melancholy_rain.wav",
                "social_metadata": {
                    "hook_caption": "Awalnya canggung...",
                    "body_caption": "Kisah dua orang yang ketemu di shift malam.",
                    "cta": "Lanjut part 2?",
                    "hashtags": ["#webtoon", "#ceritacinta", "#komik"],
                    "seo_keywords": ["part time couple", "webtoon romance", "recap komik"],
                },
                "scenes": [
                    {
                        "panel_file": f"panel_{i:02d}.png",
                        "narration": f"Di momen ke-{i}, tatapannya bikin hati berdebar...",
                        "headline": f"Babak {i}",
                        "subheadline": "Malam itu",
                        "camera_focus": ("zoom_face", "pan_down", "dramatic_shake", "zoom_out")[i - 1],
                        "ambience_track": "romantic_warm.wav",
                        "sfx": "whoosh",
                        "duration_frames": 120,
                    }
                    for i in range(1, 5)
                ],
            }
            norm = trends_mod._normalize_comic_gemini_storyboard(
                fake_gemini, panel_paths, trend, niche="cerita_percintaan", video_format="tiktok"
            )
            self.assertEqual(norm["ambient_sound"], "melancholy_rain.wav")
            self.assertEqual([s["camera_focus"] for s in norm["scenes"]], ["zoom_face", "pan_down", "dramatic_shake", "zoom_out"])
            self.assertEqual(norm["scenes"][0]["comic_panel"], "assets/comic_panels/panel_01.png")


    def test_select_story_panels_spreads_across_episode(self):
        cands = [{"filename": f"c_{i:03d}.png"} for i in range(1, 41)]
        picked = capture_mod.select_story_panels(cands, 10)
        names = [c["filename"] for c in picked]
        self.assertEqual(len(names), 10)
        self.assertEqual(names[0], "c_001.png")
        self.assertEqual(names[-1], "c_040.png")
        self.assertEqual(names, sorted(names))
        # Fewer candidates than requested -> keep all in order
        self.assertEqual(capture_mod.select_story_panels(cands[:5], 10), cands[:5])

    def test_gemini_model_candidates_configurable(self):
        with mock.patch.dict(os.environ, {"GEMINI_MODEL": "my-model", "GEMINI_FALLBACK_MODELS": "a, my-model ,b"}):
            self.assertEqual(trends_mod.gemini_model_candidates(), ["my-model", "a", "b"])
        with mock.patch.dict(os.environ, {"GEMINI_MODEL": "", "GEMINI_FALLBACK_MODELS": ""}):
            self.assertEqual(
                trends_mod.gemini_model_candidates(),
                [trends_mod.DEFAULT_GEMINI_MODEL, *trends_mod.DEFAULT_GEMINI_FALLBACK_MODELS],
            )

    def test_post_gemini_skips_missing_model(self):
        class _Resp:
            def __init__(self, code, data=None):
                self.status_code = code
                self._data = data or {}
                self.text = "x"

            def json(self):
                return self._data

        calls = []

        def fake_post(url, **_kw):
            calls.append(url)
            if "missing-model" in url:
                return _Resp(404)
            if "busy-model" in url:
                return _Resp(503)
            return _Resp(200, {"ok": True})

        env = {"GEMINI_MODEL": "missing-model", "GEMINI_FALLBACK_MODELS": "busy-model,good-model"}
        with mock.patch.dict(os.environ, env), mock.patch.object(trends_mod.time, "sleep"):
            with mock.patch.object(trends_mod.requests, "post", side_effect=fake_post):
                body, model = trends_mod.post_gemini({}, "key")
        self.assertEqual(model, "good-model")
        self.assertEqual(body, {"ok": True})
        # 404 once, 503 twice (one retry), then success
        self.assertEqual(len(calls), 4)

    def test_comic_fallback_has_no_repeated_narration(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = []
            for i in range(1, 11):
                p = Path(tmp) / f"panel_{i:02d}.png"
                Image.new("RGB", (700, 700), (50, 70, 120)).save(p)
                paths.append(p)
            sb = trends_mod.build_comic_fallback_storyboard(
                paths, {"series_title": "X"}, {}, topic=None, niche="cerita_percintaan", video_format="tiktok"
            )
            lines = [s["narration"] for s in sb["scenes"]]
            self.assertEqual(len(lines), 10)
            self.assertEqual(len(set(lines)), 10)


if __name__ == "__main__":
    unittest.main()
