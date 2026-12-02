"""
svg_art_director.py
Real-time Indonesian trend hunting (Google Trends RSS ID + Google Autocomplete),
10-video anti-repetition history tracking, and unique multi-layer 2D procedural
SVG artwork generation per story scene.
"""

from __future__ import annotations

import hashlib
import xml.etree.ElementTree as ET
from typing import Iterable

import requests

LAYOUT_VARIANTS = (
    "full_bleed_cinema",
    "pov_first_person",
    "comic_panels",
    "kinetic_editorial",
    "diary_note",
    "split_silhouette",
)

PROMO_LAYOUTS = (
    "poster_depth_hero",
    "closeup_zoom_callout",
    "sticker_collage_reel",
    "diagonal_split_versus",
    "spotlight_pedestal",
    "editorial_tip_slide",
)

MOTION_PRIMITIVES = (
    "slow_zoom",
    "pan_horizontal",
    "handheld_shake",
    "floating_layers",
    "light_flicker",
)

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
)


def fetch_google_trends_rss(limit: int = 10) -> list[str]:
    """Fetch top trending topics from Google Trends Indonesia RSS feed."""
    url = "https://trends.google.com/trending/rss?geo=ID"
    try:
        resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=6)
        if resp.status_code != 200:
            return []
        root = ET.fromstring(resp.text)
        titles: list[str] = []
        for item in root.findall("./channel/item"):
            t_el = item.find("title")
            if t_el is not None and t_el.text:
                val = " ".join(t_el.text.split()).strip()
                if val and val not in titles:
                    titles.append(val)
            if len(titles) >= limit:
                break
        return titles
    except Exception:
        return []


def fetch_google_autocomplete_id(queries: Iterable[str], limit_per_query: int = 5) -> list[str]:
    """Fetch real Indonesian search queries / public questions via Google Autocomplete."""
    endpoint = "https://suggestqueries.google.com/complete/search"
    suggestions: list[str] = []
    seen: set[str] = set()
    for q in queries:
        seed = " ".join((q or "").split()).strip()
        if not seed:
            continue
        try:
            resp = requests.get(
                endpoint,
                params={"client": "firefox", "hl": "id", "gl": "id", "q": seed},
                headers={"User-Agent": USER_AGENT},
                timeout=5,
            )
            if resp.status_code != 200:
                continue
            payload = resp.json()
            items = payload[1] if isinstance(payload, list) and len(payload) > 1 else []
            count = 0
            for raw in items:
                s = " ".join(str(raw).split()).strip()
                if s and s.lower() not in seen:
                    seen.add(s.lower())
                    suggestions.append(s)
                    count += 1
                if count >= limit_per_query:
                    break
        except Exception:
            continue
    return suggestions


def gather_realtime_trends(niche: str, topic: str | None) -> dict:
    """Combine Google Trends RSS (ID) + Autocomplete into fresh creative hooks."""
    topic_seed = (topic or "").strip()
    niche_clean = niche.replace("_", " ")
    seeds = []
    if topic_seed:
        words = topic_seed.split()
        seeds.append(" ".join(words[:4]))
        seeds.append(f"kenapa {' '.join(words[:3])}")
    seeds.append(f"cerita {niche_clean}" if "cerita" not in niche else niche_clean)
    seeds.append(f"fakta {niche_clean}")

    rss_trends = fetch_google_trends_rss(limit=8)
    autocomplete_qs = fetch_google_autocomplete_id(seeds, limit_per_query=4)
    return {
        "google_trends_id": rss_trends,
        "public_questions": autocomplete_qs,
    }


