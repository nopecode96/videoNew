#!/usr/bin/env python3
"""
00_fetch_trends.py
Universal Multi-Format & Multi-Niche content researcher and storyboard generator.
Supports --mode (promosi|storytelling), --niche (11 presets), --format (tiktok|youtube),
--ref / --url (website or TikTok public oEmbed/metadata), and --topic.
Uses Gemini (model from GEMINI_MODEL, default gemini-3.8-flash) Structured JSON Output when GEMINI_API_KEY is available, with
automatic fallback to the local Creative Angle Matrix.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import math
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, unquote, urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from PIL import Image

try:
    from pipeline.niche_presets import NICHE_IDS, get_niche_preset
    from pipeline.svg_art_director import (
        LAYOUT_VARIANTS,
        MOTION_PRIMITIVES,
        PROMO_LAYOUTS,
        choose_non_repeating_layouts,
        choose_non_repeating_promo_layouts,
        gather_realtime_trends,
        generate_procedural_scene_svg,
        sanitize_custom_svg,
    )
    from pipeline.content_filters import (
        BRAND_SENTINEL,
        CONTENT_TYPES,
        VOICE_GENDERS,
        apply_filters_to_storyboard,
        finalize_brand,
    )
except ImportError:
    from niche_presets import NICHE_IDS, get_niche_preset
    from svg_art_director import (
        LAYOUT_VARIANTS,
        MOTION_PRIMITIVES,
        PROMO_LAYOUTS,
        choose_non_repeating_layouts,
        choose_non_repeating_promo_layouts,
        gather_realtime_trends,
        generate_procedural_scene_svg,
        sanitize_custom_svg,
    )
    from content_filters import (
        BRAND_SENTINEL,
        CONTENT_TYPES,
        VOICE_GENDERS,
        apply_filters_to_storyboard,
        finalize_brand,
    )

ROOT_DIR = Path(__file__).resolve().parent.parent
TRENDS_DIR = ROOT_DIR / "01_trends"
SCRIPTS_DIR = ROOT_DIR / "02_scripts"
ASSETS_DIR = ROOT_DIR / "03_assets"
COMIC_PANELS_DIR = ASSETS_DIR / "comic_panels"
COMIC_META_FILE = ASSETS_DIR / "comic_meta.json"
HISTORY_FILE = TRENDS_DIR / "history.json"

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models/"
# Model names are configurable via .env so a renamed/retired model never breaks the pipeline:
#   GEMINI_MODEL=gemini-3.8-flash
#   GEMINI_FALLBACK_MODELS=gemini-2.5-flash,gemini-2.0-flash
DEFAULT_GEMINI_MODEL = "gemini-3.8-flash"
DEFAULT_GEMINI_FALLBACK_MODELS = ("gemini-2.5-flash", "gemini-2.0-flash")
# Comic recap: how many story panels go into one video (spread across the whole episode)
COMIC_PANEL_LIMITS = {"tiktok": 10, "youtube": 12}
VALID_SCENE_TYPES = (
    "comic_motion",
    "generative_art",
    "dynamic_ad",
    "kinetic_hook",
    "story_2d",
    "product_hero",
    "chat_sim",
    "device_mockup",
    "split_compare",
    "stat_chart",
)
VALID_CAMERA_FOCUSES = ("zoom_face", "pan_down", "zoom_out", "dramatic_shake")
VALID_COMIC_AMBIENCES = ("romantic_warm.wav", "melancholy_rain.wav", "horror_cinematic.wav")
VALID_SFX = ("whoosh", "pop", "ding")
VALID_THEMES = (
    "midnight_gold",
    "warm_story_2d",
    "clean_saas_light",
    "neon_pulse",
    "terracotta_warm",
)
VALID_VOICES = ("id-ID-ArdiNeural", "id-ID-GadisNeural")
VALID_ILLUSTRATIONS = (
    "sunset_silhouette",
    "rainy_window",
    "warm_family_home",
    "starry_rooftop",
    "city_walk_night",
    "sunrise_horizon",
    "haunted_house",
    "dark_corridor",
    "night_building",
    "busy_workspace",
    "creator_desk",
    "delivery_motion",
    "mobile_showcase",
)
VALID_CAMERA_MOTIONS = (
    "slow_dolly_in",
    "pan_across",
    "gentle_float",
    "zoom_in",
    "zoom_out",
    "pan_left",
    "pan_right",
)
VALID_STORY_MOODS = (
    "romantic_sunset",
    "warm_home",
    "rainy_melancholy",
    "sunrise_hope",
    "horror_mist",
    "tech_modern",
)
VALID_AMBIENTS = (
    "romantic_warm.wav",
    "horror_cinematic.wav",
    "melancholy_rain.wav",
    "modern_upbeat.wav",
    "rain_night",
    "warm_ambience",
    "horror_drone",
    "none",
)
VALID_FORMATS = ("tiktok", "youtube")
VALID_MODES = ("promosi", "storytelling", "comic_story")

def gemini_model_candidates() -> list[str]:
    """Primary model from GEMINI_MODEL, then GEMINI_FALLBACK_MODELS (comma separated), de-duplicated."""
    primary = os.getenv("GEMINI_MODEL", "").strip() or DEFAULT_GEMINI_MODEL
    raw_fallbacks = os.getenv("GEMINI_FALLBACK_MODELS", "")
    fallbacks = [m.strip() for m in raw_fallbacks.split(",") if m.strip()] or list(DEFAULT_GEMINI_FALLBACK_MODELS)
    out: list[str] = []
    for model in [primary, *fallbacks]:
        if model not in out:
            out.append(model)
    return out


def gemini_endpoint(model: str) -> str:
    return f"{GEMINI_API_BASE}{model}:generateContent"


def post_gemini(payload: dict, api_key: str, timeout: int = 35) -> tuple[dict, str]:
    """
    POST a generateContent payload, trying each configured model in order.
    404 (model not found), a persistent 429 (free-tier quota for that model) or a persistent 500/503
    (model overloaded) moves on to the next model; any other error is raised so the caller can use its local fallback.
    Returns (response_json, model_used).
    """
    last_error = "no Gemini model configured"
    for model in gemini_model_candidates():
        resp = None
        for attempt in range(2):
            resp = requests.post(
                gemini_endpoint(model),
                headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
                json=payload,
                timeout=timeout,
            )
            if resp.status_code == 200:
                return resp.json(), model
            if resp.status_code in (429, 503) and attempt == 0:
                time.sleep(2.0)
                continue
            break
        assert resp is not None
        last_error = f"{model}: HTTP {resp.status_code}: {resp.text[:200]}"
        if resp.status_code in (404, 429, 500, 503):
            print(f"[00_fetch_trends] Gemini model '{model}' tidak tersedia/limit ({resp.status_code}); coba model berikutnya.")
            continue
        raise RuntimeError(last_error)
    raise RuntimeError(last_error)


def comic_panel_limit(video_format: str, available: int) -> int:
    return max(0, min(available, COMIC_PANEL_LIMITS.get(video_format, 10)))


USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/128.0.0.0 Safari/537.36"
)


def clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()


def sanitize_ref_url(raw_ref: str) -> str:
    """Unwrap accidental markdown link format [url](url) if passed."""
    ref = (raw_ref or "").strip()
    md_match = re.match(r"^\[[^\]]+\]\((https?://[^)]+)\)$", ref)
    if md_match:
        return md_match.group(1).strip()
    return ref


def extract_domain(url: str) -> str:
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    return host or "etalase.online"


def short_phrase(text: str, max_words: int = 8, fallback: str = "") -> str:
    words = clean_text(text).split()
    if not words:
        return fallback
    if len(words) <= max_words:
        return " ".join(words)
    clipped = words[:max_words]
    trailing_stops = {"di", "ke", "dari", "dan", "yang", "untuk", "pada", "setiap", "saat", "dengan", "di"}
    while len(clipped) > 3 and clipped[-1].lower().strip(",.?!:") in trailing_stops:
        clipped.pop()
    return " ".join(clipped)


def scrape_tiktok_ref(url: str) -> dict:
    """Extract public caption/title/author from TikTok oEmbed API for hook inspiration."""
    oembed_url = "https://www.tiktok.com/oembed"
    title = ""
    author = ""
    thumb = ""
    try:
        resp = requests.get(oembed_url, params={"url": url}, timeout=15)
        if resp.status_code == 200:
            data = resp.json()
            title = clean_text(data.get("title", ""))
            author = clean_text(data.get("author_name", ""))
            thumb = clean_text(data.get("thumbnail_url", ""))
    except Exception:
        pass

    return {
        "source_url": url,
        "ref_kind": "tiktok",
        "brand_name": author or "tiktok.com",
        "title": title or "Inspirasi Video TikTok",
        "meta_description": title,
        "h1": [title] if title else [],
        "h2": [],
        "h3": [],
        "pain_points": [title] if title else [],
        "features": [],
        "paragraphs": [title] if title else [],
        "candidate_images": [thumb] if thumb else [],
        "scraped_at": datetime.now(timezone.utc).isoformat(),
    }


def scrape_shopee_ref(url: str) -> dict:
    """
    100% free Shopee/marketplace URL parser (Rp 0):
    - Resolves short affiliate redirects (shp.ee / s.shopee.co.id) if reachable
    - Extracts clean product name from URL slug (<Name>-i.<shop>.<item>)
    - Resolves image_ids query hashes directly to Shopee public CDN URLs
    """
    resolved_url = url
    parsed_init = urlparse(url)
    if any(short_h in parsed_init.netloc.lower() for short_h in ("shp.ee", "s.shopee.")):
        try:
            r = requests.get(
                url, headers={"User-Agent": USER_AGENT}, allow_redirects=True, timeout=10
            )
            if r.url:
                resolved_url = r.url
        except Exception:
            pass

    parsed = urlparse(resolved_url)
    raw_path = unquote(parsed.path or "").strip("/")
    # Strip "-i.<shop_id>.<item_id>" or "product/<shop_id>/<item_id>"
    slug = re.sub(r"-i\.\d+\.\d+$", "", raw_path)
    slug = re.sub(r"^product/\d+/\d+$", "", slug)
    slug = re.sub(r"[-_/]+", " ", slug).strip()
    product_title = clean_text(slug) or "Produk Pilihan Shopee"

    qs = parse_qs(parsed.query or "")
    candidate_images: list[str] = []
    for key in ("image_ids", "image_id", "img"):
        for raw_val in qs.get(key, []):
            for img_id in re.split(r"[,;\s]+", raw_val.strip()):
                img_id = img_id.strip()
                if re.match(r"^[A-Za-z0-9_-]{16,64}$", img_id):
                    cdn_url = f"https://down-id.img.susercontent.com/file/{img_id}"
                    if cdn_url not in candidate_images:
                        candidate_images.append(cdn_url)

    first_word = product_title.split()[0] if product_title.split() else "Pilihan"
    brand_label = f"{first_word} • Affiliate" if len(first_word) >= 3 else "Rekomendasi Affiliate"

    return {
        "source_url": resolved_url,
        "ref_kind": "marketplace",
        "brand_name": brand_label,
        "title": product_title,
        "meta_description": f"Review & promo {product_title}",
        "h1": [product_title],
        "h2": [],
        "h3": [],
        "pain_points": [
            f"Sering bingung cari {short_phrase(product_title, 4)} yang awet & worth it?"
        ],
        "features": [
            f"Desain praktis & standout ({short_phrase(product_title, 4)})",
            "Nyaman dipakai harian maupun traveling",
            "Banyak diminati & cocok buat kado atau koleksi pribadi",
        ],
        "paragraphs": [f"Rekomendasi produk populer: {product_title}"],
        "candidate_images": candidate_images,
        "scraped_at": datetime.now(timezone.utc).isoformat(),
    }


def scrape_url(url: str) -> dict:
    """Fetch and parse website, TikTok, or Shopee marketplace reference URL."""
    url = sanitize_ref_url(url)
    host = extract_domain(url)
    if "tiktok.com" in host:
        return scrape_tiktok_ref(url)
    if any(mkt in host for mkt in ("shopee.", "shp.ee", "tokopedia.com", "lazada.", "blibli.")):
        return scrape_shopee_ref(url)

    resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=20)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    # Collect candidate hero/product images BEFORE decomposing tags
    candidate_images: list[str] = []
    for meta_prop in ("og:image", "twitter:image"):
        m = soup.find("meta", attrs={"property": meta_prop}) or soup.find(
            "meta", attrs={"name": meta_prop}
        )
        if m and m.get("content"):
            img_url = urljoin(url, m["content"].strip())
            if img_url not in candidate_images:
                candidate_images.append(img_url)

    for img in soup.find_all("img"):
        src = (img.get("src") or img.get("data-src") or "").strip()
        if not src or src.startswith("data:") or src.lower().endswith(".svg"):
            continue
        low_src = src.lower()
        if any(skip in low_src for skip in ("icon", "logo", "avatar", "favicon", "badge")):
            continue
        full_src = urljoin(url, src)
        if full_src not in candidate_images:
            candidate_images.append(full_src)
        if len(candidate_images) >= 8:
            break

    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()

    title = clean_text(soup.title.string if soup.title and soup.title.string else "")
    meta_desc = ""
    meta_tag = soup.find("meta", attrs={"name": "description"}) or soup.find(
        "meta", attrs={"property": "og:description"}
    )
    if meta_tag and meta_tag.get("content"):
        meta_desc = clean_text(meta_tag["content"])

    h1_list = [clean_text(h.get_text(" ")) for h in soup.find_all("h1") if clean_text(h.get_text(" "))]
    h2_list = [clean_text(h.get_text(" ")) for h in soup.find_all("h2") if clean_text(h.get_text(" "))]
    h3_list = [clean_text(h.get_text(" ")) for h in soup.find_all("h3") if clean_text(h.get_text(" "))]
    paragraphs = [
        clean_text(p.get_text(" "))
        for p in soup.find_all("p")
        if 20 <= len(clean_text(p.get_text(" "))) <= 240
    ]
    list_items = [
        clean_text(li.get_text(" "))
        for li in soup.find_all("li")
        if 8 <= len(clean_text(li.get_text(" "))) <= 140
    ]

    pain_keywords = (
        "ribet", "susah", "lama", "manual", "hilang", "bingung", "numpuk",
        "telat", "kelabakan", "berantakan", "pusing", "chat", "rekap", "salah"
    )
    pain_points: list[str] = []
    features: list[str] = []
    for item in h2_list + h3_list + list_items + paragraphs:
        low = item.lower()
        if any(k in low for k in pain_keywords) and len(pain_points) < 6:
            if item not in pain_points:
                pain_points.append(item)
        elif len(features) < 10:
            if item not in features and item not in h1_list:
                features.append(item)

    return {
        "source_url": url,
        "ref_kind": "website",
        "brand_name": host,
        "title": title or (h1_list[0] if h1_list else host),
        "meta_description": meta_desc,
        "h1": h1_list[:3],
        "h2": h2_list[:8],
        "h3": h3_list[:10],
        "pain_points": pain_points[:6],
        "features": features[:10],
        "paragraphs": paragraphs[:10],
        "candidate_images": candidate_images,
        "scraped_at": datetime.now(timezone.utc).isoformat(),
    }


def build_social_metadata(trend: dict, niche: str, video_format: str, topic: str | None) -> dict:
    """Generate platform-ready caption & SEO hashtags locally."""
    preset = get_niche_preset(niche)
    brand = trend.get("brand_name", "etalase.online")
    subject = short_phrase(
        topic or (trend["h1"][0] if trend.get("h1") else trend.get("title", preset["label"])),
        6,
        preset["label"],
    )

    if niche == "cerita_horor":
        hook = f"Jam 12 malam jangan pernah buka pintu kalau dengar suara ini... ({subject})"[:120]
        body = (
            "Cerita ini terdengar sepele di awal, tapi makin malam justru makin banyak hal ganjil yang muncul. "
            "Menurut kamu, kalau ada di posisi itu bakal tetap lanjut atau langsung putar balik?"
        )
        cta = "Tulis pengalaman paling merinding kamu di kolom komentar, jangan lupa save!"
        seo = [
            "cerita horor indonesia terbaru",
            "kisah misteri malam jumat",
            "cerita seram bikin merinding",
            "horror storytelling indonesia",
        ]
    elif niche == "cerita_percintaan":
        hook = f"{subject} — kadang yang paling sakit bukan berpisah, tapi sama-sama diam."[:120]
        body = (
            "Pernah nggak sih merasa sama-sama peduli, tapi terlalu tinggi ego buat menyapa duluan? "
            "Lewat cerita singkat ini, semoga kamu nggak menunda pesan yang seharusnya dikirim malam ini."
        )
        cta = "Tag atau komen inisial orang yang langsung terlintas di pikiranmu!"
        seo = [
            "cerita cinta bikin baper",
            "storytelling ldr rindu",
            "kisah cinta gengsi menyapa",
            "animasi 2d cerita romantis",
        ]
    elif niche == "cerita_keluarga":
        hook = f"Di balik lelah kita hari ini, ada doa keluarga yang diam-diam menguatkan ({subject})."[:120]
        body = (
            "Sering kali kita sibuk mengejar mimpi sampai lupa menanyakan kabar orang rumah. "
            "Luangkan satu menit buat ingat lagi suara dan pelukan hangat yang selalu menunggu kita pulang."
        )
        cta = "Komen satu kata buat orang tuamu hari ini, lalu hubungi mereka ya!"
        seo = [
            "cerita keluarga menyentuh hati",
            "kisah rindu rumah orang tua",
            "animasi 2d kisah keluarga",
            "cerita perjuangan ayah ibu",
        ]
    elif niche in ("cerita_kehidupan", "cerita_bebas"):
        hook = f"{subject} — pelan-pelan nggak apa-apa, yang penting jangan berhenti melangkah."[:120]
        body = (
            "Nggak semua malam sepi berarti kamu tertinggal; kadang itu cuma fase sebelum pagi benar-benar tiba. "
            "Cerita pendek ini buat kamu yang lagi berjuang diam-diam dari nol."
        )
        cta = "Save video ini buat pengingat di hari beratmu, dan komen 'SEMANGAT'!"
        seo = [
            "cerita kehidupan inspiratif",
            "animasi 2d motivasi hidup",
            "refleksi diri perjuangan dari nol",
            "short film animasi indonesia",
        ]
    elif trend.get("ref_kind") == "marketplace" or niche in ("tips_affiliate", "promosi_product"):
        hook = f"Baru tau ada {subject} sepraktis ini — bikin liburan makin santai!"[:120]
        body = (
            f"Banyak yang cari {subject} karena tampilannya estetik sekaligus fungsional untuk harian maupun traveling. "
            f"Kalau kamu butuh rekomendasi produk viral yang beneran kepake, langsung cek detailnya di link ya."
        )
        cta = "Cek keranjang atau klik link di bio sebelum promo berakhir, komen 'LINK' kalau butuh!"
        seo = [
            f"review {subject.lower()}",
            f"rekomendasi {subject.lower()} shopee",
            "shopee haul viral indonesia",
            "rekomendasi produk affiliate terbaik",
        ]
    elif niche in ("tips_antigravity", "tips_claude"):
        tool_name = "Antigravity" if niche == "tips_antigravity" else "Claude"
        hook = f"Cara bikin {tool_name} kerja 10x lebih rapi buat project coding kamu!"[:120]
        body = (
            f"Banyak developer masih pakai {tool_name} cuma buat tanya-tanya dasar. "
            "Padahal kalau alur instruksi dan strukturnya tepat, tugas repetitif bisa selesai jauh lebih cepat tanpa drama."
        )
        cta = (
            "Mau dibikinin template workflow-nya? Komen 'AI' dan cek video lengkapnya!"
            if video_format == "youtube"
            else "Save video ini biar nggak lupa, dan komen 'AI' kalau mau part 2!"
        )
        seo = [
            f"tutorial {tool_name.lower()} bahasa indonesia",
            "tips ai coding produktif",
            "workflow developer pakai ai",
            "cara prompt ai untuk coding",
        ]
    elif niche in ("tips_antar_pria", "tips_antar_wanita", "tips_cinta"):
        hook = f"Hal yang jarang dibahas soal {subject.lower()}, tapi diam-diam paling nentuin..."[:120]
        body = (
            "Kadang yang bikin capek bukan masalahnya, tapi ekspektasi yang nggak pernah dikomunikasikan dengan jujur. "
            "Pelan-pelan belajar jaga ketenangan dan pilih hal yang memang sehat buat jangka panjang."
        )
        cta = "Setuju nggak? Ceritain pendapatmu di komentar dan share ke orang terdekat!"
        seo = [
            f"obrolan {niche.replace('_', ' ')}",
            "tips komunikasi hubungan sehat",
            "refleksi diri dewasa indonesia",
            "nasihat hubungan bermakna",
        ]
    else:
        hook = f"Masih kewalahan ngurus {subject} manual? Coba ubah alurnya mulai hari ini!"[:120]
        body = (
            f"Banyak pelaku usaha soal {subject} udah punya produk bagus, tapi masih habis energi di proses yang berulang. "
            f"Dengan tampilan rapi di {brand}, calon pembeli bisa langsung lihat detail dan order tanpa nunggu lama."
        )
        cta = (
            f"Cek link lengkap {brand} di deskripsi & subscribe buat tips bisnis praktis lainnya!"
            if video_format == "youtube"
            else f"Cek link di bio buat intip {brand}, atau komen 'MAU' kalau mau dibantu!"
        )
        seo = [
            f"cara promosi {subject.lower()} online",
            "katalog online whatsapp untuk umkm",
            "strategi jualan online laris",
            "rekap orderan otomatis tanpa ribet",
        ]

    return {
        "hook_caption": hook,
        "body_caption": body,
        "cta": cta,
        "hashtags": preset["default_hashtags"][:7],
        "seo_keywords": seo,
    }


def _infer_mood_for_free_story(topic: str) -> tuple[str, str, str]:
    """Auto-infer (story_mood, ambient_sound, voice_id) for cerita_bebas."""
    low = (topic or "").lower()
    if any(k in low for k in ("horor", "hantu", "mistis", "malam", "seram", "kubur")):
        return "horror_mist", "horror_drone", "id-ID-ArdiNeural"
    if any(k in low for k in ("cinta", "rindu", "sayang", "ldr", "mantan", "nikah", "gengsi", "menyapa")):
        return "romantic_sunset", "rain_night", "id-ID-GadisNeural"
    if any(k in low for k in ("ibu", "ayah", "keluarga", "rumah", "pulang", "kampung", "orang tua")):
        return "warm_home", "warm_ambience", "id-ID-GadisNeural"
    if any(k in low for k in ("coding", "ai", "startup", "tech", "aplikasi")):
        return "tech_modern", "warm_ambience", "id-ID-ArdiNeural"
    return "rainy_melancholy", "warm_ambience", "id-ID-ArdiNeural"


def _make_base_scenes(
    trend: dict,
    topic: str | None,
    mode: str,
    niche: str,
    video_format: str,
) -> list[dict]:
    """Generate local Creative Angle Matrix scenes tailored to mode, niche, and format."""
    preset = get_niche_preset(niche)
    brand = trend.get("brand_name", "etalase.online")
    has_url = bool(trend.get("source_url"))
    accent = preset["accent_color"]
    subj = short_phrase(
        topic or (trend["h1"][0] if trend.get("h1") else trend.get("title", preset["label"])),
        10,
        preset["label"],
    )
    feats = trend.get("features") or [
        "Alur kerja jauh lebih ringkas dan rapi",
        "Hemat waktu tanpa tugas berulang",
        "Hasil profesional siap langsung dipakai",
    ]
    illustrations = preset["preferred_illustrations"]

    if niche == "cerita_horor":
        core_scenes = [
            {
                "scene_type": "generative_art",
                "narration": f"Malam itu rumah mendadak membeku. Terdengar {subj.lower()}, berulang lagi.",
                "headline": subj,
                "subheadline": "Kisah mencekam yang selalu berulang di jam yang sama setiap malam.",
                "bullets": ["02:00 WIB", "Lantai Dua"],
                "illustration_variant": "haunted_house",
                "camera_motion": "slow_dolly_in",
                "motion_primitives": ["slow_zoom", "light_flicker"],
                "story_mood": "horror_mist",
                "sfx": "whoosh",
            },
            {
                "scene_type": "generative_art",
                "narration": "Lampu lorong berkedip pelan. Tepat pukul dua pagi, terdengar ketukan pelan di kaca.",
                "headline": "Ketukan Pelan di Balik Kaca Gelap",
                "subheadline": "Padahal di luar jendela lantai dua hanya ada udara kosong.",
                "bullets": ["Tiga Ketukan", "Jendela Gelap"],
                "illustration_variant": "dark_corridor",
                "camera_motion": "slow_dolly_in",
                "motion_primitives": ["handheld_shake", "light_flicker"],
                "story_mood": "horror_mist",
                "sfx": "whoosh",
            },
            {
                "scene_type": "generative_art",
                "narration": "Senter diarahkan ke tangga atas, namun bayangan di balik tirai justru mengetuk lagi.",
                "headline": "Bayangan di Balik Tirai Kamar",
                "subheadline": "Setiap langkah mendekat, suara napas dingin terasa makin jelas.",
                "bullets": ["POV Senter", "Jangan Mendekat"],
                "illustration_variant": "dark_corridor",
                "camera_motion": "pan_left",
                "motion_primitives": ["pan_horizontal", "handheld_shake"],
                "story_mood": "horror_mist",
                "sfx": "pop",
            },
            {
                "scene_type": "generative_art",
                "narration": "Di ambang pintu, cuma tersisa catatan lama dan jejak basah tepat di bawah jendela.",
                "headline": "Jejak Basah di Bawah Jendela",
                "subheadline": "Ternyata kamar lantai dua itu sudah lama dikunci dari luar.",
                "bullets": ["Catatan Lama", "Jejak Aneh"],
                "illustration_variant": "rainy_window",
                "camera_motion": "gentle_float",
                "motion_primitives": ["floating_layers", "slow_zoom"],
                "story_mood": "horror_mist",
                "sfx": "whoosh",
            },
            {
                "scene_type": "generative_art",
                "narration": "Kalau jam dua pagi nanti jendela kamarmu diketuk, jangan pernah menoleh ke luar.",
                "headline": "Jangan Pernah Buka Tirainya",
                "subheadline": "Tulis pengalaman paling merindingmu di kolom komentar!",
                "bullets": ["Kisah Malam", "Part 2"],
                "illustration_variant": "haunted_house",
                "camera_motion": "zoom_out",
                "motion_primitives": ["slow_zoom", "light_flicker"],
                "story_mood": "horror_mist",
                "sfx": "ding",
            },
        ]
    elif niche in ("cerita_percintaan", "tips_cinta"):
        core_scenes = [
            {
                "scene_type": "story_2d",
                "narration": "Ada dua orang yang sama-sama peduli, tapi... selalu kalah oleh gengsi.",
                "headline": subj,
                "subheadline": "Saling menunggu, tapi tak satu pun berani memulai lebih dulu.",
                "bullets": ["Sama-Sama Peduli", "Sama-Sama Diam"],
                "illustration_variant": "sunset_silhouette",
                "camera_motion": "slow_dolly_in",
                "story_mood": "romantic_sunset",
                "sfx": "whoosh",
            },
            {
                "scene_type": "story_2d",
                "narration": "Di balik jendela hujan malam ini, nama itu... masih sering muncul di kepala.",
                "headline": "Rindu yang Disimpan Sendiri",
                "subheadline": "Cuma berani lihat status, lalu menutup layar sebelum mengetik.",
                "bullets": ["Hujan Malam", "Pesan Tak Terkirim"],
                "illustration_variant": "rainy_window",
                "camera_motion": "gentle_float",
                "story_mood": "rainy_melancholy",
                "sfx": "whoosh",
            },
            {
                "scene_type": "story_2d",
                "narration": "Di bawah langit berbintang, mereka menatap waktu yang sama. Namun tetap membisu.",
                "headline": "Menatap Langit yang Sama",
                "subheadline": "Kadang jarak bukan soal kilometer, melainkan keberanian menyapa.",
                "bullets": ["Langit Berbintang", "Harapan Diam-Diam"],
                "illustration_variant": "starry_rooftop",
                "camera_motion": "pan_across",
                "story_mood": "romantic_sunset",
                "sfx": "pop",
            },
            {
                "scene_type": "story_2d",
                "narration": "Sepanjang langkah pulang malam itu, penyesalan pelan-pelan terasa... saat semuanya menjauh.",
                "headline": "Jangan Tunggu Sampai Terbiasa Tanpa Kabar",
                "subheadline": "Karena diam terlalu lama bisa membuat dua hati benar-benar asing.",
                "bullets": ["Jangan Terlambat", "Turunkan Ego"],
                "illustration_variant": "city_walk_night",
                "camera_motion": "pan_across",
                "story_mood": "rainy_melancholy",
                "sfx": "whoosh",
            },
            {
                "scene_type": "story_2d",
                "narration": "Jika satu sapaan bisa membuka pagi baru... kirimkan pesan itu, malam ini.",
                "headline": "Satu Sapaan Bisa Mengubah Segalanya",
                "subheadline": "Coba sapa dia duluan sebelum benar-benar kehilangan.",
                "bullets": ["Sapa Duluan", "Simpan & Bagikan"],
                "illustration_variant": "sunrise_horizon",
                "camera_motion": "zoom_out",
                "story_mood": "sunrise_hope",
                "sfx": "ding",
            },
        ]
    elif niche == "cerita_keluarga":
        core_scenes = [
            {
                "scene_type": "story_2d",
                "narration": "Di balik sibuknya hari di perantauan, ada rumah... yang selalu menunggu.",
                "headline": subj,
                "subheadline": "Meja makan sederhana yang menyimpan ribuan doa setiap malam.",
                "bullets": ["Rindu Rumah", "Kehangatan Keluarga"],
                "illustration_variant": "warm_family_home",
                "camera_motion": "slow_dolly_in",
                "story_mood": "warm_home",
                "sfx": "whoosh",
            },
            {
                "scene_type": "story_2d",
                "narration": "Saat hujan turun di kota lain, ingatan selalu pulang... ke suara ibu dan ayah.",
                "headline": "Ingatan yang Selalu Pulang",
                "subheadline": "Pertanyaan singkat 'sudah makan belum' ternyata paling kita rindukan.",
                "bullets": ["Hujan & Rindu", "Pesan Orang Tua"],
                "illustration_variant": "rainy_window",
                "camera_motion": "gentle_float",
                "story_mood": "rainy_melancholy",
                "sfx": "whoosh",
            },
            {
                "scene_type": "story_2d",
                "narration": "Mereka menua dalam diam, sambil terus mendoakan langkah kita dari jauh.",
                "headline": "Lelah yang Tak Pernah Diceritakan",
                "subheadline": "Selalu bilang 'di rumah baik-baik saja' agar kita tenang bekerja.",
                "bullets": ["Doa Tanpa Suara", "Pengorbanan Tulus"],
                "illustration_variant": "city_walk_night",
                "camera_motion": "pan_across",
                "story_mood": "warm_home",
                "sfx": "pop",
            },
            {
                "scene_type": "story_2d",
                "narration": "Sesibuk apa pun hari ini, sempatkan menelepon rumah... walau cuma sebentar.",
                "headline": "Hubungi Rumah Hari Ini",
                "subheadline": "Suaramu mungkin adalah pagi terindah yang mereka tunggu.",
                "bullets": ["Kabar Singkat", "Cinta Keluarga"],
                "illustration_variant": "sunrise_horizon",
                "camera_motion": "zoom_out",
                "story_mood": "sunrise_hope",
                "sfx": "ding",
            },
        ]
    elif niche in ("cerita_kehidupan", "cerita_bebas") or (
        mode == "storytelling" and niche not in ("tips_antigravity", "tips_claude", "promosi_website", "promosi_product")
    ):
        inferred_mood, _, _ = _infer_mood_for_free_story(topic or subj)
        core_scenes = [
            {
                "scene_type": "story_2d",
                "narration": "Tak ada yang melihat proses sunyi, saat kita mulai merintis... dari nol.",
                "headline": subj,
                "subheadline": "Setiap langkah kecil di malam sepi sedang membentuk versi terbaikmu.",
                "bullets": ["Proses Sunyi", "Mulai dari Nol"],
                "illustration_variant": "city_walk_night",
                "camera_motion": "pan_across",
                "story_mood": inferred_mood,
                "sfx": "whoosh",
            },
            {
                "scene_type": "story_2d",
                "narration": "Ada malam ketika rencana gagal, dan rasa ragu datang bersamaan.",
                "headline": "Saat Lelah Menumpuk Diam-Diam",
                "subheadline": "Menatap jendela hujan sambil bertanya apakah semua ini akan berhasil.",
                "bullets": ["Fase Ragu", "Tetap Bertahan"],
                "illustration_variant": "rainy_window",
                "camera_motion": "slow_dolly_in",
                "story_mood": "rainy_melancholy",
                "sfx": "whoosh",
            },
            {
                "scene_type": "story_2d",
                "narration": "Di bawah langit malam, satu keputusan kecil lahir... untuk tidak menyerah.",
                "headline": "Menemukan Alasan untuk Bangkit",
                "subheadline": "Pelan-pelan menata ulang langkah tanpa membandingkan diri dengan orang lain.",
                "bullets": ["Satu Langkah Lagi", "Fokus Konsisten"],
                "illustration_variant": "starry_rooftop",
                "camera_motion": "gentle_float",
                "story_mood": "romantic_sunset" if inferred_mood == "romantic_sunset" else "warm_home",
                "sfx": "pop",
            },
            {
                "scene_type": "story_2d",
                "narration": "Dan pagi akhirnya tiba, bagi mereka yang bertahan melewati gelapnya malam.",
                "headline": "Pagi Baru Selalu Menunggu",
                "subheadline": "Terus melangkah, waktumu untuk bersinar sedang mendekat.",
                "bullets": ["Titik Balik", "Harapan Baru"],
                "illustration_variant": "sunrise_horizon",
                "camera_motion": "zoom_out",
                "story_mood": "sunrise_hope",
                "sfx": "ding",
            },
        ]
    else:
        feat_1 = short_phrase(feats[0], 12, "Tampilan rapi dan mudah dipahami")
        feat_2 = short_phrase(feats[1] if len(feats) > 1 else feats[0], 12, "Proses lebih cepat dan otomatis")
        feat_3 = short_phrase(feats[2] if len(feats) > 2 else feats[0], 12, "Siap dipakai kapan saja")

        is_marketplace = trend.get("ref_kind") == "marketplace" or niche in ("promosi_product", "tips_affiliate")
        price_label = clean_text(str(trend.get("price_label", "")))
        promo_badge = clean_text(str(trend.get("promo_badge", "")))

        if is_marketplace:
            price_clause = f" cuma {price_label}" if price_label else ""
            promo_pill = promo_badge or "Rekomendasi Viral"
            core_scenes = [
                {
                    "scene_type": "dynamic_ad",
                    "promo_layout": "poster_depth_hero",
                    "narration": f"Baru tau ada {subj} secakep ini? Pantesan langsung jadi rebutan!",
                    "headline": subj,
                    "subheadline": promo_badge or "Praktis, estetik, dan fungsional banget.",
                    "bullets": [promo_pill, price_label or "Pilihan Favorit"],
                    "illustration_variant": illustrations[0],
                    "camera_motion": "zoom_in",
                    "sfx": "whoosh",
                },
                {
                    "scene_type": "dynamic_ad",
                    "promo_layout": "closeup_zoom_callout",
                    "focus_region": "lower",
                    "narration": f"Lihat deh detail {subj} ini. {feat_1}.",
                    "headline": feat_1,
                    "subheadline": feat_2,
                    "bullets": [b for b in [price_label, feat_1, feat_2] if b][:3],
                    "illustration_variant": illustrations[1],
                    "camera_motion": "zoom_in",
                    "sfx": "pop",
                },
                {
                    "scene_type": "dynamic_ad",
                    "promo_layout": "sticker_collage_reel",
                    "narration": f"Nggak heran banyak yang nanya linknya, karena {feat_2}.",
                    "headline": "Kenapa Banyak yang Suka?",
                    "subheadline": feat_2,
                    "bullets": [feat_1, feat_2, feat_3],
                    "illustration_variant": "mobile_showcase",
                    "camera_motion": "pan_left",
                    "sfx": "pop",
                },
                {
                    "scene_type": "dynamic_ad",
                    "promo_layout": "diagonal_split_versus",
                    "narration": f"Dibanding pilihan biasa, {subj} ini jauh lebih unggul dari segi fungsi maupun tampilannya.",
                    "headline": f"Beda Kelas dari yang Biasa",
                    "subheadline": "Sekali pakai, langsung kerasa nyamannya.",
                    "bullets": [],
                    "illustration_variant": illustrations[2],
                    "camera_motion": "pan_right",
                    "sfx": "pop",
                    "compare_before": {
                        "title": "Pilihan Biasa",
                        "items": [
                            "Model standar dan cepat membosankan",
                            "Kurang praktis saat dibawa bepergian",
                        ],
                    },
                    "compare_after": {
                        "title": short_phrase(subj, 5, "Produk Ini"),
                        "items": [feat_1, feat_2, feat_3],
                    },
                },
                {
                    "scene_type": "dynamic_ad",
                    "promo_layout": "spotlight_pedestal",
                    "narration": (
                        f"Mumpung promo masih aktif{price_clause}, langsung cek keranjang atau klik link di bio sekarang!"
                    ),
                    "headline": f"Amankan {subj} Sekarang!",
                    "subheadline": f"{promo_badge + ' • ' if promo_badge else ''}{price_label + ' • ' if price_label else ''}Cek keranjang atau link di bio!",
                    "bullets": [b for b in [promo_pill, price_label or "Cek Link Bio"] if b],
                    "illustration_variant": "creator_desk",
                    "camera_motion": "zoom_out",
                    "sfx": "ding",
                },
            ]
        else:
            core_scenes = [
                {
                    "scene_type": "dynamic_ad",
                    "promo_layout": "editorial_tip_slide",
                    "narration": (
                        f"Masih keteteran ngurus {subj}? Ini cara yang jauh lebih ringan!"
                        if mode == "promosi"
                        else f"Banyak orang sering salah langkah soal {subj}, padahal kuncinya sederhana."
                    ),
                    "headline": f"Kunci Praktis {subj}",
                    "subheadline": f"Ubah cara lama yang melelahkan jadi alur rapi bersama {brand}.",
                    "bullets": ["Lebih Cepat", "Lebih Terstruktur", "Tanpa Ribet"],
                    "illustration_variant": illustrations[0],
                    "camera_motion": "zoom_in",
                    "sfx": "whoosh",
                },
                {
                    "scene_type": "dynamic_ad",
                    "promo_layout": "sticker_collage_reel",
                    "narration": "Sering kali waktu habis cuma buat hal teknis yang seharusnya bisa diringkas.",
                    "headline": "Jangan Habiskan Energi di Hal Berulang",
                    "subheadline": feat_1,
                    "bullets": [feat_1, feat_2, "Hemat Waktu"],
                    "illustration_variant": illustrations[0],
                    "camera_motion": "zoom_in",
                    "sfx": "whoosh",
                },
                {
                    "scene_type": "dynamic_ad",
                    "promo_layout": "poster_depth_hero",
                    "narration": f"Lewat {brand}, semua detail {subj} tertata jelas dan siap dipilih.",
                    "headline": f"Solusi Modern di {brand}",
                    "subheadline": feat_1,
                    "bullets": [feat_1, feat_2],
                    "illustration_variant": illustrations[1],
                    "camera_motion": "zoom_in",
                    "sfx": "pop",
                },
                {
                    "scene_type": "device_mockup" if has_url else "dynamic_ad",
                    "promo_layout": "closeup_zoom_callout",
                    "focus_region": "upper",
                    "narration": (
                        f"Cukup bagikan satu link {brand}, semuanya langsung terlihat rapi di layar HP."
                        if has_url
                        else "Saat alurnya jelas, komunikasi dan eksekusi jadi terasa jauh lebih tenang."
                    ),
                    "headline": f"Tampilan Rapi & Profesional",
                    "subheadline": feat_2,
                    "bullets": [feat_1, feat_2, feat_3],
                    "illustration_variant": "mobile_showcase",
                    "camera_motion": "pan_left",
                    "sfx": "whoosh",
                },
                {
                    "scene_type": "dynamic_ad",
                    "promo_layout": "diagonal_split_versus",
                    "narration": "Bedanya langsung terasa antara cara lama yang berantakan dan cara baru yang terarah.",
                    "headline": "Cara Lama vs Alur Baru",
                    "subheadline": "Lebih tenang di proses, lebih tinggi di hasil.",
                    "bullets": [],
                    "illustration_variant": illustrations[2],
                    "camera_motion": "pan_right",
                    "sfx": "pop",
                    "compare_before": {
                        "title": "Cara Lama",
                        "items": [
                            "Langkah berulang dan menyita waktu",
                            "Informasi tercecer dan rawan lupa",
                        ],
                    },
                    "compare_after": {
                        "title": f"Dengan {brand}" if has_url else "Alur Terstruktur",
                        "items": [feat_1, feat_2, feat_3],
                    },
                },
                {
                    "scene_type": "dynamic_ad",
                    "promo_layout": "spotlight_pedestal",
                    "narration": f"Efisiensi naik hingga tiga kali lipat! Coba praktikkan lewat {brand} sekarang.",
                    "headline": f"Mulai Terapkan untuk {subj}",
                    "subheadline": f"Cek selengkapnya di {brand} hari ini!",
                    "bullets": ["Praktis", "Langsung Terasa"],
                    "illustration_variant": "creator_desk",
                    "camera_motion": "zoom_out",
                    "sfx": "ding",
                },
            ]

    # Expand cleanly to 12 structured scenes for YouTube landscape (90-180s)
    if video_format == "youtube":
        expanded: list[dict] = []
        section_labels = [
            ("Bagian 1: Pembuka", "story_2d"),
            ("Bagian 2: Masalah Utama", "chat_sim"),
            ("Bagian 3: Studi Kasus", "split_compare"),
            ("Bagian 4: Langkah Praktis", "story_2d"),
            ("Bagian 5: Demo & Bukti", "device_mockup" if has_url else "product_hero"),
            ("Bagian 6: Ringkasan & CTA", "stat_chart"),
        ]
        # Repeat/varied structured chapters so YouTube gets 12 cohesive scenes (~95-120s)
        for base in core_scenes:
            expanded.append(dict(base))
        for idx, (label, stype) in enumerate(section_labels):
            template = dict(core_scenes[idx % len(core_scenes)])
            template["scene_type"] = stype
            template["headline"] = f"{label} — {short_phrase(template['headline'], 4)}"
            template["narration"] = (
                f"Di {label.lower()}, perhatikan bagaimana langkah sederhana bisa membuat {subj} "
                "jauh lebih efektif, rapi, dan konsisten dalam jangka panjang."
            )
            template["duration_frames"] = 240  # ~8s per chapter segment
            expanded.append(template)
        scenes_source = expanded
    else:
        scenes_source = core_scenes

    recent_videos = _load_recent_videos()
    layout_seq = choose_non_repeating_layouts(
        num_scenes=len(scenes_source),
        recent_videos=recent_videos,
        seed_text=f"{niche}:{subj}:{len(recent_videos)}",
        is_horror=bool(preset["is_horror"]),
    )
    promo_seq = choose_non_repeating_promo_layouts(
        num_scenes=len(scenes_source),
        recent_videos=recent_videos,
        seed_text=f"{niche}:{subj}:{len(recent_videos)}",
        niche=niche,
        is_marketplace=(trend.get("ref_kind") == "marketplace"),
    )

    cursor = 0
    final_scenes: list[dict] = []
    for idx, sc in enumerate(scenes_source, start=1):
        dur = int(sc.get("duration_frames") or (135 if video_format == "tiktok" else 225))
        sc_copy = dict(sc)
        sc_copy["id"] = f"scene_{idx:02d}"
        sc_copy["theme_color"] = sc.get("theme_color") or accent
        sc_copy["bg_prompt"] = sc.get("bg_prompt", "")
        sc_copy["duration_frames"] = dur
        sc_copy["start_frame"] = cursor

        if mode == "storytelling" or sc_copy.get("scene_type") == "generative_art":
            sc_copy["scene_type"] = "generative_art"
            sc_copy["layout_variant"] = sc_copy.get("layout_variant") or layout_seq[idx - 1]
            if not sc_copy.get("motion_primitives"):
                sc_copy["motion_primitives"] = (
                    ["handheld_shake", "light_flicker"]
                    if sc_copy["layout_variant"] == "pov_first_person"
                    else ["slow_zoom", "floating_layers"]
                )
            if not sc_copy.get("custom_svg"):
                sc_copy["custom_svg"] = generate_procedural_scene_svg(
                    scene_idx=idx - 1,
                    topic=topic or subj,
                    niche=niche,
                    story_mood=sc_copy.get("story_mood") or preset["story_mood"],
                    video_format=video_format,
                )
        elif sc_copy.get("scene_type") == "dynamic_ad":
            candidate_layout = promo_seq[(idx - 1) % len(promo_seq)]
            # Keep diagonal_split_versus strictly for scenes with comparison data
            if candidate_layout == "diagonal_split_versus" and not sc_copy.get("compare_before"):
                candidate_layout = sc_copy.get("promo_layout") or "poster_depth_hero"
            elif sc_copy.get("compare_before"):
                candidate_layout = "diagonal_split_versus"
            elif idx == 1:
                candidate_layout = promo_seq[0] if promo_seq[0] != "diagonal_split_versus" else "poster_depth_hero"
            else:
                # Pick first unused layout from promo_seq so scenes inside the same video stay distinct
                used = {s.get("promo_layout") for s in final_scenes}
                if sc_copy.get("promo_layout") in used:
                    for alt in ("poster_depth_hero", "closeup_zoom_callout", "sticker_collage_reel", "editorial_tip_slide", "spotlight_pedestal"):
                        if alt not in used:
                            candidate_layout = alt
                            break
                    else:
                        candidate_layout = sc_copy.get("promo_layout") or "poster_depth_hero"
                else:
                    candidate_layout = sc_copy.get("promo_layout") or candidate_layout
            sc_copy["promo_layout"] = candidate_layout
            if sc_copy["promo_layout"] == "closeup_zoom_callout" and not sc_copy.get("focus_region"):
                sc_copy["focus_region"] = "upper" if idx % 2 == 0 else "lower"

        cursor += dur
        final_scenes.append(sc_copy)

    return final_scenes


def _load_history_raw() -> dict:
    if HISTORY_FILE.exists():
        try:
            data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {"last_theme": "", "history": [], "recent_videos": []}


def _load_recent_videos(limit: int = 10) -> list[dict]:
    data = _load_history_raw()
    recent = data.get("recent_videos")
    if isinstance(recent, list):
        return recent[-limit:]
    return []


def build_storyboard(
    trend: dict,
    topic: str | None,
    mode: str = "promosi",
    niche: str = "umum",
    video_format: str = "tiktok",
) -> dict:
    """Assemble format- and niche-aware storyboard using the local Creative Angle Matrix."""
    preset = get_niche_preset(niche)
    scenes = _make_base_scenes(trend, topic, mode, niche, video_format)
    total_frames = sum(s["duration_frames"] for s in scenes)
    width, height = (1920, 1080) if video_format == "youtube" else (1080, 1920)

    story_mood = preset["story_mood"]
    ambient_sound = preset["ambient_sound"]
    audio_profile = dict(preset["audio_profile"])
    voice_id = audio_profile["voice"]

    if niche == "cerita_bebas":
        story_mood, _, inferred_voice = _infer_mood_for_free_story(
            topic or trend.get("title", "")
        )
        if story_mood == "horror_mist":
            audio_profile = dict(get_niche_preset("cerita_horor")["audio_profile"])
        elif story_mood in ("romantic_sunset", "warm_home"):
            audio_profile = dict(get_niche_preset("cerita_percintaan")["audio_profile"])
        else:
            audio_profile = dict(get_niche_preset("cerita_kehidupan")["audio_profile"])
        audio_profile["voice"] = inferred_voice
        voice_id = inferred_voice
        ambient_sound = audio_profile["ambience_track"]

    return {
        "title": trend.get("title") or topic or preset["label"],
        "source_url": trend.get("source_url", ""),
        "brand_name": trend.get("brand_name", "etalase.online"),
        "mode": mode,
        "niche": niche,
        "format": video_format,
        "fps": 30,
        "width": width,
        "height": height,
        "total_duration_frames": total_frames,
        "theme_id": preset["default_theme"],
        "voice_id": voice_id,
        "voice_rate": audio_profile["rate"],
        "audio_profile": audio_profile,
        "story_mood": story_mood,
        "ambient_sound": ambient_sound,
        "is_horror": preset["is_horror"],
        "promo_badge": clean_text(str(trend.get("promo_badge", ""))),
        "price_label": clean_text(str(trend.get("price_label", ""))),
        "social_metadata": build_social_metadata(trend, niche, video_format, topic),
        "scenes": scenes,
    }


def _gemini_response_schema() -> dict:
    """Structured JSON Schema matching @RULES.md storyboard.json."""
    return {
        "type": "OBJECT",
        "properties": {
            "title": {"type": "STRING"},
            "theme_id": {"type": "STRING", "enum": list(VALID_THEMES)},
            "voice_id": {"type": "STRING", "enum": list(VALID_VOICES)},
            "story_mood": {"type": "STRING", "enum": list(VALID_STORY_MOODS)},
            "ambient_sound": {"type": "STRING", "enum": list(VALID_AMBIENTS)},
            "social_metadata": {
                "type": "OBJECT",
                "properties": {
                    "hook_caption": {"type": "STRING"},
                    "body_caption": {"type": "STRING"},
                    "cta": {"type": "STRING"},
                    "hashtags": {"type": "ARRAY", "items": {"type": "STRING"}},
                    "seo_keywords": {"type": "ARRAY", "items": {"type": "STRING"}},
                },
                "required": ["hook_caption", "body_caption", "cta", "hashtags", "seo_keywords"],
            },
            "scenes": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "id": {"type": "STRING"},
                        "scene_type": {"type": "STRING", "enum": list(VALID_SCENE_TYPES)},
                        "narration": {"type": "STRING"},
                        "headline": {"type": "STRING"},
                        "subheadline": {"type": "STRING"},
                        "bullets": {"type": "ARRAY", "items": {"type": "STRING"}},
                        "theme_color": {"type": "STRING"},
                        "bg_prompt": {"type": "STRING"},
                        "sfx": {"type": "STRING", "enum": list(VALID_SFX)},
                        "illustration_variant": {"type": "STRING", "enum": list(VALID_ILLUSTRATIONS)},
                        "camera_motion": {"type": "STRING", "enum": list(VALID_CAMERA_MOTIONS)},
                        "story_mood": {"type": "STRING", "enum": list(VALID_STORY_MOODS)},
                        "layout_variant": {"type": "STRING", "enum": list(LAYOUT_VARIANTS)},
                        "promo_layout": {"type": "STRING", "enum": list(PROMO_LAYOUTS)},
                        "focus_region": {"type": "STRING", "enum": ["upper", "center", "lower"]},
                        "motion_primitives": {
                            "type": "ARRAY",
                            "items": {"type": "STRING", "enum": list(MOTION_PRIMITIVES)},
                        },
                        "custom_svg": {"type": "STRING"},
                        "duration_frames": {"type": "INTEGER"},
                        "chat_messages": {
                            "type": "ARRAY",
                            "items": {
                                "type": "OBJECT",
                                "properties": {
                                    "sender": {"type": "STRING", "enum": ["customer", "owner"]},
                                    "text": {"type": "STRING"},
                                    "time": {"type": "STRING"},
                                },
                                "required": ["sender", "text", "time"],
                            },
                        },
                        "compare_before": {
                            "type": "OBJECT",
                            "properties": {
                                "title": {"type": "STRING"},
                                "items": {"type": "ARRAY", "items": {"type": "STRING"}},
                            },
                            "required": ["title", "items"],
                        },
                        "compare_after": {
                            "type": "OBJECT",
                            "properties": {
                                "title": {"type": "STRING"},
                                "items": {"type": "ARRAY", "items": {"type": "STRING"}},
                            },
                            "required": ["title", "items"],
                        },
                        "stat_value": {"type": "INTEGER"},
                        "stat_unit": {"type": "STRING"},
                        "stat_label": {"type": "STRING"},
                        "chart_bars": {
                            "type": "ARRAY",
                            "items": {
                                "type": "OBJECT",
                                "properties": {
                                    "label": {"type": "STRING"},
                                    "value": {"type": "INTEGER"},
                                },
                                "required": ["label", "value"],
                            },
                        },
                    },
                    "required": [
                        "id",
                        "scene_type",
                        "narration",
                        "headline",
                        "subheadline",
                        "bullets",
                        "theme_color",
                        "bg_prompt",
                        "sfx",
                        "illustration_variant",
                        "camera_motion",
                        "duration_frames",
                    ],
                },
            },
        },
        "required": ["title", "theme_id", "voice_id", "social_metadata", "scenes"],
    }


def _normalize_social_metadata(raw_meta: object, fallback_meta: dict) -> dict:
    if not isinstance(raw_meta, dict):
        return fallback_meta

    hook = clean_text(str(raw_meta.get("hook_caption", ""))) or fallback_meta["hook_caption"]
    if len(hook) > 120:
        hook = hook[:117].rstrip() + "..."
    body = clean_text(str(raw_meta.get("body_caption", ""))) or fallback_meta["body_caption"]
    cta = clean_text(str(raw_meta.get("cta", ""))) or fallback_meta["cta"]

    tags: list[str] = []
    for t in raw_meta.get("hashtags") or []:
        cleaned = re.sub(r"\s+", "", str(t).strip())
        if not cleaned:
            continue
        if not cleaned.startswith("#"):
            cleaned = f"#{cleaned}"
        if cleaned.lower() not in {x.lower() for x in tags}:
            tags.append(cleaned)
    for fb_tag in fallback_meta["hashtags"]:
        if len(tags) >= 7:
            break
        if fb_tag.lower() not in {x.lower() for x in tags}:
            tags.append(fb_tag)
    tags = tags[:8]

    keywords = [
        clean_text(str(k)) for k in (raw_meta.get("seo_keywords") or []) if clean_text(str(k))
    ][:5]
    if len(keywords) < 3:
        for fb_kw in fallback_meta["seo_keywords"]:
            if fb_kw not in keywords:
                keywords.append(fb_kw)
            if len(keywords) >= 4:
                break

    return {
        "hook_caption": hook,
        "body_caption": body,
        "cta": cta,
        "hashtags": tags,
        "seo_keywords": keywords,
    }


def _normalize_gemini_storyboard(
    raw_sb: dict,
    trend: dict,
    topic: str | None,
    mode: str,
    niche: str,
    video_format: str,
) -> dict:
    fallback = build_storyboard(trend, topic, mode=mode, niche=niche, video_format=video_format)
    preset = get_niche_preset(niche)
    raw_scenes = raw_sb.get("scenes")
    min_sc, max_sc = (10, 18) if video_format == "youtube" else (5, 7)
    if not isinstance(raw_scenes, list) or not (min_sc <= len(raw_scenes) <= max_sc):
        raise ValueError(
            f"Expected {min_sc}-{max_sc} scenes for format={video_format}, got {len(raw_scenes or [])}"
        )

    fallback_by_type = {s["scene_type"]: s for s in fallback["scenes"]}
    normalized_scenes: list[dict] = []
    cursor_frame = 0

    for idx, item in enumerate(raw_scenes, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Scene {idx} is not an object")

        stype = item.get("scene_type", "")
        if stype not in VALID_SCENE_TYPES:
            stype = VALID_SCENE_TYPES[min(idx - 1, len(VALID_SCENE_TYPES) - 1)]

        narration = clean_text(str(item.get("narration", "")))
        headline = clean_text(str(item.get("headline", "")))
        if not narration or not headline:
            raise ValueError(f"Scene {idx} missing narration or headline")

        ref_scene = fallback_by_type.get(stype, fallback["scenes"][min(idx - 1, len(fallback["scenes"]) - 1)])
        dur_frames = int(item.get("duration_frames") or (135 if video_format == "tiktok" else 240))
        dur_frames = max(105, min(360 if video_format == "youtube" else 195, dur_frames))

        color = clean_text(str(item.get("theme_color", "")))
        if not re.match(r"^#[0-9A-Fa-f]{6}$", color):
            color = ref_scene["theme_color"]

        sfx = item.get("sfx", ref_scene["sfx"])
        if sfx not in VALID_SFX:
            sfx = ref_scene["sfx"]

        illustration = item.get(
            "illustration_variant",
            ref_scene.get("illustration_variant", preset["preferred_illustrations"][0]),
        )
        if illustration not in VALID_ILLUSTRATIONS:
            illustration = preset["preferred_illustrations"][0]

        camera_motion = item.get("camera_motion", ref_scene.get("camera_motion", "zoom_in"))
        if camera_motion not in VALID_CAMERA_MOTIONS:
            camera_motion = "zoom_in"

        scene_mood = item.get("story_mood", ref_scene.get("story_mood", fallback["story_mood"]))
        if scene_mood not in VALID_STORY_MOODS:
            scene_mood = fallback["story_mood"]

        bullets = [clean_text(str(b)) for b in (item.get("bullets") or []) if clean_text(str(b))][:4]

        layout_variant = item.get("layout_variant", ref_scene.get("layout_variant", ""))
        if layout_variant not in LAYOUT_VARIANTS:
            layout_variant = ref_scene.get("layout_variant") or LAYOUT_VARIANTS[(idx - 1) % len(LAYOUT_VARIANTS)]

        raw_prims = item.get("motion_primitives") or ref_scene.get("motion_primitives") or ["slow_zoom"]
        motion_prims = [p for p in raw_prims if p in MOTION_PRIMITIVES][:3] or ["slow_zoom"]

        cleaned_svg = sanitize_custom_svg(str(item.get("custom_svg", "")))
        if (mode == "storytelling" or stype == "generative_art") and not cleaned_svg:
            cleaned_svg = ref_scene.get("custom_svg") or generate_procedural_scene_svg(
                scene_idx=idx - 1,
                topic=topic or trend.get("title", ""),
                niche=niche,
                story_mood=scene_mood,
                video_format=video_format,
            )

        if mode == "storytelling" and stype in ("story_2d", "chat_sim", "split_compare", "kinetic_hook"):
            stype = "generative_art"

        scene_obj: dict = {
            "id": f"scene_{idx:02d}",
            "scene_type": stype,
            "narration": narration,
            "headline": headline,
            "subheadline": clean_text(str(item.get("subheadline", ""))) or ref_scene["subheadline"],
            "bullets": bullets,
            "theme_color": color,
            "bg_prompt": clean_text(str(item.get("bg_prompt", ""))),
            "sfx": sfx,
            "illustration_variant": illustration,
            "camera_motion": camera_motion,
            "story_mood": scene_mood,
            "duration_frames": dur_frames,
            "start_frame": cursor_frame,
        }
        if stype == "generative_art" or cleaned_svg:
            scene_obj["layout_variant"] = layout_variant
            scene_obj["motion_primitives"] = motion_prims
        if cleaned_svg:
            scene_obj["custom_svg"] = cleaned_svg

        if stype == "dynamic_ad" or (mode == "promosi" and item.get("promo_layout") in PROMO_LAYOUTS):
            promo_layout = item.get("promo_layout")
            if promo_layout not in PROMO_LAYOUTS:
                promo_layout = ref_scene.get("promo_layout") or PROMO_LAYOUTS[(idx - 1) % len(PROMO_LAYOUTS)]
            scene_obj["scene_type"] = "dynamic_ad"
            scene_obj["promo_layout"] = promo_layout
            focus_reg = item.get("focus_region")
            if focus_reg in ("upper", "center", "lower"):
                scene_obj["focus_region"] = focus_reg
            elif promo_layout == "closeup_zoom_callout":
                scene_obj["focus_region"] = "upper" if idx % 2 == 0 else "lower"

        if stype == "chat_sim":
            msgs = item.get("chat_messages")
            if isinstance(msgs, list) and len(msgs) >= 2:
                scene_obj["chat_messages"] = [
                    {
                        "sender": m.get("sender") if m.get("sender") in ("customer", "owner") else "customer",
                        "text": clean_text(str(m.get("text", ""))),
                        "time": clean_text(str(m.get("time", "20:45"))) or "20:45",
                    }
                    for m in msgs[:4]
                    if clean_text(str(m.get("text", "")))
                ]
            if not scene_obj.get("chat_messages"):
                scene_obj["chat_messages"] = fallback_by_type.get("chat_sim", ref_scene).get("chat_messages", [])
        elif stype == "split_compare":
            cb = item.get("compare_before")
            ca = item.get("compare_after")
            ref_cmp = fallback_by_type.get("split_compare", ref_scene)
            scene_obj["compare_before"] = (
                {
                    "title": clean_text(str(cb.get("title", "Sebelum"))) or "Sebelum",
                    "items": [clean_text(str(x)) for x in cb.get("items", []) if clean_text(str(x))][:3]
                    or ref_cmp.get("compare_before", {}).get("items", []),
                }
                if isinstance(cb, dict)
                else ref_cmp.get("compare_before", {"title": "Sebelum", "items": []})
            )
            scene_obj["compare_after"] = (
                {
                    "title": clean_text(str(ca.get("title", "Sesudah"))) or "Sesudah",
                    "items": [clean_text(str(x)) for x in ca.get("items", []) if clean_text(str(x))][:3]
                    or ref_cmp.get("compare_after", {}).get("items", []),
                }
                if isinstance(ca, dict)
                else ref_cmp.get("compare_after", {"title": "Sesudah", "items": []})
            )
        elif stype == "stat_chart":
            ref_stat = fallback_by_type.get("stat_chart", ref_scene)
            scene_obj["stat_value"] = int(item.get("stat_value") or ref_stat.get("stat_value", 3))
            scene_obj["stat_unit"] = clean_text(str(item.get("stat_unit", ""))) or ref_stat.get("stat_unit", "x")
            scene_obj["stat_label"] = clean_text(str(item.get("stat_label", ""))) or ref_stat.get("stat_label", "")
            bars = item.get("chart_bars")
            if isinstance(bars, list) and len(bars) >= 3:
                scene_obj["chart_bars"] = [
                    {
                        "label": clean_text(str(b.get("label", f"Mg {i+1}"))) or f"Mg {i+1}",
                        "value": max(10, min(100, int(b.get("value") or 50))),
                    }
                    for i, b in enumerate(bars[:4])
                ]
            else:
                scene_obj["chart_bars"] = ref_stat.get("chart_bars", [])

        normalized_scenes.append(scene_obj)
        cursor_frame += dur_frames

    theme_id = raw_sb.get("theme_id", fallback["theme_id"])
    if theme_id not in VALID_THEMES:
        theme_id = fallback["theme_id"]

    voice_id = raw_sb.get("voice_id", fallback["voice_id"])
    if voice_id not in VALID_VOICES:
        voice_id = fallback["voice_id"]

    story_mood = raw_sb.get("story_mood", fallback["story_mood"])
    if story_mood not in VALID_STORY_MOODS:
        story_mood = fallback["story_mood"]

    ambient_sound = raw_sb.get("ambient_sound", fallback["ambient_sound"])
    if ambient_sound not in VALID_AMBIENTS:
        ambient_sound = fallback["ambient_sound"]

    audio_profile = dict(fallback["audio_profile"])
    if voice_id in VALID_VOICES and niche not in ("cerita_horor", "cerita_percintaan", "cerita_keluarga", "tips_cinta"):
        audio_profile["voice"] = voice_id
    else:
        voice_id = audio_profile["voice"]

    width, height = (1920, 1080) if video_format == "youtube" else (1080, 1920)
    return {
        "title": clean_text(str(raw_sb.get("title", ""))) or fallback["title"],
        "source_url": trend.get("source_url", ""),
        "brand_name": trend.get("brand_name", "etalase.online"),
        "mode": mode,
        "niche": niche,
        "format": video_format,
        "fps": 30,
        "width": width,
        "height": height,
        "total_duration_frames": cursor_frame,
        "theme_id": theme_id,
        "voice_id": voice_id,
        "voice_rate": audio_profile["rate"],
        "audio_profile": audio_profile,
        "story_mood": story_mood,
        "ambient_sound": audio_profile["ambience_track"],
        "is_horror": preset["is_horror"],
        "social_metadata": _normalize_social_metadata(
            raw_sb.get("social_metadata"), fallback["social_metadata"]
        ),
        "scenes": normalized_scenes,
    }


def generate_storyboard_with_gemini(
    trend: dict,
    topic: str | None,
    api_key: str,
    mode: str,
    niche: str,
    video_format: str,
) -> dict:
    """Call Gemini 3.8 Flash REST endpoint with Structured JSON Output."""
    preset = get_niche_preset(niche)
    format_guide = (
        "Format YOUTUBE LANDSCAPE (1920x1080, 30fps): buat 12-16 adegan terstruktur "
        "(Intro Hook -> Latar Belakang Masalah -> 3-4 Poin Utama + Contoh -> Perbandingan -> Penutup & CTA), "
        "total durasi 90-180 detik (tiap narration 18-28 kata)."
        if video_format == "youtube"
        else "Format TIKTOK/REELS PORTRAIT (1080x1920, 30fps): buat 5-7 adegan cepat & padat, "
        "total durasi 25-45 detik (tiap narration 9-14 kata)."
    )

    recent_videos = _load_recent_videos(limit=10)
    svg_vb = "0 0 1920 1080" if video_format == "youtube" else "0 0 1080 1920"

    system_prompt = (
        "Kamu adalah AI Art Director, Illustrator Vektor SVG 2D, dan Scriptwriter video Indonesia.\n"
        f"Mode: {mode.upper()} | Niche: {preset['label']} ({niche})\n"
        f"Gaya Niche Wajib: {preset['style_instruction']}\n"
        f"{format_guide}\n"
        "Aturan ketatnya:\n"
        "- Gunakan bahasa Indonesia yang natural, percakapan, emosional, dan sesuai niche.\n"
        "- PANDUAN TANDA BACA & PROSODI: Tulis naskah storytelling dengan kalimat-kalimat pendek. "
        "Gunakan tanda koma (,) untuk mengatur ritme napas narator secara natural.\n"
        "- ANTI-MONOTON & ANTI-KOTAK: DILARANG menggunakan template kotak presentasi berulang pada mode storytelling. "
        "DILARANG mengulang layout_variant pembuka dan pola hook yang sama dengan riwayat recent_videos di history.json.\n"
        "- Untuk storytelling atau adegan visual kustom, gunakan scene_type='generative_art', rotasikan 6 layout_variant "
        "('full_bleed_cinema', 'comic_panels', 'pov_first_person', 'kinetic_editorial', 'diary_note', 'split_silhouette'), "
        "isi motion_primitives (pilihan: 'slow_zoom', 'pan_horizontal', 'handheld_shake', 'floating_layers', 'light_flicker'), "
        "dan GAMBAR LANGSUNG setiap adegan secara unik di field custom_svg!\n"
        f"- Aturan custom_svg: String <svg viewBox=\"{svg_vb}\" xmlns=\"http://www.w3.org/2000/svg\">...</svg> yang valid, berlapis "
        "(langit/dinding, siluet karakter, properti spesifik cerita seperti jendela lantai 2, jam 02:00, ketukan kaca, senter, "
        "catatan, sumber cahaya <radialGradient>/<linearGradient>, dan bayangan) — BERBEDA di setiap adegan (variasikan wide shot, close-up objek, dan POV).\n"
        "- Untuk mode promosi, boleh kombinasikan generative_art dengan kinetic_hook, product_hero, chat_sim, device_mockup, split_compare, stat_chart.\n"
        "- Pilih theme_id (midnight_gold, warm_story_2d, clean_saas_light, neon_pulse, terracotta_warm), "
        "voice_id (id-ID-ArdiNeural atau id-ID-GadisNeural), story_mood (romantic_sunset, warm_home, rainy_melancholy, "
        "sunrise_hope, horror_mist, tech_modern), ambient_sound (rain_night, warm_ambience, horror_drone, none), "
        "illustration_variant, dan camera_motion sesuai mood.\n"
        "- Wajib isi social_metadata (hook_caption <=120 char, body_caption, cta, 6-8 hashtags, 3-5 seo_keywords)."
    )

    user_payload = {
        "mode": mode,
        "niche": niche,
        "format": video_format,
        "topic_override": topic or "",
        "extracted_reference": trend,
        "recent_videos_history_to_avoid_repeating": recent_videos[-5:],
    }

    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": (
                            "Berikut konteks & hasil ekstraksi referensi. Hasilkan JSON storyboard sesuai schema:\n"
                            + json.dumps(user_payload, ensure_ascii=False)
                        )
                    }
                ],
            }
        ],
        "generationConfig": {
            "temperature": 0.75,
            "responseMimeType": "application/json",
            "responseSchema": _gemini_response_schema(),
        },
    }

    body, model_used = post_gemini(payload, api_key, timeout=35)
    print(f"[00_fetch_trends] Gemini model dipakai: {model_used}")
    text_out = (
        body.get("candidates", [{}])[0]
        .get("content", {})
        .get("parts", [{}])[0]
        .get("text", "")
    )
    if not text_out:
        raise RuntimeError("Empty response text from Gemini API")

    parsed = json.loads(text_out)
    return _normalize_gemini_storyboard(parsed, trend, topic, mode, niche, video_format)


DARK_THEMES = ("warm_story_2d", "midnight_gold", "neon_pulse")


def resolve_theme_with_history(
    requested_theme: str,
    candidate_theme: str,
    source_url: str,
    dark_only: bool = False,
    storyboard: dict | None = None,
) -> str:
    history_data = _load_history_raw()

    pool = DARK_THEMES if dark_only else VALID_THEMES
    last_theme = history_data.get("last_theme", "")
    if requested_theme != "auto" and requested_theme in VALID_THEMES:
        chosen = requested_theme
    else:
        chosen = candidate_theme if candidate_theme in pool else pool[0]
        if chosen == last_theme:
            idx = pool.index(chosen)
            chosen = pool[(idx + 1) % len(pool)]

    entries = history_data.get("history") if isinstance(history_data.get("history"), list) else []
    entries.append(
        {
            "theme_id": chosen,
            "source_url": source_url,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    )

    recent_videos = history_data.get("recent_videos") if isinstance(history_data.get("recent_videos"), list) else []
    if isinstance(storyboard, dict):
        layouts = [
            s.get("promo_layout") or s.get("layout_variant") or s.get("scene_type", "")
            for s in storyboard.get("scenes", [])
        ]
        hook_head = (storyboard.get("scenes") or [{}])[0].get("headline", "")
        recent_videos.append(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "mode": storyboard.get("mode", ""),
                "niche": storyboard.get("niche", ""),
                "topic": storyboard.get("title", ""),
                "theme_id": chosen,
                "story_mood": storyboard.get("story_mood", ""),
                "hook_style": hook_head[:80],
                "layout_sequence": layouts,
            }
        )

    HISTORY_FILE.write_text(
        json.dumps(
            {
                "last_theme": chosen,
                "history": entries[-20:],
                "recent_videos": recent_videos[-10:],
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return chosen


def _comic_natural_sort_key(path: Path) -> list[int | str]:
    return [int(tok) if tok.isdigit() else tok.lower() for tok in re.split(r"(\d+)", path.name)]


def _load_comic_panels_and_meta() -> tuple[list[Path], dict]:
    meta: dict = {}
    if COMIC_META_FILE.exists():
        try:
            loaded = json.loads(COMIC_META_FILE.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                meta = loaded
        except Exception:
            meta = {}

    panels: list[Path] = []
    if COMIC_PANELS_DIR.exists():
        panels = sorted(
            [
                p
                for p in COMIC_PANELS_DIR.iterdir()
                if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
            ],
            key=_comic_natural_sort_key,
        )
    return panels, meta


def _default_comic_ambience(niche: str, title_hint: str) -> str:
    txt = f"{niche} {title_hint}".lower()
    if "horor" in niche or any(k in txt for k in ("horor", "hantu", "mist", "seram", "malam", "ketukan")):
        return "horror_cinematic.wav"
    if niche in ("cerita_kehidupan", "tips_antar_pria") or any(k in txt for k in ("hujan", "sedih", "galau", "perjuangan")):
        return "melancholy_rain.wav"
    return "romantic_warm.wav"


def _encode_panel_jpeg_b64(panel_path: Path, max_dim: int = 1024) -> tuple[str, int, int]:
    """Encode panel image into JPEG base64 capped at max_dim while returning natural (width, height)."""
    with Image.open(panel_path) as im:
        rgb = im.convert("RGB")
        orig_w, orig_h = rgb.size
        resized = rgb.copy()
        if max(orig_w, orig_h) > max_dim:
            resized.thumbnail((max_dim, max_dim))
        buf = io.BytesIO()
        resized.save(buf, format="JPEG", quality=84)
        return base64.b64encode(buf.getvalue()).decode("ascii"), orig_w, orig_h


def _gemini_comic_response_schema() -> dict:
    return {
        "type": "OBJECT",
        "properties": {
            "title": {"type": "STRING"},
            "theme_id": {"type": "STRING", "enum": list(VALID_THEMES)},
            "voice_id": {"type": "STRING", "enum": list(VALID_VOICES)},
            "story_mood": {"type": "STRING", "enum": list(VALID_STORY_MOODS)},
            "ambience_track": {"type": "STRING", "enum": list(VALID_COMIC_AMBIENCES)},
            "social_metadata": {
                "type": "OBJECT",
                "properties": {
                    "hook_caption": {"type": "STRING"},
                    "body_caption": {"type": "STRING"},
                    "cta": {"type": "STRING"},
                    "hashtags": {"type": "ARRAY", "items": {"type": "STRING"}},
                    "seo_keywords": {"type": "ARRAY", "items": {"type": "STRING"}},
                },
                "required": ["hook_caption", "body_caption", "cta", "hashtags", "seo_keywords"],
            },
            "scenes": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "panel_file": {"type": "STRING"},
                        "narration": {"type": "STRING"},
                        "headline": {"type": "STRING"},
                        "subheadline": {"type": "STRING"},
                        "camera_focus": {"type": "STRING", "enum": list(VALID_CAMERA_FOCUSES)},
                        "ambience_track": {"type": "STRING", "enum": list(VALID_COMIC_AMBIENCES)},
                        "sfx": {"type": "STRING", "enum": list(VALID_SFX)},
                        "duration_frames": {"type": "INTEGER"},
                    },
                    "required": [
                        "panel_file",
                        "narration",
                        "headline",
                        "camera_focus",
                        "ambience_track",
                        "sfx",
                        "duration_frames",
                    ],
                },
            },
        },
        "required": ["title", "ambience_track", "voice_id", "social_metadata", "scenes"],
    }


def build_comic_fallback_storyboard(
    panel_paths: list[Path],
    comic_meta: dict,
    trend: dict,
    topic: str | None,
    niche: str,
    video_format: str,
) -> dict:
    """Sequential fallback generator when GEMINI_API_KEY is absent or fails."""
    if not panel_paths:
        raise FileNotFoundError(
            f"Tidak ada panel komik di {COMIC_PANELS_DIR}. Jalankan 02_capture_assets.py --comic-url / --comic-dir dulu."
        )

    preset = get_niche_preset(niche)
    selected = panel_paths[: comic_panel_limit(video_format, len(panel_paths))]

    series_title = clean_text(str(comic_meta.get("series_title") or ""))
    episode_title = clean_text(str(comic_meta.get("episode_title") or ""))
    author = clean_text(str(comic_meta.get("author") or ""))
    title = clean_text(topic or episode_title or series_title or preset["label"])
    default_amb = _default_comic_ambience(niche, title)

    audio_profile = dict(preset["audio_profile"])
    audio_profile["ambience_track"] = default_amb
    voice_id = audio_profile["voice"]

    n_panels = len(selected)
    focus_cycle = ("zoom_out", "zoom_face", "pan_down", "dramatic_shake")
    climax_indices = (
        {max(3, n_panels // 2), n_panels - 1}
        if n_panels >= 6
        else ({n_panels - 1} if n_panels >= 4 else ({2} if n_panels == 3 else set()))
    )
    scenes: list[dict] = []
    cursor_frame = 0
    climax_count = 0
    middle_count = 0

    for idx, panel_path in enumerate(selected, start=1):
        with Image.open(panel_path) as im:
            pw, ph = im.size
        is_tall = ph > pw * 1.18

        if idx == 1:
            camera_focus = "zoom_out" if not is_tall else "pan_down"
            beat_head = f"Awal Cerita: {short_phrase(title, 5, 'Babak Pembuka')}"
            narration = (
                f"Di awal cerita {short_phrase(title, 6, 'episode ini')}, suasana tampak tenang... "
                "tapi tatapan mata itu seperti menyimpan sesuatu yang belum terucap."
            )
        elif idx == n_panels:
            camera_focus = "zoom_out"
            beat_head = "Akhir Adegan"
            narration = (
                "Momen penutup ini bikin penasaran... kira-kira apa keputusan mereka "
                "di adegan selanjutnya? Tulis pendapatmu di kolom komentar."
            )
        elif idx in climax_indices:
            camera_focus = "dramatic_shake"
            beat_head = f"Titik Ketegangan #{idx}"
            climax_lines = (
                "Tepat di detik itu, semuanya terasa berubah... ekspresi mereka langsung menangkap "
                "ketegangan yang sulit disembunyikan.",
                "Lalu datang momen yang paling bikin deg-degan... satu kalimat, dan suasananya tidak lagi sama.",
            )
            narration = climax_lines[climax_count % len(climax_lines)]
            climax_count += 1
        else:
            camera_focus = "pan_down" if is_tall else focus_cycle[idx % len(focus_cycle)]
            # Distinct lines in order: no sentence repeats within one video (up to 8 middle beats)
            templates = [
                "Pelan-pelan, percakapan kecil ini mulai membuka isi hati yang sebenarnya...",
                "Perhatikan detail ekspresinya... ada rasa canggung, sekaligus harapan yang diam-diam tumbuh di sela dialog.",
                "Dari sudut pandang ini, kita mulai mengerti kenapa pilihan tadi terasa begitu berat... semuanya saling terhubung.",
                "Suasana makin intens, setiap tatapan terasa membawa cerita tersendiri yang bikin ikut terbawa perasaan.",
                "Ada jarak yang tak terlihat di antara mereka... dekat, tapi seperti masih saling menebak.",
                "Hal kecil yang tadi terlihat biasa, ternyata jadi petunjuk penting untuk babak berikutnya.",
                "Di balik senyum itu, ada keraguan yang belum berani diucapkan...",
                "Waktu seperti melambat, dan setiap kata terasa punya arti yang lebih dalam.",
            ]
            narration = templates[middle_count % len(templates)]
            middle_count += 1
            beat_head = f"Panel {idx}"

        dur_frames = 135 if video_format == "tiktok" else 165
        scenes.append(
            {
                "id": f"scene_{idx:02d}",
                "scene_type": "comic_motion",
                "comic_panel": f"assets/comic_panels/{panel_path.name}",
                "panel_width": pw,
                "panel_height": ph,
                "camera_focus": camera_focus,
                "ambience_track": default_amb,
                "narration": narration,
                "headline": beat_head,
                "subheadline": series_title or f"Panel {idx} dari {n_panels}",
                "bullets": [],
                "theme_color": preset["accent_color"],
                "bg_prompt": "",
                "sfx": "whoosh",
                "duration_frames": dur_frames,
                "start_frame": cursor_frame,
            }
        )
        cursor_frame += dur_frames

    source_url = clean_text(str(comic_meta.get("source_url") or trend.get("source_url") or ""))
    credit_line = f"Kredit karya asli: {series_title or title}" + (f" oleh {author}." if author else ".")
    social_meta = build_social_metadata(trend, niche, video_format, title)
    social_meta["body_caption"] = f"{social_meta['body_caption']} {credit_line}".strip()
    if "#webtoonindonesia" not in [t.lower() for t in social_meta["hashtags"]]:
        social_meta["hashtags"] = (["#webtoonindonesia", "#recapkomik"] + social_meta["hashtags"])[:8]

    width, height = (1920, 1080) if video_format == "youtube" else (1080, 1920)
    return {
        "title": title,
        "source_url": source_url,
        "brand_name": series_title or "Webtoon Recap",
        "mode": "comic_story",
        "niche": niche,
        "format": video_format,
        "fps": 30,
        "width": width,
        "height": height,
        "total_duration_frames": cursor_frame,
        "theme_id": preset["default_theme"],
        "voice_id": voice_id,
        "voice_rate": audio_profile["rate"],
        "audio_profile": audio_profile,
        "story_mood": preset["story_mood"],
        "ambient_sound": default_amb,
        "is_horror": bool(preset["is_horror"] or default_amb == "horror_cinematic.wav"),
        "comic_source": {
            "series_title": series_title,
            "episode_title": episode_title,
            "author": author,
            "source_url": source_url,
        },
        "social_metadata": social_meta,
        "scenes": scenes,
    }


def _normalize_comic_gemini_storyboard(
    raw_sb: dict,
    panel_paths: list[Path],
    fallback: dict,
    niche: str,
    video_format: str,
) -> dict:
    raw_scenes = raw_sb.get("scenes")
    if not isinstance(raw_scenes, list) or not raw_scenes:
        raise ValueError("Gemini comic response missing scenes array")

    panel_map = {p.name: p for p in panel_paths}
    preset = get_niche_preset(niche)
    normalized_scenes: list[dict] = []
    cursor_frame = 0

    for idx, panel_path in enumerate(panel_paths, start=1):
        item = raw_scenes[idx - 1] if idx - 1 < len(raw_scenes) and isinstance(raw_scenes[idx - 1], dict) else {}
        matched_name = clean_text(str(item.get("panel_file", "")))
        chosen_path = panel_map.get(matched_name, panel_path)

        with Image.open(chosen_path) as im:
            pw, ph = im.size

        fb_scene = fallback["scenes"][min(idx - 1, len(fallback["scenes"]) - 1)]
        narration = clean_text(str(item.get("narration", ""))) or fb_scene["narration"]
        headline = clean_text(str(item.get("headline", ""))) or fb_scene["headline"]
        subheadline = clean_text(str(item.get("subheadline", ""))) or fb_scene["subheadline"]

        camera_focus = item.get("camera_focus", fb_scene["camera_focus"])
        if camera_focus not in VALID_CAMERA_FOCUSES:
            camera_focus = fb_scene["camera_focus"]

        amb_track = item.get("ambience_track", fb_scene["ambience_track"])
        if amb_track not in VALID_COMIC_AMBIENCES:
            amb_track = fallback["ambient_sound"]

        sfx = item.get("sfx", "whoosh")
        if sfx not in VALID_SFX:
            sfx = "whoosh"

        dur_frames = int(item.get("duration_frames") or (135 if video_format == "tiktok" else 165))
        dur_frames = max(90, min(240, dur_frames))

        normalized_scenes.append(
            {
                "id": f"scene_{idx:02d}",
                "scene_type": "comic_motion",
                "comic_panel": f"assets/comic_panels/{chosen_path.name}",
                "panel_width": pw,
                "panel_height": ph,
                "camera_focus": camera_focus,
                "ambience_track": amb_track,
                "narration": narration,
                "headline": headline,
                "subheadline": subheadline,
                "bullets": [],
                "theme_color": preset["accent_color"],
                "bg_prompt": "",
                "sfx": "whoosh",
                "duration_frames": dur_frames,
                "start_frame": cursor_frame,
            }
        )
        cursor_frame += dur_frames

    top_amb = raw_sb.get("ambience_track", fallback["ambient_sound"])
    if top_amb not in VALID_COMIC_AMBIENCES:
        top_amb = fallback["ambient_sound"]

    audio_profile = dict(fallback["audio_profile"])
    audio_profile["ambience_track"] = top_amb

    voice_id = raw_sb.get("voice_id", fallback["voice_id"])
    if voice_id not in VALID_VOICES:
        voice_id = fallback["voice_id"]
    if niche not in ("cerita_horor", "cerita_percintaan", "cerita_keluarga", "tips_cinta"):
        audio_profile["voice"] = voice_id
    else:
        voice_id = audio_profile["voice"]

    theme_id = raw_sb.get("theme_id", fallback["theme_id"])
    if theme_id not in VALID_THEMES:
        theme_id = fallback["theme_id"]

    story_mood = raw_sb.get("story_mood", fallback["story_mood"])
    if story_mood not in VALID_STORY_MOODS:
        story_mood = fallback["story_mood"]

    out = dict(fallback)
    out.update(
        {
            "title": clean_text(str(raw_sb.get("title", ""))) or fallback["title"],
            "theme_id": theme_id,
            "voice_id": voice_id,
            "voice_rate": audio_profile["rate"],
            "audio_profile": audio_profile,
            "story_mood": story_mood,
            "ambient_sound": top_amb,
            "is_horror": bool(preset["is_horror"] or top_amb == "horror_cinematic.wav"),
            "total_duration_frames": cursor_frame,
            "social_metadata": _normalize_social_metadata(
                raw_sb.get("social_metadata"), fallback["social_metadata"]
            ),
            "scenes": normalized_scenes,
        }
    )
    return out


def generate_comic_storyboard_with_gemini(
    panel_paths: list[Path],
    comic_meta: dict,
    trend: dict,
    topic: str | None,
    api_key: str,
    niche: str,
    video_format: str,
) -> dict:
    """Send the selected comic panels to Gemini Vision (model from GEMINI_MODEL) in one multimodal request."""
    selected_panels = panel_paths[: comic_panel_limit(video_format, len(panel_paths))]
    if not selected_panels:
        raise FileNotFoundError(f"Tidak ada panel komik di {COMIC_PANELS_DIR}.")

    fallback = build_comic_fallback_storyboard(selected_panels, comic_meta, trend, topic, niche, video_format)
    preset = get_niche_preset(niche)

    system_prompt = (
        "Kamu adalah pencerita (storyteller) video recap komik/webtoon berbahasa Indonesia yang sangat ekspresif.\n"
        f"Niche: {preset['label']} ({niche}) | Format: {video_format}\n"
        f"Gaya Bahasa: {preset['style_instruction']}\n"
        "Tugasmu mengamati ekspresi karakter, bahasa tubuh, dialog/teks di dalam balon kata, pencahayaan, dan alur visual "
        "dari panel komik yang dikirimkan secara berurutan (panel diambil merata dari awal sampai akhir episode), "
        "lalu menyusun RANGKUMAN CERITA episode tersebut sebagai naskah video recap yang hidup.\n"
        "Aturan wajib:\n"
        f"- Hasilkan TEPAT {len(selected_panels)} scene secara berurutan sesuai nama file panel yang dikirim.\n"
        "- Gabungan narasi semua scene harus menjadi SATU rangkuman utuh: pembuka (siapa tokohnya & situasinya), "
        "konflik, titik balik/klimaks, lalu penutup dengan hook penasaran untuk episode berikutnya.\n"
        "- JANGAN membacakan ulang dialog satu per satu; ringkas maknanya. Sebut nama tokoh jika terlihat di teks panel.\n"
        "- Tulis narasi Bahasa Indonesia yang natural, mengalir, emosional (seperti manusia bercerita, BUKAN terjemahan kaku).\n"
        "- Sisipkan tanda jeda napas yang terasa hidup berupa tanda koma (,) dan elipsis (...) di bagian klimaks/emosional.\n"
        "- Panjang tiap narasi panel: 12–24 kata (padat, mengalir nyaman dibacakan voiceover).\n"
        "- Tentukan camera_focus terbaik untuk tiap panel:\n"
        "  * 'zoom_face' -> saat fokus ekspresi wajah/tatapan karakter.\n"
        "  * 'pan_down' -> untuk panel vertikal panjang atau membaca alur dari atas ke bawah.\n"
        "  * 'zoom_out' -> untuk adegan pembuka latar/ruangan atau penutup luas.\n"
        "  * 'dramatic_shake' -> untuk panel kejutan, konflik, pengakuan, atau klimaks emosional.\n"
        "- Tentukan ambience_track yang paling sesuai ('romantic_warm.wav', 'melancholy_rain.wav', atau 'horror_cinematic.wav').\n"
        "- Sertakan kredit judul/komik secara sopan di social_metadata.body_caption."
    )

    parts: list[dict] = [
        {
            "text": (
                "Berikut metadata & urutan panel komik untuk diceritakan menjadi storyboard JSON:\n"
                + json.dumps(
                    {
                        "series_title": comic_meta.get("series_title", ""),
                        "episode_title": comic_meta.get("episode_title", ""),
                        "author": comic_meta.get("author", ""),
                        "topic_hint": topic or "",
                        "panel_files": [p.name for p in selected_panels],
                    },
                    ensure_ascii=False,
                )
            )
        }
    ]
    for idx, p_path in enumerate(selected_panels, start=1):
        b64_data, orig_w, orig_h = _encode_panel_jpeg_b64(p_path)
        parts.append({"text": f"Panel {idx}: file={p_path.name} ({orig_w}x{orig_h}px)"})
        parts.append({"inlineData": {"mimeType": "image/jpeg", "data": b64_data}})

    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {
            "temperature": 0.72,
            "responseMimeType": "application/json",
            "responseSchema": _gemini_comic_response_schema(),
        },
    }

    body, model_used = post_gemini(payload, api_key, timeout=65)
    print(f"[00_fetch_trends] Gemini model dipakai: {model_used}")
    text_out = (
        body.get("candidates", [{}])[0]
        .get("content", {})
        .get("parts", [{}])[0]
        .get("text", "")
    )
    if not text_out:
        raise RuntimeError("Empty response text from Gemini Vision API")

    parsed = json.loads(text_out)
    return _normalize_comic_gemini_storyboard(parsed, selected_panels, fallback, niche, video_format)


def build_storyboard_smart(
    trend: dict,
    topic: str | None,
    mode: str,
    niche: str,
    video_format: str,
    requested_theme: str = "auto",
) -> tuple[dict, str]:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if mode == "comic_story":
        panel_paths, comic_meta = _load_comic_panels_and_meta()
        if not api_key:
            print("[00_fetch_trends] GEMINI_API_KEY not set; using sequential local comic narration fallback.")
            sb = build_comic_fallback_storyboard(panel_paths, comic_meta, trend, topic, niche, video_format)
            engine = "comic_local_fallback"
        else:
            try:
                print(
                    f"[00_fetch_trends] Analyzing {comic_panel_limit(video_format, len(panel_paths))} "
                    f"comic panel(s) via Gemini Vision ({', '.join(gemini_model_candidates())})..."
                )
                sb = generate_comic_storyboard_with_gemini(
                    panel_paths, comic_meta, trend, topic, api_key, niche, video_format
                )
                engine = "gemini-vision"
            except Exception as exc:
                print(
                    f"[00_fetch_trends] Gemini Vision failed ({exc}); "
                    "falling back to sequential local comic generator."
                )
                sb = build_comic_fallback_storyboard(panel_paths, comic_meta, trend, topic, niche, video_format)
                engine = "comic_local_fallback"
    elif not api_key:
        print("[00_fetch_trends] GEMINI_API_KEY not set; using local Creative Angle Matrix.")
        sb = build_storyboard(trend, topic, mode=mode, niche=niche, video_format=video_format)
        engine = "local_matrix"
    else:
        try:
            print(
                f"[00_fetch_trends] Generating {video_format}/{niche} script via Gemini ({gemini_model_candidates()[0]})..."
            )
            sb = generate_storyboard_with_gemini(trend, topic, api_key, mode, niche, video_format)
            engine = "gemini"
        except Exception as exc:
            print(
                f"[00_fetch_trends] Gemini request failed ({exc}); "
                "falling back to local Creative Angle Matrix."
            )
            sb = build_storyboard(trend, topic, mode=mode, niche=niche, video_format=video_format)
            engine = "local_matrix_fallback"

    sb["theme_selection"] = requested_theme
    sb["theme_id"] = resolve_theme_with_history(
        requested_theme,
        sb.get("theme_id", "midnight_gold"),
        trend.get("source_url", ""),
        dark_only=bool(sb.get("is_horror") or mode == "comic_story"),
        storyboard=sb,
    )
    return sb, engine


def main() -> None:
    load_dotenv(ROOT_DIR / ".env")
    parser = argparse.ArgumentParser(description="Universal Multi-Format & Multi-Niche Trend Fetcher")
    parser.add_argument("--mode", type=str, default="promosi", choices=list(VALID_MODES))
    parser.add_argument("--niche", type=str, default="umum", choices=list(NICHE_IDS))
    parser.add_argument("--format", dest="video_format", type=str, default="tiktok", choices=list(VALID_FORMATS))
    parser.add_argument("--ref", type=str, default="", help="Reference URL (website or TikTok)")
    parser.add_argument("--url", type=str, default="", help="Alias for --ref")
    parser.add_argument("--comic-url", type=str, default="", help="Webtoon/comic episode URL (for comic_story)")
    parser.add_argument("--comic-dir", type=str, default="", help="Local comic panels directory (for comic_story)")
    parser.add_argument("--topic", type=str, default="", help="Optional topic/idea when not using --ref")
    parser.add_argument("--theme", type=str, default="auto", choices=["auto", *VALID_THEMES])
    parser.add_argument("--image", type=str, default="", help="Optional product image path or URL")
    parser.add_argument("--price", type=str, default="", help="Optional promo price badge (e.g. 'Rp 2.899.000')")
    parser.add_argument("--promo", type=str, default="", help="Optional promo tag (e.g. 'Diskon 30%%')")
    parser.add_argument("--usp", type=str, default="", help="Optional product selling points separated by ';'")
    parser.add_argument("--type", dest="content_type", type=str, default="", choices=["", *CONTENT_TYPES])
    parser.add_argument("--subtype", type=str, default="", help="Subtype for --type (see content_filters.py)")
    parser.add_argument("--voice", dest="voice_gender", type=str, default="auto", choices=list(VOICE_GENDERS))
    parser.add_argument("--brand", type=str, default=None, help="Tips: brand to mention (empty = neutral)")
    args = parser.parse_args()

    ref_url = sanitize_ref_url(args.comic_url or args.ref or args.url)
    TRENDS_DIR.mkdir(parents=True, exist_ok=True)
    SCRIPTS_DIR.mkdir(parents=True, exist_ok=True)

    preset = get_niche_preset(args.niche)

    if args.mode == "comic_story":
        _, comic_meta = _load_comic_panels_and_meta()
        effective_topic = (
            args.topic
            or clean_text(str(comic_meta.get("episode_title") or comic_meta.get("series_title") or ""))
            or preset["label"]
        )
        source_url = clean_text(str(comic_meta.get("source_url") or ref_url or args.comic_dir or ""))
        trend_data = {
            "source_url": source_url,
            "ref_kind": "comic",
            "brand_name": clean_text(str(comic_meta.get("series_title") or "Webtoon Recap")),
            "title": effective_topic,
            "meta_description": effective_topic,
            "h1": [effective_topic],
            "h2": [],
            "h3": [],
            "pain_points": [],
            "features": [],
            "paragraphs": [],
            "candidate_images": [],
            "scraped_at": datetime.now(timezone.utc).isoformat(),
        }
    elif ref_url:
        print(f"[00_fetch_trends] Extracting reference URL: {ref_url}")
        trend_data = scrape_url(ref_url)
    else:
        effective_topic = args.topic or preset["label"]
        print(f"[00_fetch_trends] Building trend profile for niche={args.niche}, topic={effective_topic}")
        trend_data = {
            "source_url": "",
            "ref_kind": "topic",
            "brand_name": "etalase.online",
            "title": effective_topic,
            "meta_description": effective_topic,
            "h1": [effective_topic],
            "h2": [],
            "h3": [],
            "pain_points": [],
            "features": [],
            "paragraphs": [],
            "candidate_images": [],
            "scraped_at": datetime.now(timezone.utc).isoformat(),
        }

    realtime = gather_realtime_trends(args.niche, args.topic or trend_data.get("title"))
    trend_data["google_trends_id"] = realtime.get("google_trends_id", [])
    trend_data["public_questions"] = realtime.get("public_questions", [])
    if args.image:
        cand = list(trend_data.get("candidate_images") or [])
        trend_data["candidate_images"] = [args.image] + [c for c in cand if c != args.image]
    if args.price:
        trend_data["price_label"] = clean_text(args.price)
    if args.promo:
        trend_data["promo_badge"] = clean_text(args.promo)
    if args.usp:
        usps = [clean_text(x) for x in re.split(r"[;|]+", args.usp) if clean_text(x)]
        if usps:
            trend_data["features"] = usps + [f for f in trend_data.get("features", []) if f not in usps]
    print(
        f"[00_fetch_trends] Realtime trends -> {len(trend_data['google_trends_id'])} RSS ID, "
        f"{len(trend_data['public_questions'])} Autocomplete queries"
    )

    # Tips are neutral unless --brand is given: build with a sentinel and
    # rewrite it after the storyboard exists (see content_filters.finalize_brand).
    tips_brand: str | None = None
    if args.content_type == "tips":
        tips_brand = clean_text(args.brand or "")
        trend_data["brand_name"] = BRAND_SENTINEL

    trend_path = TRENDS_DIR / "latest_trend.json"
    trend_path.write_text(json.dumps(trend_data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[00_fetch_trends] Saved trend data -> {trend_path}")

    storyboard, engine = build_storyboard_smart(
        trend_data,
        args.topic or None,
        mode=args.mode,
        niche=args.niche,
        video_format=args.video_format,
        requested_theme=args.theme,
    )
    if tips_brand is not None:
        finalize_brand(storyboard, tips_brand)
    if args.content_type:
        apply_filters_to_storyboard(
            storyboard,
            content_type=args.content_type,
            subtype=args.subtype,
            voice_gender=args.voice_gender,
            variation_offset=len(_load_recent_videos()),
        )
        print(
            f"[00_fetch_trends] Filter -> type={args.content_type}/{args.subtype}, "
            f"voice={storyboard['voice_gender']} ({storyboard['voice_id']}, f5_ref="
            f"{storyboard['audio_profile'].get('f5_ref')}), cast={len(storyboard['cast'])} karakter"
        )
    storyboard_path = SCRIPTS_DIR / "storyboard.json"
    storyboard_path.write_text(json.dumps(storyboard, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"[00_fetch_trends] Generated storyboard via {engine} "
        f"[mode={args.mode}, niche={args.niche}, format={args.video_format}, "
        f"theme={storyboard['theme_id']}, voice={storyboard['voice_id']}] "
        f"({len(storyboard['scenes'])} scenes, ~{math.ceil(storyboard['total_duration_frames'] / 30)}s) -> {storyboard_path}"
    )


if __name__ == "__main__":
    main()
