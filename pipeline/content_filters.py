"""
content_filters.py
Filter layer for the animated video generator (Rp 0, 100% local).

Maps user-facing filters onto the existing 15 niche presets so the existing
flow (01_trends -> 02_scripts -> 03_assets -> 04_final_video) stays the same:

  --type        storytelling | tips | promosi
  --subtype     storytelling: horor | pria_pria | wanita_wanita
                tips:         affiliate | umkm | ai
                promosi:      locallytrip | etalase | sistemforwarding | produk
  --voice       pria | wanita | auto
  --orientation portrait | landscape

After 00_fetch_trends builds the storyboard, `apply_filters_to_storyboard`
stamps the filter choice onto it: voice gender (edge-tts + F5 ref + VoxCPM2
design), character cast, character scenes, and a per-scene shape/pattern plan
that never repeats inside one video.
"""

from __future__ import annotations

import hashlib
from typing import Any

# ---------------------------------------------------------------------------
# Filter catalogue
# ---------------------------------------------------------------------------

ORIENTATION_TO_FORMAT = {"portrait": "tiktok", "landscape": "youtube"}
FORMAT_TO_ORIENTATION = {v: k for k, v in ORIENTATION_TO_FORMAT.items()}

VOICE_GENDERS = ("auto", "pria", "wanita")

# Each subtype resolves to an existing niche + mode. `cast` describes the
# characters drawn in SVG (no external assets, no licence risk).
CONTENT_TYPES: dict[str, dict[str, dict[str, Any]]] = {
    "storytelling": {
        "horor": {
            "label": "Cerita Horor",
            "niche": "cerita_horor",
            "mode": "storytelling",
            "default_voice": "pria",
            "default_topic": "Kisah horor misterius di rumah kos tua",
            "cast": [
                {"id": "tokoh", "gender": "voice", "role": "protagonist"},
                {"id": "sosok", "gender": "none", "role": "ghost"},
            ],
        },
        "pria_pria": {
            "label": "Cerita Man to Man",
            "niche": "tips_antar_pria",
            "mode": "storytelling",
            "default_voice": "pria",
            "default_topic": "Obrolan jujur antar pria soal disiplin dan uang",
            "cast": [
                {"id": "pria_a", "gender": "pria", "role": "speaker"},
                {"id": "pria_b", "gender": "pria", "role": "listener"},
            ],
        },
        "wanita_wanita": {
            "label": "Cerita Women to Women",
            "niche": "tips_antar_wanita",
            "mode": "storytelling",
            "default_voice": "wanita",
            "default_topic": "Curhat bestie soal batasan diri dan self-care",
            "cast": [
                {"id": "wanita_a", "gender": "wanita", "role": "speaker"},
                {"id": "wanita_b", "gender": "wanita", "role": "listener"},
            ],
        },
    },
    "tips": {
        "affiliate": {
            "label": "Tips Affiliate",
            "niche": "tips_affiliate",
            "mode": "promosi",
            "default_voice": "wanita",
            "default_topic": "Cara pemula dapat komisi affiliate pertama",
            "cast": [{"id": "presenter", "gender": "voice", "role": "presenter"}],
        },
        "umkm": {
            "label": "Tips UMKM",
            "niche": "tips_umkm",
            "mode": "promosi",
            "default_voice": "pria",
            "default_topic": "3 cara UMKM naikkan omzet tanpa iklan berbayar",
            "cast": [{"id": "presenter", "gender": "voice", "role": "presenter"}],
        },
        "ai": {
            "label": "Tips AI",
            "niche": "tips_claude",
            "mode": "promosi",
            "default_voice": "pria",
            "default_topic": "Cara pakai AI untuk kerja lebih cepat",
            "cast": [{"id": "presenter", "gender": "voice", "role": "presenter"}],
        },
    },
    "promosi": {
        "locallytrip": {
            "label": "Promosi locallytrip.com",
            "niche": "promosi_website",
            "mode": "promosi",
            "default_voice": "wanita",
            "ref_url": "https://locallytrip.com",
            "brand_name": "locallytrip.com",
            "cast": [{"id": "presenter", "gender": "voice", "role": "presenter"}],
        },
        "etalase": {
            "label": "Promosi etalase.online",
            "niche": "promosi_website",
            "mode": "promosi",
            "default_voice": "pria",
            "ref_url": "https://etalase.online",
            "brand_name": "etalase.online",
            "cast": [{"id": "presenter", "gender": "voice", "role": "presenter"}],
        },
        "sistemforwarding": {
            "label": "Promosi sistemforwarding.com",
            "niche": "promosi_website",
            "mode": "promosi",
            "default_voice": "pria",
            "ref_url": "https://sistemforwarding.com",
            "brand_name": "sistemforwarding.com",
            "cast": [{"id": "presenter", "gender": "voice", "role": "presenter"}],
        },
        "produk": {
            "label": "Iklan Produk (upload gambar)",
            "niche": "promosi_product",
            "mode": "promosi",
            "default_voice": "wanita",
            "requires_image": True,
            "cast": [{"id": "presenter", "gender": "voice", "role": "presenter"}],
        },
    },
}


