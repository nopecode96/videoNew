import React from "react";
import {
  Img,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { PseudoImageToVideo } from "../components/PseudoImageToVideo";
import { ThemeBackground } from "../components/ThemeBackground";
import { ThemeConfig } from "../themes/themeRegistry";
import {
  CameraMotion,
  IllustrationVariant,
  SceneData,
  StoryMood,
} from "../types/storyboard";
import { UniversalStory2D } from "./UniversalStory2D";

const STORY_VARIANTS = new Set<string>([
  "sunset_silhouette",
  "rainy_window",
  "warm_family_home",
  "starry_rooftop",
  "city_walk_night",
  "sunrise_horizon",
  "haunted_house",
  "dark_corridor",
]);

interface Props {
  scene: SceneData;
  theme: ThemeConfig;
  hasProductCutout?: boolean;
  isHorror?: boolean;
  defaultMood?: StoryMood;
}

function getCameraTransform(
  motion: CameraMotion,
  frame: number,
  durationInFrames: number
): string {
  const end = Math.max(durationInFrames - 1, 1);
  switch (motion) {
    case "zoom_out": {
      const s = interpolate(frame, [0, end], [1.09, 1.0], {
        extrapolateRight: "clamp",
      });
      return `scale(${s})`;
    }
    case "pan_left": {
      const tx = interpolate(frame, [0, end], [16, -16], {
        extrapolateRight: "clamp",
      });
      return `scale(1.07) translateX(${tx}px)`;
    }
    case "pan_right": {
      const tx = interpolate(frame, [0, end], [-16, 16], {
        extrapolateRight: "clamp",
      });
      return `scale(1.07) translateX(${tx}px)`;
    }
    case "slow_dolly_in":
    case "zoom_in":
    default: {
      const s = interpolate(frame, [0, end], [1.0, 1.09], {
        extrapolateRight: "clamp",
      });
      return `scale(${s})`;
    }
    case "pan_across": {
      const tx = interpolate(frame, [0, end], [16, -16], {
        extrapolateRight: "clamp",
      });
      return `scale(1.07) translateX(${tx}px)`;
    }
    case "gentle_float": {
      const fy = Math.sin(frame / 20) * 6;
      return `scale(1.04) translateY(${fy}px)`;
    }
  }
}

const NightBuildingSvg: React.FC<{
  frame: number;
  accent: string;
  secondaryAccent: string;
}> = ({ frame, accent, secondaryAccent }) => {
  const breathe = Math.sin(frame / 14) * 3;
  const starTwinkle = interpolate(Math.sin(frame / 10), [-1, 1], [0.4, 1]);
  const windowFlicker = interpolate(Math.sin(frame / 18), [-1, 1], [0.78, 1]);
  const signSwing = Math.sin(frame / 22) * 3.5;
  const cloudX = interpolate(frame % 180, [0, 180], [-40, 60]);

  return (
    <svg viewBox="0 0 900 650" className="w-full h-full">
      <defs>
        <linearGradient id="nbSky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#080E26" />
          <stop offset="100%" stopColor="#1E1B3A" />
        </linearGradient>
        <radialGradient id="nbWinGlow" cx="50%" cy="50%" r="55%">
          <stop offset="0%" stopColor="#FEF08A" stopOpacity="0.95" />
          <stop offset="100%" stopColor={accent} stopOpacity="0.15" />
        </radialGradient>
      </defs>

      <rect width="900" height="650" fill="url(#nbSky)" />
      {/* Stars & Moon */}
      <circle cx="145" cy="110" r="34" fill="#FEF08A" />
      <circle cx="160" cy="100" r="30" fill="#0B112B" />
      <g opacity={starTwinkle}>
        <circle cx="280" cy="86" r="3.5" fill="#F8FAFC" />
        <circle cx="420" cy="64" r="3" fill="#FEF08A" />
        <circle cx="640" cy="96" r="4" fill="#F8FAFC" />
        <circle cx="775" cy="72" r="3" fill="#FEF08A" />
      </g>

      {/* Drifting Night Clouds */}
      <g transform={`translate(${cloudX}, 0)`} opacity="0.22">
        <ellipse cx="260" cy="155" rx="75" ry="22" fill="#94A3B8" />
        <ellipse cx="670" cy="135" rx="90" ry="24" fill="#94A3B8" />
      </g>

      {/* Distant Buildings */}
      <rect x="45" y="250" width="120" height="300" fill="#111936" />
      <rect x="730" y="220" width="130" height="330" fill="#111936" />

      {/* Main Cozy Storefront Building */}
      <rect
        x="190"
        y="165"
        width="520"
        height="385"
        rx="14"
        fill="#1E2542"
        stroke="#334155"
        strokeWidth="5"
      />
      {/* Roof Trim */}
      <rect x="172" y="148" width="556" height="28" rx="8" fill="#334155" />

      {/* Upper Apartment Windows (Warm Yellow) */}
      {[240, 385, 535].map((x, idx) => (
        <g key={idx} opacity={idx === 1 ? windowFlicker : 0.9}>
          <rect
            x={x}
            y="205"
            width="110"
            height="92"
            rx="10"
            fill="url(#nbWinGlow)"
            stroke="#475569"
            strokeWidth="5"
          />
          <line
            x1={x + 55}
            y1="205"
            x2={x + 55}
            y2="297"
            stroke="#475569"
            strokeWidth="4"
          />
        </g>
      ))}

      {/* Storefront Awning */}
      <path
        d="M180 342 L720 342 L740 388 L160 388 Z"
        fill={accent}
        opacity="0.92"
      />

      {/* Glowing Shop Display Window & Door */}
      <rect
        x="228"
        y="396"
        width="245"
        height="136"
        rx="10"
        fill="#FEF3C7"
        opacity={windowFlicker}
      />
      <rect x="520" y="396" width="125" height="154" rx="8" fill="#0F172A" stroke="#64748B" strokeWidth="4" />

      {/* Swaying Open Sign */}
      <g transform={`rotate(${signSwing}, 582, 388)`}>
        <rect x="546" y="422" width="72" height="34" rx="8" fill={secondaryAccent} />
        <text
          x="582"
          y="445"
          textAnchor="middle"
          fill="#0F172A"
          fontSize="16"
          fontWeight="900"
        >
          OPEN
        </text>
      </g>

      {/* Street & Sidewalk */}
      <rect x="0" y="548" width="900" height="102" fill="#090D1A" />

      {/* Minimalist Owner Standing in Front Holding Glowing Phone */}
      <g transform={`translate(0, ${breathe})`}>
        <ellipse cx="445" cy="548" rx="46" ry="10" fill="rgba(0,0,0,0.45)" />
        <path
          d="M412 544 C412 456 478 456 478 544 Z"
          fill="#0F172A"
          stroke="#475569"
          strokeWidth="3"
        />
        <circle cx="445" cy="432" r="28" fill="#FDBA74" />
        <rect
          x="468"
          y="466"
          width="24"
          height="42"
          rx="5"
          fill="#38BDF8"
          stroke="#E0F2FE"
          strokeWidth="2"
        />
      </g>
    </svg>
  );
};

const BusyWorkspaceSvg: React.FC<{
  frame: number;
  accent: string;
  secondaryAccent: string;
}> = ({ frame, accent, secondaryAccent }) => {
  const lampSwing = Math.sin(frame / 22) * 2.5;
  const screenGlow = interpolate(Math.sin(frame / 9), [-1, 1], [0.7, 1]);
  const ping1Y = interpolate((frame % 48) / 48, [0, 1], [0, -34]);
  const ping1Opacity = interpolate(
    (frame % 48) / 48,
    [0, 0.2, 0.85, 1],
    [0, 1, 1, 0]
  );
  const ping2Y = interpolate(((frame + 24) % 48) / 48, [0, 1], [0, -38]);
  const ping2Opacity = interpolate(
    ((frame + 24) % 48) / 48,
    [0, 0.2, 0.85, 1],
    [0, 1, 1, 0]
  );

  return (
    <svg viewBox="0 0 900 650" className="w-full h-full">
      <defs>
        <linearGradient id="bwWall" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#1E2033" />
          <stop offset="100%" stopColor="#111524" />
        </linearGradient>
        <radialGradient id="bwLamp" cx="50%" cy="20%" r="70%">
          <stop offset="0%" stopColor="#FDE68A" stopOpacity="0.45" />
          <stop offset="100%" stopColor={accent} stopOpacity="0" />
        </radialGradient>
      </defs>

      <rect width="900" height="650" fill="url(#bwWall)" />
      <rect x="0" y="510" width="900" height="140" fill="#0B0E18" />

      {/* Hanging Lamp */}
      <g transform={`rotate(${lampSwing}, 450, 0)`}>
        <line x1="450" y1="0" x2="450" y2="108" stroke="#64748B" strokeWidth="4" />
        <polygon points="390,162 510,162 482,108 418,108" fill={accent} />
        <ellipse cx="450" cy="300" rx="280" ry="190" fill="url(#bwLamp)" />
      </g>

      {/* Desk */}
      <rect x="70" y="432" width="760" height="24" rx="8" fill="#78350F" />
      <rect x="96" y="456" width="708" height="96" fill="#451A03" />

      {/* Laptop in Center */}
      <rect
        x="325"
        y="265"
        width="250"
        height="155"
        rx="14"
        fill="#0F172A"
        stroke="#475569"
        strokeWidth="5"
      />
      <rect
        x="340"
        y="280"
        width="220"
        height="122"
        rx="6"
        fill="#0284C7"
        opacity={screenGlow}
      />
      <rect x="358" y="300" width="140" height="16" rx="6" fill="#E0F2FE" />
      <rect x="358" y="330" width="184" height="14" rx="6" fill="#BAE6FD" />
      <rect x="358" y="356" width="110" height="14" rx="6" fill={secondaryAccent} />
      <polygon points="305,420 595,420 620,432 280,432" fill="#334155" />

      {/* Stacked Product Boxes & Cookie Jars */}
      <rect x="120" y="346" width="84" height="86" rx="14" fill="rgba(255,255,255,0.14)" stroke="#94A3B8" strokeWidth="3" />
      <rect x="128" y="334" width="68" height="14" rx="5" fill={accent} />
      <circle cx="150" cy="396" r="12" fill="#FBBF24" />
      <circle cx="176" cy="402" r="12" fill="#F59E0B" />

      <rect x="655" y="344" width="115" height="88" rx="10" fill="#92400E" stroke={secondaryAccent} strokeWidth="3" />
      <rect x="706" y="344" width="14" height="88" fill={secondaryAccent} />
      <rect x="675" y="274" width="90" height="70" rx="8" fill="#B45309" stroke={secondaryAccent} strokeWidth="3" />

      {/* Floating Notification Badges */}
      <g transform={`translate(245, ${215 + ping1Y})`} opacity={ping1Opacity}>
        <rect width="120" height="42" rx="21" fill="#EF4444" />
        <text x="60" y="27" textAnchor="middle" fill="#FFFFFF" fontSize="19" fontWeight="800">
          +18 Chat
        </text>
      </g>
      <g transform={`translate(545, ${205 + ping2Y})`} opacity={ping2Opacity}>
        <rect width="124" height="42" rx="21" fill="#22C55E" />
        <text x="62" y="27" textAnchor="middle" fill="#FFFFFF" fontSize="19" fontWeight="800">
          Order Baru
        </text>
      </g>
    </svg>
  );
};

const CreatorDeskSvg: React.FC<{
  frame: number;
  accent: string;
  secondaryAccent: string;
}> = ({ frame, accent, secondaryAccent }) => {
  const breathe = Math.sin(frame / 15) * 3;
  const barPulse = interpolate(Math.sin(frame / 12), [-1, 1], [0.7, 1]);

  return (
    <svg viewBox="0 0 900 650" className="w-full h-full">
      <defs>
        <linearGradient id="cdBg" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#0F172A" />
          <stop offset="100%" stopColor="#1E1B3A" />
        </linearGradient>
      </defs>
      <rect width="900" height="650" fill="url(#cdBg)" />

      {/* Ambient Monitor Backlight */}
      <ellipse cx="450" cy="270" rx="280" ry="150" fill={accent} opacity="0.16" />

      {/* Wide Studio Monitor */}
      <rect x="220" y="135" width="460" height="255" rx="20" fill="#020617" stroke="#475569" strokeWidth="7" />
      <rect x="425" y="390" width="50" height="48" fill="#334155" />
      <rect x="370" y="434" width="160" height="14" rx="7" fill="#475569" />

      {/* Rising Growth Chart Inside Monitor */}
      <g opacity={barPulse}>
        <rect x="275" y="290" width="52" height="68" rx="8" fill={secondaryAccent} />
        <rect x="355" y="254" width="52" height="104" rx="8" fill={secondaryAccent} />
        <rect x="435" y="218" width="52" height="140" rx="8" fill={accent} />
        <rect x="515" y="176" width="52" height="182" rx="8" fill="#22C55E" />
        <path
          d="M 295 280 Q 415 225 545 165"
          fill="none"
          stroke="#FFFFFF"
          strokeWidth="6"
          strokeLinecap="round"
        />
      </g>

      {/* Studio Desk */}
      <rect x="90" y="446" width="720" height="24" rx="8" fill="#334155" />
      <rect x="120" y="470" width="660" height="140" fill="#0F172A" />

      {/* Creator Silhouette Seated */}
      <g transform={`translate(0, ${breathe})`}>
        <path
          d="M360 610 C360 475 540 475 540 610 Z"
          fill="#1E293B"
          stroke="#475569"
          strokeWidth="4"
        />
        <circle cx="450" cy="402" r="46" fill="#FDBA74" />
        <path
          d="M402 396 C402 350 498 350 498 396 C485 370 418 370 402 396 Z"
          fill="#0F172A"
        />
      </g>
    </svg>
  );
};

const DeliveryMotionSvg: React.FC<{
  frame: number;
  accent: string;
  secondaryAccent: string;
}> = ({ frame, accent, secondaryAccent }) => {
  const progress = (frame % 90) / 90;
  const boxX = interpolate(progress, [0, 1], [150, 620]);
  const wheelSpin = frame * 10;
  const pinPulse = interpolate(Math.sin(frame / 8), [-1, 1], [0.9, 1.15]);

  return (
    <svg viewBox="0 0 900 650" className="w-full h-full">
      <rect width="900" height="650" fill="#0F172A" />
      <ellipse cx="450" cy="310" rx="340" ry="180" fill={accent} opacity="0.12" />

      {/* Dashed Delivery Route */}
      <path
        d="M 120 430 Q 450 280 760 430"
        fill="none"
        stroke={secondaryAccent}
        strokeWidth="6"
        strokeDasharray="16 14"
        opacity="0.7"
      />
      <rect x="60" y="465" width="780" height="18" rx="9" fill="#1E293B" />

      {/* Origin Store Icon */}
      <rect x="95" y="345" width="90" height="120" rx="14" fill="#1E293B" stroke="#475569" strokeWidth="4" />
      <text x="140" y="415" textAnchor="middle" fontSize="42">🏪</text>

      {/* Moving Hamper / Package Cart */}
      <g transform={`translate(${boxX}, 355)`}>
        <rect x="0" y="0" width="128" height="92" rx="14" fill={accent} stroke="#FFFFFF" strokeWidth="3" />
        <rect x="56" y="0" width="16" height="92" fill={secondaryAccent} />
        <rect x="0" y="38" width="128" height="14" fill={secondaryAccent} />
        <circle cx="28" cy="102" r="16" fill="#E2E8F0" transform={`rotate(${wheelSpin}, 28, 102)`} />
        <circle cx="100" cy="102" r="16" fill="#E2E8F0" transform={`rotate(${wheelSpin}, 100, 102)`} />
      </g>

      {/* Pulsing Destination Location Pin */}
      <g transform={`translate(745, 345) scale(${pinPulse})`}>
        <circle cx="0" cy="0" r="46" fill="#22C55E" opacity="0.22" />
        <path
          d="M 0 -42 C -24 -42 -42 -24 -42 0 C -42 28 0 64 0 64 C 0 64 42 28 42 0 C 42 -24 24 -42 0 -42 Z"
          fill="#22C55E"
        />
        <circle cx="0" cy="-2" r="14" fill="#FFFFFF" />
      </g>
    </svg>
  );
};

const MobileShowcaseSvg: React.FC<{
  frame: number;
  accent: string;
  secondaryAccent: string;
}> = ({ frame, accent, secondaryAccent }) => {
  const float1 = Math.sin(frame / 14) * 10;
  const float2 = Math.cos(frame / 16) * 10;
  const glow = interpolate(Math.sin(frame / 10), [-1, 1], [0.55, 0.95]);

  return (
    <svg viewBox="0 0 900 650" className="w-full h-full">
      <rect width="900" height="650" fill="#0B1325" />
      <circle cx="450" cy="325" r="240" fill={accent} opacity={0.14 * glow} />

      {/* Center Illuminated Smartphone */}
      <rect
        x="345"
        y="85"
        width="210"
        height="420"
        rx="34"
        fill="#020617"
        stroke="#64748B"
        strokeWidth="6"
      />
      <rect x="362" y="106" width="176" height="378" rx="22" fill="#F8FAFC" />
      <rect x="415" y="114" width="70" height="14" rx="7" fill="#0F172A" />

      {/* UI Skeleton inside Phone */}
      <rect x="380" y="148" width="140" height="82" rx="14" fill={accent} opacity="0.9" />
      <rect x="380" y="246" width="140" height="44" rx="10" fill="#E2E8F0" />
      <rect x="380" y="302" width="140" height="44" rx="10" fill="#E2E8F0" />
      <rect x="380" y="366" width="140" height="46" rx="23" fill="#22C55E" />

      {/* Floating Product Cards Around Phone */}
      <g transform={`translate(90, ${170 + float1})`}>
        <rect width="195" height="118" rx="20" fill="#1E293B" stroke={accent} strokeWidth="3" />
        <rect x="20" y="24" width="52" height="52" rx="12" fill={accent} />
        <rect x="86" y="30" width="88" height="14" rx="6" fill="#F8FAFC" />
        <rect x="86" y="56" width="64" height="14" rx="6" fill={secondaryAccent} />
      </g>

      <g transform={`translate(615, ${245 + float2})`}>
        <rect width="195" height="118" rx="20" fill="#1E293B" stroke="#22C55E" strokeWidth="3" />
        <circle cx="48" cy="59" r="24" fill="#22C55E" />
        <text x="48" y="67" textAnchor="middle" fill="#FFFFFF" fontSize="24" fontWeight="900">
          ✓
        </text>
        <rect x="86" y="36" width="88" height="14" rx="6" fill="#F8FAFC" />
        <rect x="86" y="62" width="72" height="14" rx="6" fill="#94A3B8" />
      </g>
    </svg>
  );
};

export const StoryScene2D: React.FC<Props> = ({
  scene,
  theme,
  hasProductCutout,
  isHorror,
  defaultMood,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames, width, height } = useVideoConfig();
  const isLandscape = width > height;

  const variant: IllustrationVariant =
    scene.illustration_variant || "night_building";

  if (!scene.bg_image && STORY_VARIANTS.has(variant)) {
    return (
      <UniversalStory2D
        scene={scene}
        theme={theme}
        defaultMood={defaultMood}
      />
    );
  }

  const accent = isHorror ? "#EF4444" : scene.theme_color || theme.accentColor;
  const motion: CameraMotion = scene.camera_motion || "zoom_in";
  const cameraTransform = getCameraTransform(motion, frame, durationInFrames);

  const cardIn = spring({
    frame: frame - 4,
    fps,
    config: { damping: 16, stiffness: 130 },
  });

  const renderSvgIllustration = () => {
    if (hasProductCutout && !isHorror && variant === "mobile_showcase") {
      return (
        <PseudoImageToVideo
          src={staticFile("assets/product_cutout.png")}
          accentColor={accent}
          secondaryAccent={theme.secondaryAccent}
          isLight={theme.isLight}
          width={isLandscape ? 840 : 900}
          height={isLandscape ? 640 : 660}
        />
      );
    }

    switch (variant) {
      case "busy_workspace":
        return (
          <BusyWorkspaceSvg
            frame={frame}
            accent={accent}
            secondaryAccent={theme.secondaryAccent}
          />
        );
      case "creator_desk":
        return (
          <CreatorDeskSvg
            frame={frame}
            accent={accent}
            secondaryAccent={theme.secondaryAccent}
          />
        );
      case "delivery_motion":
        return (
          <DeliveryMotionSvg
            frame={frame}
            accent={accent}
            secondaryAccent={theme.secondaryAccent}
          />
        );
      case "mobile_showcase":
        return (
          <MobileShowcaseSvg
            frame={frame}
            accent={accent}
            secondaryAccent={theme.secondaryAccent}
          />
        );
      case "night_building":
      default:
        return (
          <NightBuildingSvg
            frame={frame}
            accent={accent}
            secondaryAccent={theme.secondaryAccent}
          />
        );
    }
  };

  const textBlock = (
    <div
      style={{
        opacity: cardIn,
        transform: `translateY(${interpolate(cardIn, [0, 1], [28, 0])}px)`,
      }}
    >
      <div
        className="inline-flex items-center gap-2 px-5 py-2 rounded-full mb-5"
        style={{
          backgroundColor: theme.cardBg,
          border: `1.5px solid ${accent}`,
        }}
      >
        <span
          className="w-2.5 h-2.5 rounded-full"
          style={{ backgroundColor: accent }}
        />
        <span
          className="text-xl font-bold tracking-wider uppercase"
          style={{ color: accent }}
        >
          {isHorror ? "Kisah Misteri" : "Situasi Nyata"}
        </span>
      </div>
      <h1
        className={
          isLandscape
            ? "text-[52px] font-black leading-[1.12] tracking-tight mb-4"
            : "text-[54px] font-black leading-[1.12] tracking-tight mb-4"
        }
        style={{ color: theme.primaryText }}
      >
        {scene.headline}
      </h1>
      <p
        className={
          isLandscape
            ? "text-[28px] font-medium leading-snug mb-6"
            : "text-[30px] font-medium leading-snug"
        }
        style={{ color: theme.secondaryText }}
      >
        {scene.subheadline}
      </p>

      {isLandscape && scene.bullets && scene.bullets.length > 0 && (
        <div className="flex flex-wrap gap-3">
          {scene.bullets.map((b, idx) => (
            <div
              key={idx}
              className="px-6 py-3 rounded-2xl text-[24px] font-semibold"
              style={{
                backgroundColor: theme.cardBg,
                border: `1.5px solid ${theme.cardBorder}`,
                color: theme.primaryText,
              }}
            >
              • {b}
            </div>
          ))}
        </div>
      )}
    </div>
  );

  const visualCard = !scene.bg_image && (
    <div
      className="w-full rounded-[36px] overflow-hidden"
      style={{
        height: isLandscape ? 650 : 670,
        border: `2px solid ${theme.cardBorder}`,
        backgroundColor: "#111626",
        boxShadow: theme.isLight
          ? "0 22px 50px rgba(15, 23, 42, 0.16)"
          : "0 25px 60px rgba(0, 0, 0, 0.55)",
      }}
    >
      <div
        className="w-full h-full"
        style={{
          transform: cameraTransform,
          transformOrigin: "50% 55%",
        }}
      >
        {renderSvgIllustration()}
      </div>
    </div>
  );

  return (
    <div
      className="relative w-full h-full overflow-hidden"
      style={{ fontFamily: theme.fontFamily }}
    >
      <ThemeBackground theme={theme} />

      {isHorror && (
        <div
          className="absolute inset-0 pointer-events-none"
          style={{
            background:
              "radial-gradient(circle at 50% 50%, rgba(127,29,29,0.16) 0%, rgba(0,0,0,0.68) 100%)",
          }}
        />
      )}

      {scene.bg_image && (
        <div
          className="absolute inset-0"
          style={{ transform: cameraTransform }}
        >
          <Img
            src={staticFile(scene.bg_image)}
            className="w-full h-full object-cover"
          />
          <div
            className="absolute inset-0"
            style={{
              background: theme.isLight
                ? "linear-gradient(180deg, rgba(255,255,255,0.82) 0%, rgba(255,255,255,0.45) 48%, rgba(255,255,255,0.92) 100%)"
                : "linear-gradient(180deg, rgba(9,11,18,0.72) 0%, rgba(9,11,18,0.45) 48%, rgba(9,11,18,0.88) 100%)",
            }}
          />
        </div>
      )}

      {isLandscape ? (
        <div
          style={{
            position: "absolute",
            top: 132,
            bottom: 165,
            left: 80,
            right: 80,
            display: "grid",
            gridTemplateColumns: "0.95fr 1.05fr",
            alignItems: "center",
            gap: 48,
          }}
        >
          {textBlock}
          {visualCard}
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
            gap: 28,
          }}
        >
          {textBlock}
          {visualCard}

          {scene.bullets && scene.bullets.length > 0 && (
            <div className="flex flex-wrap gap-3">
              {scene.bullets.map((b, idx) => (
                <div
                  key={idx}
                  className="px-6 py-3 rounded-2xl text-[26px] font-semibold"
                  style={{
                    backgroundColor: theme.cardBg,
                    border: `1.5px solid ${theme.cardBorder}`,
                    color: theme.primaryText,
                  }}
                >
                  • {b}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
