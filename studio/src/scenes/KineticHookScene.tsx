import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { ThemeBackground } from "../components/ThemeBackground";
import { ThemeConfig } from "../themes/themeRegistry";
import { SceneData } from "../types/storyboard";

interface Props {
  scene: SceneData;
  theme: ThemeConfig;
}

export const KineticHookScene: React.FC<Props> = ({ scene, theme }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const isLandscape = width > height;

  const accent = theme.accentColor;
  const words = scene.headline.split(/\s+/).filter(Boolean);

  const lineLength = 680;
  const drawProgress = interpolate(frame, [10, 42], [lineLength, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const subIn = spring({
    frame: frame - Math.min(words.length * 3 + 4, 24),
    fps,
    config: { damping: 16, stiffness: 120 },
  });

  const bgPulse = interpolate(Math.sin(frame / 18), [-1, 1], [0.85, 1.1]);

  return (
    <div
      className="relative w-full h-full overflow-hidden"
      style={{ fontFamily: theme.fontFamily }}
    >
      <ThemeBackground theme={theme} />

      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="absolute inset-0 w-full h-full opacity-35 pointer-events-none"
      >
        <defs>
          <radialGradient id={`hookGlow-${theme.id}`} cx="50%" cy="45%" r="48%">
            <stop offset="0%" stopColor={accent} stopOpacity="0.28" />
            <stop offset="100%" stopColor={accent} stopOpacity="0" />
          </radialGradient>
        </defs>
        <circle
          cx={width / 2}
          cy={height * 0.45}
          r={380 * bgPulse}
          fill={`url(#hookGlow-${theme.id})`}
        />
      </svg>

      <div
        style={{
          position: "absolute",
          top: isLandscape ? 132 : 220,
          bottom: isLandscape ? 165 : 440,
          left: isLandscape ? 110 : 72,
          right: isLandscape ? 110 : 72,
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          alignItems: isLandscape ? "center" : "flex-start",
          textAlign: isLandscape ? "center" : "left",
          gap: isLandscape ? 28 : 38,
        }}
      >
        <div>
          <span
            className="inline-flex items-center gap-3 px-6 py-3 rounded-full text-[22px] font-extrabold uppercase tracking-widest"
            style={{
              backgroundColor: theme.cardBg,
              border: `2px solid ${accent}`,
              color: accent,
            }}
          >
            ⚡ SOROTAN UTAMA
          </span>
        </div>

        <div
          className={`flex flex-wrap gap-x-5 gap-y-3 ${
            isLandscape ? "justify-center max-w-[1440px]" : ""
          }`}
        >
          {words.map((word, idx) => {
            const spr = spring({
              frame: frame - idx * 3,
              fps,
              config: { damping: 13, stiffness: 190 },
            });
            const isHighlight = idx >= words.length - 3;
            return (
              <span
                key={idx}
                style={{
                  display: "inline-block",
                  fontSize: isLandscape ? 82 : 78,
                  fontWeight: 900,
                  lineHeight: 1.08,
                  letterSpacing: "-0.02em",
                  color: isHighlight ? accent : theme.primaryText,
                  opacity: spr,
                  transform: `translateY(${interpolate(spr, [0, 1], [48, 0])}px) scale(${interpolate(spr, [0, 1], [0.88, 1])})`,
                  textShadow: theme.isLight
                    ? "0 4px 16px rgba(15, 23, 42, 0.08)"
                    : "0 8px 30px rgba(0, 0, 0, 0.45)",
                }}
              >
                {word}
              </span>
            );
          })}
        </div>

        <svg width="720" height="28" viewBox="0 0 720 28" fill="none">
          <path
            d="M 6 18 Q 220 4 460 16 T 700 10"
            stroke={accent}
            strokeWidth="10"
            strokeLinecap="round"
            strokeDasharray={lineLength}
            strokeDashoffset={drawProgress}
          />
        </svg>

        <div
          style={{
            opacity: subIn,
            transform: `translateY(${interpolate(subIn, [0, 1], [32, 0])}px)`,
          }}
        >
          <p
            className={`text-[34px] font-semibold leading-snug mb-6 ${
              isLandscape ? "max-w-[1160px]" : ""
            }`}
            style={{ color: theme.secondaryText }}
          >
            {scene.subheadline}
          </p>

          <div
            className={`flex flex-wrap gap-4 ${
              isLandscape ? "justify-center" : ""
            }`}
          >
            {(scene.bullets || []).map((b, i) => (
              <div
                key={i}
                className="px-7 py-4 rounded-2xl text-[26px] font-bold"
                style={{
                  backgroundColor: theme.cardBg,
                  border: `1.5px solid ${theme.cardBorder}`,
                  color: theme.primaryText,
                  boxShadow: theme.isLight
                    ? "0 8px 22px rgba(15, 23, 42, 0.08)"
                    : "none",
                }}
              >
                ✦ {b}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
