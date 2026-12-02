import React from "react";
import {
  Audio,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { ThemeBackground } from "../components/ThemeBackground";
import { ThemeConfig } from "../themes/themeRegistry";
import { SceneData } from "../types/storyboard";

interface Props {
  scene: SceneData;
  theme: ThemeConfig;
}

export const StatChartScene: React.FC<Props> = ({ scene, theme }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const isLandscape = width > height;

  const accent = theme.accentColor;
  const secondary = theme.secondaryAccent;
  const targetVal = scene.stat_value ?? 3;
  const unit = scene.stat_unit ?? "x Lipat";
  const statLabel = scene.stat_label ?? "Lebih Cepat Proses Orderan";
  const bars = scene.chart_bars?.length
    ? scene.chart_bars
    : [
        { label: "Mg 1", value: 30 },
        { label: "Mg 2", value: 55 },
        { label: "Mg 3", value: 78 },
        { label: "Mg 4", value: 96 },
      ];

  const countProgress = interpolate(frame, [5, 45], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const displayedNumber = Math.max(1, Math.round(targetVal * countProgress));

  const trendLineLen = 650;
  const trendDraw = interpolate(frame, [20, 62], [trendLineLen, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const ctaSpr = spring({
    frame: frame - 30,
    fps,
    config: { damping: 14, stiffness: 150 },
  });

  const metricCard = (
    <div
      className="rounded-[34px] p-8 text-center"
      style={{
        backgroundColor: theme.cardBg,
        border: `2px solid ${theme.cardBorder}`,
        boxShadow: theme.isLight
          ? "0 18px 40px rgba(15, 23, 42, 0.1)"
          : "0 20px 50px rgba(0, 0, 0, 0.35)",
      }}
    >
      <div
        className="text-[22px] font-bold uppercase tracking-widest mb-2"
        style={{ color: accent }}
      >
        Dampak & Hasil Nyata
      </div>
      <div
        className="text-[102px] font-black leading-none tracking-tight mb-3"
        style={{ color: accent }}
      >
        {displayedNumber}
        <span
          className="text-[52px] ml-2"
          style={{ color: theme.primaryText }}
        >
          {unit}
        </span>
      </div>
      <div
        className="text-[28px] font-bold"
        style={{ color: theme.primaryText }}
      >
        {statLabel}
      </div>
    </div>
  );

  const chartCard = (
    <div
      className="rounded-[34px] p-7"
      style={{
        backgroundColor: theme.cardBg,
        border: `2px solid ${theme.cardBorder}`,
      }}
    >
      <div className="flex items-center justify-between mb-4">
        <span
          className="text-[24px] font-bold"
          style={{ color: theme.primaryText }}
        >
          Grafik Pertumbuhan
        </span>
        <span className="text-[22px] font-bold text-emerald-500">
          +210% Trend
        </span>
      </div>

      <svg
        viewBox="0 0 800 340"
        className={isLandscape ? "w-full h-[380px]" : "w-full h-[310px]"}
      >
        {[60, 130, 200, 270].map((y, idx) => (
          <line
            key={idx}
            x1="40"
            y1={y}
            x2="760"
            y2={y}
            stroke={
              theme.isLight
                ? "rgba(15, 23, 42, 0.12)"
                : "rgba(148, 163, 184, 0.18)"
            }
            strokeWidth="2"
            strokeDasharray="6 6"
          />
        ))}

        {bars.map((bar, idx) => {
          const spr = spring({
            frame: frame - (10 + idx * 7),
            fps,
            config: { damping: 14, stiffness: 120 },
          });
          const maxBarH = 210;
          const barH = (bar.value / 100) * maxBarH * spr;
          const x = 95 + idx * 175;
          const y = 275 - barH;
          const isLast = idx === bars.length - 1;

          return (
            <g key={idx}>
              <rect
                x={x}
                y={y}
                width="96"
                height={Math.max(barH, 4)}
                rx="14"
                fill={isLast ? accent : secondary}
              />
              <text
                x={x + 48}
                y={Math.max(y - 14, 30)}
                textAnchor="middle"
                fill={theme.primaryText}
                fontSize="24"
                fontWeight="800"
                opacity={spr}
              >
                {Math.round(bar.value * spr)}%
              </text>
              <text
                x={x + 48}
                y="316"
                textAnchor="middle"
                fill={theme.secondaryText}
                fontSize="24"
                fontWeight="700"
              >
                {bar.label}
              </text>
            </g>
          );
        })}

        <path
          d="M 143 200 Q 320 155 493 105 T 668 55"
          fill="none"
          stroke="#22C55E"
          strokeWidth="7"
          strokeLinecap="round"
          strokeDasharray={trendLineLen}
          strokeDashoffset={trendDraw}
        />
      </svg>
    </div>
  );

  const ctaCard = (
    <div
      className="rounded-[28px] px-8 py-6 text-center"
      style={{
        opacity: ctaSpr,
        transform: `scale(${interpolate(ctaSpr, [0, 1], [0.92, 1])})`,
        background: `linear-gradient(135deg, ${accent} 0%, ${secondary} 100%)`,
        boxShadow: `0 18px 40px ${accent}44`,
      }}
    >
      <div className="text-[34px] font-black text-slate-950 leading-tight mb-1">
        {scene.headline}
      </div>
      <div className="text-[24px] font-bold text-slate-900">
        {scene.subheadline}
      </div>
    </div>
  );

  return (
    <div
      className="relative w-full h-full overflow-hidden"
      style={{ fontFamily: theme.fontFamily }}
    >
      <ThemeBackground theme={theme} />

      <Sequence from={18} durationInFrames={30}>
        <Audio src={staticFile("sfx/ding.wav")} volume={0.6} />
      </Sequence>

      {isLandscape ? (
        <div
          style={{
            position: "absolute",
            top: 132,
            bottom: 165,
            left: 80,
            right: 80,
            display: "grid",
            gridTemplateColumns: "0.95fr 1.05fr",
            alignItems: "center",
            gap: 44,
          }}
        >
          <div className="flex flex-col gap-6">
            {metricCard}
            {ctaCard}
          </div>
          {chartCard}
        </div>
      ) : (
        <div
          style={{
            position: "absolute",
            top: 220,
            bottom: 440,
            left: 72,
            right: 72,
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
            gap: 24,
          }}
        >
          {metricCard}
          {chartCard}
          {ctaCard}
        </div>
      )}
    </div>
  );
};
