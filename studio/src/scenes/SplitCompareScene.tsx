import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { ThemeBackground } from "../components/ThemeBackground";
import { ThemeConfig } from "../themes/themeRegistry";
import { SceneData } from "../types/storyboard";

interface Props {
  scene: SceneData;
  theme: ThemeConfig;
}

export const SplitCompareScene: React.FC<Props> = ({ scene, theme }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const isLandscape = width > height;

  const before = scene.compare_before || {
    title: "Cara Manual",
    items: [
      "Kirim foto katalog berulang kali",
      "Rekap order rawan salah catat",
      "Pembeli kabur karena respon lama",
    ],
  };
  const after = scene.compare_after || {
    title: "Pakai Etalase Digital",
    items: [
      "1 link katalog lengkap & rapi",
      "Pembeli checkout mandiri",
      "Rekap order otomatis tersimpan",
    ],
  };

  const beforeCardIn = spring({
    frame: frame - 4,
    fps,
    config: { damping: 16, stiffness: 140 },
  });
  const afterCardIn = spring({
    frame: frame - 18,
    fps,
    config: { damping: 16, stiffness: 140 },
  });

  const crossDraw = interpolate(frame, [10, 32], [100, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const checkDraw = interpolate(frame, [26, 50], [100, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const beforeCard = (
    <div
      className="rounded-[32px] p-7 border-2"
      style={{
        opacity: beforeCardIn,
        transform: `translateX(${interpolate(beforeCardIn, [0, 1], [-50, 0])}px)`,
        backgroundColor: theme.isLight
          ? "rgba(254, 226, 226, 0.9)"
          : "rgba(127, 29, 29, 0.28)",
        borderColor: "rgba(239, 68, 68, 0.6)",
        height: isLandscape ? 460 : undefined,
      }}
    >
      <div className="flex items-center gap-4 mb-5">
        <div className="w-14 h-14 rounded-2xl bg-red-500/20 flex items-center justify-center">
          <svg width="36" height="36" viewBox="0 0 36 36" fill="none">
            <path
              d="M9 9 L27 27"
              stroke="#EF4444"
              strokeWidth="5"
              strokeLinecap="round"
              strokeDasharray="100"
              strokeDashoffset={crossDraw}
            />
            <path
              d="M27 9 L9 27"
              stroke="#EF4444"
              strokeWidth="5"
              strokeLinecap="round"
              strokeDasharray="100"
              strokeDashoffset={crossDraw}
            />
          </svg>
        </div>
        <div>
          <div className="text-[20px] font-bold uppercase tracking-wider text-red-500">
            Sebelum
          </div>
          <div
            className="text-[32px] font-black"
            style={{ color: theme.isLight ? "#7F1D1D" : "#FFFFFF" }}
          >
            {before.title}
          </div>
        </div>
      </div>
      <div className="flex flex-col gap-3">
        {before.items.map((item, idx) => (
          <div
            key={idx}
            className="flex items-start gap-3 text-[26px] font-semibold"
            style={{ color: theme.isLight ? "#991B1B" : "#FEE2E2" }}
          >
            <span className="text-red-500 font-black">✕</span>
            <span>{item}</span>
          </div>
        ))}
      </div>
    </div>
  );

  const afterCard = (
    <div
      className="rounded-[32px] p-7 border-2"
      style={{
        opacity: afterCardIn,
        transform: `translateX(${interpolate(afterCardIn, [0, 1], [50, 0])}px)`,
        backgroundColor: theme.isLight
          ? "rgba(209, 250, 229, 0.92)"
          : "rgba(6, 78, 59, 0.36)",
        borderColor: "rgba(16, 185, 129, 0.78)",
        boxShadow: "0 20px 50px rgba(16, 185, 129, 0.16)",
        height: isLandscape ? 460 : undefined,
      }}
    >
      <div className="flex items-center gap-4 mb-5">
        <div className="w-14 h-14 rounded-2xl bg-emerald-500/25 flex items-center justify-center">
          <svg width="38" height="38" viewBox="0 0 36 36" fill="none">
            <path
              d="M7 19 L15 27 L29 10"
              stroke="#10B981"
              strokeWidth="5.5"
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeDasharray="100"
              strokeDashoffset={checkDraw}
            />
          </svg>
        </div>
        <div>
          <div className="text-[20px] font-bold uppercase tracking-wider text-emerald-600">
            Sesudah
          </div>
          <div
            className="text-[32px] font-black"
            style={{ color: theme.isLight ? "#064E3B" : "#FFFFFF" }}
          >
            {after.title}
          </div>
        </div>
      </div>
      <div className="flex flex-col gap-3">
        {after.items.map((item, idx) => (
          <div
            key={idx}
            className="flex items-start gap-3 text-[26px] font-semibold"
            style={{ color: theme.isLight ? "#065F46" : "#ECFDF5" }}
          >
            <span className="text-emerald-500 font-black">✓</span>
            <span>{item}</span>
          </div>
        ))}
      </div>
    </div>
  );

  return (
    <div
      className="relative w-full h-full overflow-hidden"
      style={{ fontFamily: theme.fontFamily }}
    >
      <ThemeBackground theme={theme} />

      <div
        style={{
          position: "absolute",
          top: isLandscape ? 132 : 220,
          bottom: isLandscape ? 165 : 440,
          left: isLandscape ? 80 : 72,
          right: isLandscape ? 80 : 72,
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          gap: 24,
        }}
      >
        <div className={isLandscape ? "text-center" : ""}>
          <span
            className="inline-block px-5 py-2 rounded-full text-[22px] font-bold uppercase tracking-wider mb-3"
            style={{
              backgroundColor: theme.cardBg,
              border: `1.5px solid ${theme.accentColor}`,
              color: theme.accentColor,
            }}
          >
            Perbandingan Nyata
          </span>
          <h2
            className="text-[50px] font-black leading-[1.12] mb-2"
            style={{ color: theme.primaryText }}
          >
            {scene.headline}
          </h2>
          <p
            className="text-[28px] font-medium"
            style={{ color: theme.secondaryText }}
          >
            {scene.subheadline}
          </p>
        </div>

        {isLandscape ? (
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "1fr 1fr",
              gap: 36,
              alignItems: "stretch",
            }}
          >
            {beforeCard}
            {afterCard}
          </div>
        ) : (
          <div className="flex flex-col gap-6">
            {beforeCard}
            {afterCard}
          </div>
        )}
      </div>
    </div>
  );
};
