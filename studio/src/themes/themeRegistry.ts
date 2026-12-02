export type ThemeId =
  | "midnight_gold"
  | "warm_story_2d"
  | "clean_saas_light"
  | "neon_pulse"
  | "terracotta_warm";

export type PatternType = "dots" | "grid" | "waves" | "none";
export type SubtitleStyle = "pill" | "stroke" | "highlight_box";

export interface ThemeConfig {
  id: string;
  name: string;
  isLight: boolean;
  bgGradient: string;
  patternType: PatternType;
  patternColor: string;
  cardBg: string;
  cardBorder: string;
  primaryText: string;
  secondaryText: string;
  accentColor: string;
  secondaryAccent: string;
  fontFamily: string;
  subtitleStyle: SubtitleStyle;
}

export const THEME_PRESETS: Record<ThemeId, ThemeConfig> = {
  midnight_gold: {
    id: "midnight_gold",
    name: "Midnight Gold",
    isLight: false,
    bgGradient:
      "radial-gradient(circle at 50% 35%, #172038 0%, #0B101D 60%, #05070D 100%)",
    patternType: "dots",
    patternColor: "rgba(245, 158, 11, 0.16)",
    cardBg: "rgba(15, 23, 42, 0.84)",
    cardBorder: "rgba(245, 158, 11, 0.34)",
    primaryText: "#F8FAFC",
    secondaryText: "#CBD5E1",
    accentColor: "#F59E0B",
    secondaryAccent: "#FACC15",
    fontFamily:
      "'Inter', 'SF Pro Display', -apple-system, BlinkMacSystemFont, sans-serif",
    subtitleStyle: "pill",
  },
  warm_story_2d: {
    id: "warm_story_2d",
    name: "Warm Story 2D",
    isLight: false,
    bgGradient:
      "radial-gradient(circle at 50% 30%, #2D1E42 0%, #151733 56%, #090B1A 100%)",
    patternType: "waves",
    patternColor: "rgba(251, 146, 60, 0.14)",
    cardBg: "rgba(22, 20, 44, 0.86)",
    cardBorder: "rgba(251, 146, 60, 0.36)",
    primaryText: "#FFFBEB",
    secondaryText: "#E2E8F0",
    accentColor: "#FB923C",
    secondaryAccent: "#FDE047",
    fontFamily:
      "'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif",
    subtitleStyle: "pill",
  },
  clean_saas_light: {
    id: "clean_saas_light",
    name: "Clean SaaS Light",
    isLight: true,
    bgGradient:
      "linear-gradient(180deg, #FCFBF8 0%, #F4EFE6 55%, #EDE6DA 100%)",
    patternType: "dots",
    patternColor: "rgba(15, 23, 42, 0.08)",
    cardBg: "rgba(255, 255, 255, 0.94)",
    cardBorder: "rgba(15, 23, 42, 0.12)",
    primaryText: "#111827",
    secondaryText: "#475569",
    accentColor: "#EA580C",
    secondaryAccent: "#F97316",
    fontFamily:
      "'Inter', 'SF Pro Display', -apple-system, BlinkMacSystemFont, sans-serif",
    subtitleStyle: "highlight_box",
  },
  neon_pulse: {
    id: "neon_pulse",
    name: "Neon Pulse",
    isLight: false,
    bgGradient:
      "radial-gradient(circle at 50% 42%, #071E26 0%, #05080F 62%, #020306 100%)",
    patternType: "grid",
    patternColor: "rgba(34, 211, 238, 0.14)",
    cardBg: "rgba(8, 15, 26, 0.88)",
    cardBorder: "rgba(163, 230, 53, 0.42)",
    primaryText: "#F8FAFC",
    secondaryText: "#94A3B8",
    accentColor: "#A3E635",
    secondaryAccent: "#22D3EE",
    fontFamily:
      "'Space Grotesk', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif",
    subtitleStyle: "stroke",
  },
  terracotta_warm: {
    id: "terracotta_warm",
    name: "Terracotta Warm",
    isLight: true,
    bgGradient:
      "linear-gradient(180deg, #FBF6EE 0%, #F4E8D8 58%, #EADAC7 100%)",
    patternType: "waves",
    patternColor: "rgba(194, 65, 12, 0.11)",
    cardBg: "rgba(255, 252, 247, 0.92)",
    cardBorder: "rgba(194, 65, 12, 0.24)",
    primaryText: "#2C1A12",
    secondaryText: "#6B4F3F",
    accentColor: "#C2410C",
    secondaryAccent: "#4D7C0F",
    fontFamily:
      "'Georgia', 'Inter', -apple-system, BlinkMacSystemFont, serif",
    subtitleStyle: "highlight_box",
  },
};

export const THEME_IDS = Object.keys(THEME_PRESETS) as ThemeId[];

export function getThemeById(
  id?: string,
  customPalette?: Partial<ThemeConfig>
): ThemeConfig {
  const base =
    id && id in THEME_PRESETS
      ? THEME_PRESETS[id as ThemeId]
      : THEME_PRESETS.midnight_gold;

  if (!customPalette || typeof customPalette !== "object") {
    return base;
  }

  return {
    ...base,
    ...Object.fromEntries(
      Object.entries(customPalette).filter(([, v]) => v !== undefined && v !== "")
    ),
  };
}
