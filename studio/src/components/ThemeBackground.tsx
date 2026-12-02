import React from "react";
import { interpolate, useCurrentFrame } from "remotion";
import { ThemeConfig } from "../themes/themeRegistry";

interface ThemeBackgroundProps {
  theme: ThemeConfig;
}

export const ThemeBackground: React.FC<ThemeBackgroundProps> = ({ theme }) => {
  const frame = useCurrentFrame();
  const drift = interpolate(Math.sin(frame / 40), [-1, 1], [-16, 16]);

  return (
    <div
      className="absolute inset-0 overflow-hidden"
      style={{
        background: theme.bgGradient,
      }}
    >
      {theme.patternType === "dots" && (
        <svg
          width="1080"
          height="1920"
          viewBox="0 0 1080 1920"
          className="absolute inset-0 w-full h-full"
          style={{ transform: `translateY(${drift}px)` }}
        >
          <defs>
            <pattern
              id={`dots-${theme.id}`}
              x="0"
              y="0"
              width="48"
              height="48"
              patternUnits="userSpaceOnUse"
            >
              <circle cx="24" cy="24" r="3" fill={theme.patternColor} />
            </pattern>
          </defs>
          <rect width="1080" height="1920" fill={`url(#dots-${theme.id})`} />
        </svg>
      )}

      {theme.patternType === "grid" && (
        <svg
          width="1080"
          height="1920"
          viewBox="0 0 1080 1920"
          className="absolute inset-0 w-full h-full"
          style={{ transform: `translateY(${drift * 0.5}px)` }}
        >
          <defs>
            <pattern
              id={`grid-${theme.id}`}
              width="72"
              height="72"
              patternUnits="userSpaceOnUse"
            >
              <path
                d="M 72 0 L 0 0 0 72"
                fill="none"
                stroke={theme.patternColor}
                strokeWidth="1.5"
              />
            </pattern>
          </defs>
          <rect width="1080" height="1920" fill={`url(#grid-${theme.id})`} />
        </svg>
      )}

      {theme.patternType === "waves" && (
        <svg
          width="1080"
          height="1920"
          viewBox="0 0 1080 1920"
          className="absolute inset-0 w-full h-full"
          style={{ transform: `translateX(${drift}px)` }}
        >
          {[260, 580, 960, 1340, 1680].map((y, idx) => (
            <path
              key={idx}
              d={`M -120 ${y} Q 240 ${y - 70} 540 ${y} T 1200 ${y}`}
              fill="none"
              stroke={theme.patternColor}
              strokeWidth="3"
            />
          ))}
        </svg>
      )}
    </div>
  );
};
