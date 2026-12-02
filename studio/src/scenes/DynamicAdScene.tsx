import React from "react";
import {
  Img,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { CharacterRig2D } from "../components/CharacterRig2D";
import { ThemeBackground } from "../components/ThemeBackground";
import { ThemeConfig } from "../themes/themeRegistry";
import { PromoLayout, SceneData } from "../types/storyboard";

interface DynamicAdSceneProps {
  scene: SceneData;
  theme: ThemeConfig;
  hasProductCutout?: boolean;
  hasMockup?: boolean;
  promoBadge?: string;
  priceLabel?: string;
}

export const DynamicAdScene: React.FC<DynamicAdSceneProps> = ({
  scene,
  theme,
  hasProductCutout,
  hasMockup,
  promoBadge,
  priceLabel,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames, width, height } = useVideoConfig();
  const isLandscape = width > height;

  const layout: PromoLayout = scene.promo_layout || "poster_depth_hero";
  const accent = theme.accentColor;
  const secondary = theme.secondaryAccent;

  const imgSrc = hasProductCutout
    ? staticFile("assets/product_cutout.png")
    : hasMockup
    ? staticFile("assets/mockup.png")
    : "";

  const entry = spring({
    frame,
    fps,
    config: { damping: 14, stiffness: 125 },
  });
  const end = Math.max(durationInFrames - 1, 1);
  const floatY = Math.sin(frame / 16) * 10;
  const subtleTilt = Math.sin(frame / 22) * 2.5;
  const pushScale = interpolate(frame, [0, end], [0.97, 1.05], {
    extrapolateRight: "clamp",
  });

  const indexLabel = scene.id ? scene.id.replace(/\D/g, "").padStart(2, "0") : "01";
  const heroWords = (scene.headline || "").split(/\s+/).filter(Boolean);

  // Render borderless focal hero image (or lively 2D rigged character when no image)
  const renderFocalSubject = (opts?: {
    zoom?: number;
    originY?: string;
    extraTransform?: string;
    maxH?: number;
    shadow?: boolean;
  }) => {
    const zoom = opts?.zoom ?? 1;
    const originY = opts?.originY ?? "50%";
    const maxH = opts?.maxH ?? (isLandscape ? 620 : 880);
    const showShadow = opts?.shadow ?? true;

    if (!imgSrc) {
      return (
        <svg
          viewBox="0 0 600 600"
          style={{
            width: isLandscape ? 520 : 620,
            height: isLandscape ? 520 : 620,
            overflow: "visible",
          }}
        >
          <ellipse
            cx="300"
            cy="495"
            rx="165"
            ry="24"
            fill={theme.isLight ? "rgba(15,23,42,0.14)" : "rgba(0,0,0,0.42)"}
          />
          <CharacterRig2D
            x={300}
            y={395}
            scale={1.45}
            facing={1}
            frame={frame}
            pose="dawn_hope"
            hairStyle="short"
            bodyColor={theme.isLight ? "#1E293B" : "#0F172A"}
            rimColor={accent}
            accentColor={secondary}
            prop="phone"
          />
        </svg>
      );
    }

    return (
      <div
        style={{
          position: "relative",
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        {/* Soft radial studio halo behind cutout (zero card border) */}
        <div
          style={{
            position: "absolute",
            width: maxH * 0.78,
            height: maxH * 0.78,
            borderRadius: "50%",
            background: `radial-gradient(circle, ${accent}38 0%, ${secondary}18 48%, transparent 74%)`,
            filter: "blur(6px)",
            pointerEvents: "none",
          }}
        />
        <Img
          src={imgSrc}
          style={{
            maxHeight: maxH,
            maxWidth: isLandscape ? 740 : 880,
            objectFit: "contain",
            transformOrigin: `50% ${originY}`,
            transform: `scale(${zoom}) ${opts?.extraTransform || ""}`,
            filter: theme.isLight
              ? "drop-shadow(0 28px 36px rgba(15,23,42,0.20))"
              : "drop-shadow(0 28px 42px rgba(0,0,0,0.62))",
            borderRadius: hasProductCutout ? 0 : 28,
          }}
        />
        {showShadow && (
          <div
            style={{
              width: maxH * 0.44,
              height: 24,
              marginTop: -12,
              borderRadius: "50%",
              backgroundColor: theme.isLight
                ? "rgba(15, 23, 42, 0.16)"
                : "rgba(0, 0, 0, 0.45)",
              filter: "blur(8px)",
            }}
          />
        )}
      </div>
    );
  };

  // ==================== 1. POSTER DEPTH HERO (Sec-0 Hook / Showcase) ====================
  const renderPosterDepthHero = () => {
    const giantWord = (heroWords[0] || "PILIHAN").toUpperCase();
    const secondGiant = (heroWords[1] || "FAVORIT").toUpperCase();

    return (
      <>
        <ThemeBackground theme={theme} />

        {/* Oversized Z-Depth Background Typography BEHIND the product cutout */}
        <div
          className="absolute inset-x-0 flex flex-col items-center justify-center pointer-events-none select-none"
          style={{
            top: isLandscape ? 110 : 320,
            zIndex: 4,
            opacity: theme.isLight ? 0.14 : 0.12,
            transform: `scale(${interpolate(entry, [0, 1], [1.14, 1])})`,
          }}
        >
          <div
            style={{
              fontSize: isLandscape ? 210 : 185,
              fontWeight: 900,
              lineHeight: 0.88,
              letterSpacing: "-0.04em",
              color: accent,
              whiteSpace: "nowrap",
            }}
          >
            {giantWord}
          </div>
          <div
            style={{
              fontSize: isLandscape ? 190 : 165,
              fontWeight: 900,
              lineHeight: 0.88,
              letterSpacing: "-0.04em",
              color: theme.primaryText,
              whiteSpace: "nowrap",
            }}
          >
            {secondGiant}
          </div>
        </div>

        {/* Borderless Large Product Cutout in Front of Giant Type */}
        <div
          className="absolute inset-0 flex items-center justify-center pointer-events-none"
          style={{
            top: isLandscape ? 70 : 270,
            bottom: isLandscape ? 120 : 280,
            left: isLandscape ? "42%" : 0,
            zIndex: 10,
            opacity: entry,
            transform: `translateY(${floatY + interpolate(entry, [0, 1], [50, 0])}px) scale(${pushScale})`,
          }}
        >
          {renderFocalSubject({ maxH: isLandscape ? 650 : 880 })}
        </div>

        {/* Floating Editorial Hook Copy (Zero Box Container) */}
        <div
          className="absolute pointer-events-none"
          style={{
            top: isLandscape ? 150 : 155,
            left: isLandscape ? 84 : 68,
            right: isLandscape ? "48%" : 68,
            zIndex: 20,
            opacity: entry,
            transform: `translateY(${interpolate(entry, [0, 1], [24, 0])}px)`,
          }}
        >
          {(promoBadge || scene.bullets[0]) && (
            <div
              style={{
                display: "inline-block",
                backgroundColor: accent,
                color: "#FFFFFF",
                fontSize: 22,
                fontWeight: 800,
                padding: "8px 20px",
                borderRadius: 999,
                letterSpacing: "0.04em",
                marginBottom: 16,
                boxShadow: `0 10px 24px ${accent}44`,
              }}
            >
              {promoBadge || scene.bullets[0]}
            </div>
          )}
          <h1
            style={{
              margin: 0,
              color: theme.primaryText,
              fontSize: isLandscape ? 64 : 62,
              fontWeight: 900,
              lineHeight: 1.06,
              letterSpacing: "-0.025em",
            }}
          >
            {scene.headline}
          </h1>
          {scene.subheadline && (
            <p
              style={{
                marginTop: 14,
                color: theme.secondaryText,
                fontSize: isLandscape ? 28 : 28,
                fontWeight: 600,
                lineHeight: 1.35,
              }}
            >
              {scene.subheadline}
            </p>
          )}
          {priceLabel && (
            <div
              style={{
                marginTop: 18,
                display: "inline-block",
                fontSize: 38,
                fontWeight: 900,
                color: accent,
              }}
            >
              {priceLabel}
            </div>
          )}
        </div>
      </>
    );
  };

  // ==================== 2. CLOSEUP ZOOM CALLOUT (Macro Detail Focus) ====================
  const renderCloseupZoomCallout = () => {
    const region = scene.focus_region || "lower";
    const originY = region === "upper" ? "22%" : region === "lower" ? "76%" : "50%";
    const zoom = interpolate(frame, [0, end], [1.45, 1.72], {
      extrapolateRight: "clamp",
    });
    const lineLen = 280;
    const lineDraw = interpolate(frame, [6, 30], [lineLen, 0], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    const targetDotX = isLandscape ? 1220 : 590;
    const targetDotY = region === "upper" ? (isLandscape ? 430 : 780) : (isLandscape ? 620 : 1080);

    return (
      <>
        <ThemeBackground theme={theme} />

        {/* Macro Zoomed Product Detail */}
        <div
          className="absolute inset-0 flex items-center justify-center overflow-hidden pointer-events-none"
          style={{
            top: isLandscape ? 110 : 450,
            bottom: isLandscape ? 80 : 280,
            left: isLandscape ? "35%" : 0,
            zIndex: 8,
            opacity: entry,
          }}
        >
          {renderFocalSubject({
            zoom,
            originY,
            maxH: isLandscape ? 660 : 860,
            shadow: false,
          })}
        </div>

        {/* Animated Vector Callout Pointer & Target Ring */}
        <svg
          viewBox={`0 0 ${width} ${height}`}
          className="absolute inset-0 w-full h-full pointer-events-none"
          style={{ zIndex: 18 }}
        >
          <circle
            cx={targetDotX}
            cy={targetDotY}
            r={interpolate(Math.sin(frame / 8), [-1, 1], [24, 34])}
            fill="none"
            stroke={accent}
            strokeWidth="3.5"
            opacity="0.7"
          />
          <circle cx={targetDotX} cy={targetDotY} r="10" fill={accent} />
          <path
            d={
              isLandscape
                ? `M ${targetDotX} ${targetDotY} L 920 340 L 680 340`
                : `M ${targetDotX} ${targetDotY} L 420 560 L 180 560`
            }
            fill="none"
            stroke={accent}
            strokeWidth="5"
            strokeLinecap="round"
            strokeDasharray={lineLen}
            strokeDashoffset={lineDraw}
          />
        </svg>

        {/* Crisp Callout Copy */}
        <div
          className="absolute pointer-events-none"
          style={{
            top: isLandscape ? 180 : 175,
            left: isLandscape ? 84 : 68,
            right: isLandscape ? "52%" : 68,
            zIndex: 22,
            opacity: entry,
          }}
        >
          <div
            style={{
              fontSize: 22,
              fontWeight: 800,
              color: accent,
              letterSpacing: "0.08em",
              textTransform: "uppercase",
              marginBottom: 10,
            }}
          >
            DETAIL UTAMA
          </div>
          <h2
            style={{
              margin: 0,
              color: theme.primaryText,
              fontSize: isLandscape ? 52 : 50,
              fontWeight: 900,
              lineHeight: 1.1,
            }}
          >
            {scene.headline}
          </h2>
          {scene.subheadline && (
            <p
              style={{
                marginTop: 14,
                color: theme.secondaryText,
                fontSize: 27,
                fontWeight: 600,
                lineHeight: 1.35,
              }}
            >
              {scene.subheadline}
            </p>
          )}
        </div>
      </>
    );
  };

  // ==================== 3. STICKER COLLAGE REEL (Dynamic Pop Stickers) ====================
  const renderStickerCollageReel = () => {
    const bullets = (scene.bullets || []).slice(0, 3);
    const barW = interpolate(entry, [0, 1], [0, 100]);

    return (
      <>
        <ThemeBackground theme={theme} />

        {/* Tilted Editorial Accent Ribbon Across Backdrop */}
        <div
          className="absolute pointer-events-none"
          style={{
            top: isLandscape ? "34%" : "44%",
            left: "-10%",
            right: "-10%",
            height: isLandscape ? 220 : 280,
            backgroundColor: `${accent}18`,
            transform: "rotate(-6deg)",
            zIndex: 3,
          }}
        />

        {/* Tilted Floating Product Cutout */}
        <div
          className="absolute inset-0 flex items-center justify-center pointer-events-none"
          style={{
            top: isLandscape ? 110 : 380,
            bottom: isLandscape ? 110 : 300,
            left: isLandscape ? "44%" : 0,
            zIndex: 9,
            opacity: entry,
            transform: `rotate(${subtleTilt}deg) translateY(${floatY}px)`,
          }}
        >
          {renderFocalSubject({ maxH: isLandscape ? 600 : 780 })}
        </div>

        {/* Headline with CapCut-Style Sweeping Highlight Bar */}
        <div
          className="absolute pointer-events-none"
          style={{
            top: isLandscape ? 148 : 165,
            left: isLandscape ? 84 : 68,
            right: isLandscape ? "48%" : 68,
            zIndex: 20,
          }}
        >
          <div style={{ position: "relative", display: "inline-block" }}>
            <div
              style={{
                position: "absolute",
                left: -8,
                bottom: 6,
                width: `${barW}%`,
                height: 24,
                backgroundColor: `${accent}42`,
                borderRadius: 6,
                zIndex: -1,
              }}
            />
            <h1
              style={{
                margin: 0,
                color: theme.primaryText,
                fontSize: isLandscape ? 54 : 52,
                fontWeight: 900,
                lineHeight: 1.1,
              }}
            >
              {scene.headline}
            </h1>
          </div>

          {/* Pop-in Sticker Tags (Tilted Scrapbook Look, NOT Static Box Grid) */}
          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              gap: 14,
              marginTop: 26,
            }}
          >
            {bullets.map((b, i) => {
              const s = spring({
                frame: Math.max(0, frame - (i * 7 + 5)),
                fps,
                config: { damping: 11, stiffness: 200 },
              });
              const rot = i % 2 === 0 ? -2.2 : 2.0;
              return (
                <div
                  key={i}
                  style={{
                    padding: "12px 22px",
                    borderRadius: 14,
                    backgroundColor: i === 0 ? accent : secondary,
                    color: "#FFFFFF",
                    fontSize: 25,
                    fontWeight: 800,
                    boxShadow: "0 12px 28px rgba(0,0,0,0.18)",
                    opacity: s,
                    transform: `rotate(${rot}deg) scale(${interpolate(s, [0, 1], [0.65, 1])})`,
                  }}
                >
                  ✓ {b}
                </div>
              );
            })}
          </div>
        </div>
      </>
    );
  };

  // ==================== 4. DIAGONAL SPLIT VERSUS (Non-Boxy Before vs After) ====================
  const renderDiagonalSplitVersus = () => {
    const beforeItems = scene.compare_before?.items || [
      "Ribet & kurang praktis",
      "Desain standar membosankan",
    ];
    const afterItems = scene.compare_after?.items || scene.bullets || [
      "Praktis & langsung standout",
    ];

    return (
      <>
        {/* Top/Left Muted Contrast Half */}
        <div
          className="absolute inset-0"
          style={{
            background: theme.isLight ? "#E2E8F0" : "#0F172A",
            clipPath: isLandscape
              ? "polygon(0 0, 54% 0, 44% 100%, 0 100%)"
              : "polygon(0 0, 100% 0, 100% 45%, 0 53%)",
          }}
        />

        {/* Bottom/Right Vibrant Accented Solution Half */}
        <div
          className="absolute inset-0"
          style={{
            background: theme.bgGradient,
            clipPath: isLandscape
              ? "polygon(54% 0, 100% 0, 100% 100%, 44% 100%)"
              : "polygon(0 53%, 100% 45%, 100% 100%, 0 100%)",
          }}
        />

        {/* Diagonal Luminous Divider */}
        <svg
          viewBox={`0 0 ${width} ${height}`}
          className="absolute inset-0 w-full h-full pointer-events-none"
          style={{ zIndex: 14 }}
        >
          <line
            x1={isLandscape ? width * 0.54 : 0}
            y1={isLandscape ? 0 : height * 0.53}
            x2={isLandscape ? width * 0.44 : width}
            y2={isLandscape ? height : height * 0.45}
            stroke={accent}
            strokeWidth="8"
          />
        </svg>

        {/* Left/Top: Before Items */}
        <div
          className="absolute pointer-events-none"
          style={{
            top: isLandscape ? 165 : 165,
            left: isLandscape ? 84 : 68,
            maxWidth: isLandscape ? 720 : 880,
            zIndex: 18,
            opacity: entry,
          }}
        >
          <div
            style={{
              fontSize: 22,
              fontWeight: 800,
              color: "#DC2626",
              letterSpacing: "0.08em",
              marginBottom: 8,
            }}
          >
            ✕ {scene.compare_before?.title || "PILIHAN BIASA"}
          </div>
          <h2
            style={{
              margin: 0,
              color: theme.isLight ? "#1E293B" : "#E2E8F0",
              fontSize: isLandscape ? 42 : 42,
              fontWeight: 900,
              lineHeight: 1.15,
              marginBottom: 16,
            }}
          >
            {scene.headline}
          </h2>
          {beforeItems.slice(0, 2).map((item, i) => (
            <div
              key={i}
              style={{
                fontSize: 27,
                fontWeight: 600,
                color: theme.isLight ? "#475569" : "#94A3B8",
                marginBottom: 8,
              }}
            >
              ✕ {item}
            </div>
          ))}
        </div>

        {/* Right/Bottom: Solution Cutout + Winning Checkmarks */}
        <div
          className="absolute pointer-events-none flex items-center justify-between"
          style={{
            bottom: isLandscape ? 140 : 280,
            left: isLandscape ? "50%" : 64,
            right: isLandscape ? 72 : 64,
            top: isLandscape ? 180 : "50%",
            zIndex: 18,
            gap: 24,
          }}
        >
          <div style={{ flex: 1 }}>
            <div
              style={{
                fontSize: 24,
                fontWeight: 900,
                color: accent,
                letterSpacing: "0.06em",
                marginBottom: 12,
              }}
            >
              ✓ {scene.compare_after?.title || "REKOMENDASI TERBAIK"}
            </div>
            {afterItems.slice(0, 3).map((item, i) => (
              <div
                key={i}
                style={{
                  fontSize: isLandscape ? 28 : 27,
                  fontWeight: 800,
                  color: theme.primaryText,
                  lineHeight: 1.32,
                  marginBottom: 10,
                }}
              >
                ✓ {item}
              </div>
            ))}
          </div>
          {imgSrc && (
            <div style={{ transform: `translateY(${floatY * 0.7}px)` }}>
              {renderFocalSubject({ maxH: isLandscape ? 460 : 520, shadow: false })}
            </div>
          )}
        </div>
      </>
    );
  };

  // ==================== 5. SPOTLIGHT PEDESTAL (Studio Podium Finale / CTA) ====================
  const renderSpotlightPedestal = () => {
    const pulseRing = interpolate(Math.sin(frame / 10), [-1, 1], [0.95, 1.06]);
    return (
      <>
        <ThemeBackground theme={theme} />

        {/* Overhead Studio Spotlight Cone */}
        <svg
          viewBox={`0 0 ${width} ${height}`}
          className="absolute inset-0 w-full h-full pointer-events-none"
          style={{ zIndex: 4 }}
        >
          <polygon
            points={`${width * 0.5},0 ${width * 0.14},${height * 0.78} ${width * 0.86},${height * 0.78}`}
            fill={accent}
            opacity="0.11"
          />
          <ellipse
            cx={width * 0.5}
            cy={isLandscape ? height * 0.78 : height * 0.70}
            rx={isLandscape ? 290 * pulseRing : 310 * pulseRing}
            ry="44"
            fill={accent}
            opacity="0.22"
          />
        </svg>

        {/* Center Stage Cutout or Big Stat */}
        <div
          className="absolute inset-0 flex items-center justify-center pointer-events-none"
          style={{
            top: isLandscape ? 140 : 420,
            bottom: isLandscape ? 150 : 340,
            zIndex: 10,
            opacity: entry,
            transform: `translateY(${floatY}px) scale(${pushScale})`,
          }}
        >
          {renderFocalSubject({ maxH: isLandscape ? 540 : 720 })}
        </div>

        {/* Bold Centered Headline + Action Pill */}
        <div
          className="absolute inset-x-0 text-center pointer-events-none"
          style={{
            top: isLandscape ? 120 : 165,
            paddingLeft: 72,
            paddingRight: 72,
            zIndex: 20,
            opacity: entry,
          }}
        >
          <h1
            style={{
              margin: 0,
              color: theme.primaryText,
              fontSize: isLandscape ? 56 : 56,
              fontWeight: 900,
              lineHeight: 1.08,
            }}
          >
            {scene.headline}
          </h1>
          {scene.subheadline && (
            <p
              style={{
                marginTop: 12,
                color: theme.secondaryText,
                fontSize: 28,
                fontWeight: 600,
              }}
            >
              {scene.subheadline}
            </p>
          )}
        </div>
      </>
    );
  };

  // ==================== 6. EDITORIAL TIP SLIDE (Magazine Numbered Breakdown) ====================
  const renderEditorialTipSlide = () => {
    const bullets = (scene.bullets || []).slice(0, 3);
    return (
      <>
        <ThemeBackground theme={theme} />

        {/* Giant Watermark Index */}
        <div
          className="absolute pointer-events-none select-none"
          style={{
            top: isLandscape ? 95 : 140,
            right: isLandscape ? 90 : 54,
            fontSize: isLandscape ? 240 : 230,
            fontWeight: 900,
            lineHeight: 0.85,
            color: accent,
            opacity: 0.14,
            zIndex: 4,
          }}
        >
          {indexLabel}
        </div>

        {/* Borderless Visual on Lower/Right Side */}
        <div
          className="absolute pointer-events-none flex items-center justify-center"
          style={{
            top: isLandscape ? 150 : "50%",
            bottom: isLandscape ? 130 : 270,
            left: isLandscape ? "54%" : 0,
            right: 0,
            zIndex: 9,
            opacity: entry,
            transform: `translateY(${floatY}px)`,
          }}
        >
          {renderFocalSubject({ maxH: isLandscape ? 580 : 660 })}
        </div>

        {/* Left/Upper Clean Magazine Typography + Animated Check Rows */}
        <div
          className="absolute pointer-events-none"
          style={{
            top: isLandscape ? 160 : 175,
            left: isLandscape ? 88 : 68,
            right: isLandscape ? "48%" : 68,
            zIndex: 20,
            opacity: entry,
          }}
        >
          <div
            style={{
              width: interpolate(entry, [0, 1], [0, 140]),
              height: 6,
              backgroundColor: accent,
              borderRadius: 99,
              marginBottom: 16,
            }}
          />
          <h2
            style={{
              margin: 0,
              color: theme.primaryText,
              fontSize: isLandscape ? 52 : 50,
              fontWeight: 900,
              lineHeight: 1.1,
            }}
          >
            {scene.headline}
          </h2>
          {scene.subheadline && (
            <p
              style={{
                marginTop: 12,
                color: theme.secondaryText,
                fontSize: 27,
                fontWeight: 600,
                lineHeight: 1.35,
              }}
            >
              {scene.subheadline}
            </p>
          )}
          <div style={{ marginTop: 22, display: "flex", flexDirection: "column", gap: 12 }}>
            {bullets.map((b, i) => {
              const rowIn = spring({
                frame: Math.max(0, frame - (i * 6 + 6)),
                fps,
                config: { damping: 16, stiffness: 140 },
              });
              return (
                <div
                  key={i}
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: 14,
                    opacity: rowIn,
                    transform: `translateX(${interpolate(rowIn, [0, 1], [-28, 0])}px)`,
                  }}
                >
                  <span
                    style={{
                      width: 34,
                      height: 34,
                      borderRadius: "50%",
                      backgroundColor: accent,
                      color: "#FFFFFF",
                      display: "inline-flex",
                      alignItems: "center",
                      justifyContent: "center",
                      fontSize: 19,
                      fontWeight: 900,
                      flexShrink: 0,
                    }}
                  >
                    {i + 1}
                  </span>
                  <span
                    style={{
                      color: theme.primaryText,
                      fontSize: 27,
                      fontWeight: 700,
                    }}
                  >
                    {b}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      </>
    );
  };

  const renderByLayout = () => {
    switch (layout) {
      case "closeup_zoom_callout":
        return renderCloseupZoomCallout();
      case "sticker_collage_reel":
        return renderStickerCollageReel();
      case "diagonal_split_versus":
        return renderDiagonalSplitVersus();
      case "spotlight_pedestal":
        return renderSpotlightPedestal();
      case "editorial_tip_slide":
        return renderEditorialTipSlide();
      case "poster_depth_hero":
      default:
        return renderPosterDepthHero();
    }
  };

  return (
    <div
      className="relative w-full h-full overflow-hidden"
      style={{ fontFamily: theme.fontFamily }}
    >
      {renderByLayout()}
    </div>
  );
};
