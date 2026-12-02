import React from "react";
import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { CharacterPose, CharacterRig2D } from "../components/CharacterRig2D";
import { PatternLayer } from "../components/PatternLayer";
import { ThemeConfig } from "../themes/themeRegistry";
import {
  CastMember,
  FrameShape,
  SceneData,
  StoryMood,
  StoryboardData,
} from "../types/storyboard";

/**
 * CharacterScene: flat 2D character illustration scene (100% SVG, Rp 0).
 * - Cast (gender, hair, skin, outfit) comes from storyboard.cast
 * - Pose per character per scene from scene.character_poses
 * - Different window shape (frame_shape) + pattern (pattern_variant) per scene
 * - Works in portrait (1080x1920) and landscape (1920x1080) safe zones
 */

const MOOD_SKY: Record<StoryMood, [string, string, string]> = {
  romantic_sunset: ["#3B1D4A", "#B4495F", "#F59E6B"],
  warm_home: ["#3A2A22", "#7A4A2E", "#E8A75C"],
  rainy_melancholy: ["#0F1C33", "#22385C", "#4B6A8F"],
  sunrise_hope: ["#2A3A5C", "#E07A3F", "#FCD58A"],
  horror_mist: ["#05070B", "#141B24", "#2A1418"],
  tech_modern: ["#0B1730", "#123B66", "#1E7FA8"],
};

const VALID_POSES: CharacterPose[] = [
  "seated_bench",
  "phone_gaze",
  "seated_table",
  "rooftop_wind",
  "walk",
  "dawn_hope",
  "eerie_idle",
  "present",
  "explain",
];

function shapePath(shape: FrameShape, x: number, y: number, w: number, h: number): string {
  switch (shape) {
    case "arch": {
      const r = w / 2;
      return `M ${x} ${y + h} L ${x} ${y + r} A ${r} ${r} 0 0 1 ${x + w} ${y + r} L ${x + w} ${y + h} Z`;
    }
    case "circle": {
      const r = Math.min(w, h) / 2;
      const cx = x + w / 2;
      const cy = y + h / 2;
      return `M ${cx - r} ${cy} A ${r} ${r} 0 1 0 ${cx + r} ${cy} A ${r} ${r} 0 1 0 ${cx - r} ${cy} Z`;
    }
    case "diagonal":
      return `M ${x} ${y + h * 0.14} L ${x + w} ${y} L ${x + w} ${y + h * 0.86} L ${x} ${y + h} Z`;
    case "blob":
      return `M ${x + w * 0.5} ${y} Q ${x + w * 1.02} ${y + h * 0.02} ${x + w * 0.96} ${y + h * 0.48} Q ${x + w * 0.92} ${y + h} ${x + w * 0.46} ${y + h * 0.98} Q ${x - w * 0.02} ${y + h * 0.96} ${x + w * 0.04} ${y + h * 0.5} Q ${x + w * 0.06} ${y} ${x + w * 0.5} ${y} Z`;
    case "ticket": {
      const n = Math.min(w, h) * 0.07;
      const my = y + h / 2;
      return `M ${x} ${y} L ${x + w} ${y} L ${x + w} ${my - n} A ${n} ${n} 0 0 0 ${x + w} ${my + n} L ${x + w} ${y + h} L ${x} ${y + h} L ${x} ${my + n} A ${n} ${n} 0 0 0 ${x} ${my - n} Z`;
    }
    case "full":
    default: {
      const r = 44;
      return `M ${x + r} ${y} H ${x + w - r} Q ${x + w} ${y} ${x + w} ${y + r} V ${y + h - r} Q ${x + w} ${y + h} ${x + w - r} ${y + h} H ${x + r} Q ${x} ${y + h} ${x} ${y + h - r} V ${y + r} Q ${x} ${y} ${x + r} ${y} Z`;
    }
  }
}

interface CharacterSceneProps {
  scene: SceneData;
  theme: ThemeConfig;
  storyboard: StoryboardData;
  sceneIndex: number;
}

