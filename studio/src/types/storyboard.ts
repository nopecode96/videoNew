import { ThemeConfig } from "../themes/themeRegistry";

export type VideoFormat = "tiktok" | "youtube";
export type ContentMode = "promosi" | "storytelling" | "comic_story";

export type SceneType =
  | "comic_motion"
  | "generative_art"
  | "dynamic_ad"
  | "story_2d"
  | "kinetic_hook"
  | "product_hero"
  | "chat_sim"
  | "device_mockup"
  | "split_compare"
  | "stat_chart"
  | "character_story";

export type CameraFocus =
  | "zoom_face"
  | "pan_down"
  | "zoom_out"
  | "dramatic_shake";

export type PromoLayout =
  | "poster_depth_hero"
  | "closeup_zoom_callout"
  | "sticker_collage_reel"
  | "diagonal_split_versus"
  | "spotlight_pedestal"
  | "editorial_tip_slide";

export type LayoutVariant =
  | "full_bleed_cinema"
  | "comic_panels"
  | "pov_first_person"
  | "kinetic_editorial"
  | "diary_note"
  | "split_silhouette";

export type MotionPrimitive =
  | "slow_zoom"
  | "pan_horizontal"
  | "handheld_shake"
  | "floating_layers"
  | "light_flicker";

export type StoryMood =
  | "romantic_sunset"
  | "warm_home"
  | "rainy_melancholy"
  | "sunrise_hope"
  | "horror_mist"
  | "tech_modern";

export type AmbientSound =
  | "rain_night"
  | "warm_ambience"
  | "horror_drone"
  | "none";

export type IllustrationVariant =
  | "sunset_silhouette"
  | "rainy_window"
  | "warm_family_home"
  | "starry_rooftop"
  | "city_walk_night"
  | "sunrise_horizon"
  | "haunted_house"
  | "dark_corridor"
  | "night_building"
  | "busy_workspace"
  | "creator_desk"
  | "delivery_motion"
  | "mobile_showcase";

export type CameraMotion =
  | "slow_dolly_in"
  | "pan_across"
  | "gentle_float"
  | "zoom_in"
  | "zoom_out"
  | "pan_left"
  | "pan_right";

export type PatternVariant =
  | "dots_orbit"
  | "wave_bands"
  | "triangle_rain"
  | "halftone_burst"
  | "blob_drift"
  | "confetti"
  | "concentric_rings"
  | "zigzag_stripes"
  | "hex_grid"
  | "star_sparkle";

export type FrameShape = "arch" | "circle" | "diagonal" | "blob" | "ticket" | "full";

export interface CastMember {
  id: string;
  role: "presenter" | "speaker" | "listener" | "protagonist" | "ghost";
  gender: "pria" | "wanita" | "none";
  hair_style: "short" | "long" | "ponytail" | "hoodie";
  skin_color: string;
  hair_color: string;
  outfit_color: string;
  eerie?: boolean;
  beard?: boolean;
}

export interface ChatMessage {
  sender: "customer" | "owner";
  text: string;
  time: string;
}

export interface CompareGroup {
  title: string;
  items: string[];
}

export interface ChartBar {
  label: string;
  value: number;
}

export interface SocialMetadata {
  hook_caption: string;
  body_caption: string;
  cta: string;
  hashtags: string[];
  seo_keywords: string[];
}

export interface SceneData {
  id: string;
  scene_type: SceneType;
  narration: string;
  headline: string;
  subheadline: string;
  bullets: string[];
  theme_color: string;
  bg_prompt?: string;
  bg_image?: string;
  sfx?: "whoosh" | "pop" | "ding";
  illustration_variant?: IllustrationVariant;
  camera_motion?: CameraMotion;
  story_mood?: StoryMood;
  custom_svg?: string;
  layout_variant?: LayoutVariant;
  promo_layout?: PromoLayout;
  focus_region?: "upper" | "center" | "lower";
  motion_primitives?: MotionPrimitive[];
  duration_frames: number;
  start_frame: number;
  audio_duration_ms?: number;
  chat_messages?: ChatMessage[];
  compare_before?: CompareGroup;
  compare_after?: CompareGroup;
  stat_value?: number;
  stat_unit?: string;
  stat_label?: string;
  chart_bars?: ChartBar[];
  pattern_variant?: PatternVariant;
  pattern_seed?: number;
  frame_shape?: FrameShape;
  character_poses?: Record<string, string>;
  character_overlay?: boolean;
  comic_panel?: string;
  panel_width?: number;
  panel_height?: number;
  camera_focus?: CameraFocus;
  ambience_track?: string;
}

export interface AudioProfile {
  voice: string;
  rate: string;
  pitch: string;
  pause_comma_ms: number;
  pause_period_ms: number;
  pause_ellipsis_ms: number;
  ambience_track: string;
}

export interface StoryboardData {
  title: string;
  source_url: string;
  brand_name: string;
  mode?: ContentMode;
  niche?: string;
  format?: VideoFormat;
  fps: number;
  width: number;
  height: number;
  total_duration_frames: number;
  theme_id?: string;
  voice_id?: string;
  voice_rate?: string;
  audio_profile?: AudioProfile;
  story_mood?: StoryMood;
  ambient_sound?: AmbientSound | string;
  is_horror?: boolean;
  custom_palette?: Partial<ThemeConfig>;
  has_mockup?: boolean;
  has_product_cutout?: boolean;
  promo_badge?: string;
  price_label?: string;
  theme_selection?: string;
  social_metadata?: SocialMetadata;
  content_type?: "storytelling" | "tips" | "promosi";
  content_subtype?: string;
  content_label?: string;
  voice_gender?: "pria" | "wanita";
  orientation?: "portrait" | "landscape";
  cast?: CastMember[];
  scenes: SceneData[];
}

export interface WordTimestamp {
  word: string;
  start_ms: number;
  end_ms: number;
  scene_id: string;
}

export interface SubtitlesData {
  voice: string;
  rate: string;
  fps: number;
  total_duration_ms: number;
  words: WordTimestamp[];
}
