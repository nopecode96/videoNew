import React from "react";
import {
  AbsoluteFill,
  Easing,
  Img,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { ThemeConfig } from "../themes/themeRegistry";
import { CameraFocus, SceneData } from "../types/storyboard";

interface ComicMotionSceneProps {
  scene: SceneData;
  theme: ThemeConfig;
}

function resolveFittedDimensions(
  natW: number | undefined,
  natH: number | undefined,
  maxW: number,
  maxH: number
): { width: number; height: number } | null {
  if (!natW || !natH || natW <= 0 || natH <= 0) {
    return null;
  }
  const scale = Math.min(maxW / natW, maxH / natH);
  return {
    width: Math.round(natW * scale),
    height: Math.round(natH * scale),
  };
}

export const ComicMotionScene: React.FC<ComicMotionSceneProps> = ({
  scene,
  theme,
}) => {
  const frame = useCurrentFrame();
  const { fps, width, height, durationInFrames } = useVideoConfig();
  const isLandscape = width > height;
  const endFrame = Math.max(durationInFrames - 1, 1);

  const panelPath = scene.comic_panel || "assets/comic_panels/panel_01.png";
  const panelSrc = staticFile(panelPath);
  const focus: CameraFocus = scene.camera_focus || "zoom_face";

  // Entrance transition: smooth scale + fade over opening frames
  const enterSpring = spring({
    frame,
    fps,
    config: { damping: 18, stiffness: 120, mass: 0.9 },
  });
  const enterScale = interpolate(enterSpring, [0, 1], [0.94, 1.0]);
  const enterOpacity = interpolate(frame, [0, 10], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const exitOpacity = interpolate(
    frame,
    [Math.max(0, endFrame - 7), endFrame],
    [1, 0.88],
    {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    }
  );
  const cardOpacity = Math.min(enterOpacity, exitOpacity);

  // Camera focus animation inside panel frame
  let camScale = 1.0;
  let camTxPx = 0;
  let camTyPct = 0;
  let camRotDeg = 0;
  let transformOrigin = "50% 45%";
  let flashOpacity = 0;

  if (focus === "zoom_face") {
    transformOrigin = "50% 30%";
    camScale = interpolate(frame, [0, endFrame], [1.0, 1.14], {
      easing: Easing.inOut(Easing.quad),
      extrapolateRight: "clamp",
    });
  } else if (focus === "pan_down") {
    transformOrigin = "50% 50%";
    const aspect =
      scene.panel_width && scene.panel_height
        ? scene.panel_height / scene.panel_width
        : 1.25;
    const travelPct = aspect > 1.35 ? 6.5 : 4.5;
    camScale = aspect > 1.35 ? 1.15 : 1.11;
    camTyPct = interpolate(frame, [0, endFrame], [travelPct, -travelPct], {
      easing: Easing.inOut(Easing.sin),
      extrapolateRight: "clamp",
    });
  } else if (focus === "zoom_out") {
    transformOrigin = "50% 45%";
    camScale = interpolate(frame, [0, endFrame], [1.15, 1.0], {
      easing: Easing.out(Easing.cubic),
      extrapolateRight: "clamp",
    });
  } else if (focus === "dramatic_shake") {
    transformOrigin = "50% 42%";
    camScale = interpolate(frame, [0, endFrame], [1.05, 1.11], {
      extrapolateRight: "clamp",
    });
    if (frame < 16) {
      const damp = interpolate(frame, [0, 15], [1, 0], {
        extrapolateRight: "clamp",
      });
      camTxPx = Math.sin(frame * 2.25) * damp * 11;
      camTyPct = Math.cos(frame * 2.7) * damp * 1.4;
      camRotDeg = Math.sin(frame * 1.9) * damp * 1.35;
    }
    flashOpacity = interpolate(frame, [0, 2, 14], [0.0, 0.52, 0.0], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
  }

  // Gentle ambient backdrop counter-drift
  const bgScale = interpolate(frame, [0, endFrame], [1.18, 1.24], {
    extrapolateRight: "clamp",
  });

  // Safe stage box (avoids bottom KaraokeSubtitle + TikTok UI dead zone)
  const stageTop = isLandscape ? 64 : 112;
  const stageBottom = isLandscape ? 160 : 372;
  const stageSide = isLandscape ? 140 : 60;
  const maxPanelW = width - stageSide * 2;
  const maxPanelH = height - stageTop - stageBottom;

  const fitted = resolveFittedDimensions(
    scene.panel_width,
    scene.panel_height,
    maxPanelW,
    maxPanelH
  );

  return (
    <AbsoluteFill style={{ backgroundColor: "#06080E", overflow: "hidden" }}>
      {/* 1. Dynamic Ambient Backdrop (blurred & darkened version of same panel) */}
      <AbsoluteFill style={{ overflow: "hidden" }}>
        <Img
          src={panelSrc}
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
            transform: `scale(${bgScale.toFixed(4)})`,
            filter: "blur(38px) brightness(0.36) saturate(1.18)",
          }}
        />
        {/* Subtle mood-tinted vignette */}
        <AbsoluteFill
          style={{
            background: `radial-gradient(circle at 50% 44%, transparent 25%, rgba(4, 6, 12, 0.78) 100%)`,
          }}
        />
        {/* Bottom gradient protection for KaraokeSubtitle readability */}
        <div
          style={{
            position: "absolute",
            left: 0,
            right: 0,
            bottom: 0,
            height: isLandscape ? 220 : 440,
            background:
              "linear-gradient(to top, rgba(4, 6, 12, 0.92) 0%, rgba(4, 6, 12, 0.62) 55%, transparent 100%)",
          }}
        />
      </AbsoluteFill>

      {/* 2. Foreground Animated Comic Panel */}
      <div
        style={{
          position: "absolute",
          top: stageTop,
          bottom: stageBottom,
          left: stageSide,
          right: stageSide,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <div
          style={{
            width: fitted ? fitted.width : maxPanelW,
            height: fitted ? fitted.height : maxPanelH,
            maxWidth: maxPanelW,
            maxHeight: maxPanelH,
            borderRadius: 24,
            overflow: "hidden",
            position: "relative",
            opacity: cardOpacity,
            transform: `scale(${enterScale.toFixed(4)})`,
            boxShadow:
              "0 28px 80px rgba(0, 0, 0, 0.72), 0 0 0 1.5px rgba(255, 255, 255, 0.16)",
            backgroundColor: "rgba(10, 12, 18, 0.72)",
          }}
        >
          <Img
            src={panelSrc}
            style={{
              width: "100%",
              height: "100%",
              objectFit: fitted ? "cover" : "contain",
              display: "block",
              transformOrigin,
              transform: `translate(${camTxPx.toFixed(2)}px, ${camTyPct.toFixed(
                3
              )}%) scale(${camScale.toFixed(4)}) rotate(${camRotDeg.toFixed(2)}deg)`,
            }}
          />

          {/* Soft cinematic edge inner sheen */}
          <AbsoluteFill
            style={{
              pointerEvents: "none",
              boxShadow: "inset 0 0 42px rgba(0, 0, 0, 0.24)",
            }}
          />

          {/* Gentle white flash overlay for dramatic_shake climax panels */}
          {flashOpacity > 0.005 && (
            <AbsoluteFill
              style={{
                pointerEvents: "none",
                background:
                  "radial-gradient(circle at 50% 45%, rgba(255,255,255,0.95) 0%, rgba(255,248,235,0.65) 100%)",
                opacity: flashOpacity,
              }}
            />
          )}
        </div>
      </div>

      {/* 3. Subtle story beat indicator dot/tag in top margin (non-intrusive) */}
      {scene.headline && (
        <div
          style={{
            position: "absolute",
            top: isLandscape ? 22 : 52,
            left: isLandscape ? 80 : 54,
            opacity: enterOpacity * 0.86,
            display: "flex",
            alignItems: "center",
            gap: 10,
            pointerEvents: "none",
          }}
        >
          <span
            style={{
              width: 8,
              height: 8,
              borderRadius: "999px",
              backgroundColor: theme.accentColor,
              boxShadow: `0 0 12px ${theme.accentColor}`,
            }}
          />
          <span
            style={{
              fontSize: isLandscape ? 18 : 22,
              fontWeight: 700,
              letterSpacing: "0.03em",
              color: "rgba(248, 250, 252, 0.85)",
              textShadow: "0 2px 10px rgba(0,0,0,0.85)",
            }}
          >
            {scene.headline}
          </span>
        </div>
      )}
    </AbsoluteFill>
  );
};
