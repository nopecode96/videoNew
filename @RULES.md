# @RULES.md — Faceless Video Factory v2 Architecture & UI Rules

## 1. Platform & Prinsip Arsitektur
- **Target Hardware:** macOS Apple Silicon (`arm64` / M1), menggunakan binary native `@remotion/compositor-darwin-arm64`.
- **Dual Format Video:**
  - `tiktok`: Portrait 9:16 (`1080x1920`), `30 fps`, target 25–45 detik (5–7 adegan).
  - `youtube`: Landscape 16:9 (`1920x1080`), `30 fps`, target 90–180 detik (12–18 adegan terstruktur: Intro -> Poin Utama -> Studi Kasus -> Penutup).
- **100% Gratis & Lokal:**
  - TTS utama menggunakan **F5-TTS-INDO-FINETUNE-V2 4-bit MLX** (`models/f5-tts-indo-mlx/model_v1_4b.safetensors`, ~1,0 GB RAM Apple Silicon MLX) dengan preset klip referensi mood (`f5_ref` per niche) dan sinkronisasi subtitle energi RMS; opsi **VoxCPM2** (`tools/llama.cpp-omni/build/bin/voxcpm2-cli`) atau *fallback* `edge-tts` (`--tts-engine auto | f5 | voxcpm2 | edge`).
  - **Pseudo Image-to-Video (Rp 0):** Ekstraksi gambar produk/hero dari URL target dan penghapusan latar lokal menggunakan `rembg` + `onnxruntime` (`CPUExecutionProvider`) menjadi `03_assets/product_cutout.png`, dianimasikan dengan `<PseudoImageToVideo />` (3D tilt, floating, glossy shimmer, radial glow + bokeh SVG, camera push/pull).
  - Visual 2D menggunakan vektor SVG prosedural + React (`spring`, `interpolate`) + Tailwind CSS.
  - Gemini API (`gemini-3.8-flash`) dan Cloudflare Image Worker bersifat opsional di `.env` (fallback otomatis lokal untuk Gemini jika tidak tersedia/error; untuk CF Image Worker gagal eksplisit jika diisi dan error).

---

## 2. Parameter CLI `run_factory.py`
```bash
.venv/bin/python run_factory.py \
  --mode promosi \
  --niche promosi_website \
  --format tiktok \
  --ref "https://rafa.etalase.online" \
  --output "04_final_video/rafa_v1.mp4"
```
- `--mode`: `promosi` | `storytelling` | `comic_story` (default: `promosi`).
- `--comic-url`: Opsional (untuk `--mode comic_story`) — URL episode Webtoon/komik untuk diekstrak & dipotong panel vertikalnya otomatis ke `03_assets/comic_panels/`.
- `--comic-dir`: Opsional (untuk `--mode comic_story`) — path folder lokal berisi panel komik (`.png`/`.jpg`/`.webp`) yang diurutkan otomatis.
- `--niche`: Salah satu dari 15 preset di `pipeline/niche_presets.py`:
  `umum`, `promosi_website`, `promosi_product`, `cerita_percintaan`, `cerita_keluarga`, `cerita_kehidupan`, `cerita_horor`, `cerita_bebas`, `tips_umkm`, `tips_affiliate`, `tips_antigravity`, `tips_claude`, `tips_antar_pria`, `tips_antar_wanita`, `tips_cinta`.
- `--format`: `tiktok` (`1080x1920`) | `youtube` (`1920x1080`).
- `--ref` (alias `--url`): Opsional — URL website, URL produk Shopee (`shopee.co.id` / `s.shopee.co.id` / `shp.ee`, otomatis ekstrak slug + `image_ids` CDN gratis Rp 0), atau URL TikTok publik.
- `--topic`: Opsional — topik bebas jika tanpa `--ref`.
- `--image` / `--price` / `--promo` / `--usp`: Opsional — gambar produk tambahan (path lokal/URL), label harga, tag promo, dan poin keunggulan (`;` separated) untuk iklan produk/affiliate gratis tanpa API berbayar.
- `--theme`: `auto` | `midnight_gold` | `warm_story_2d` | `clean_saas_light` | `neon_pulse` | `terracotta_warm`.
- `--tts-engine`: `auto` (default: F5-TTS MLX 4-bit -> VoxCPM2 -> edge-tts) | `f5` | `voxcpm2` | `edge`.
- `--output`: Path MP4 final (default otomatis: `04_final_video/<niche>_<format>_<timestamp>.mp4`).

