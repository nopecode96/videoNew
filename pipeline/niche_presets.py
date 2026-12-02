"""
niche_presets.py
Configuration library for all supported content niches across promosi & storytelling modes,
including Universal 2D Animated Storytelling genres and detailed vocal/prosody audio_profile.
"""

from __future__ import annotations

from typing import TypedDict


class AudioProfile(TypedDict):
    voice: str
    voxcpm2_design: str
    f5_ref: str
    rate: str
    pitch: str
    pause_comma_ms: int
    pause_period_ms: int
    pause_ellipsis_ms: int
    ambience_track: str


class NichePreset(TypedDict):
    id: str
    label: str
    default_theme: str
    voice_id: str
    voice_rate: str
    audio_profile: AudioProfile
    story_mood: str
    ambient_sound: str
    preferred_illustrations: list[str]
    style_instruction: str
    default_hashtags: list[str]
    accent_color: str
    is_horror: bool
    is_story_genre: bool


NICHE_IDS = (
    "umum",
    "promosi_website",
    "promosi_product",
    "cerita_percintaan",
    "cerita_keluarga",
    "cerita_kehidupan",
    "cerita_horor",
    "cerita_bebas",
    "tips_umkm",
    "tips_affiliate",
    "tips_antigravity",
    "tips_claude",
    "tips_antar_pria",
    "tips_antar_wanita",
    "tips_cinta",
)

_PROFILE_HORROR: AudioProfile = {
    "voice": "id-ID-ArdiNeural",
    "voxcpm2_design": "A deep, calm young Indonesian man voice, eerie atmospheric storytelling tone, deliberate pacing",
    "f5_ref": "horror_dark",
    "rate": "-12%",
    "pitch": "-6Hz",
    "pause_comma_ms": 400,
    "pause_period_ms": 850,
    "pause_ellipsis_ms": 1200,
    "ambience_track": "horror_cinematic.wav",
}

_PROFILE_ROMANTIC_WARM: AudioProfile = {
    "voice": "id-ID-GadisNeural",
    "voxcpm2_design": "A soft, warm young Indonesian woman storytelling voice, gentle emotional tone",
    "f5_ref": "romantic_warm",
    "rate": "-4%",
    "pitch": "+1Hz",
    "pause_comma_ms": 320,
    "pause_period_ms": 700,
    "pause_ellipsis_ms": 1000,
    "ambience_track": "romantic_warm.wav",
}

_PROFILE_REFLECTIVE_MALE: AudioProfile = {
    "voice": "id-ID-ArdiNeural",
    "voxcpm2_design": "A warm, calm young Indonesian man voice, reflective storytelling tone, natural conversational pacing",
    "f5_ref": "reflective_calm",
    "rate": "-3%",
    "pitch": "-2Hz",
    "pause_comma_ms": 300,
    "pause_period_ms": 650,
    "pause_ellipsis_ms": 900,
    "ambience_track": "melancholy_rain.wav",
}

_PROFILE_UPBEAT_MALE: AudioProfile = {
    "voice": "id-ID-ArdiNeural",
    "voxcpm2_design": "An energetic, clear young Indonesian man voice, friendly conversational presenter tone, brisk natural pacing",
    "f5_ref": "upbeat_male",
    "rate": "+6%",
    "pitch": "+0Hz",
    "pause_comma_ms": 200,
    "pause_period_ms": 400,
    "pause_ellipsis_ms": 600,
    "ambience_track": "modern_upbeat.wav",
}

_PROFILE_UPBEAT_FEMALE: AudioProfile = {
    "voice": "id-ID-GadisNeural",
    "voxcpm2_design": "A bright, clear young Indonesian woman voice, warm conversational creator tone, engaging natural pacing",
    "f5_ref": "upbeat_female",
    "rate": "+6%",
    "pitch": "+0Hz",
    "pause_comma_ms": 200,
    "pause_period_ms": 400,
    "pause_ellipsis_ms": 600,
    "ambience_track": "modern_upbeat.wav",
}

