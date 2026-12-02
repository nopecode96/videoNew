import React from "react";
import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { ThemeConfig } from "../themes/themeRegistry";

interface BrandWatermarkProps {
  brandName: string;
  theme: ThemeConfig;
  promoBadge?: string;
}

export const BrandWatermark: React.FC<BrandWatermarkProps> = ({
  brandName,
  theme,
  promoBadge,
}) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const isLandscape = width > height;
  const pulse = interpolate(Math.sin(frame / 10), [-1, 1], [0.55, 1]);

  return (
    <div
      style={{
        position: "absolute",
        top: isLandscape ? 28 : 48,
        left: isLandscape ? 80 : 72,
        right: isLandscape ? 80 : 72,
        height: isLandscape ? 72 : 100,
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        zIndex: 40,
        pointerEvents: "none",
        fontFamily: theme.fontFamily,
      }}
    >
      <div
        style={{
          display: "inline-flex",
          alignItems: "center",
          gap: 12,
          padding: isLandscape ? "10px 22px" : "14px 26px",
          borderRadius: 9999,
          backgroundColor: theme.cardBg,
          border: `1.5px solid ${theme.cardBorder}`,
          boxShadow: theme.isLight
            ? "0 10px 26px rgba(15, 23, 42, 0.10)"
            : "0 10px 30px rgba(0, 0, 0, 0.35)",
          backdropFilter: "blur(10px)",
        }}
      >
        <span
          style={{
            width: 12,
            height: 12,
            borderRadius: "50%",
            backgroundColor: theme.accentColor,
            opacity: pulse,
            boxShadow: `0 0 12px ${theme.accentColor}`,
          }}
        />
        <span
          style={{
            color: theme.primaryText,
            fontSize: isLandscape ? 24 : 28,
            fontWeight: 700,
            letterSpacing: "0.02em",
          }}
        >
          {brandName}
        </span>
      </div>

      {promoBadge ? (
        <div
          style={{
            padding: isLandscape ? "8px 20px" : "10px 22px",
            borderRadius: 9999,
            backgroundColor: theme.accentColor,
            color: "#FFFFFF",
            fontSize: isLandscape ? 19 : 22,
            fontWeight: 800,
            letterSpacing: "0.04em",
            boxShadow: `0 8px 20px ${theme.accentColor}44`,
          }}
        >
          {promoBadge.toUpperCase()}
        </div>
      ) : null}
    </div>
  );
};