def list_subtypes() -> list[str]:
    return [f"{t}/{s}" for t, subs in CONTENT_TYPES.items() for s in subs]


def resolve_filter(content_type: str, subtype: str) -> dict[str, Any]:
    """Return the subtype spec, or raise ValueError with the valid choices."""
    subs = CONTENT_TYPES.get(content_type)
    if subs is None:
        raise ValueError(
            f"--type '{content_type}' tidak dikenal. Pilihan: {', '.join(CONTENT_TYPES)}"
        )
    spec = subs.get(subtype)
    if spec is None:
        raise ValueError(
            f"--subtype '{subtype}' tidak valid untuk --type {content_type}. "
            f"Pilihan: {', '.join(subs)}"
        )
    return spec


def resolve_voice_gender(requested: str, spec: dict[str, Any]) -> str:
    if requested in ("pria", "wanita"):
        return requested
    return str(spec.get("default_voice") or "pria")


# ---------------------------------------------------------------------------
# Voice gender (edge-tts + F5 refs + VoxCPM2 design)
# ---------------------------------------------------------------------------

EDGE_VOICE = {"pria": "id-ID-ArdiNeural", "wanita": "id-ID-GadisNeural"}

# Available F5 refs in models/f5-tts-indo-mlx/refs. Mood-preserving swap to
# the closest ref of the requested gender.
F5_REF_GENDER = {
    "upbeat_male": "pria",
    "horror_dark": "pria",
    "reflective_calm": "pria",
    "upbeat_female": "wanita",
    "romantic_warm": "wanita",
}
F5_REF_SWAP = {
    ("upbeat_male", "wanita"): "upbeat_female",
    ("upbeat_female", "pria"): "upbeat_male",
    ("romantic_warm", "pria"): "reflective_calm",
    ("reflective_calm", "wanita"): "romantic_warm",
    ("horror_dark", "wanita"): "romantic_warm",
}


def apply_voice_gender(audio_profile: dict[str, Any], gender: str) -> dict[str, Any]:
    profile = dict(audio_profile)
    profile["voice"] = EDGE_VOICE[gender]
    ref = str(profile.get("f5_ref") or "")
    if ref and F5_REF_GENDER.get(ref) != gender:
        profile["f5_ref"] = F5_REF_SWAP.get((ref, gender), ref)
    design = str(profile.get("voxcpm2_design") or "")
    if gender == "pria":
        design = design.replace("woman", "man").replace("Woman", "Man")
    else:
        design = design.replace(" man ", " woman ").replace(" man,", " woman,")
        design = design.replace("Man ", "Woman ")
    profile["voxcpm2_design"] = design
    # Pitch: horror male preset uses -6Hz; keep female voices from sounding
    # unnaturally deep after a swap.
    if gender == "wanita" and str(profile.get("pitch", "")).startswith("-"):
        profile["pitch"] = "-2Hz"
    return profile


# ---------------------------------------------------------------------------
# Characters, poses, shapes and patterns
# ---------------------------------------------------------------------------

HAIR_BY_GENDER = {
    "pria": ["short"],
    "wanita": ["long", "ponytail"],
    "none": ["hoodie"],
}

