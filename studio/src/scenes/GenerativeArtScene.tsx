import React, { useMemo } from "react";
import {
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { CharacterRig2D } from "../components/CharacterRig2D";
import { ThemeConfig } from "../themes/themeRegistry";
import {
  LayoutVariant,
  MotionPrimitive,
  SceneData,
  StoryMood,
} from "../types/storyboard";
import { UniversalStory2D } from "./UniversalStory2D";

interface GenerativeArtSceneProps {
  scene: SceneData;
  theme: ThemeConfig;
  isHorror?: boolean;
  defaultMood?: StoryMood;
}

interface ParsedSvg {
  viewBox: string;
  innerMarkup: string;
}

function sanitizeCustomSvg(raw?: string): ParsedSvg | null {
  if (!raw || typeof raw !== "string") return null;
  const trimmed = raw.trim();
  if (!trimmed.includes("<svg") || !trimmed.includes("</svg>")) return null;

  // Strip unsafe tags and inline event handlers
  let cleaned = trimmed
    .replace(/<script[\s\S]*?<\/script>/gi, "")
    .replace(/<foreignObject[\s\S]*?<\/foreignObject>/gi, "")
    .replace(/\son[a-z]+\s*=\s*("[^"]*"|'[^']*'|[^\s>]+)/gi, "")
    .replace(/javascript:/gi, "");

  const openMatch = cleaned.match(/<svg([^>]*)>/i);
  const closeIdx = cleaned.toLowerCase().lastIndexOf("</svg>");
  if (!openMatch || closeIdx === -1) return null;

  const attrs = openMatch[1] || "";
  const vbMatch = attrs.match(/viewBox\s*=\s*["']([^"']+)["']/i);
  const viewBox = vbMatch ? vbMatch[1].trim() : "0 0 1080 1920";

  const startInner = cleaned.indexOf(">", openMatch.index || 0) + 1;
  const innerMarkup = cleaned.slice(startInner, closeIdx).trim();
  if (!innerMarkup) return null;

  return { viewBox, innerMarkup };
}

function buildMotionTransform(
  primitives: MotionPrimitive[] | undefined,
  frame: number,
  durationInFrames: number
): { transform: string; flickerOpacity: number; floatY: number } {
  const list: MotionPrimitive[] =
    primitives && primitives.length > 0 ? primitives : ["slow_zoom"];
  const end = Math.max(durationInFrames - 1, 1);

  let scale = 1.03;
  let tx = 0;
  let ty = 0;
  let rot = 0;
  let flickerOpacity = 1;
  let floatY = 0;

  if (list.includes("slow_zoom")) {
    scale = interpolate(frame, [0, end], [1.01, 1.11], {
      extrapolateRight: "clamp",
    });
  }
  if (list.includes("pan_horizontal")) {
    scale = Math.max(scale, 1.07);
    tx += interpolate(frame, [0, end], [26, -26], {
      extrapolateRight: "clamp",
    });
  }
  if (list.includes("handheld_shake")) {
    scale = Math.max(scale, 1.06);
    tx += Math.sin(frame * 0.43) * 4.5 + Math.cos(frame * 0.71) * 2.5;
    ty += Math.cos(frame * 0.37) * 4.0 + Math.sin(frame * 0.89) * 2.0;
    rot += Math.sin(frame * 0.29) * 0.55;
  }
  if (list.includes("floating_layers")) {
    floatY = Math.sin(frame / 18) * 10;
    ty += floatY;
  }
  if (list.includes("light_flicker")) {
    const spike = frame % 43;
    flickerOpacity =
      spike === 4 || spike === 6 || spike === 21 ? 0.58 : 0.94 + Math.sin(frame * 0.5) * 0.06;
  }

  return {
    transform: `scale(${scale.toFixed(4)}) translate(${tx.toFixed(2)}px, ${ty.toFixed(2)}px) rotate(${rot.toFixed(2)}deg)`,
    flickerOpacity,
    floatY,
  };
}

const ATMOSPHERE_MOTES = [
  { x: 110, y: 240, r: 3.5, sp: 18, ph: 0.2 },
  { x: 290, y: 490, r: 5, sp: 24, ph: 1.4 },
  { x: 460, y: 340, r: 4, sp: 16, ph: 2.1 },
  { x: 640, y: 610, r: 5.5, sp: 22, ph: 3.0 },
  { x: 820, y: 280, r: 4, sp: 19, ph: 3.9 },
  { x: 960, y: 520, r: 4.5, sp: 25, ph: 4.8 },
  { x: 210, y: 890, r: 5, sp: 21, ph: 1.1 },
  { x: 740, y: 980, r: 3.5, sp: 17, ph: 2.7 },
  { x: 520, y: 1240, r: 4.5, sp: 23, ph: 4.2 },
  { x: 890, y: 1360, r: 4, sp: 20, ph: 5.1 },
];

export const GenerativeArtScene: React.FC<GenerativeArtSceneProps> = ({
  scene,
  theme,
  isHorror = false,
  defaultMood = "horror_mist",
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames, width, height } = useVideoConfig();
  const isLandscape = width > height;

  const parsedSvg = useMemo(
    () => sanitizeCustomSvg(scene.custom_svg),
    [scene.custom_svg]
  );

  // If no custom_svg was provided and layout is plain full_bleed_cinema, reuse UniversalStory2D artwork
  const layout: LayoutVariant = scene.layout_variant || "full_bleed_cinema";
  const mood: StoryMood = scene.story_mood || defaultMood;
  const accent = scene.theme_color || theme.accentColor || "#EF4444";

  const { transform, flickerOpacity } = buildMotionTransform(
    scene.motion_primitives,
    frame,
    durationInFrames
  );

  const reveal = spring({
    frame: frame - 3,
    fps,
    config: { damping: 17, stiffness: 115 },
  });

  const renderSvgBackdrop = (extraStyle?: React.CSSProperties) => {
    if (!parsedSvg) {
      return (
        <div className="absolute inset-0 w-full h-full" style={extraStyle}>
          <UniversalStory2D
            scene={{ ...scene, headline: "", subheadline: "", bullets: [] }}
            theme={theme}
            defaultMood={defaultMood}
          />
        </div>
      );
    }

    return (
      <div
        className="absolute inset-0 w-full h-full overflow-hidden"
        style={{
          transform,
          transformOrigin: "50% 50%",
          opacity: flickerOpacity,
          ...extraStyle,
        }}
      >
        <svg
          viewBox={parsedSvg.viewBox}
          preserveAspectRatio="xMidYMid slice"
          className="w-full h-full"
          dangerouslySetInnerHTML={{ __html: parsedSvg.innerMarkup }}
        />
      </div>
    );
  };

  const renderAtmosphereOverlay = () => {
    const isRainy = mood === "horror_mist" || mood === "rainy_melancholy";
    const moteColor = isHorror || mood === "horror_mist" ? "#FCA5A5" : "#FDE68A";

    return (
      <svg
        viewBox={isLandscape ? "0 0 1920 1080" : "0 0 1080 1920"}
        preserveAspectRatio="xMidYMid slice"
        className="absolute inset-0 w-full h-full pointer-events-none"
        style={{ zIndex: 12 }}
      >
        {isRainy &&
          Array.from({ length: 24 }).map((_, idx) => {
            const wMax = isLandscape ? 1920 : 1080;
            const hMax = isLandscape ? 1080 : 1920;
            const bx = (idx * 97) % wMax;
            const spd = 22 + (idx % 4) * 5;
            const y = ((frame * spd + idx * 113) % (hMax + 120)) - 60;
            const x = bx - y * 0.14;
            return (
              <line
                key={idx}
                x1={x}
                y1={y}
                x2={x - 10}
                y2={y + 42}
                stroke="#CBD5E1"
                strokeWidth="2"
                strokeLinecap="round"
                opacity="0.28"
              />
            );
          })}

        {ATMOSPHERE_MOTES.map((m, idx) => {
          const mxPos = m.x + Math.cos(frame / m.sp + m.ph) * 20;
          const myPos = m.y + Math.sin(frame / (m.sp * 1.1) + m.ph) * 26;
          const op = interpolate(Math.sin(frame / m.sp + m.ph), [-1, 1], [0.08, 0.48]);
          return (
            <circle
              key={idx}
              cx={mxPos}
              cy={myPos}
              r={m.r}
              fill={moteColor}
              opacity={op}
            />
          );
        })}

        {/* Subtle Dark Vignette */}
        <defs>
          <radialGradient id="gen-vignette" cx="50%" cy="48%" r="72%">
            <stop offset="48%" stopColor="#000000" stopOpacity="0" />
            <stop offset="100%" stopColor="#030408" stopOpacity={isHorror ? "0.78" : "0.58"} />
          </radialGradient>
        </defs>
        <rect
          x="0"
          y="0"
          width={isLandscape ? 1920 : 1080}
          height={isLandscape ? 1080 : 1920}
          fill="url(#gen-vignette)"
        />
      </svg>
    );
  };

  // ==================== 6 NON-BOXY DYNAMIC LAYOUT VARIANTS ====================

  const renderFullBleedCinema = () => {
    const ruleW = interpolate(reveal, [0, 1], [0, isLandscape ? 220 : 160]);
    return (
      <>
        {renderSvgBackdrop()}
        {renderAtmosphereOverlay()}
        <div
          className="absolute inset-x-0 pointer-events-none"
          style={{
            top: isLandscape ? 54 : 84,
            paddingLeft: isLandscape ? 92 : 68,
            paddingRight: isLandscape ? 260 : 68,
            zIndex: 24,
            opacity: reveal,
            transform: `translateY(${interpolate(reveal, [0, 1], [22, 0])}px)`,
          }}
        >
          <div
            style={{
              height: 4,
              width: ruleW,
              backgroundColor: accent,
              borderRadius: 99,
              marginBottom: 18,
              boxShadow: `0 0 18px ${accent}`,
            }}
          />
          <h1
            style={{
              margin: 0,
              color: "#F8FAFC",
              fontSize: isLandscape ? 56 : 54,
              fontWeight: 900,
              lineHeight: 1.12,
              letterSpacing: "-0.02em",
              textShadow: "0 6px 28px rgba(0,0,0,0.88)",
            }}
          >
            {scene.headline}
          </h1>
          {scene.subheadline && (
            <p
              style={{
                marginTop: 14,
                color: "#E2E8F0",
                fontSize: isLandscape ? 28 : 28,
                fontWeight: 500,
                lineHeight: 1.38,
                maxWidth: isLandscape ? 1050 : 880,
                textShadow: "0 4px 18px rgba(0,0,0,0.92)",
              }}
            >
              {scene.subheadline}
            </p>
          )}
        </div>
      </>
    );
  };

  const renderComicPanels = () => {
    const p1 = spring({ frame, fps, config: { damping: 16, stiffness: 130 } });
    const p2 = spring({ frame: Math.max(0, frame - 10), fps, config: { damping: 16, stiffness: 130 } });
    const p3 = spring({ frame: Math.max(0, frame - 20), fps, config: { damping: 16, stiffness: 130 } });

    return (
      <>
        {/* Dark Comic Gutter Backdrop */}
        <div className="absolute inset-0" style={{ backgroundColor: "#06080E" }} />

        {/* Panel 1: Top Diagonal Wide Shot */}
        <div
          className="absolute inset-0 overflow-hidden"
          style={{
            clipPath: isLandscape
              ? "polygon(0 0, 58% 0, 48% 100%, 0 100%)"
              : "polygon(0 4%, 100% 0, 100% 39%, 0 45%)",
            transform: `translateX(${interpolate(p1, [0, 1], [-80, 0])}px)`,
            opacity: p1,
            zIndex: 4,
          }}
        >
          {renderSvgBackdrop({
            transform: "scale(1.12) translateY(-4%)",
          })}
        </div>

        {/* Panel 2: Middle Tight Shot */}
        <div
          className="absolute inset-0 overflow-hidden"
          style={{
            clipPath: isLandscape
              ? "polygon(60% 0, 100% 0, 100% 54%, 51% 48%)"
              : "polygon(0 47%, 100% 41%, 100% 72%, 0 77%)",
            transform: `translateX(${interpolate(p2, [0, 1], [80, 0])}px)`,
            opacity: p2,
            zIndex: 5,
          }}
        >
          {renderSvgBackdrop({
            transform: "scale(1.36) translate(-4%, 6%)",
            filter: "contrast(1.12) saturate(1.15)",
          })}
        </div>

        {/* Panel 3: Lower Tension Close-Up */}
        <div
          className="absolute inset-0 overflow-hidden"
          style={{
            clipPath: isLandscape
              ? "polygon(51% 50%, 100% 56%, 100% 100%, 50% 100%)"
              : "polygon(0 79%, 100% 74%, 100% 100%, 0 100%)",
            transform: `translateY(${interpolate(p3, [0, 1], [60, 0])}px)`,
            opacity: p3,
            zIndex: 6,
          }}
        >
          {renderSvgBackdrop({
            transform: "scale(1.52) translate(5%, -10%)",
          })}
        </div>

        {/* Sharp Comic Ink Divider Lines */}
        <svg
          viewBox={isLandscape ? "0 0 1920 1080" : "0 0 1080 1920"}
          className="absolute inset-0 w-full h-full pointer-events-none"
          style={{ zIndex: 14 }}
        >
          {!isLandscape ? (
            <>
              <line x1="0" y1="864" x2="1080" y2="748" stroke="#F8FAFC" strokeWidth="10" />
              <line x1="0" y1="1478" x2="1080" y2="1420" stroke="#F8FAFC" strokeWidth="10" />
            </>
          ) : (
            <>
              <line x1="1113" y1="0" x2="922" y2="1080" stroke="#F8FAFC" strokeWidth="10" />
              <line x1="979" y1="518" x2="1920" y2="583" stroke="#F8FAFC" strokeWidth="10" />
            </>
          )}
        </svg>

        {renderAtmosphereOverlay()}

        {/* Angled Comic Narrative Banner */}
        <div
          className="absolute pointer-events-none"
          style={{
            top: isLandscape ? 50 : 72,
            left: isLandscape ? 60 : 54,
            maxWidth: isLandscape ? 860 : 940,
            zIndex: 24,
            opacity: reveal,
            transform: `rotate(-1.2deg) translateY(${interpolate(reveal, [0, 1], [24, 0])}px)`,
          }}
        >
          <div
            style={{
              display: "inline-block",
              backgroundColor: accent,
              color: "#090B10",
              fontWeight: 900,
              fontSize: isLandscape ? 22 : 24,
              padding: "6px 18px",
              letterSpacing: "0.08em",
              textTransform: "uppercase",
              marginBottom: 10,
            }}
          >
            {scene.bullets[0] || "ADEGAN"}
          </div>
          <h2
            style={{
              margin: 0,
              color: "#FFFFFF",
              fontSize: isLandscape ? 46 : 48,
              fontWeight: 900,
              lineHeight: 1.12,
              textShadow: "4px 4px 0 #000000, 0 8px 24px rgba(0,0,0,0.95)",
            }}
          >
            {scene.headline}
          </h2>
        </div>
      </>
    );
  };

  const renderPovFirstPerson = () => {
    const beamX = 50 + Math.sin(frame / 22) * 18;
    const beamY = 52 + Math.cos(frame / 17) * 10;
    const camPulse = interpolate(Math.sin(frame / 12), [-1, 1], [0.45, 1]);

    return (
      <>
        {renderSvgBackdrop()}

        {/* Dynamic First-Person Flashlight Cone + Dark Peripheral Shadow */}
        <div
          className="absolute inset-0 pointer-events-none"
          style={{
            zIndex: 13,
            background: isHorror || mood === "horror_mist"
              ? `radial-gradient(circle at ${beamX}% ${beamY}%, rgba(254,240,138,0.06) 0%, rgba(4,6,12,0.52) 32%, rgba(2,3,6,0.92) 72%)`
              : `radial-gradient(circle at ${beamX}% ${beamY}%, rgba(255,255,255,0.04) 0%, rgba(4,6,14,0.38) 50%, rgba(4,6,14,0.82) 100%)`,
          }}
        />
        {renderAtmosphereOverlay()}

        {/* Minimal Bare Camera / POV HUD Corner Marks (NO SaaS box) */}
        <div
          className="absolute pointer-events-none flex items-center justify-between"
          style={{
            top: isLandscape ? 42 : 68,
            left: isLandscape ? 64 : 56,
            right: isLandscape ? 64 : 56,
            zIndex: 22,
            color: "#E2E8F0",
            fontFamily: "ui-monospace, SFMono-Regular, Menlo, monospace",
            fontSize: 22,
            letterSpacing: "0.12em",
            textShadow: "0 2px 10px rgba(0,0,0,0.95)",
          }}
        >
          <span style={{ display: "inline-flex", alignItems: "center", gap: 10 }}>
            <span
              style={{
                width: 12,
                height: 12,
                borderRadius: "50%",
                backgroundColor: accent,
                opacity: camPulse,
              }}
            />
            POV • 02:00 WIB
          </span>
          <span>[ {scene.bullets[0] || "LIVE"} ]</span>
        </div>

        {/* Bare Floating POV Headline */}
        <div
          className="absolute inset-x-0 pointer-events-none"
          style={{
            top: isLandscape ? 115 : 155,
            paddingLeft: isLandscape ? 84 : 64,
            paddingRight: isLandscape ? 200 : 64,
            zIndex: 24,
            opacity: reveal,
          }}
        >
          <h1
            style={{
              margin: 0,
              color: "#F8FAFC",
              fontSize: isLandscape ? 50 : 48,
              fontWeight: 800,
              lineHeight: 1.15,
              textShadow: "0 6px 26px rgba(0,0,0,0.95)",
            }}
          >
            {scene.headline}
          </h1>
          {scene.subheadline && (
            <p
              style={{
                marginTop: 12,
                color: "#CBD5E1",
                fontSize: isLandscape ? 26 : 26,
                lineHeight: 1.38,
                textShadow: "0 4px 16px rgba(0,0,0,0.95)",
              }}
            >
              {scene.subheadline}
            </p>
          )}
        </div>
      </>
    );
  };

  const renderKineticEditorial = () => {
    const words = (scene.headline || "").split(/\s+/).filter(Boolean);
    const sceneIdxLabel = scene.id ? scene.id.replace(/\D/g, "").padStart(2, "0") : "01";

    return (
      <>
        {renderSvgBackdrop({
          filter: "brightness(0.76) contrast(1.08)",
        })}
        {renderAtmosphereOverlay()}

        {/* Giant Editorial Watermark Index */}
        <div
          className="absolute pointer-events-none select-none"
          style={{
            top: isLandscape ? 30 : 64,
            right: isLandscape ? 72 : 48,
            fontSize: isLandscape ? 210 : 220,
            fontWeight: 900,
            lineHeight: 0.85,
            color: accent,
            opacity: 0.16,
            zIndex: 18,
          }}
        >
          {sceneIdxLabel}
        </div>

        {/* Magazine-Style Word-by-Word Kinetic Title (No Card Container) */}
        <div
          className="absolute inset-x-0 pointer-events-none"
          style={{
            top: isLandscape ? 88 : 132,
            paddingLeft: isLandscape ? 92 : 68,
            paddingRight: isLandscape ? 180 : 68,
            zIndex: 24,
          }}
        >
          <div style={{ display: "flex", flexWrap: "wrap", gap: "8px 16px" }}>
            {words.map((word, wIdx) => {
              const s = spring({
                frame: Math.max(0, frame - wIdx * 3),
                fps,
                config: { damping: 15, stiffness: 160 },
              });
              const isEmphasis = wIdx === words.length - 1 || wIdx === 1;
              return (
                <span
                  key={wIdx}
                  style={{
                    color: isEmphasis ? accent : "#F8FAFC",
                    fontStyle: isEmphasis ? "italic" : "normal",
                    fontSize: isLandscape ? 64 : 62,
                    fontWeight: 900,
                    lineHeight: 1.08,
                    letterSpacing: "-0.025em",
                    textShadow: "0 8px 30px rgba(0,0,0,0.92)",
                    opacity: s,
                    transform: `translateY(${interpolate(s, [0, 1], [34, 0])}px)`,
                  }}
                >
                  {word}
                </span>
              );
            })}
          </div>
          {scene.subheadline && (
            <p
              style={{
                marginTop: 18,
                color: "#E2E8F0",
                fontSize: isLandscape ? 28 : 28,
                fontWeight: 500,
                lineHeight: 1.4,
                maxWidth: 880,
                opacity: reveal,
                textShadow: "0 4px 18px rgba(0,0,0,0.95)",
              }}
            >
              {scene.subheadline}
            </p>
          )}
        </div>
      </>
    );
  };

  const renderDiaryNote = () => {
    const paperIn = spring({
      frame: frame - 4,
      fps,
      config: { damping: 15, stiffness: 110 },
    });
    const spotY = interpolate(frame, [0, Math.max(durationInFrames - 1, 1)], [25, 65]);

    return (
      <>
        {renderSvgBackdrop({
          filter: "brightness(0.62) blur(1px)",
        })}
        {renderAtmosphereOverlay()}

        {/* Spotlighted Handwritten / Aged Paper Clipping */}
        <div
          className="absolute inset-x-0 flex justify-center pointer-events-none"
          style={{
            top: isLandscape ? 110 : 190,
            paddingLeft: 56,
            paddingRight: 56,
            zIndex: 24,
            opacity: paperIn,
            transform: `translateY(${interpolate(paperIn, [0, 1], [48, 0])}px) rotate(-1.8deg)`,
          }}
        >
          <div
            style={{
              position: "relative",
              width: "100%",
              maxWidth: isLandscape ? 920 : 860,
              backgroundColor: "#F5EBD6",
              backgroundImage:
                "repeating-linear-gradient(transparent, transparent 44px, rgba(120, 85, 50, 0.22) 45px)",
              padding: isLandscape ? "42px 52px" : "48px 52px",
              boxShadow: "0 28px 65px rgba(0, 0, 0, 0.78)",
              borderLeft: `8px solid ${accent}`,
            }}
          >
            {/* Masking Tape Strip */}
            <div
              style={{
                position: "absolute",
                top: -18,
                left: "50%",
                transform: "translateX(-50%) rotate(2deg)",
                width: 170,
                height: 36,
                backgroundColor: "rgba(254, 240, 138, 0.72)",
                boxShadow: "0 2px 6px rgba(0,0,0,0.2)",
              }}
            />

            {/* Flashlight Pool Across Paper */}
            <div
              style={{
                position: "absolute",
                inset: 0,
                background: `radial-gradient(circle at 50% ${spotY}%, rgba(255,255,255,0.22) 0%, rgba(20,12,8,0.12) 100%)`,
              }}
            />

            <div style={{ position: "relative", zIndex: 2 }}>
              <div
                style={{
                  fontFamily: "Georgia, serif",
                  fontSize: 22,
                  fontWeight: 700,
                  color: "#991B1B",
                  letterSpacing: "0.08em",
                  textTransform: "uppercase",
                  marginBottom: 14,
                }}
              >
                CATATAN • {scene.bullets[0] || "02:00 WIB"}
              </div>
              <h2
                style={{
                  margin: 0,
                  fontFamily: "Georgia, serif",
                  fontSize: isLandscape ? 44 : 44,
                  fontWeight: 800,
                  color: "#1C1917",
                  lineHeight: 1.2,
                }}
              >
                {scene.headline}
              </h2>
              {scene.subheadline && (
                <p
                  style={{
                    marginTop: 18,
                    fontFamily: "Georgia, serif",
                    fontStyle: "italic",
                    fontSize: isLandscape ? 28 : 28,
                    color: "#44403C",
                    lineHeight: 1.45,
                  }}
                >
                  “{scene.subheadline}”
                </p>
              )}
            </div>
          </div>
        </div>
      </>
    );
  };

  const renderSplitSilhouette = () => {
    const splitSlide = spring({
      frame,
      fps,
      config: { damping: 18, stiffness: 120 },
    });

    return (
      <>
        {/* Left/Top Shadow Realm */}
        <div
          className="absolute inset-0 overflow-hidden"
          style={{
            clipPath: isLandscape
              ? "polygon(0 0, 54% 0, 44% 100%, 0 100%)"
              : "polygon(0 0, 100% 0, 100% 48%, 0 58%)",
          }}
        >
          {renderSvgBackdrop({
            filter: "contrast(1.18) brightness(0.88)",
          })}
        </div>

        {/* Right/Bottom Lit Contrast Realm */}
        <div
          className="absolute inset-0 overflow-hidden"
          style={{
            clipPath: isLandscape
              ? "polygon(54% 0, 100% 0, 100% 100%, 44% 100%)"
              : "polygon(0 58%, 100% 48%, 100% 100%, 0 100%)",
          }}
        >
          <div
            className="w-full h-full"
            style={{
              background: `linear-gradient(155deg, ${accent}33 0%, #05070D 68%)`,
            }}
          >
            <svg
              viewBox={isLandscape ? "0 0 1920 1080" : "0 0 1080 1920"}
              className="w-full h-full"
            >
              <CharacterRig2D
                x={isLandscape ? 1420 : 620}
                y={isLandscape ? 810 : 1440}
                scale={isLandscape ? 2.1 : 2.35}
                facing={-1}
                frame={frame}
                pose={isHorror ? "eerie_idle" : "rooftop_wind"}
                hairStyle="long"
                bodyColor="#030509"
                rimColor={accent}
                accentColor={accent}
                eerieEyes={isHorror}
              />
            </svg>
          </div>
        </div>

        {/* Diagonal Luminous Slash Line */}
        <svg
          viewBox={isLandscape ? "0 0 1920 1080" : "0 0 1080 1920"}
          className="absolute inset-0 w-full h-full pointer-events-none"
          style={{ zIndex: 15 }}
        >
          <line
            x1={isLandscape ? "1036" : "0"}
            y1={isLandscape ? "0" : "1113"}
            x2={isLandscape ? "844" : "1080"}
            y2={isLandscape ? "1080" : "921"}
            stroke={accent}
            strokeWidth="6"
            opacity={splitSlide}
          />
        </svg>

        {renderAtmosphereOverlay()}

        {/* Editorial Split Callout */}
        <div
          className="absolute inset-x-0 pointer-events-none"
          style={{
            top: isLandscape ? 72 : 108,
            paddingLeft: isLandscape ? 88 : 68,
            paddingRight: isLandscape ? 600 : 88,
            zIndex: 24,
            opacity: reveal,
            transform: `translateX(${interpolate(reveal, [0, 1], [-28, 0])}px)`,
          }}
        >
          <h1
            style={{
              margin: 0,
              color: "#F8FAFC",
              fontSize: isLandscape ? 54 : 52,
              fontWeight: 900,
              lineHeight: 1.12,
              textShadow: "0 8px 28px rgba(0,0,0,0.95)",
            }}
          >
            {scene.headline}
          </h1>
          {scene.subheadline && (
            <p
              style={{
                marginTop: 14,
                color: "#E2E8F0",
                fontSize: 27,
                lineHeight: 1.38,
                textShadow: "0 4px 16px rgba(0,0,0,0.95)",
              }}
            >
              {scene.subheadline}
            </p>
          )}
        </div>
      </>
    );
  };

  const renderByLayout = () => {
    switch (layout) {
      case "comic_panels":
        return renderComicPanels();
      case "pov_first_person":
        return renderPovFirstPerson();
      case "kinetic_editorial":
        return renderKineticEditorial();
      case "diary_note":
        return renderDiaryNote();
      case "split_silhouette":
        return renderSplitSilhouette();
      case "full_bleed_cinema":
      default:
        return renderFullBleedCinema();
    }
  };

  return (
    <div
      className="relative w-full h-full overflow-hidden"
      style={{
        fontFamily: theme.fontFamily,
        backgroundColor: "#04060B",
      }}
    >
      {renderByLayout()}
    </div>
  );
};