NICHE_PRESETS: dict[str, NichePreset] = {
    "umum": {
        "id": "umum",
        "label": "Konten Umum / Edukasi Populer",
        "default_theme": "midnight_gold",
        "voice_id": "id-ID-ArdiNeural",
        "voice_rate": "+6%",
        "audio_profile": dict(_PROFILE_UPBEAT_MALE),
        "story_mood": "tech_modern",
        "ambient_sound": "modern_upbeat.wav",
        "preferred_illustrations": ["creator_desk", "mobile_showcase", "busy_workspace"],
        "style_instruction": (
            "Bahasa Indonesia santai, komunikatif, to-the-point, mudah dipahami audiens luas, "
            "hook pembuka langsung menyorot fakta unik atau masalah sehari-hari."
        ),
        "default_hashtags": ["#fyp", "#edukasi", "#faktaunik", "#infomenarik", "#tipsseharihari", "#kontenkreator"],
        "accent_color": "#F59E0B",
        "is_horror": False,
        "is_story_genre": False,
    },
    "promosi_website": {
        "id": "promosi_website",
        "label": "Promosi Website / SaaS / Etalase Digital",
        "default_theme": "clean_saas_light",
        "voice_id": "id-ID-ArdiNeural",
        "voice_rate": "+6%",
        "audio_profile": dict(_PROFILE_UPBEAT_MALE),
        "story_mood": "tech_modern",
        "ambient_sound": "modern_upbeat.wav",
        "preferred_illustrations": ["mobile_showcase", "creator_desk", "busy_workspace"],
        "style_instruction": (
            "Persuasif berbasis masalah-solusi (PAS), menonjolkan kemudahan workflow digital, "
            "tampilan website rapi di HP, demo mockup web, perbandingan sebelum-sesudah, dan CTA konversi kuat."
        ),
        "default_hashtags": ["#fyp", "#kontenkreator", "#bisnisonline", "#katalogonline", "#umkmindonesia", "#websitebisnis"],
        "accent_color": "#EA580C",
        "is_horror": False,
        "is_story_genre": False,
    },
    "promosi_product": {
        "id": "promosi_product",
        "label": "Promosi Produk Fisik / Digital / Hampers",
        "default_theme": "terracotta_warm",
        "voice_id": "id-ID-GadisNeural",
        "voice_rate": "+6%",
        "audio_profile": dict(_PROFILE_UPBEAT_FEMALE),
        "story_mood": "warm_home",
        "ambient_sound": "modern_upbeat.wav",
        "preferred_illustrations": ["mobile_showcase", "delivery_motion", "busy_workspace"],
        "style_instruction": (
            "Fokus pada manfaat nyata produk, visual showcase produk cutout yang menonjol, "
            "pengalaman pembeli, bukti sosial, dan ajakan checkout tanpa terkesan memaksa."
        ),
        "default_hashtags": ["#fyp", "#racunbelanja", "#reviewproduk", "#idejualan", "#produklaris", "#umkmindonesia"],
        "accent_color": "#C2410C",
        "is_horror": False,
        "is_story_genre": False,
    },
    "cerita_percintaan": {
        "id": "cerita_percintaan",
        "label": "Cerita Percintaan, LDR & Rindu",
        "default_theme": "warm_story_2d",
        "voice_id": "id-ID-GadisNeural",
        "voice_rate": "-4%",
        "audio_profile": dict(_PROFILE_ROMANTIC_WARM),
        "story_mood": "romantic_sunset",
        "ambient_sound": "romantic_warm.wav",
        "preferred_illustrations": [
            "sunset_silhouette",
            "rainy_window",
            "starry_rooftop",
            "city_walk_night",
            "sunrise_horizon",
        ],
        "style_instruction": (
            "Narasi puitis, lembut, jujur, emosional, dan sangat relatable tentang cinta, LDR, "
            "gengsi, atau pertemuan tak terduga. Gunakan kalimat pendek, tanda koma untuk jeda napas, "
            "dan elipsis (...) sebelum bagian yang paling mengharukan."
        ),
        "default_hashtags": ["#fyp", "#ceritacinta", "#storytelling", "#galau", "#ldr", "#hubungansehat"],
        "accent_color": "#FB923C",
        "is_horror": False,
        "is_story_genre": True,
    },
    "cerita_keluarga": {
        "id": "cerita_keluarga",
        "label": "Cerita Keluarga, Orang Tua & Rindu Rumah",
        "default_theme": "terracotta_warm",
        "voice_id": "id-ID-GadisNeural",
        "voice_rate": "-4%",
        "audio_profile": dict(_PROFILE_ROMANTIC_WARM),
        "story_mood": "warm_home",
        "ambient_sound": "romantic_warm.wav",
        "preferred_illustrations": [
            "warm_family_home",
            "rainy_window",
            "city_walk_night",
            "sunrise_horizon",
        ],
        "style_instruction": (
            "Narasi hangat, tulus, dan penuh rasa syukur tentang perjuangan orang tua, rindu rumah, "
            "atau pengorbanan keluarga. Gunakan kalimat pendek dengan koma & elipsis (...) agar jeda napas terasa alami."
        ),
        "default_hashtags": ["#fyp", "#ceritakeluarga", "#rindurumah", "#orangtua", "#storytelling", "#refleksidiri"],
        "accent_color": "#F59E0B",
        "is_horror": False,
        "is_story_genre": True,
    },
    "cerita_kehidupan": {
        "id": "cerita_kehidupan",
        "label": "Cerita Kehidupan, Perjuangan & Bangkit",
        "default_theme": "midnight_gold",
        "voice_id": "id-ID-ArdiNeural",
        "voice_rate": "-3%",
        "audio_profile": dict(_PROFILE_REFLECTIVE_MALE),
        "story_mood": "rainy_melancholy",
        "ambient_sound": "melancholy_rain.wav",
        "preferred_illustrations": [
            "city_walk_night",
            "rainy_window",
            "starry_rooftop",
            "sunrise_horizon",
        ],
        "style_instruction": (
            "Narasi reflektif tentang merintis dari nol, menghadapi kegagalan, lelah yang tidak "
            "terlihat orang lain, lalu perlahan bangkit. Sisipkan koma dan elipsis (...) untuk ritme jeda tenang."
        ),
        "default_hashtags": ["#fyp", "#ceritakehidupan", "#perjuangan", "#selfimprovement", "#buildinpublic", "#storytelling"],
        "accent_color": "#F59E0B",
        "is_horror": False,
        "is_story_genre": True,
    },
    "cerita_horor": {
        "id": "cerita_horor",
        "label": "Cerita Horor Atmosferik & Misteri",
        "default_theme": "warm_story_2d",
        "voice_id": "id-ID-ArdiNeural",
        "voice_rate": "-12%",
        "audio_profile": dict(_PROFILE_HORROR),
        "story_mood": "horror_mist",
        "ambient_sound": "horror_cinematic.wav",
        "preferred_illustrations": ["haunted_house", "dark_corridor", "rainy_window", "night_building"],
        "style_instruction": (
            "Gaya narasi atmosferik, lambat, berat, dan mencekam. Gunakan kalimat-kalimat pendek, "
            "tanda koma untuk ketegangan, dan elipsis (...) tepat sebelum penampakan atau kejutan ganjil."
        ),
        "default_hashtags": ["#fyp", "#ceritahoror", "#hororindonesia", "#kisahmisteri", "#malamjumat", "#storytelling"],
        "accent_color": "#EF4444",
        "is_horror": True,
        "is_story_genre": True,
    },
    "cerita_bebas": {
        "id": "cerita_bebas",
        "label": "Cerita Bebas (Auto-Adaptif)",
        "default_theme": "warm_story_2d",
        "voice_id": "id-ID-ArdiNeural",
        "voice_rate": "-3%",
        "audio_profile": dict(_PROFILE_REFLECTIVE_MALE),
        "story_mood": "rainy_melancholy",
        "ambient_sound": "melancholy_rain.wav",
        "preferred_illustrations": [
            "starry_rooftop",
            "rainy_window",
            "city_walk_night",
            "sunset_silhouette",
            "sunrise_horizon",
        ],
        "style_instruction": (
            "Storytelling sinematik yang menyesuaikan emosi topik bebas (persahabatan, motivasi, "
            "nostalgia, atau refleksi) dengan kalimat pendek, koma, dan elipsis (...) yang ekspresif."
        ),
        "default_hashtags": ["#fyp", "#storytelling", "#ceritapendek", "#animasi2d", "#refleksi", "#kontenkreator"],
        "accent_color": "#FB923C",
        "is_horror": False,
        "is_story_genre": True,
    },
    "tips_umkm": {
        "id": "tips_umkm",
        "label": "Tips Bisnis & Operasional UMKM",
        "default_theme": "terracotta_warm",
        "voice_id": "id-ID-GadisNeural",
        "voice_rate": "+6%",
        "audio_profile": dict(_PROFILE_UPBEAT_FEMALE),
        "story_mood": "warm_home",
        "ambient_sound": "modern_upbeat.wav",
        "preferred_illustrations": ["busy_workspace", "delivery_motion", "mobile_showcase"],
        "style_instruction": (
            "Gaya mentor bisnis ramah dan praktis, membahas kendala nyata UMKM (chat menumpuk, "
            "stok, rekap order, omzet), dengan langkah solutif yang langsung bisa dipraktikkan."
        ),
        "default_hashtags": ["#fyp", "#tipsumkm", "#bisnisrumahan", "#jualanonline", "#strategibisnis", "#umkmindonesia"],
        "accent_color": "#F59E0B",
        "is_horror": False,
        "is_story_genre": False,
    },
    "tips_affiliate": {
        "id": "tips_affiliate",
        "label": "Tips Affiliate Marketing & Konten Komisi",
        "default_theme": "midnight_gold",
        "voice_id": "id-ID-GadisNeural",
        "voice_rate": "+6%",
        "audio_profile": dict(_PROFILE_UPBEAT_FEMALE),
        "story_mood": "tech_modern",
        "ambient_sound": "modern_upbeat.wav",
        "preferred_illustrations": ["mobile_showcase", "creator_desk", "delivery_motion"],
        "style_instruction": (
            "Energik dan taktis ala affiliator sukses, bahas hook 3 detik pertama, cara pilih "
            "produk winning, cara sisip keranjang kuning/link bio, dan strategi konsistensi komisi."
        ),
        "default_hashtags": ["#fyp", "#affiliateindonesia", "#tipsaffiliate", "#cuanonline", "#tiktokaffiliate", "#kontenkreator"],
        "accent_color": "#F59E0B",
        "is_horror": False,
        "is_story_genre": False,
    },
    "tips_antigravity": {
        "id": "tips_antigravity",
        "label": "Tips Antigravity IDE & Agentic Workflow",
        "default_theme": "neon_pulse",
        "voice_id": "id-ID-ArdiNeural",
        "voice_rate": "+6%",
        "audio_profile": dict(_PROFILE_UPBEAT_MALE),
        "story_mood": "tech_modern",
        "ambient_sound": "modern_upbeat.wav",
        "preferred_illustrations": ["creator_desk", "busy_workspace", "mobile_showcase"],
        "style_instruction": (
            "Gaya tech creator modern dan tajam, menonjolkan workflow coding otonom, subagent, "
            "otomasi terminal/IDE di Antigravity, efisiensi developer, dan demo hasil nyata."
        ),
        "default_hashtags": ["#fyp", "#antigravity", "#aicoding", "#developerindonesia", "#codingtips", "#techcreator"],
        "accent_color": "#22D3EE",
        "is_horror": False,
        "is_story_genre": False,
    },
    "tips_claude": {
        "id": "tips_claude",
        "label": "Tips Claude AI & Prompt Engineering",
        "default_theme": "neon_pulse",
        "voice_id": "id-ID-ArdiNeural",
        "voice_rate": "+6%",
        "audio_profile": dict(_PROFILE_UPBEAT_MALE),
        "story_mood": "tech_modern",
        "ambient_sound": "modern_upbeat.wav",
        "preferred_illustrations": ["creator_desk", "busy_workspace", "mobile_showcase"],
        "style_instruction": (
            "Gaya tech creator & AI practitioner, membahas teknik prompt terstruktur, coding "
            "workflow dengan Claude Code/Artifacts, dan cara menghindari output AI yang generik."
        ),
        "default_hashtags": ["#fyp", "#claudeai", "#promptengineering", "#aitips", "#codingindonesia", "#produktivitas"],
        "accent_color": "#A3E635",
        "is_horror": False,
        "is_story_genre": False,
    },
    "tips_antar_pria": {
        "id": "tips_antar_pria",
        "label": "Obrolan & Tips Antar Pria (Brotherhood)",
        "default_theme": "midnight_gold",
        "voice_id": "id-ID-ArdiNeural",
        "voice_rate": "-3%",
        "audio_profile": dict(_PROFILE_REFLECTIVE_MALE),
        "story_mood": "rainy_melancholy",
        "ambient_sound": "melancholy_rain.wav",
        "preferred_illustrations": ["city_walk_night", "starry_rooftop", "creator_desk"],
        "style_instruction": (
            "Gaya obrolan jujur antar pria dewasa yang tenang, reflektif, tidak menggurui, "
            "membahas mindset, disiplin, keuangan, atau komunikasi dengan kalimat pendek dan jeda alami."
        ),
        "default_hashtags": ["#fyp", "#obrolanpria", "#selfimprovement", "#mindsetpria", "#tipsdewasa", "#storytelling"],
        "accent_color": "#F59E0B",
        "is_horror": False,
        "is_story_genre": True,
    },
    "tips_antar_wanita": {
        "id": "tips_antar_wanita",
        "label": "Obrolan & Tips Antar Wanita (Bestie Talk)",
        "default_theme": "terracotta_warm",
        "voice_id": "id-ID-GadisNeural",
        "voice_rate": "-2%",
        "audio_profile": {
            "voice": "id-ID-GadisNeural",
            "voxcpm2_design": "A gentle, expressive young Indonesian woman voice, warm empathetic storytelling tone",
            "f5_ref": "romantic_warm",
            "rate": "-2%",
            "pitch": "+1Hz",
            "pause_comma_ms": 280,
            "pause_period_ms": 600,
            "pause_ellipsis_ms": 900,
            "ambience_track": "romantic_warm.wav",
        },
        "story_mood": "warm_home",
        "ambient_sound": "romantic_warm.wav",
        "preferred_illustrations": ["rainy_window", "warm_family_home", "sunset_silhouette"],
        "style_instruction": (
            "Gaya obrolan hangat, empatik, jujur ala sesama wanita/bestie, relatable tentang "
            "karier, self-care, batasan diri, atau keseimbangan hidup dengan nada menenangkan."
        ),
        "default_hashtags": ["#fyp", "#curhatwanita", "#selflove", "#tipswanita", "#mindsetpositif", "#bestietalk"],
        "accent_color": "#FB923C",
        "is_horror": False,
        "is_story_genre": True,
    },
    "tips_cinta": {
        "id": "tips_cinta",
        "label": "Tips Hubungan & Percintaan (Relationship)",
        "default_theme": "warm_story_2d",
        "voice_id": "id-ID-GadisNeural",
        "voice_rate": "-4%",
        "audio_profile": dict(_PROFILE_ROMANTIC_WARM),
        "story_mood": "romantic_sunset",
        "ambient_sound": "romantic_warm.wav",
        "preferred_illustrations": ["sunset_silhouette", "rainy_window", "starry_rooftop"],
        "style_instruction": (
            "Gaya reflektif, emosional, hangat, dan menyentuh hati tentang dinamika pasangan, "
            "komunikasi sehat, red flag vs green flag, serta cara menjaga kepercayaan."
        ),
        "default_hashtags": ["#fyp", "#tipscinta", "#relationshipindonesia", "#hubungansehat", "#curhatmalam", "#storytelling"],
        "accent_color": "#FB7185",
        "is_horror": False,
        "is_story_genre": True,
    },
}


def get_niche_preset(niche_id: str) -> NichePreset:
    return NICHE_PRESETS.get(niche_id, NICHE_PRESETS["umum"])