---

## 3. Skema `storyboard.json`
File `02_scripts/storyboard.json` (disinkronkan ke `studio/public/data/storyboard.json`):

```json
{
  "title": "Judul Kampanye",
  "source_url": "https://example.com/...",
  "brand_name": "etalase.online",
  "mode": "promosi",
  "niche": "promosi_website",
  "format": "tiktok",
  "fps": 30,
  "width": 1080,
  "height": 1920,
  "total_duration_frames": 840,
  "theme_id": "clean_saas_light",
  "voice_id": "id-ID-ArdiNeural",
  "voice_rate": "+8%",
  "story_mood": "romantic_sunset",
  "ambient_sound": "rain_night",
  "is_horror": false,
  "has_mockup": true,
  "has_product_cutout": true,
  "social_metadata": {
    "hook_caption": "Kalimat pembuka singkat pemancing rasa penasaran (maks 120 karakter)",
    "body_caption": "2-3 kalimat natural percakapan merangkum solusi video tanpa hard-selling.",
    "cta": "Cek link di bio buat rapihin katalog tokomu sekarang!",
    "hashtags": ["#fyp", "#kontenkreator", "#bisnisonline", "#katalogonline", "#umkmindonesia"],
    "seo_keywords": ["katalog online whatsapp", "cara rekap orderan otomatis"]
  },
  "scenes": [
    {
      "id": "scene_01",
      "scene_type": "kinetic_hook",
      "narration": "Teks narasi bahasa Indonesia natural untuk dibacakan voiceover.",
      "headline": "Headline singkat & tajam",
      "subheadline": "Penjelasan pendukung singkat",
      "bullets": ["Poin 1", "Poin 2"],
      "theme_color": "#EA580C",
      "bg_prompt": "",
      "sfx": "whoosh",
      "illustration_variant": "mobile_showcase",
      "camera_motion": "zoom_in",
      "duration_frames": 120,
      "start_frame": 0
    }
  ]
}
```

### Daftar `scene_type` Tersedia
1. `comic_motion` — **Comic / Webtoon Storytelling Engine** (`ComicMotionScene.tsx`), merender panel komik (`03_assets/comic_panels/panel_XX.png`) dengan *dynamic blurred & darkened ambient backdrop* penuh layar, animasi kamera sinematik (`zoom_face`, `pan_down`, `zoom_out`, `dramatic_shake`), transisi masuk *scale + fade* + `whoosh.wav` volume rendah, serta narasi rangkuman cerita berbasis Gemini Vision multimodal (model dari `GEMINI_MODEL`, default `gemini-3.8-flash`).
2. `generative_art` — **Generative SVG & Dynamic Layout Engine** (`GenerativeArtScene.tsx`), merender kode `custom_svg` unik per adegan dengan `motion_primitives` dan 6 `layout_variant` non-kotak (`full_bleed_cinema`, `comic_panels`, `pov_first_person`, `kinetic_editorial`, `diary_note`, `split_silhouette`). Mode `storytelling` otomatis menyembunyikan `BrandWatermark` & badge tema untuk tampilan *full-bleed* sinematik.
3. `kinetic_hook` — Tipografi hook tebal dengan animasi `spring` per kata + garis aksen SVG menggambar otomatis.
4. `story_2d` — Ilustrasi vektor SVG 2D (`night_building`, `busy_workspace`, `creator_desk`, `delivery_motion`, `mobile_showcase`), mendukung efek horor gelap & `<PseudoImageToVideo />` saat `has_product_cutout` aktif.
5. `product_hero` — Adegan showcase utama dengan komponen `<PseudoImageToVideo />` untuk menghidupkan `product_cutout.png` (3D tilt, float, glossy shimmer, bokeh glow).
6. `chat_sim` — Simulasi chat WhatsApp/DM dengan typing indicator & gelembung berurutan disertai SFX `pop.wav`.
7. `device_mockup` — Bingkai smartphone modern dengan auto-scroll screenshot halaman target (`mockup.png`).
8. `split_compare` — Perbandingan **Sebelum** (silang merah animatif) vs **Sesudah** (centang hijau animatif).
9. `stat_chart` — Counter angka statistik naik otomatis + grafik batang SVG bertumbuh disertai SFX `ding.wav`.

