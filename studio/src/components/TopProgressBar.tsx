import React from "react";
import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { ThemeConfig } from "../themes/themeRegistry";

interface TopProgressBarProps {
  theme: ThemeConfig;
}

export const TopProgressBar: React.FC<TopProgressBarProps> = ({ theme }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();

  const progress = interpolate(
    frame,
    [0, Math.max(durationInFrames - 1, 1)],
    [0, 100],
    {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    }
  );

  return (
    <div
      style={{
        position: "absolute",
        top: 0,
        left: 0,
        right: 0,
        height: 10,
        backgroundColor: theme.isLight
          ? "rgba(15, 23, 42, 0.12)"
          : "rgba(255, 255, 255, 0.14)",
        zIndex: 50,
      }}
    >
      <div
        style={{
          height: "100%",
          width: `${progress}%`,
          background: `linear-gradient(90deg, ${theme.accentColor}, ${theme.secondaryAccent})`,
          boxShadow: `0 0 18px ${theme.accentColor}`,
          borderTopRightRadius: 6,
          borderBottomRightRadius: 6,
        }}
      />
    </div>
  );
};