def choose_non_repeating_layouts(
    num_scenes: int,
    recent_videos: list[dict],
    seed_text: str,
    is_horror: bool = False,
) -> list[str]:
    """
    Pick a non-boxy layout_variant sequence across all 6 variants without repeating
    the opening layout or exact sequence used in recent videos.
    """
    digest = int(hashlib.sha256(seed_text.encode("utf-8")).hexdigest()[:8], 16)
    last_layouts = recent_videos[-1].get("layout_sequence", []) if recent_videos else []
    last_first = last_layouts[0] if last_layouts else ""

    base_order = (
        [
            "full_bleed_cinema",
            "pov_first_person",
            "comic_panels",
            "kinetic_editorial",
            "diary_note",
            "split_silhouette",
        ]
        if is_horror
        else [
            "full_bleed_cinema",
            "kinetic_editorial",
            "comic_panels",
            "pov_first_person",
            "split_silhouette",
            "diary_note",
        ]
    )

    shift = digest % len(base_order)
    rotated = base_order[shift:] + base_order[:shift]
    if rotated[0] == last_first:
        rotated = rotated[1:] + rotated[:1]

    seq: list[str] = []
    for i in range(num_scenes):
        candidate = rotated[i % len(rotated)]
        if seq and candidate == seq[-1]:
            candidate = rotated[(i + 1) % len(rotated)]
        seq.append(candidate)
    return seq


def choose_non_repeating_promo_layouts(
    num_scenes: int,
    recent_videos: list[dict],
    seed_text: str,
    niche: str,
    is_marketplace: bool = False,
) -> list[str]:
    """
    Pick varied, non-boxy frame choreography for promo, affiliate, website, and tips themes,
    avoiding identical consecutive layouts or repeating recent history openers.
    """
    digest = int(hashlib.sha256(seed_text.encode("utf-8")).hexdigest()[:8], 16)
    last_layouts = recent_videos[-1].get("layout_sequence", []) if recent_videos else []
    last_first = last_layouts[0] if last_layouts else ""

    if is_marketplace or niche in ("promosi_product", "tips_affiliate"):
        sequences = [
            ["poster_depth_hero", "closeup_zoom_callout", "sticker_collage_reel", "diagonal_split_versus", "spotlight_pedestal"],
            ["sticker_collage_reel", "poster_depth_hero", "closeup_zoom_callout", "diagonal_split_versus", "spotlight_pedestal"],
            ["poster_depth_hero", "diagonal_split_versus", "closeup_zoom_callout", "sticker_collage_reel", "spotlight_pedestal"],
        ]
    elif niche in ("tips_antigravity", "tips_claude", "tips_umkm", "tips_antar_pria", "tips_antar_wanita"):
        sequences = [
            ["editorial_tip_slide", "sticker_collage_reel", "diagonal_split_versus", "closeup_zoom_callout", "spotlight_pedestal"],
            ["poster_depth_hero", "editorial_tip_slide", "diagonal_split_versus", "sticker_collage_reel", "spotlight_pedestal"],
            ["sticker_collage_reel", "editorial_tip_slide", "poster_depth_hero", "diagonal_split_versus", "spotlight_pedestal"],
        ]
    else:
        sequences = [
            ["poster_depth_hero", "editorial_tip_slide", "sticker_collage_reel", "diagonal_split_versus", "spotlight_pedestal"],
            ["editorial_tip_slide", "poster_depth_hero", "diagonal_split_versus", "sticker_collage_reel", "spotlight_pedestal"],
        ]

    base = list(sequences[digest % len(sequences)])
    if base[0] == last_first and len(sequences) > 1:
        base = list(sequences[(digest + 1) % len(sequences)])

    out: list[str] = []
    for i in range(num_scenes):
        out.append(base[i % len(base)])
    return out


def sanitize_custom_svg(raw_svg: str) -> str:
    """Validate minimal <svg>...</svg> structure and reject malformed blocks."""
    s = (raw_svg or "").strip()
    if "<svg" in s and "</svg>" in s:
        start = s.find("<svg")
        end = s.rfind("</svg>") + len("</svg>")
        return s[start:end]
    return ""