### Daftar `theme_id` & `voice_id`
- `midnight_gold` — Navy-hitam mewah, aksen emas hangat, pola titik, subtitle `pill`.
- `warm_story_2d` — Biru tua ke ungu gelap, cahaya jendela kuning hangat, pola gelombang, subtitle `pill`.
- `clean_saas_light` — Latar terang broken-white/krem, kartu putih, teks gelap kontras tinggi, aksen oranye-merah, subtitle `highlight_box`.
- `neon_pulse` — Hitam pekat dengan pola grid tipis, aksen hijau limau/cyan, subtitle `stroke`.
- `terracotta_warm` — Krem hangat & coklat tua, aksen terakota/sage, subtitle `highlight_box`.
- `voice_id`: `id-ID-ArdiNeural` atau `id-ID-GadisNeural` (`voice_rate` default `+8%`, storytelling `-2%` s.d. `+2%`, horor `-4%`).

### Universal 2D Animated Storytelling (`UniversalStory2D.tsx`) & Profil Audio Prosodi
- **`audio_profile` per Niche (`pipeline/niche_presets.py`):**
  - `cerita_horor`: `id-ID-ArdiNeural`, `rate="-12%"`, `pitch="-6Hz"`, jeda `400/850/1200ms`, `horror_cinematic.wav`.
  - `cerita_percintaan` / `cerita_keluarga` / `tips_cinta`: `id-ID-GadisNeural`, `rate="-4%"`, `pitch="+1Hz"`, jeda `320/700/1000ms`, `romantic_warm.wav`.
  - `cerita_kehidupan` / `tips_antar_pria`: `id-ID-ArdiNeural`, `rate="-3%"`, `pitch="-2Hz"`, jeda `300/650/900ms`, `melancholy_rain.wav`.
  - `promosi_*` / `tips_umkm` / `tips_affiliate` / `tips_antigravity` / `tips_claude`: `rate="+6%"`, `pitch="+0Hz"`, jeda `200/400/600ms`, `modern_upbeat.wav`.
- **`ambience_track` & Auto-Ducking (`MainVideo.tsx`):** `romantic_warm.wav`, `horror_cinematic.wav`, `melancholy_rain.wav`, `modern_upbeat.wav` diputar *loop* dengan *dynamic volume ducking* (`0.11` saat narator berbicara, naik halus ke `0.24` saat jeda napas, plus fade-in 15 frame & fade-out 30 frame).
- **`story_mood`:** `romantic_sunset`, `warm_home`, `rainy_melancholy`, `sunrise_hope`, `horror_mist`, `tech_modern`.
- **`illustration_variant` (8 varian cerita 2D + 5 varian bisnis/tech):**
  - Cerita 2D: `sunset_silhouette`, `rainy_window`, `warm_family_home`, `starry_rooftop`, `city_walk_night`, `sunrise_horizon`, `haunted_house`, `dark_corridor`.
  - Bisnis/Tech: `night_building`, `busy_workspace`, `creator_desk`, `delivery_motion`, `mobile_showcase`.
