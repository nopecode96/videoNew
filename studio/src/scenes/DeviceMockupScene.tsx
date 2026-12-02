import React from "react";
import {
  Img,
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
  hasMockup?: boolean;
}

export const DeviceMockupScene: React.FC<Props> = ({
  scene,
  theme,
  hasMockup,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames, width, height } = useVideoConfig();
  const isLandscape = width > height;

  const accent = theme.accentColor;
  const phoneIn = spring({
    frame,
    fps,
    config: { damping: 16, stiffness: 120 },
  });

  const scrollY = interpolate(
    frame,
    [15, Math.max(durationInFrames - 15, 30)],
    [0, -480],
    {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    }
  );

  const headerAndBullets = (
    <div className={isLandscape ? "text-left" : "w-full text-center"}>
      <span
        className="inline-block px-5 py-2 rounded-full text-[22px] font-bold uppercase tracking-wider mb-3"
        style={{
          backgroundColor: theme.cardBg,
          border: `1.5px solid ${accent}`,
          color: accent,
        }}
      >
        Tampilan Katalog Mobile
      </span>
      <h2
        className={
          isLandscape
            ? "text-[54px] font-black leading-[1.12] mb-3"
            : "text-[48px] font-black leading-[1.12] mb-2"
        }
        style={{ color: theme.primaryText }}
      >
        {scene.headline}
      </h2>
      <p
        className={
          isLandscape
            ? "text-[29px] font-medium mb-6"
            : "text-[26px] font-medium"
        }
        style={{ color: theme.secondaryText }}
      >
        {scene.subheadline}
      </p>

      {isLandscape && scene.bullets && scene.bullets.length > 0 && (
        <div className="flex flex-col gap-3">
          {scene.bullets.map((b, i) => (
            <div
              key={i}
              className="px-6 py-4 rounded-2xl text-[24px] font-bold"
              style={{
                backgroundColor: theme.cardBg,
                border: `1.5px solid ${theme.cardBorder}`,
                color: theme.primaryText,
              }}
            >
              ✓ {b}
            </div>
          ))}
        </div>
      )}
    </div>
  );

  const phoneFrame = (
    <div
      style={{
        opacity: phoneIn,
        transform: `translateY(${interpolate(phoneIn, [0, 1], [60, 0])}px) scale(${interpolate(phoneIn, [0, 1], [0.94, 1])})`,
        width: isLandscape ? 390 : 470,
        height: isLandscape ? 730 : 880,
        borderRadius: 52,
        padding: 14,
        background: "linear-gradient(145deg, #334155 0%, #0F172A 100%)",
        boxShadow: theme.isLight
          ? "0 30px 70px rgba(15, 23, 42, 0.25), 0 0 0 2px rgba(15, 23, 42, 0.12)"
          : "0 35px 80px rgba(0, 0, 0, 0.75), 0 0 0 2px rgba(255,255,255,0.12)",
        position: "relative",
      }}
    >
      <div
        style={{
          position: "absolute",
          top: 24,
          left: "50%",
          transform: "translateX(-50%)",
          width: 112,
          height: 26,
          borderRadius: 20,
          backgroundColor: "#020617",
          zIndex: 20,
        }}
      />

      <div
        style={{
          width: "100%",
          height: "100%",
          borderRadius: 40,
          overflow: "hidden",
          backgroundColor: "#FFFFFF",
          position: "relative",
          display: "flex",
          flexDirection: "column",
        }}
      >
        <div
          style={{
            height: 48,
            width: "100%",
            backgroundColor: "#FFFFFF",
            flexShrink: 0,
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            padding: "0 24px",
            fontSize: 15,
            fontWeight: 700,
            color: "#0F172A",
            zIndex: 15,
            borderBottom: "1px solid rgba(15, 23, 42, 0.06)",
          }}
        >
          <span>09:41</span>
          <span>5G • 100%</span>
        </div>
        <div style={{ flex: 1, overflow: "hidden", position: "relative" }}>
          {hasMockup ? (
            <div style={{ transform: `translateY(${scrollY}px)` }}>
              <Img
                src={staticFile("assets/mockup.png")}
                style={{
                  width: "100%",
                  height: "auto",
                  display: "block",
                }}
              />
            </div>
          ) : (
            <div className="w-full h-full bg-slate-900 flex flex-col items-center justify-center p-8 text-center">
              <div className="text-[44px] mb-4">📱</div>
              <div className="text-[28px] font-bold text-white mb-2">
                Katalog Digital Siap Pakai
              </div>
              <div className="text-[22px] text-slate-400">
                Preview web tampil otomatis di sini
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );

  return (
    <div
      className="relative w-full h-full overflow-hidden"
      style={{ fontFamily: theme.fontFamily }}
    >
      <ThemeBackground theme={theme} />

      {isLandscape ? (
        <div
          style={{
            position: "absolute",
            top: 132,
            bottom: 165,
            left: 90,
            right: 90,
            display: "grid",
            gridTemplateColumns: "1.1fr 0.9fr",
            alignItems: "center",
            gap: 56,
          }}
        >
          {headerAndBullets}
          <div className="flex justify-center">{phoneFrame}</div>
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
            alignItems: "center",
            justifyContent: "space-between",
            gap: 22,
          }}
        >
          {headerAndBullets}
          {phoneFrame}

          {scene.bullets && scene.bullets.length > 0 && (
            <div className="flex flex-wrap justify-center gap-3">
              {scene.bullets.map((b, i) => (
                <div
                  key={i}
                  className="px-5 py-2.5 rounded-xl text-[22px] font-bold"
                  style={{
                    backgroundColor: theme.cardBg,
                    border: `1.5px solid ${theme.cardBorder}`,
                    color: theme.primaryText,
                  }}
                >
                  ✓ {b}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
