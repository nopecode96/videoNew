import React from "react";
import {
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { PseudoImageToVideo } from "../components/PseudoImageToVideo";
import { ThemeBackground } from "../components/ThemeBackground";
import { ThemeConfig } from "../themes/themeRegistry";
import { SceneData } from "../types/storyboard";

interface Props {
  scene: SceneData;
  theme: ThemeConfig;
  hasProductCutout?: boolean;
  hasMockup?: boolean;
}

export const ProductHeroScene: React.FC<Props> = ({
  scene,
  theme,
  hasProductCutout,
  hasMockup,
}) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const isLandscape = width > height;

  const textIn = spring({
    frame: frame - 3,
    fps,
    config: { damping: 16, stiffness: 130 },
  });

  const imgSrc = hasProductCutout
    ? staticFile("assets/product_cutout.png")
    : hasMockup
    ? staticFile("assets/mockup.png")
    : "";

  const visualBlock = (
    <div
      className="rounded-[36px] flex items-center justify-center overflow-hidden"
      style={{
        backgroundColor: theme.cardBg,
        border: `2px solid ${theme.cardBorder}`,
        boxShadow: theme.isLight
          ? "0 24px 50px rgba(15, 23, 42, 0.14)"
          : "0 26px 60px rgba(0, 0, 0, 0.55)",
        width: isLandscape ? "100%" : 936,
        height: isLandscape ? 680 : 660,
      }}
    >
      {imgSrc ? (
        <PseudoImageToVideo
          src={imgSrc}
          accentColor={theme.accentColor}
          secondaryAccent={theme.secondaryAccent}
          isLight={theme.isLight}
          width={isLandscape ? 820 : 900}
          height={isLandscape ? 640 : 620}
        />
      ) : (
        <div className="p-10 text-center">
          <div className="text-[64px] mb-4">✨</div>
          <div
            className="text-[36px] font-black"
            style={{ color: theme.primaryText }}
          >
            {scene.headline}
          </div>
        </div>
      )}
    </div>
  );

  const copyBlock = (
    <div
      style={{
        opacity: textIn,
        transform: `translateY(${interpolate(textIn, [0, 1], [26, 0])}px)`,
        display: "flex",
        flexDirection: "column",
        gap: 18,
      }}
    >
      <div>
        <span
          className="inline-flex items-center gap-2 px-5 py-2 rounded-full text-[21px] font-bold uppercase tracking-wider"
          style={{
            backgroundColor: theme.cardBg,
            border: `1.5px solid ${theme.accentColor}`,
            color: theme.accentColor,
          }}
        >
          ✦ Sorotan Utama
        </span>
      </div>
      <h2
        className={
          isLandscape
            ? "text-[56px] font-black leading-[1.1]"
            : "text-[52px] font-black leading-[1.12]"
        }
        style={{ color: theme.primaryText }}
      >
        {scene.headline}
      </h2>
      <p
        className={
          isLandscape
            ? "text-[30px] font-medium leading-snug"
            : "text-[28px] font-medium leading-snug"
        }
        style={{ color: theme.secondaryText }}
      >
        {scene.subheadline}
      </p>
      {scene.bullets && scene.bullets.length > 0 && (
        <div className="flex flex-wrap gap-3 pt-2">
          {scene.bullets.map((b, idx) => (
            <div
              key={idx}
              className="px-6 py-3 rounded-2xl text-[24px] font-bold"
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
            left: 80,
            right: 80,
            display: "grid",
            gridTemplateColumns: "1fr 1.08fr",
            alignItems: "center",
            gap: 54,
          }}
        >
          {copyBlock}
          {visualBlock}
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
          {copyBlock}
          {visualBlock}
        </div>
      )}
    </div>
  );
};