- **`camera_motion`:** `slow_dolly_in`, `pan_across`, `gentle_float`, `zoom_in`, `zoom_out`, `pan_left`, `pan_right`.
- **Aturan `GenerativeArtScene` (`custom_svg`, `layout_variant`, `motion_primitives`):**
  - `custom_svg`: String `<svg viewBox="0 0 1080 1920">` (portrait) atau `<svg viewBox="0 0 1920 1080">` (landscape) berisi ilustrasi 2D berlapis unik per adegan; dibersihkan otomatis di runtime.
  - `layout_variant` (dirotasi anti-repetisi lewat `01_trends/history.json`): `full_bleed_cinema`, `comic_panels`, `pov_first_person`, `kinetic_editorial`, `diary_note`, `split_silhouette`.
  - `motion_primitives`: Array kombinasi dari `slow_zoom`, `pan_horizontal`, `handheld_shake`, `floating_layers`, `light_flicker`.
  - **Tampilan Mode:** `mode === "storytelling"` menyembunyikan `BrandWatermark` dan badge nama tema di atas layar; `mode === "promosi"` tetap menampilkannya.

---

## 4. Aturan Zona Aman Layout (Portrait vs Landscape)
### A. Mode Portrait TikTok / IG Reels (`1080x1920`)
- **Zona Atas (`y: 0..180px`):** Hanya `TopProgressBar` dan `BrandWatermark`.
- **Zona Konten Utama (`top: 220px..1480px`, `px: 72px`):** Seluruh visual utama & kartu adegan.
- **Zona Subtitle (`bottom: 180px..340px`):** Hanya `KaraokeSubtitle` (maks 2 baris, kontras tinggi).
- **Zona Mati Bawah (`bottom: 0..170px`):** Kosong agar aman dari UI TikTok/Reels.

### B. Mode Landscape YouTube (`1920x1080`)
- **Zona Atas (`y: 0..110px`, `px: 80px`):** `TopProgressBar` dan `BrandWatermark` ringkas.
- **Zona Konten Widescreen 2 Kolom (`top: 132px`, `bottom: 165px`, `px: 80px`):**
  - Kolom kiri: badge niche, headline, subheadline, dan poin-poin utama.
  - Kolom kanan: visual utama (SVG 2D, `<PseudoImageToVideo />`, chat card, mockup HP, atau grafik).
- **Zona Subtitle Bawah (`bottom: 36px`, `px: 140px`):** `KaraokeSubtitle` rata tengah rapi di bagian bawah layar.

---

## 5. Filter Generator Video Animasi (`--type`, `--subtype`, `--voice`, `--orientation`)
Lapisan filter di atas 15 preset niche (`pipeline/content_filters.py`). Alur tetap sama: `01_trends -> 02_scripts -> 03_assets -> 04_final_video`, tetap Rp 0 dan lokal.

```bash
.venv/bin/python run_factory.py --type storytelling --subtype horor --voice pria --orientation portrait
.venv/bin/python run_factory.py --type storytelling --subtype wanita_wanita --orientation landscape
.venv/bin/python run_factory.py --type tips --subtype ai --voice wanita
.venv/bin/python run_factory.py --type promosi --subtype etalase --orientation portrait
.venv/bin/python run_factory.py --type promosi --subtype produk --image ~/Desktop/produk.jpg --price "Rp 199.000"
```

| `--type` | `--subtype` | Niche | Karakter |
|---|---|---|---|
| `storytelling` | `horor` | `cerita_horor` | tokoh (gender suara) + sosok bayangan |
| `storytelling` | `pria_pria` | `tips_antar_pria` | 2 pria |
| `storytelling` | `wanita_wanita` | `tips_antar_wanita` | 2 wanita |
| `tips` | `affiliate` / `umkm` / `ai` | `tips_affiliate` / `tips_umkm` / `tips_claude` | 1 presenter |
| `promosi` | `locallytrip` / `etalase` / `sistemforwarding` | `promosi_website` (+ `--ref` otomatis) | presenter di adegan pembuka & CTA |
| `promosi` | `produk` | `promosi_product` (wajib `--image`) | presenter di adegan pembuka & CTA |

