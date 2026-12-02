"""Run: python -m unittest discover -s tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline import content_filters as cf  # noqa: E402
from pipeline.niche_presets import NICHE_IDS  # noqa: E402


def _sb(n=6, fmt="tiktok", ref="upbeat_male"):
    return {
        "title": "Uji",
        "format": fmt,
        "audio_profile": {"voice": "id-ID-ArdiNeural", "f5_ref": ref, "pitch": "-6Hz",
                          "voxcpm2_design": "A calm young Indonesian man voice"},
        "scenes": [{"id": f"s{i}", "scene_type": "kinetic_hook"} for i in range(n)],
    }


class ContentFilterTests(unittest.TestCase):
    def test_every_subtype_maps_to_existing_niche(self):
        for t, subs in cf.CONTENT_TYPES.items():
            for s, spec in subs.items():
                self.assertIn(spec["niche"], NICHE_IDS, f"{t}/{s}")

    def test_invalid_subtype_raises(self):
        with self.assertRaises(ValueError):
            cf.resolve_filter("tips", "horor")

    def test_voice_gender_switches_all_engines(self):
        sb = cf.apply_filters_to_storyboard(_sb(ref="horror_dark"), content_type="storytelling",
                                            subtype="horor", voice_gender="wanita")
        self.assertEqual(sb["voice_id"], "id-ID-GadisNeural")
        self.assertEqual(sb["audio_profile"]["f5_ref"], "romantic_warm")
        self.assertIn("woman", sb["audio_profile"]["voxcpm2_design"])

    def test_patterns_and_shapes_never_repeat_back_to_back(self):
        sb = cf.apply_filters_to_storyboard(_sb(n=12), content_type="tips", subtype="ai", voice_gender="auto")
        pats = [s["pattern_variant"] for s in sb["scenes"]]
        shapes = [s["frame_shape"] for s in sb["scenes"]]
        self.assertEqual(len(set(pats[:10])), 10)
        for a, b in zip(pats, pats[1:]):
            self.assertNotEqual(a, b)
        for a, b in zip(shapes, shapes[1:]):
            self.assertNotEqual(a, b)

    def test_cast_genders(self):
        sb = cf.apply_filters_to_storyboard(_sb(), content_type="storytelling", subtype="wanita_wanita", voice_gender="auto")
        self.assertEqual([c["gender"] for c in sb["cast"]], ["wanita", "wanita"])
        self.assertTrue(all(s["scene_type"] == "character_story" for s in sb["scenes"]))

    def test_promo_keeps_scenes_and_adds_presenter(self):
        sb = cf.apply_filters_to_storyboard(_sb(), content_type="promosi", subtype="etalase", voice_gender="pria")
        self.assertEqual(sb["brand_name"], "etalase.online")
        self.assertTrue(sb["scenes"][0]["character_overlay"])
        self.assertTrue(sb["scenes"][-1]["character_overlay"])
        self.assertEqual(sb["scenes"][1]["scene_type"], "kinetic_hook")

    def test_tips_keeps_info_scenes(self):
        sb = _sb(n=3)
        sb["scenes"][1]["compare_before"] = {"title": "a", "items": []}
        cf.apply_filters_to_storyboard(sb, content_type="tips", subtype="umkm", voice_gender="auto")
        self.assertEqual(sb["scenes"][1]["scene_type"], "kinetic_hook")
        self.assertEqual(sb["scenes"][0]["scene_type"], "character_story")

    def test_tips_brand_neutral_and_custom(self):
        sb = {
            "scenes": [{"narration": "Lewat __BRAND__, semua tertata.", "headline": "Solusi Modern di __BRAND__",
                        "compare_after": {"title": "Dengan __BRAND__", "items": []}}],
            "social_metadata": {"cta": "Cek link di bio buat intip __BRAND__, atau komen 'MAU'!"},
        }
        import copy
        neutral = cf.finalize_brand(copy.deepcopy(sb), "")
        text = str(neutral)
        self.assertNotIn("__BRAND__", text)
        self.assertEqual(neutral["brand_name"], "")
        self.assertEqual(neutral["scenes"][0]["headline"], "Solusi yang Lebih Modern")
        self.assertEqual(neutral["scenes"][0]["compare_after"]["title"], "Alur Terstruktur")
        branded = cf.finalize_brand(copy.deepcopy(sb), "locallytrip.com")
        self.assertEqual(branded["scenes"][0]["headline"], "Solusi Modern di locallytrip.com")


if __name__ == "__main__":
    unittest.main()