export const CharacterScene: React.FC<CharacterSceneProps> = ({
  scene,
  theme,
  storyboard,
  sceneIndex,
}) => {
  const frame = useCurrentFrame();
  const { fps, width: W, height: H, durationInFrames } = useVideoConfig();
  const portrait = H > W;
  const mood: StoryMood = scene.story_mood || storyboard.story_mood || "tech_modern";
  const sky = MOOD_SKY[mood] || MOOD_SKY.tech_modern;
  const isHorror = Boolean(storyboard.is_horror) || mood === "horror_mist";

  // --- Layout (respects @RULES.md safe zones) ---
  const stage = portrait
    ? { x: 72, y: 640, w: W - 144, h: 820 }
    : { x: 900, y: 150, w: W - 980, h: 740 };
  const text = portrait
    ? { x: 72, y: 230, w: W - 144 }
    : { x: 80, y: 190, w: 780 };

  const shape: FrameShape = scene.frame_shape || "full";
  const clipId = `clip-${scene.id}`;
  const d = shapePath(shape, stage.x, stage.y, stage.w, stage.h);

  const enter = spring({ frame, fps, config: { damping: 18, stiffness: 90 } });
  const exit = interpolate(frame, [durationInFrames - 10, durationInFrames], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const cameraScale = interpolate(frame, [0, durationInFrames], [1.0, 1.06]);

  // --- Cast placement ---
  const cast: CastMember[] = (storyboard.cast || []).filter((c) => c.role !== "ghost");
  const ghost = (storyboard.cast || []).find((c) => c.role === "ghost");
  const groundY = stage.y + stage.h * 0.86;
  const rigScale = (stage.h * 0.62) / 300;
  const slots =
    cast.length >= 2
      ? [stage.x + stage.w * 0.32, stage.x + stage.w * 0.68]
      : [stage.x + stage.w * 0.5];
  const talker = cast.length >= 2 ? sceneIndex % 2 : 0;

  const poseOf = (c: CastMember): CharacterPose => {
    const p = scene.character_poses?.[c.id] as CharacterPose | undefined;
    return p && VALID_POSES.includes(p) ? p : c.role === "presenter" ? "present" : "walk";
  };
  // Poses that sit down need a seat; give them a bench.
  const needsSeat = cast.some((c) => ["seated_bench", "seated_table"].includes(poseOf(c)));

  const bubbleOpacity = interpolate(frame % 60, [0, 10, 50, 60], [0, 1, 1, 0]);
  const ghostFlicker = isHorror
    ? 0.25 + 0.35 * Math.abs(Math.sin(frame / 9)) * (frame % 40 < 30 ? 1 : 0.2)
    : 0;

  const headlineSize = portrait ? 66 : 58;
  const subSize = portrait ? 36 : 30;
  const bullets = (scene.bullets || []).slice(0, 3);

  return (
    <AbsoluteFill style={{ background: theme.bgGradient, opacity: exit }}>
      {/* Per-scene procedural pattern behind everything */}
      <PatternLayer
        variant={scene.pattern_variant}
        seed={scene.pattern_seed}
        colors={[theme.accentColor, theme.secondaryAccent, sky[2]]}
        opacity={isHorror ? 0.12 : 0.22}
      />

      <svg viewBox={`0 0 ${W} ${H}`} width={W} height={H} style={{ position: "absolute", inset: 0 }}>
        <defs>
          <clipPath id={clipId}>
            <path d={d} />
          </clipPath>
          <linearGradient id={`sky-${scene.id}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={sky[0]} />
            <stop offset="60%" stopColor={sky[1]} />
            <stop offset="100%" stopColor={sky[2]} />
          </linearGradient>
        </defs>

        {/* Shaped window */}
        <g
          opacity={enter}
          transform={`translate(0 ${(1 - enter) * 60})`}
        >
          <path d={d} fill="none" stroke={theme.accentColor} strokeWidth={10} opacity={0.9} transform="translate(14 14)" />
          <g clipPath={`url(#${clipId})`}>
            <g
              transform={`translate(${stage.x + stage.w / 2} ${stage.y + stage.h / 2}) scale(${cameraScale}) translate(${-(stage.x + stage.w / 2)} ${-(stage.y + stage.h / 2)})`}
            >
              <rect x={stage.x} y={stage.y} width={stage.w} height={stage.h} fill={`url(#sky-${scene.id})`} />
              {/* Sun / moon */}
              <circle
                cx={stage.x + stage.w * 0.76}
                cy={stage.y + stage.h * 0.24}
                r={stage.w * 0.09}
                fill={isHorror ? "#E5E7EB" : "#FDE68A"}
                opacity={isHorror ? 0.55 : 0.85}
              />
              {/* Distant skyline */}
              {Array.from({ length: 9 }, (_, i) => {
                const bw = stage.w / 9;
                const bh = stage.h * (0.16 + ((i * 37 + (scene.pattern_seed || 0)) % 10) / 40);
                return (
                  <rect
                    key={i}
                    x={stage.x + i * bw}
                    y={groundY - bh}
                    width={bw - 6}
                    height={bh}
                    fill={sky[0]}
                    opacity={0.55}
                  />
                );
              })}
              {/* Ground */}
              <rect x={stage.x} y={groundY} width={stage.w} height={stage.h} fill={sky[0]} />
              <ellipse cx={stage.x + stage.w / 2} cy={groundY + 6} rx={stage.w * 0.42} ry={18} fill="#000" opacity={0.25} />
              {needsSeat && (
                <g>
                  <rect x={stage.x + stage.w * 0.18} y={groundY - 74 * rigScale} width={stage.w * 0.64} height={16 * rigScale} rx={6} fill="#3F2A1D" />
                  <rect x={stage.x + stage.w * 0.2} y={groundY - 74 * rigScale} width={12 * rigScale} height={74 * rigScale} fill="#3F2A1D" />
                  <rect x={stage.x + stage.w * 0.78} y={groundY - 74 * rigScale} width={12 * rigScale} height={74 * rigScale} fill="#3F2A1D" />
                </g>
              )}

              {/* Ghost silhouette (horror only) */}
              {ghost && (
                <g opacity={ghostFlicker}>
                  <CharacterRig2D
                    x={stage.x + stage.w * 0.82}
                    y={groundY - 96 * rigScale * 1.08}
                    scale={rigScale * 1.08}
                    facing={-1}
                    frame={frame}
                    pose="eerie_idle"
                    hairStyle="long"
                    bodyColor="#020305"
                    rimColor="#94A3B8"
                    accentColor="#DC2626"
                    eerieEyes
                    phaseOffset={3}
                  />
                </g>
              )}

              {/* Main cast */}
              {cast.map((c, i) => {
                const pose = poseOf(c);
                const seated = pose === "seated_bench" || pose === "seated_table";
                const slideIn = spring({ frame: frame - 6 - i * 6, fps, config: { damping: 16 } });
                const x = (slots[i] ?? slots[0]) + (1 - slideIn) * (i === 0 ? -160 : 160);
                const y = seated ? groundY - 74 * rigScale : groundY - 96 * rigScale;
                const facing: 1 | -1 = cast.length >= 2 ? (i === 0 ? 1 : -1) : 1;
                return (
                  <CharacterRig2D
                    key={c.id}
                    x={x}
                    y={y}
                    scale={rigScale}
                    facing={facing}
                    frame={frame}
                    pose={pose}
                    hairStyle={c.hair_style}
                    bodyColor={c.outfit_color}
                    rimColor="#FFFFFF"
                    accentColor={theme.accentColor}
                    skinColor={c.skin_color}
                    hairColor={c.hair_color}
                    beard={c.beard}
                    talking={i === talker}
                    prop={pose === "phone_gaze" ? "phone" : isHorror && i === 0 ? "flashlight" : "none"}
                    phaseOffset={i * 1.7}
                  />
                );
              })}

              {/* Speech bubble above the current talker */}
              {cast.length > 0 && (
                <g
                  opacity={bubbleOpacity}
                  transform={`translate(${(slots[talker] ?? slots[0]) + (cast.length >= 2 ? (talker === 0 ? 40 : -40) : 70) * rigScale} ${groundY - 330 * rigScale})`}
                >
                  <rect x={-70} y={-46} width={140} height={78} rx={36} fill="#FFFFFF" />
                  <path d="M -16 30 L -34 58 L 6 30 Z" fill="#FFFFFF" />
                  {[0, 1, 2].map((k) => (
                    <circle
                      key={k}
                      cx={-34 + k * 34}
                      cy={-7}
                      r={9}
                      fill={theme.accentColor}
                      opacity={0.35 + 0.65 * Math.abs(Math.sin(frame / 6 - k))}
                    />
                  ))}
                </g>
              )}
            </g>
          </g>
        </g>
      </svg>

      {/* Text block */}
      <div
        style={{
          position: "absolute",
          left: text.x,
          top: text.y,
          width: text.w,
          transform: `translateY(${(1 - enter) * 40}px)`,
          opacity: enter,
        }}
      >
        {storyboard.content_label && (
          <div
            style={{
              display: "inline-block",
              padding: "8px 22px",
              borderRadius: 999,
              background: theme.accentColor,
              color: "#111827",
              fontWeight: 800,
              fontSize: portrait ? 28 : 24,
              marginBottom: 18,
            }}
          >
            {storyboard.content_label}
          </div>
        )}
        <div
          style={{
            color: theme.primaryText,
            fontWeight: 900,
            fontSize: headlineSize,
            lineHeight: 1.08,
            textShadow: "0 4px 18px rgba(0,0,0,0.35)",
          }}
        >
          {scene.headline}
        </div>
        {scene.subheadline && (
          <div style={{ color: theme.secondaryText, fontSize: subSize, marginTop: 16, lineHeight: 1.3 }}>
            {scene.subheadline}
          </div>
        )}
        {!portrait && bullets.length > 0 && (
          <div style={{ marginTop: 28 }}>
            {bullets.map((b, i) => {
              const s = spring({ frame: frame - 12 - i * 8, fps, config: { damping: 16 } });
              return (
                <div
                  key={i}
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: 16,
                    marginBottom: 14,
                    padding: "14px 20px",
                    borderRadius: 18,
                    background: theme.cardBg,
                    border: `2px solid ${theme.cardBorder}`,
                    color: theme.primaryText,
                    fontSize: 28,
                    opacity: s,
                    transform: `translateX(${(1 - s) * -40}px)`,
                  }}
                >
                  <span style={{ color: theme.accentColor, fontWeight: 900 }}>{i + 1}</span>
                  {b}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </AbsoluteFill>
  );
};