- `--voice pria|wanita|auto`: mengganti suara edge-tts (Ardi/Gadis), klip referensi F5 (`upbeat_male`↔`upbeat_female`, `reflective_calm`↔`romantic_warm`, `horror_dark`→`romantic_warm`) dan deskripsi VoxCPM2.
- `--orientation portrait|landscape`: alias `--format tiktok|youtube`.
- `--brand` (khusus `--type tips`): kosong = tips netral tanpa brand dan tanpa watermark; isi (mis. `--brand etalase.online`) untuk menyelipkan brand di narasi, judul, dan caption.
- Field storyboard baru: `content_type`, `content_subtype`, `content_label`, `voice_gender`, `orientation`, `cast[]`; per adegan: `pattern_variant`, `pattern_seed`, `frame_shape`, `character_poses`, `character_overlay`.
- `scene_type: "character_story"` (`CharacterScene.tsx`): karakter SVG `CharacterRig2D` (warna kulit/rambut/baju, mulut bicara, pose `present`/`explain`) dalam jendela berbentuk `arch|circle|diagonal|blob|ticket|full`.
- `PatternLayer.tsx`: 10 pola prosedural (`dots_orbit`, `wave_bands`, `triangle_rain`, `halftone_burst`, `blob_drift`, `confetti`, `concentric_rings`, `zigzag_stripes`, `hex_grid`, `star_sparkle`) yang tidak berulang berturut-turut dalam satu video.
- **Mode `comic_story` (Webtoon / Comic Storytelling):**
  - Alur eksekusi: `02_capture_assets.py` (ekstrak/potong panel + SFX) -> `00_fetch_trends.py` (Gemini Vision membaca panel atau fallback lokal) -> `01_gen_voice.py` -> `03_sync_to_studio.py` (`studio/public/assets/comic_panels/`) -> Remotion render `MainVideo`.
  - Ekstraksi Webtoon: Playwright (User-Agent browser normal + `Referer: https://www.webtoons.com/`) menggulir halaman agar *lazy-loaded images* termuat, mengunduh semua strip episode, Pillow memotong strip di garis pemisah polos putih/hitam, lalu dipilih 8–12 panel yang **tersebar merata dari awal sampai akhir episode** (agar video menjadi rangkuman utuh) ke `03_assets/comic_panels/`. Strip mentah yang dipakai (maks. 12) disimpan di `03_assets/raw_panels/`. `--comic-dir` dengan lebih dari 12 gambar juga dipilih merata.
  - Narasi: Gemini Vision diminta menulis **rangkuman cerita** (pembuka, konflik, klimaks, penutup + hook), bukan membacakan ulang dialog; tiap panel mendapat `camera_focus` dan `ambience_track` (`romantic_warm.wav` | `melancholy_rain.wav` | `horror_cinematic.wav`). Jumlah panel per video: TikTok 10, YouTube 12.
  - Model Gemini bisa diatur di `.env`: `GEMINI_MODEL` (default `gemini-3.8-flash`) dan `GEMINI_FALLBACK_MODELS` (default `gemini-2.5-flash,gemini-2.0-flash`). Model yang 404/kuota habis (429) dilewati ke model berikutnya. Tanpa `GEMINI_API_KEY` (atau jika semua gagal) dipakai fallback narasi lokal berurutan, tetap Rp 0.
  - Selalu tampilkan peringatan kredit/hak cipta kreator asli di log terminal dan metadata caption.
  - Contoh perintah lengkap:
    ```bash
    .venv/bin/python run_factory.py \
      --mode comic_story \
      --niche cerita_percintaan \
      --format tiktok \
      --comic-url "https://www.webtoons.com/id/romance/part-time-couple/ep-1/viewer?title_no=8849&episode_no=1" \
      --output "04_final_video/webtoon_story_v1.mp4"

    # Atau dari folder panel komik lokal:
    .venv/bin/python run_factory.py \
      --mode comic_story \
      --niche cerita_percintaan \
      --format tiktok \
      --comic-dir "03_assets/my_comic_panels" \
      --output "04_final_video/local_comic_v1.mp4"
    ```
- Tes: `python -m unittest discover -s tests`.