# Warm, readable flat-illustration colours. Index chosen by seed.
SKIN_TONES = ["#F2C9A0", "#D9A27A", "#B9805A", "#8D5A3B"]
HAIR_COLORS = ["#1F1A17", "#3B2A20", "#5A3A22", "#111827"]
OUTFITS_PRIA = ["#1D4ED8", "#0F766E", "#374151", "#B45309"]
OUTFITS_WANITA = ["#BE185D", "#7C3AED", "#0E7490", "#C2410C"]

POSES_BY_ROLE = {
    "presenter": ["present", "explain", "phone_gaze", "walk", "present"],
    "speaker": ["explain", "seated_table", "walk", "seated_bench", "present"],
    "listener": ["seated_table", "phone_gaze", "seated_bench", "walk", "dawn_hope"],
    "protagonist": ["walk", "phone_gaze", "eerie_idle", "dawn_hope", "walk"],
    "ghost": ["eerie_idle"],
}

PATTERN_VARIANTS = (
    "dots_orbit",
    "wave_bands",
    "triangle_rain",
    "halftone_burst",
    "blob_drift",
    "confetti",
    "concentric_rings",
    "zigzag_stripes",
    "hex_grid",
    "star_sparkle",
)

FRAME_SHAPES = ("arch", "circle", "diagonal", "blob", "ticket", "full")

# Scene types kept as-is for tips (they carry data the character cannot show).
_INFO_SCENES = {"chat_sim", "split_compare", "stat_chart", "device_mockup"}
_INFO_FIELDS = ("compare_before", "chat_messages", "chart_bars", "stat_value")


def _is_info_scene(scene: dict[str, Any]) -> bool:
    return scene.get("scene_type") in _INFO_SCENES or any(scene.get(k) for k in _INFO_FIELDS)


def _seed(text: str) -> int:
    return int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:8], 16)


def _no_repeat_sequence(options: tuple[str, ...], count: int, seed: int) -> list[str]:
    """Deterministic shuffle; never repeats until every option was used and
    never puts the same value on two adjacent scenes."""
    out: list[str] = []
    rnd = seed
    pool: list[str] = []
    while len(out) < count:
        if not pool:
            pool = list(options)
            # Fisher-Yates with an LCG so the result is stable per seed.
            for i in range(len(pool) - 1, 0, -1):
                rnd = (rnd * 1103515245 + 12345) & 0x7FFFFFFF
                j = rnd % (i + 1)
                pool[i], pool[j] = pool[j], pool[i]
            if out and pool[0] == out[-1] and len(pool) > 1:
                pool[0], pool[-1] = pool[-1], pool[0]
        out.append(pool.pop(0))
    return out