def _mood_colors(story_mood: str) -> tuple[str, str, str, str, str]:
    """Return (skyTop, skyBottom, accentGlow, silhouetteDark, lightWarm)."""
    palettes = {
        "horror_mist": ("#05070D", "#191118", "#EF4444", "#020306", "#FDE047"),
        "rainy_melancholy": ("#081020", "#1E293B", "#38BDF8", "#050914", "#BAE6FD"),
        "romantic_sunset": ("#1D1030", "#9D3253", "#FB923C", "#11091D", "#FDE68A"),
        "warm_home": ("#1A121C", "#422214", "#F59E0B", "#140D0B", "#FEF08A"),
        "sunrise_hope": ("#1E293B", "#D97706", "#FBBF24", "#14100C", "#FEF9C3"),
        "tech_modern": ("#040814", "#10233F", "#22D3EE", "#060D1A", "#A5F3FC"),
    }
    return palettes.get(story_mood, palettes["horror_mist"])


def generate_procedural_scene_svg(
    scene_idx: int,
    topic: str,
    niche: str,
    story_mood: str,
    video_format: str,
) -> str:
    """
    Generate a unique, richly layered 2D SVG scene tailored to the beat index,
    topic keywords (e.g., lantai dua, jendela, jam 2 pagi), and story_mood.
    """
    is_landscape = video_format == "youtube"
    w, h = (1920, 1080) if is_landscape else (1080, 1920)
    sky_top, sky_bot, glow, sil, warm = _mood_colors(story_mood)
    low_topic = (topic or "").lower()
    is_horror = niche == "cerita_horor" or story_mood == "horror_mist"

    # Normalized anchor multipliers so art looks crisp in both 9:16 and 16:9
    cx = w * 0.5
    cy = h * 0.52

    if is_horror:
        beat = scene_idx % 5
        if beat == 0:
            # Two-story house exterior at night with glowing 2nd-floor window & bare branches
            hx = cx - 240
            hy = cy - 120
            clock_label = "02:00" if ("2" in low_topic or "dua" in low_topic) else "00:00"
            return (
                f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
                f'<defs><linearGradient id="bg0" x1="0" y1="0" x2="0" y2="1">'
                f'<stop offset="0%" stop-color="{sky_top}"/><stop offset="100%" stop-color="{sky_bot}"/></linearGradient>'
                f'<radialGradient id="winGlow" cx="50%" cy="50%" r="50%">'
                f'<stop offset="0%" stop-color="{warm}" stop-opacity="0.78"/>'
                f'<stop offset="100%" stop-color="{glow}" stop-opacity="0"/></radialGradient></defs>'
                f'<rect width="{w}" height="{h}" fill="url(#bg0)"/>'
                f'<circle cx="{w*0.22:.0f}" cy="{h*0.20:.0f}" r="90" fill="#CBD5E1" opacity="0.24"/>'
                f'<circle cx="{w*0.22:.0f}" cy="{h*0.20:.0f}" r="54" fill="#E2E8F0" opacity="0.72"/>'
                # Dead Twisted Trees
                f'<path d="M {hx-130} {hy+380} Q {hx-90} {hy+180} {hx-160} {hy-20} M {hx-115} {hy+140} L {hx-40} {hy+70}" '
                f'stroke="{sil}" stroke-width="18" fill="none" stroke-linecap="round"/>'
                f'<path d="M {hx+610} {hy+380} Q {hx+570} {hy+160} {hx+640} {hy-40} M {hx+590} {hy+150} L {hx+510} {hy+80}" '
                f'stroke="{sil}" stroke-width="18" fill="none" stroke-linecap="round"/>'
                # Two-story house body + pitched roof
                f'<polygon points="{hx-30},{hy+30} {cx},{hy-160} {hx+510},{hy+30}" fill="{sil}"/>'
                f'<rect x="{hx}" y="{hy+30}" width="480" height="390" fill="{sil}"/>'
                f'<rect x="{hx+360}" y="{hy-125}" width="48" height="110" fill="{sil}"/>'
                # Ground floor dark porch & door
                f'<rect x="{cx-45}" y="{hy+275}" width="90" height="145" rx="4" fill="#0B0F17" stroke="#1E293B" stroke-width="3"/>'
                f'<rect x="{hx+55}" y="{hy+255}" width="84" height="90" rx="4" fill="#090D16" stroke="#1E293B" stroke-width="3"/>'
                f'<rect x="{hx+341}" y="{hy+255}" width="84" height="90" rx="4" fill="#090D16" stroke="#1E293B" stroke-width="3"/>'
                # Highlighted 2nd-floor window + glow halo + tapping silhouette shadow inside
                f'<circle cx="{cx:.0f}" cy="{hy+125}" r="145" fill="url(#winGlow)"/>'
                f'<rect x="{cx-56}" y="{hy+68}" width="112" height="118" rx="6" fill="{warm}" opacity="0.88"/>'
                f'<circle cx="{cx+12}" cy="{hy+114}" r="18" fill="#1E1410" opacity="0.82"/>'
                f'<path d="M {cx-6} {hy+186} C {cx-6} {hy+132} {cx+32} {hy+132} {cx+32} {hy+186} Z" fill="#1E1410" opacity="0.82"/>'
                f'<line x1="{cx:.0f}" y1="{hy+68}" x2="{cx:.0f}" y2="{hy+186}" stroke="{sil}" stroke-width="7"/>'
                f'<line x1="{cx-56}" y1="{hy+126}" x2="{cx+56}" y2="{hy+126}" stroke="{sil}" stroke-width="7"/>'
                # Ground horizon + drifting mist ellipses
                f'<rect x="0" y="{hy+410}" width="{w}" height="{h-(hy+410):.0f}" fill="{sil}"/>'
                f'<ellipse cx="{cx-120}" cy="{hy+405}" rx="380" ry="42" fill="#94A3B8" opacity="0.16"/>'
                f'<ellipse cx="{cx+160}" cy="{hy+430}" rx="420" ry="50" fill="#94A3B8" opacity="0.12"/>'
                f'<text x="{cx:.0f}" y="{hy+225}" text-anchor="middle" fill="{glow}" opacity="0.55" font-size="22" font-family="monospace" font-weight="bold">{clock_label} • LT. 2</text>'
                f'</svg>'
            )

        if beat == 1:
            # Close-up tall 2nd floor glass window panes with knocking ripple + eerie hand silhouette
            wx, wy = cx - 220, cy - 260
            return (
                f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
                f'<defs><linearGradient id="bg1" x1="0" y1="0" x2="0" y2="1">'
                f'<stop offset="0%" stop-color="#030509"/><stop offset="100%" stop-color="#130D14"/></linearGradient></defs>'
                f'<rect width="{w}" height="{h}" fill="url(#bg1)"/>'
                # Bedroom wall silhouette + window cutout
                f'<rect x="{wx}" y="{wy}" width="440" height="560" rx="10" fill="#0B1324" stroke="#334155" stroke-width="14"/>'
                f'<circle cx="{wx+320}" cy="{wy+110}" r="36" fill="#E2E8F0" opacity="0.32"/>'
                # Shadowy figure outside window pane reaching up to tap glass
                f'<path d="M {cx-70} {wy+560} C {cx-70} {wy+340} {cx+65} {wy+340} {cx+65} {wy+560} Z" fill="#020306"/>'
                f'<circle cx="{cx-5}" cy="{wy+290}" r="42" fill="#020306"/>'
                f'<circle cx="{cx+12}" cy="{wy+286}" r="4" fill="{glow}"/>'
                f'<circle cx="{cx-10}" cy="{wy+286}" r="4" fill="{glow}"/>'
                # Raised hand pressing on upper glass pane + acoustic knock rings
                f'<path d="M {cx+42} {wy+400} L {cx+88} {wy+250} L {cx+108} {wy+255} L {cx+66} {wy+410} Z" fill="#020306"/>'
                f'<circle cx="{cx+98}" cy="{wy+244}" r="18" fill="none" stroke="{glow}" stroke-width="3" opacity="0.9"/>'
                f'<circle cx="{cx+98}" cy="{wy+244}" r="42" fill="none" stroke="{glow}" stroke-width="2" opacity="0.55"/>'
                f'<circle cx="{cx+98}" cy="{wy+244}" r="70" fill="none" stroke="{glow}" stroke-width="1.5" opacity="0.3"/>'
                # Window mullion crossbars & curtains
                f'<line x1="{cx:.0f}" y1="{wy}" x2="{cx:.0f}" y2="{wy+560}" stroke="#1E293B" stroke-width="14"/>'
                f'<line x1="{wx}" y1="{wy+280}" x2="{wx+440}" y2="{wy+280}" stroke="#1E293B" stroke-width="14"/>'
                f'<path d="M {wx-10} {wy-10} Q {wx+75} {wy+260} {wx+28} {wy+575} L {wx-25} {wy+575} Z" fill="#07090F"/>'
                f'<path d="M {wx+450} {wy-10} Q {wx+365} {wy+260} {wx+412} {wy+575} L {wx+465} {wy+575} Z" fill="#07090F"/>'
                # Wall clock nearby showing 02:00
                f'<circle cx="{wx+515}" cy="{wy+140}" r="54" fill="#0F172A" stroke="#475569" stroke-width="6"/>'
                f'<line x1="{wx+515}" y1="{wy+140}" x2="{wx+540}" y2="{wy+126}" stroke="{glow}" stroke-width="4" stroke-linecap="round"/>'
                f'<line x1="{wx+515}" y1="{wy+140}" x2="{wx+515}" y2="{wy+102}" stroke="#F8FAFC" stroke-width="3" stroke-linecap="round"/>'
                f'</svg>'
            )

        if beat == 2:
            # First-person POV dark wooden staircase up to 2nd floor landing + swinging bulb
            return (
                f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
                f'<rect width="{w}" height="{h}" fill="#030408"/>'
                f'<polygon points="0,0 {cx-240:.0f},{cy-240:.0f} {cx-240:.0f},{cy+220:.0f} 0,{h}" fill="#090D16"/>'
                f'<polygon points="{w},0 {cx+240:.0f},{cy-240:.0f} {cx+240:.0f},{cy+220:.0f} {w},{h}" fill="#090D16"/>'
                # 2nd floor landing doorway ajar + glowing sliver of red/amber light
                f'<rect x="{cx-100:.0f}" y="{cy-180:.0f}" width="200" height="360" fill="#04050A" stroke="#1E293B" stroke-width="5"/>'
                f'<polygon points="{cx-100:.0f},{cy-180:.0f} {cx-35:.0f},{cy-160:.0f} {cx-35:.0f},{cy+180:.0f} {cx-100:.0f},{cy+180:.0f}" fill="{glow}" opacity="0.28"/>'
                # Shadowy figure peeking from ajar door crack
                f'<circle cx="{cx-48:.0f}" cy="{cy-35:.0f}" r="22" fill="#020306"/>'
                f'<circle cx="{cx-42:.0f}" cy="{cy-38:.0f}" r="3.5" fill="{glow}"/>'
                # Stair steps descending toward camera
                + "".join(
                    f'<rect x="{cx-210-i*38:.0f}" y="{cy+180+i*54:.0f}" width="{420+i*76:.0f}" height="28" fill="#0F172A" stroke="#1E293B" stroke-width="2"/>'
                    for i in range(6)
                )
                + f'<polygon points="{cx:.0f},{cy-340:.0f} {cx-260:.0f},{cy+260:.0f} {cx+260:.0f},{cy+260:.0f}" fill="{warm}" opacity="0.10"/>'
                f'<circle cx="{cx:.0f}" cy="{cy-340:.0f}" r="14" fill="{warm}" opacity="0.88"/>'
                f'<line x1="{cx:.0f}" y1="0" x2="{cx:.0f}" y2="{cy-340:.0f}" stroke="#475569" stroke-width="4"/>'
                f'</svg>'
            )

        if beat == 3:
            # Close-up wooden sill / glass corner with wet handprint & muddy footprints
            return (
                f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
                f'<rect width="{w}" height="{h}" fill="#06080E"/>'
                f'<rect x="0" y="{cy+120:.0f}" width="{w}" height="{h-(cy+120):.0f}" fill="#141115"/>'
                # Pale moonlight beam diagonal across floor
                f'<polygon points="{cx-160:.0f},0 {cx+220:.0f},0 {cx+420:.0f},{h} {cx-320:.0f},{h}" fill="#94A3B8" opacity="0.12"/>'
                # Footprints leading toward window
                + "".join(
                    f'<ellipse cx="{cx-60+(i%2)*90:.0f}" cy="{cy+200+i*78:.0f}" rx="20" ry="42" fill="#020305" stroke="{glow}" stroke-opacity="0.35" stroke-width="2" transform="rotate({-8 if i%2==0 else 8}, {cx-60+(i%2)*90:.0f}, {cy+200+i*78:.0f})"/>'
                    for i in range(4)
                )
                + f'</svg>'
            )

        # Beat 4: Tall ominous doorway silhouette against crimson/dawn mist
        return (
            f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
            f'<defs><linearGradient id="bg4" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0%" stop-color="#05070E"/><stop offset="100%" stop-color="#2D1216"/></linearGradient></defs>'
            f'<rect width="{w}" height="{h}" fill="url(#bg4)"/>'
            f'<rect x="{cx-150:.0f}" y="{cy-260:.0f}" width="300" height="580" fill="#18121B" stroke="{glow}" stroke-opacity="0.45" stroke-width="4"/>'
            f'<path d="M {cx-62:.0f} {cy+320:.0f} C {cx-62:.0f} {cy+60:.0f} {cx+62:.0f} {cy+60:.0f} {cx+62:.0f} {cy+320:.0f} Z" fill="#020306"/>'
            f'<circle cx="{cx:.0f}" cy="{cy+10:.0f}" r="42" fill="#020306"/>'
            f'<circle cx="{cx-14:.0f}" cy="{cy+6:.0f}" r="4.5" fill="{glow}"/>'
            f'<circle cx="{cx+14:.0f}" cy="{cy+6:.0f}" r="4.5" fill="{glow}"/>'
            f'<rect x="0" y="{cy+320:.0f}" width="{w}" height="{h-(cy+320):.0f}" fill="#020306"/>'
            f'</svg>'
        )

    # Non-horror emotional / romance / family / life multi-layer SVGs
    beat = scene_idx % 4
    if beat == 0:
        return (
            f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
            f'<defs><linearGradient id="rb0" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0%" stop-color="{sky_top}"/><stop offset="100%" stop-color="{sky_bot}"/></linearGradient></defs>'
            f'<rect width="{w}" height="{h}" fill="url(#rb0)"/>'
            f'<circle cx="{cx:.0f}" cy="{cy-40:.0f}" r="185" fill="{warm}" opacity="0.22"/>'
            f'<circle cx="{cx:.0f}" cy="{cy-40:.0f}" r="110" fill="{warm}" opacity="0.88"/>'
            f'<path d="M 0 {cy+200:.0f} Q {cx:.0f} {cy+140:.0f} {w} {cy+210:.0f} L {w} {h} L 0 {h} Z" fill="{sil}"/>'
            f'<rect x="{cx-190:.0f}" y="{cy+120:.0f}" width="380" height="18" rx="6" fill="#0B0614"/>'
            f'<circle cx="{cx-85:.0f}" cy="{cy+15:.0f}" r="30" fill="{sil}"/>'
            f'<path d="M {cx-120:.0f} {cy+135:.0f} C {cx-120:.0f} {cy+48:.0f} {cx-50:.0f} {cy+48:.0f} {cx-50:.0f} {cy+135:.0f} Z" fill="{sil}"/>'
            f'<circle cx="{cx+85:.0f}" cy="{cy+18:.0f}" r="28" fill="{sil}"/>'
            f'<path d="M {cx+52:.0f} {cy+135:.0f} C {cx+52:.0f} {cy+50:.0f} {cx+118:.0f} {cy+50:.0f} {cx+118:.0f} {cy+135:.0f} Z" fill="{sil}"/>'
            f'</svg>'
        )
    if beat == 1:
        return (
            f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
            f'<rect width="{w}" height="{h}" fill="{sky_top}"/>'
            f'<circle cx="{cx-140:.0f}" cy="{cy-120:.0f}" r="55" fill="{glow}" opacity="0.35"/>'
            f'<circle cx="{cx+160:.0f}" cy="{cy-60:.0f}" r="42" fill="{warm}" opacity="0.35"/>'
            f'<rect x="{cx-260:.0f}" y="{cy-260:.0f}" width="520" height="520" rx="18" fill="#0F172A" stroke="#334155" stroke-width="14" opacity="0.65"/>'
            f'<line x1="{cx:.0f}" y1="{cy-260:.0f}" x2="{cx:.0f}" y2="{cy+260:.0f}" stroke="#1E293B" stroke-width="12"/>'
            f'<line x1="{cx-260:.0f}" y1="{cy:.0f}" x2="{cx+260:.0f}" y2="{cy:.0f}" stroke="#1E293B" stroke-width="12"/>'
            f'<rect x="{cx+30:.0f}" y="{cy+40:.0f}" width="44" height="72" rx="8" fill="#38BDF8" opacity="0.9"/>'
            f'</svg>'
        )
    if beat == 2:
        return (
            f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
            f'<defs><linearGradient id="rb2" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0%" stop-color="#090D1A"/><stop offset="100%" stop-color="{sky_bot}"/></linearGradient></defs>'
            f'<rect width="{w}" height="{h}" fill="url(#rb2)"/>'
            f'<circle cx="{cx+220:.0f}" cy="{cy-280:.0f}" r="56" fill="#FEF08A" opacity="0.88"/>'
            f'<circle cx="{cx+242:.0f}" cy="{cy-294:.0f}" r="48" fill="#090D1A"/>'
            f'<rect x="0" y="{cy+220:.0f}" width="{w}" height="{h-(cy+220):.0f}" fill="{sil}"/>'
            f'<circle cx="{cx:.0f}" cy="{cy+20:.0f}" r="36" fill="{sil}"/>'
            f'<path d="M {cx-48:.0f} {cy+225:.0f} C {cx-48:.0f} {cy+68:.0f} {cx+48:.0f} {cy+68:.0f} {cx+48:.0f} {cy+225:.0f} Z" fill="{sil}"/>'
            f'</svg>'
        )
    return (
        f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
        f'<defs><linearGradient id="rb3" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{sky_top}"/><stop offset="100%" stop-color="{sky_bot}"/></linearGradient></defs>'
        f'<rect width="{w}" height="{h}" fill="url(#rb3)"/>'
        f'<circle cx="{cx:.0f}" cy="{cy+80:.0f}" r="140" fill="{warm}" opacity="0.9"/>'
        f'<path d="M 0 {cy+200:.0f} Q {cx:.0f} {cy+120:.0f} {w} {cy+200:.0f} L {w} {h} L 0 {h} Z" fill="{sil}"/>'
        f'</svg>'
    )
