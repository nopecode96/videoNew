import React from "react";
import {
  Img,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

export interface PseudoImageToVideoProps {
  src: string;
  accentColor?: string;
  secondaryAccent?: string;
  isLight?: boolean;
  width?: number;
  height?: number;
}

const BOKEH_PARTICLES = [
  { x: 140, y: 120, r: 16, speed: 18, phase: 0.2 },
  { x: 640, y: 150, r: 22, speed: 22, phase: 1.4 },
  { x: 200, y: 490, r: 12, speed: 15, phase: 2.1 },
  { x: 600, y: 470, r: 18, speed: 20, phase: 3.3 },
  { x: 390, y: 95, r: 10, speed: 14, phase: 4.2 },
  { x: 105, y: 310, r: 14, speed: 24, phase: 5.0 },
  { x: 680, y: 330, r: 15, speed: 17, phase: 0.9 },
];

export const PseudoImageToVideo: React.FC<PseudoImageToVideoProps> = ({
  src,
  accentColor = "#F59E0B",
  secondaryAccent = "#38BDF8",
  isLight = false,
  width = 780,
  height = 560,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  // Entry spring + smooth camera push/pull synced to duration
  const entry = spring({
    frame,
    fps,
    config: { damping: 15, stiffness: 120 },
  });
  const cameraPush = interpolate(
    frame,
    [0, Math.max(durationInFrames - 1, 1)],
    [0.98, 1.06],
    { extrapolateRight: "clamp" }
  );
  const beatPulse = 1 + Math.sin(frame / 14) * 0.015;

  // 3D perspective tilt + smooth floating motion
  const floatY = Math.sin(frame / 16) * 12;
  const rotateY = Math.sin(frame / 24) * 8;
  const rotateX = Math.cos(frame / 28) * 4;

  // Dynamic glossy diagonal shimmer sweeping every ~90 frames
  const sweepCycle = frame % 90;
  const shimmerX = interpolate(sweepCycle, [12, 48], [-140, 140], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const shimmerOpacity = interpolate(sweepCycle, [12, 30, 48], [0, 0.55, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Pulsing radial glow + dynamic floor shadow inverse to float height
  const glowScale = interpolate(Math.sin(frame / 12), [-1, 1], [0.92, 1.12]);
  const shadowScale = interpolate(floatY, [-12, 12], [0.84, 1.06]);
  const shadowOpacity = interpolate(floatY, [-12, 12], [0.22, 0.44]);

  return (
    <div
      style={{
        position: "relative",
        width,
        height,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        overflow: "hidden",
        borderRadius: 34,
      }}
    >
      {/* Depth Glow & Animated SVG Bokeh Backdrop */}
      <svg
        viewBox="0 0 780 580"
        className="absolute inset-0 w-full h-full pointer-events-none"
      >
        <defs>
          <radialGradient id="p2vGlow" cx="50%" cy="48%" r="48%">
            <stop offset="0%" stopColor={accentColor} stopOpacity="0.42" />
            <stop offset="55%" stopColor={secondaryAccent} stopOpacity="0.16" />
            <stop offset="100%" stopColor={accentColor} stopOpacity="0" />
          </radialGradient>
        </defs>
        <circle
          cx="390"
          cy="275"
          r={240 * glowScale}
          fill="url(#p2vGlow)"
        />
        {BOKEH_PARTICLES.map((p, idx) => {
          const py = p.y + Math.sin(frame / p.speed + p.phase) * 18;
          const op = interpolate(
            Math.sin(frame / p.speed + p.phase),
            [-1, 1],
            [0.16, 0.55]
          );
          return (
            <circle
              key={idx}
              cx={p.x}
              cy={py}
              r={p.r}
              fill={idx % 2 === 0 ? accentColor : secondaryAccent}
              opacity={op}
            />
          );
        })}
      </svg>

      {/* Dynamic Floor Shadow Beneath Floating Product */}
      <div
        style={{
          position: "absolute",
          bottom: 36,
          width: "56%",
          height: 36,
          borderRadius: "50%",
          background: isLight
            ? "radial-gradient(ellipse, rgba(15,23,42,0.28) 0%, rgba(15,23,42,0) 72%)"
            : "radial-gradient(ellipse, rgba(0,0,0,0.72) 0%, rgba(0,0,0,0) 72%)",
          transform: `scale(${shadowScale})`,
          opacity: shadowOpacity * entry,
          filter: "blur(6px)",
        }}
      />

      {/* 3D Floating Cutout Image + Glossy Diagonal Shimmer */}
      <div
        style={{
          position: "relative",
          maxWidth: "82%",
          maxHeight: "78%",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          opacity: entry,
          transform: `
            perspective(1000px)
            translateY(${floatY}px)
            rotateY(${rotateY}deg)
            rotateX(${rotateX}deg)
            scale(${entry * cameraPush * beatPulse})
          `,
          filter: isLight
            ? "drop-shadow(0 24px 36px rgba(15, 23, 42, 0.24))"
            : "drop-shadow(0 28px 44px rgba(0, 0, 0, 0.72))",
          overflow: "hidden",
          borderRadius: 24,
        }}
      >
        <Img
          src={src}
          style={{
            maxWidth: "100%",
            maxHeight: Math.round(height * 0.74),
            objectFit: "contain",
            display: "block",
            borderRadius: 20,
          }}
        />

        {/* Diagonal Glossy Light Sweep */}
        <div
          style={{
            position: "absolute",
            inset: 0,
            pointerEvents: "none",
            opacity: shimmerOpacity,
            transform: `translateX(${shimmerX}%) skewX(-24deg)`,
            background:
              "linear-gradient(90deg, rgba(255,255,255,0) 0%, rgba(255,255,255,0.65) 50%, rgba(255,255,255,0) 100%)",
          }}
        />
      </div>
    </div>
  );
};