def build_cast(spec: dict[str, Any], voice_gender: str, seed: int) -> list[dict[str, Any]]:
    cast: list[dict[str, Any]] = []
    for idx, member in enumerate(spec.get("cast", [])):
        gender = member["gender"]
        if gender == "voice":
            gender = voice_gender
        s = seed + idx * 7919
        hair_opts = HAIR_BY_GENDER[gender]
        outfits = OUTFITS_WANITA if gender == "wanita" else OUTFITS_PRIA
        cast.append(
            {
                "id": member["id"],
                "role": member["role"],
                "gender": gender,
                "hair_style": hair_opts[s % len(hair_opts)],
                "skin_color": SKIN_TONES[(s // 3) % len(SKIN_TONES)],
                "hair_color": HAIR_COLORS[(s // 5) % len(HAIR_COLORS)],
                "outfit_color": outfits[(s // 7) % len(outfits)],
                "eerie": member["role"] == "ghost",
                "beard": gender == "pria" and idx % 2 == 1,
            }
        )
    return cast


# ---------------------------------------------------------------------------
# Brand handling for tips (neutral by default, optional --brand)
# ---------------------------------------------------------------------------

BRAND_SENTINEL = "__BRAND__"

# Ordered rewrites of the local template phrases that mention the brand.
_NEUTRAL_REWRITES: list[tuple[str, str]] = [
    (r"\s*(jadi alur rapi )?bersama __BRAND__", r" jadi alur yang lebih rapi"),
    (r"Lewat __BRAND__, ", "Dengan alur yang tepat, "),
    (r"Solusi Modern di __BRAND__", "Solusi yang Lebih Modern"),
    (r"Cukup bagikan satu link __BRAND__, ", "Cukup satu langkah sederhana, "),
    (r"^Dengan __BRAND__$", "Alur Terstruktur"),
    (r"Coba praktikkan lewat __BRAND__ sekarang\.", "Coba praktikkan mulai sekarang."),
    (r"Cek selengkapnya di __BRAND__ hari ini!", "Simpan video ini & praktikkan hari ini!"),
    (r"Dengan tampilan rapi di __BRAND__, ", "Dengan alur yang rapi, "),
    (r"Cek link lengkap __BRAND__ di deskripsi & ", ""),
    (r"Cek link di bio buat intip __BRAND__, atau ", "Simpan dulu video ini, atau "),
    (r"(lewat|di|pakai|bersama|dengan) __BRAND__", r"\1 cara ini"),
    (r"__BRAND__", "cara ini"),
]


def _rewrite(value: Any, brand: str) -> Any:
    import re

    if isinstance(value, str):
        if BRAND_SENTINEL not in value:
            return value
        if brand:
            return value.replace(BRAND_SENTINEL, brand)
        out = value
        for pat, rep in _NEUTRAL_REWRITES:
            out = re.sub(pat, rep, out)
        out = re.sub(r"\s{2,}", " ", out).strip()
        return out[:1].upper() + out[1:] if out else out
    if isinstance(value, list):
        return [_rewrite(v, brand) for v in value]
    if isinstance(value, dict):
        return {k: _rewrite(v, brand) for k, v in value.items()}
    return value


def finalize_brand(storyboard: dict[str, Any], brand: str) -> dict[str, Any]:
    """Replace the brand sentinel with `brand`, or neutral wording when empty."""
    for key in ("scenes", "social_metadata", "title", "promo_badge"):
        if key in storyboard:
            storyboard[key] = _rewrite(storyboard[key], brand)
    storyboard["brand_name"] = brand
    return storyboard


def apply_filters_to_storyboard(
    storyboard: dict[str, Any],
    *,
    content_type: str,
    subtype: str,
    voice_gender: str,
    variation_offset: int = 0,
) -> dict[str, Any]:
    """Stamp filters on a storyboard produced by 00_fetch_trends (in place)."""
    spec = resolve_filter(content_type, subtype)
    gender = resolve_voice_gender(voice_gender, spec)
    seed = _seed(f"{storyboard.get('title', '')}|{content_type}|{subtype}") + variation_offset * 104729

    storyboard["content_type"] = content_type
    storyboard["content_subtype"] = subtype
    storyboard["content_label"] = spec["label"]
    storyboard["voice_gender"] = gender
    storyboard["orientation"] = FORMAT_TO_ORIENTATION.get(str(storyboard.get("format")), "portrait")
    if spec.get("brand_name"):
        storyboard["brand_name"] = spec["brand_name"]

    profile = apply_voice_gender(dict(storyboard.get("audio_profile") or {}), gender)
    storyboard["audio_profile"] = profile
    storyboard["voice_id"] = profile["voice"]

    cast = build_cast(spec, gender, seed)
    storyboard["cast"] = cast

    scenes = storyboard.get("scenes") or []
    patterns = _no_repeat_sequence(PATTERN_VARIANTS, len(scenes), seed)
    shapes = _no_repeat_sequence(FRAME_SHAPES, len(scenes), seed // 3 + 17)

    for idx, scene in enumerate(scenes):
        scene["pattern_variant"] = patterns[idx]
        scene["pattern_seed"] = (seed + idx * 2654435761) & 0x7FFFFFFF
        scene["frame_shape"] = shapes[idx]
        poses = {
            m["id"]: POSES_BY_ROLE[m["role"]][(idx + i) % len(POSES_BY_ROLE[m["role"]])]
            for i, m in enumerate(cast)
        }
        scene["character_poses"] = poses

        if content_type == "storytelling":
            scene["scene_type"] = "character_story"
            scene.pop("promo_layout", None)
        elif content_type == "tips":
            if not _is_info_scene(scene):
                scene["scene_type"] = "character_story"
                scene.pop("promo_layout", None)
        else:  # promosi: keep product/website scenes, presenter on hook + CTA
            if idx == 0 or idx == len(scenes) - 1:
                scene["character_overlay"] = True
    return storyboard
