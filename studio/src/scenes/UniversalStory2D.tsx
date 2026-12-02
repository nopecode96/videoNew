import React from "react";
import {
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { ThemeConfig } from "../themes/themeRegistry";
import { CharacterRig2D } from "../components/CharacterRig2D";
import {
  CameraMotion,
  IllustrationVariant,
  SceneData,
  StoryMood,
} from "../types/storyboard";

interface UniversalStory2DProps {
  scene: SceneData;
  theme: ThemeConfig;
  defaultMood?: StoryMood;
}

interface MoodPalette {
  skyTop: string;
  skyMid: string;
  skyBottom: string;
  glow: string;
  accent: string;
  silhouette: string;
  particleColor: string;
}

const MOOD_PALETTES: Record<StoryMood, MoodPalette> = {
  romantic_sunset: {
    skyTop: "#1F1235",
    skyMid: "#7C2D50",
    skyBottom: "#F97316",
    glow: "#FDBA74",
    accent: "#FB923C",
    silhouette: "#140B24",
    particleColor: "#FDE68A",
  },
  warm_home: {
    skyTop: "#1A1325",
    skyMid: "#2B1E1A",
    skyBottom: "#452414",
    glow: "#FDE047",
    accent: "#F59E0B",
    silhouette: "#160F0D",
    particleColor: "#FEF08A",
  },
  rainy_melancholy: {
    skyTop: "#091122",
    skyMid: "#13213C",
    skyBottom: "#1E293B",
    glow: "#60A5FA",
    accent: "#38BDF8",
    silhouette: "#070B14",
    particleColor: "#BAE6FD",
  },
  sunrise_hope: {
    skyTop: "#1E293B",
    skyMid: "#C2410C",
    skyBottom: "#FDE047",
    glow: "#FEF08A",
    accent: "#FBBF24",
    silhouette: "#1C1410",
    particleColor: "#FEF9C3",
  },
  horror_mist: {
    skyTop: "#040609",
    skyMid: "#0C1219",
    skyBottom: "#1B1114",
    glow: "#EF4444",
    accent: "#DC2626",
    silhouette: "#030407",
    particleColor: "#94A3B8",
  },
  tech_modern: {
    skyTop: "#050914",
    skyMid: "#0B192C",
    skyBottom: "#112240",
    glow: "#22D3EE",
    accent: "#38BDF8",
    silhouette: "#060D1A",
    particleColor: "#A5F3FC",
  },
};

function getCinematicCamera(
  motion: CameraMotion,
  frame: number,
  durationInFrames: number
): string {
  const end = Math.max(durationInFrames - 1, 1);
  switch (motion) {
    case "slow_dolly_in":
    case "zoom_in": {
      const s = interpolate(frame, [0, end], [1.0, 1.09], {
        extrapolateRight: "clamp",
      });
      return `scale(${s})`;
    }
    case "zoom_out": {
      const s = interpolate(frame, [0, end], [1.09, 1.0], {
        extrapolateRight: "clamp",
      });
      return `scale(${s})`;
    }
    case "pan_across":
    case "pan_left": {
      const tx = interpolate(frame, [0, end], [24, -24], {
        extrapolateRight: "clamp",
      });
      return `scale(1.06) translateX(${tx}px)`;
    }
    case "pan_right": {
      const tx = interpolate(frame, [0, end], [-24, 24], {
        extrapolateRight: "clamp",
      });
      return `scale(1.06) translateX(${tx}px)`;
    }
    case "gentle_float":
    default: {
      const fy = Math.sin(frame / 22) * 8;
      const fx = Math.cos(frame / 28) * 6;
      return `scale(1.04) translate(${fx}px, ${fy}px)`;
    }
  }
}

const PARTICLES = [
  { x: 140, y: 260, r: 4, sp: 19, ph: 0.4 },
  { x: 320, y: 420, r: 6, sp: 24, ph: 1.5 },
  { x: 540, y: 310, r: 5, sp: 16, ph: 2.3 },
  { x: 780, y: 480, r: 7, sp: 22, ph: 3.1 },
  { x: 960, y: 290, r: 4, sp: 18, ph: 4.0 },
  { x: 1180, y: 520, r: 6, sp: 25, ph: 5.2 },
  { x: 1420, y: 340, r: 5, sp: 20, ph: 0.9 },
  { x: 640, y: 680, r: 5, sp: 21, ph: 2.8 },
  { x: 260, y: 760, r: 6, sp: 17, ph: 3.9 },
  { x: 890, y: 780, r: 4, sp: 23, ph: 4.7 },
];

const SunsetSilhouetteLayer: React.FC<{
  frame: number;
  pal: MoodPalette;
}> = ({ frame, pal }) => {
  const breathe1 = Math.sin(frame / 16) * 2.5;
  const breathe2 = Math.sin(frame / 16 + 1.1) * 2.5;
  const headTurn = Math.sin(frame / 36) * 4;
  const birdX = interpolate(frame % 240, [0, 240], [-80, 1680]);
  const birdFlap = Math.sin(frame / 5) * 6;
  const waterShimmer = Math.sin(frame / 12) * 14;

  return (
    <g>
      {/* Glowing Setting Sun */}
      <circle cx="800" cy="540" r="175" fill={pal.glow} opacity="0.24" />
      <circle cx="800" cy="540" r="108" fill={pal.glow} opacity="0.88" />

      {/* Distant Ocean / Lake Reflection */}
      <rect x="0" y="610" width="1600" height="450" fill="rgba(15,10,30,0.42)" />
      {[640, 675, 715, 760].map((y, idx) => (
        <ellipse
          key={idx}
          cx={800 + (idx % 2 === 0 ? waterShimmer : -waterShimmer)}
          cy={y}
          rx={140 - idx * 24}
          ry="5"
          fill={pal.glow}
          opacity={0.42 - idx * 0.08}
        />
      ))}

      {/* Flying Birds */}
      <g transform={`translate(${birdX}, 260)`} opacity="0.72">
        <path
          d={`M 0 0 Q 14 ${-10 + birdFlap} 28 0 Q 42 ${-10 + birdFlap} 56 0`}
          fill="none"
          stroke={pal.silhouette}
          strokeWidth="4"
          strokeLinecap="round"
        />
        <path
          d={`M 75 24 Q 86 ${16 - birdFlap} 98 24 Q 110 ${16 - birdFlap} 122 24`}
          fill="none"
          stroke={pal.silhouette}
          strokeWidth="3.5"
          strokeLinecap="round"
        />
      </g>

      {/* Hill / Pier Ground */}
      <path d="M 0 740 Q 800 695 1600 755 L 1600 1060 L 0 1060 Z" fill={pal.silhouette} />

      {/* Bench Silhouette */}
      <rect x="595" y="675" width="410" height="18" rx="6" fill="#0B0614" />
      <rect x="615" y="625" width="370" height="16" rx="5" fill="#0B0614" />
      <rect x="635" y="675" width="16" height="65" fill="#0B0614" />
      <rect x="949" y="675" width="16" height="65" fill="#0B0614" />

      {/* Two Rigged Characters Seated Side-by-Side (Quiet Distance / Unspoken Feelings) */}
      <CharacterRig2D
        x={695}
        y={676}
        scale={0.78}
        facing={1}
        frame={frame}
        pose="seated_bench"
        hairStyle="short"
        bodyColor={pal.silhouette}
        rimColor={pal.glow}
        accentColor={pal.accent}
        prop="phone"
        phaseOffset={0}
      />
      <CharacterRig2D
        x={905}
        y={676}
        scale={0.75}
        facing={-1}
        frame={frame}
        pose="seated_bench"
        hairStyle="ponytail"
        bodyColor={pal.silhouette}
        rimColor={pal.glow}
        accentColor={pal.accent}
        prop="none"
        phaseOffset={1.6}
      />
    </g>
  );
};

const RainyWindowLayer: React.FC<{
  frame: number;
  pal: MoodPalette;
}> = ({ frame, pal }) => {
  const breathe = Math.sin(frame / 16) * 2.5;
  const steamWave = Math.sin(frame / 10) * 8;
  const bokehPulse = interpolate(Math.sin(frame / 14), [-1, 1], [0.25, 0.65]);

  return (
    <g>
      {/* Distant City Bokeh Lights Through Glass */}
      {[
        { x: 350, y: 420, r: 34, c: "#FBBF24" },
        { x: 520, y: 360, r: 46, c: "#38BDF8" },
        { x: 760, y: 440, r: 38, c: "#F472B6" },
        { x: 1020, y: 380, r: 44, c: "#FBBF24" },
        { x: 1210, y: 460, r: 30, c: "#38BDF8" },
      ].map((b, idx) => (
        <circle
          key={idx}
          cx={b.x}
          cy={b.y}
          r={b.r}
          fill={b.c}
          opacity={bokehPulse * (idx % 2 === 0 ? 0.85 : 1)}
        />
      ))}

      {/* Diagonal Falling Raindrops */}
      {Array.from({ length: 26 }).map((_, idx) => {
        const baseX = (idx * 67) % 1600;
        const speed = 18 + (idx % 5) * 4;
        const yPos = ((frame * speed + idx * 83) % 900) - 80;
        const xPos = baseX - yPos * 0.22;
        return (
          <line
            key={idx}
            x1={xPos}
            y1={yPos}
            x2={xPos - 14}
            y2={yPos + 46}
            stroke={pal.particleColor}
            strokeWidth="2.5"
            strokeLinecap="round"
            opacity="0.45"
          />
        );
      })}

      {/* Large Window Frame Silhouette */}
      <rect x="0" y="0" width="210" height="1060" fill={pal.silhouette} />
      <rect x="1390" y="0" width="210" height="1060" fill={pal.silhouette} />
      <rect x="0" y="0" width="1600" height="160" fill={pal.silhouette} />
      <rect x="0" y="720" width="1600" height="340" fill={pal.silhouette} />
      <line x1="800" y1="160" x2="800" y2="720" stroke={pal.silhouette} strokeWidth="18" />
      <line x1="210" y1="450" x2="1390" y2="450" stroke={pal.silhouette} strokeWidth="14" />

      {/* Warm Steaming Mug on Windowsill */}
      <rect x="520" y="666" width="56" height="54" rx="10" fill="#1E293B" stroke={pal.glow} strokeWidth="2" />
      <path
        d={`M 538 654 Q ${528 + steamWave} 628 542 602`}
        fill="none"
        stroke="#E2E8F0"
        strokeWidth="3.5"
        strokeLinecap="round"
        opacity="0.55"
      />
      <path
        d={`M 556 654 Q ${568 - steamWave} 624 552 595`}
        fill="none"
        stroke="#E2E8F0"
        strokeWidth="3"
        strokeLinecap="round"
        opacity="0.45"
      />

      {/* Rigged Character Gazing Out Rainy Window + Glowing Phone */}
      <CharacterRig2D
        x={1015}
        y={728}
        scale={1.32}
        facing={-1}
        frame={frame}
        pose="phone_gaze"
        hairStyle="long"
        bodyColor="#0B1120"
        rimColor={pal.glow}
        accentColor={pal.accent}
        prop="phone"
        phaseOffset={0.4}
      />
    </g>
  );
};

const WarmFamilyHomeLayer: React.FC<{
  frame: number;
  pal: MoodPalette;
}> = ({ frame, pal }) => {
  const lampSwing = Math.sin(frame / 24) * 2.5;
  const breathe = Math.sin(frame / 16) * 2.5;
  const nod = Math.sin(frame / 26) * 3;

  return (
    <g>
      {/* Window Showing Calm Evening Trees */}
      <rect x="260" y="190" width="340" height="270" rx="16" fill="#0F172A" stroke="#475569" strokeWidth="10" />
      <circle cx="340" cy="260" r="24" fill="#FEF08A" opacity="0.8" />
      <path d="M 410 460 Q 450 320 510 460 Z" fill="#1E293B" />
      <path d="M 480 460 Q 535 290 590 460 Z" fill="#1E293B" />

      {/* Warm Hanging Dining Lamp */}
      <g transform={`rotate(${lampSwing}, 820, 0)`}>
        <line x1="820" y1="0" x2="820" y2="230" stroke="#64748B" strokeWidth="5" />
        <polygon points="730,305 910,305 865,230 775,230" fill={pal.accent} />
        <ellipse cx="820" cy="520" rx="420" ry="260" fill={pal.glow} opacity="0.22" />
      </g>

      {/* Dining Table */}
      <rect x="460" y="640" width="720" height="28" rx="10" fill="#78350F" />
      <rect x="520" y="668" width="24" height="190" fill="#451A03" />
      <rect x="1096" y="668" width="24" height="190" fill="#451A03" />
      <rect x="0" y="830" width="1600" height="230" fill={pal.silhouette} />

      {/* Rigged Family Characters Seated Around Table */}
      <CharacterRig2D
        x={610}
        y={642}
        scale={1.0}
        facing={1}
        frame={frame}
        pose="seated_table"
        hairStyle="short"
        bodyColor={pal.silhouette}
        rimColor={pal.glow}
        accentColor={pal.accent}
        prop="coffee"
        phaseOffset={0}
      />
      <CharacterRig2D
        x={815}
        y={642}
        scale={0.84}
        facing={1}
        frame={frame}
        pose="seated_table"
        hairStyle="short"
        bodyColor={pal.silhouette}
        rimColor={pal.glow}
        accentColor={pal.accent}
        phaseOffset={1.1}
      />
      <CharacterRig2D
        x={1020}
        y={642}
        scale={1.02}
        facing={-1}
        frame={frame}
        pose="seated_table"
        hairStyle="long"
        bodyColor={pal.silhouette}
        rimColor={pal.glow}
        accentColor={pal.accent}
        phaseOffset={2.2}
      />
    </g>
  );
};

const StarryRooftopLayer: React.FC<{
  frame: number;
  pal: MoodPalette;
}> = ({ frame, pal }) => {
  const twinkle = interpolate(Math.sin(frame / 10), [-1, 1], [0.35, 1]);
  const windSway = Math.sin(frame / 12) * 7;
  const breathe = Math.sin(frame / 16) * 2.5;

  return (
    <g>
      {/* Twinkling Starfield & Crescent Moon */}
      <circle cx="1140" cy="260" r="56" fill="#FEF08A" />
      <circle cx="1164" cy="244" r="48" fill={pal.skyTop} />
      {[
        [240, 210],
        [430, 160],
        [620, 290],
        [810, 190],
        [980, 320],
        [1350, 200],
        [330, 380],
        [720, 390],
        [1260, 420],
      ].map(([x, y], idx) => (
        <circle
          key={idx}
          cx={x}
          cy={y}
          r={idx % 2 === 0 ? 4.5 : 3}
          fill="#FEF9C3"
          opacity={idx % 2 === 0 ? twinkle : 1.2 - twinkle}
        />
      ))}

      {/* Rooftop Railing & Ledge */}
      <rect x="0" y="750" width="1600" height="310" fill={pal.silhouette} />
      <line x1="0" y1="640" x2="1600" y2="640" stroke={pal.silhouette} strokeWidth="14" />
      {Array.from({ length: 12 }).map((_, i) => (
        <rect key={i} x={i * 140 + 40} y="640" width="12" height="115" fill={pal.silhouette} />
      ))}

      {/* Rigged Character Looking Up at Stars with Wind Sway */}
      <CharacterRig2D
        x={800}
        y={742}
        scale={1.32}
        facing={1}
        frame={frame}
        pose="rooftop_wind"
        hairStyle="ponytail"
        bodyColor="#090D1C"
        rimColor={pal.glow}
        accentColor={pal.accent}
        phaseOffset={0.2}
      />
    </g>
  );
};

const CityWalkNightLayer: React.FC<{
  frame: number;
  pal: MoodPalette;
}> = ({ frame, pal }) => {
  const scrollFar = -((frame * 2.2) % 800);
  const scrollNear = -((frame * 4.5) % 800);
  const stepBob = Math.abs(Math.sin(frame / 7)) * -8;
  const legSwing = Math.sin(frame / 7) * 20;

  return (
    <g>
      {/* Far Parallax Skyline */}
      <g transform={`translate(${scrollFar}, 0)`} opacity="0.65">
        {[0, 800, 1600].map((offset) => (
          <g key={offset} transform={`translate(${offset}, 0)`}>
            <rect x="40" y="340" width="130" height="440" fill="#0E172A" />
            <rect x="200" y="260" width="160" height="520" fill="#111C33" />
            <rect x="390" y="390" width="140" height="390" fill="#0E172A" />
            <rect x="560" y="290" width="180" height="490" fill="#111C33" />
          </g>
        ))}
      </g>

      {/* Near Streetlamps & Light Cones */}
      <g transform={`translate(${scrollNear}, 0)`}>
        {[0, 800, 1600].map((offset) => (
          <g key={offset} transform={`translate(${offset}, 0)`}>
            {[160, 560].map((lx) => (
              <g key={lx}>
                <polygon
                  points={`${lx - 18},360 ${lx + 18},360 ${lx + 140},780 ${lx - 140},780`}
                  fill={pal.glow}
                  opacity="0.16"
                />
                <rect x={lx - 6} y="345" width="12" height="435" fill="#1E293B" />
                <circle cx={lx} cy="348" r="20" fill={pal.glow} />
              </g>
            ))}
          </g>
        ))}
      </g>

      {/* Sidewalk */}
      <rect x="0" y="775" width="1600" height="285" fill={pal.silhouette} />

      {/* Rigged Walking Character */}
      <CharacterRig2D
        x={800}
        y={682}
        scale={1.0}
        facing={1}
        frame={frame}
        pose="walk"
        hairStyle="hoodie"
        bodyColor="#050812"
        rimColor={pal.glow}
        accentColor={pal.accent}
      />
    </g>
  );
};

const SunriseHorizonLayer: React.FC<{
  frame: number;
  pal: MoodPalette;
}> = ({ frame, pal }) => {
  const sunLift = interpolate(frame, [0, 120], [50, -20], {
    extrapolateRight: "clamp",
  });
  const rayExpand = interpolate(frame, [0, 120], [0.7, 1.25], {
    extrapolateRight: "clamp",
  });
  const breathe = Math.sin(frame / 16) * 2;

  return (
    <g>
      {/* Expanding Golden God Rays */}
      <g
        transform={`translate(800, ${580 + sunLift}) scale(${rayExpand})`}
        opacity="0.22"
      >
        {[-55, -30, -8, 14, 38, 60].map((deg, i) => (
          <polygon
            key={i}
            points="0,0 -90,-620 90,-620"
            fill={pal.glow}
            transform={`rotate(${deg})`}
          />
        ))}
      </g>

      {/* Rising Sun */}
      <circle cx="800" cy={595 + sunLift} r="135" fill={pal.glow} opacity="0.92" />

      {/* Distant Rolling Hills */}
      <path d="M 0 660 Q 420 580 860 650 T 1600 630 L 1600 1060 L 0 1060 Z" fill="#2A1C16" opacity="0.72" />
      <path d="M 0 745 Q 800 680 1600 745 L 1600 1060 L 0 1060 Z" fill={pal.silhouette} />

      {/* Hopeful Rigged Character Facing Dawn */}
      <CharacterRig2D
        x={800}
        y={678}
        scale={1.1}
        facing={1}
        frame={frame}
        pose="dawn_hope"
        hairStyle="short"
        bodyColor={pal.silhouette}
        rimColor={pal.glow}
        accentColor={pal.accent}
        prop="coffee"
      />
    </g>
  );
};

const HauntedHouseLayer: React.FC<{
  frame: number;
  pal: MoodPalette;
}> = ({ frame, pal }) => {
  const flicker = Math.sin(frame * 0.9) > 0.7 ? 0.15 : 0.92;
  const mistDrift = Math.sin(frame / 26) * 45;

  return (
    <g>
      {/* Misty Moon */}
      <circle cx="320" cy="240" r="68" fill="#E2E8F0" opacity="0.25" />

      {/* Creepy House Silhouette */}
      <polygon points="500,440 800,250 1100,440" fill={pal.silhouette} />
      <rect x="540" y="440" width="520" height="320" fill={pal.silhouette} />
      <rect x="920" y="280" width="54" height="120" fill={pal.silhouette} />

      {/* Flickering Attic & Porch Windows */}
      <rect x="765" y="340" width="70" height="75" rx="6" fill="#FDE047" opacity={flicker} />
      <rect x="615" y="510" width="110" height="115" rx="6" fill="#EF4444" opacity={0.45 * flicker} />
      <rect x="875" y="510" width="110" height="115" rx="6" fill="#FDE047" opacity={0.35} />

      {/* Drifting Ground Mist */}
      <ellipse cx={640 + mistDrift} cy="780" rx="520" ry="70" fill="#94A3B8" opacity="0.16" />
      <ellipse cx={980 - mistDrift} cy="830" rx="580" ry="85" fill="#94A3B8" opacity="0.14" />
      <rect x="0" y="760" width="1600" height="300" fill={pal.silhouette} opacity="0.88" />
    </g>
  );
};

const DarkCorridorLayer: React.FC<{
  frame: number;
  pal: MoodPalette;
}> = ({ frame, pal }) => {
  const bulbFlicker = frame % 37 < 4 ? 0.15 : 0.9;
  const swing = Math.sin(frame / 20) * 3;
  const shadowScale = interpolate(frame, [0, 120], [0.92, 1.12], {
    extrapolateRight: "clamp",
  });

  return (
    <g>
      {/* Perspective Hallway Lines */}
      <polygon points="0,0 580,280 580,720 0,1060" fill="#070A10" />
      <polygon points="1600,0 1020,280 1020,720 1600,1060" fill="#070A10" />
      <rect x="580" y="280" width="440" height="440" fill="#020306" stroke="#1E293B" strokeWidth="6" />

      {/* Distant Doorway */}
      <rect x="720" y="390" width="160" height="330" fill="#090D16" stroke="#334155" strokeWidth="4" />

      {/* Swinging Flickering Overhead Bulb */}
      <g transform={`rotate(${swing}, 800, 0)`} opacity={bulbFlicker}>
        <line x1="800" y1="0" x2="800" y2="210" stroke="#475569" strokeWidth="4" />
        <polygon points="800,215 440,780 1160,780" fill="#FEF08A" opacity="0.12" />
        <circle cx="800" cy="215" r="14" fill="#FEF08A" />
      </g>

      {/* Distant Eerie Shadow Figure */}
      <g transform={`translate(800, 720) scale(${shadowScale}) translate(-800, -720)`}>
        <CharacterRig2D
          x={800}
          y={645}
          scale={0.78}
          facing={1}
          frame={frame}
          pose="eerie_idle"
          hairStyle="long"
          bodyColor="#010204"
          rimColor="#EF4444"
          accentColor="#DC2626"
          eerieEyes={true}
        />
      </g>
    </g>
  );
};

export const UniversalStory2D: React.FC<UniversalStory2DProps> = ({
  scene,
  theme,
  defaultMood = "romantic_sunset",
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames, width, height } = useVideoConfig();
  const isLandscape = width > height;

  const mood: StoryMood = scene.story_mood || defaultMood;
  const pal = MOOD_PALETTES[mood] || MOOD_PALETTES.romantic_sunset;
  const variant: IllustrationVariant =
    scene.illustration_variant || "sunset_silhouette";
  const motion: CameraMotion = scene.camera_motion || "slow_dolly_in";
  const cameraTransform = getCinematicCamera(motion, frame, durationInFrames);

  const textIn = spring({
    frame: frame - 4,
    fps,
    config: { damping: 16, stiffness: 120 },
  });

  const renderSceneLayer = () => {
    switch (variant) {
      case "rainy_window":
        return <RainyWindowLayer frame={frame} pal={pal} />;
      case "warm_family_home":
        return <WarmFamilyHomeLayer frame={frame} pal={pal} />;
      case "starry_rooftop":
        return <StarryRooftopLayer frame={frame} pal={pal} />;
      case "city_walk_night":
        return <CityWalkNightLayer frame={frame} pal={pal} />;
      case "sunrise_horizon":
        return <SunriseHorizonLayer frame={frame} pal={pal} />;
      case "haunted_house":
        return <HauntedHouseLayer frame={frame} pal={pal} />;
      case "dark_corridor":
        return <DarkCorridorLayer frame={frame} pal={pal} />;
      case "sunset_silhouette":
      default:
        return <SunsetSilhouetteLayer frame={frame} pal={pal} />;
    }
  };

  return (
    <div
      className="relative w-full h-full overflow-hidden"
      style={{
        fontFamily: theme.fontFamily,
        background: `linear-gradient(180deg, ${pal.skyTop} 0%, ${pal.skyMid} 52%, ${pal.skyBottom} 100%)`,
      }}
    >
      {/* Full-Bleed Multi-Layer Procedural 2D SVG Canvas */}
      <div
        className="absolute inset-0 w-full h-full"
        style={{
          transform: cameraTransform,
          transformOrigin: "50% 55%",
        }}
      >
        <svg
          viewBox="0 0 1600 1060"
          preserveAspectRatio="xMidYMid slice"
          className="w-full h-full"
        >
          {renderSceneLayer()}

          {/* Floating Atmospheric CSS/SVG Particles */}
          {PARTICLES.map((p, idx) => {
            const py = p.y + Math.sin(frame / p.sp + p.ph) * 26;
            const px = p.x + Math.cos(frame / (p.sp * 1.2) + p.ph) * 18;
            const op = interpolate(
              Math.sin(frame / p.sp + p.ph),
              [-1, 1],
              [0.12, 0.62]
            );
            return (
              <circle
                key={idx}
                cx={px}
                cy={py}
                r={p.r}
                fill={pal.particleColor}
                opacity={op}
              />
            );
          })}
        </svg>
      </div>

      {/* Cinematic Top & Bottom Contrast Vignette */}
      <div
        className="absolute inset-0 pointer-events-none"
        style={{
          background:
            "linear-gradient(180deg, rgba(6,8,16,0.72) 0%, rgba(6,8,16,0.12) 42%, rgba(6,8,16,0.22) 68%, rgba(6,8,16,0.82) 100%)",
        }}
      />

      {/* Sleek Cinematic Letterbox on YouTube 16:9 */}
      {isLandscape && (
        <>
          <div
            style={{
              position: "absolute",
              top: 0,
              left: 0,
              right: 0,
              height: 36,
              backgroundColor: "#04050A",
              zIndex: 25,
            }}
          />
          <div
            style={{
              position: "absolute",
              bottom: 0,
              left: 0,
              right: 0,
              height: 36,
              backgroundColor: "#04050A",
              zIndex: 25,
            }}
          />
        </>
      )}

      {/* Safe Narrative Overlay (Upper-Mid Safe Zone so Center Character & Lower Subtitle Stay Clear) */}
      <div
        style={{
          position: "absolute",
          top: isLandscape ? 128 : 200,
          left: isLandscape ? 80 : 72,
          right: isLandscape ? 620 : 72,
          opacity: textIn,
          transform: `translateY(${interpolate(textIn, [0, 1], [22, 0])}px)`,
          zIndex: 30,
        }}
      >
        <div
          className="inline-flex items-center gap-2 px-5 py-2 rounded-full mb-4"
          style={{
            backgroundColor: "rgba(10, 12, 20, 0.72)",
            border: `1.5px solid ${pal.accent}`,
          }}
        >
          <span
            className="w-2.5 h-2.5 rounded-full"
            style={{ backgroundColor: pal.accent }}
          />
          <span
            className="text-[20px] font-bold tracking-wider uppercase"
            style={{ color: pal.glow }}
          >
            {scene.bullets?.[0] || "Cerita 2D"}
          </span>
        </div>

        <h1
          className={
            isLandscape
              ? "text-[52px] font-black leading-[1.12] text-white mb-3"
              : "text-[54px] font-black leading-[1.12] text-white mb-3"
          }
          style={{
            textShadow: "0 4px 20px rgba(0, 0, 0, 0.75)",
          }}
        >
          {scene.headline}
        </h1>

        <p
          className={
            isLandscape
              ? "text-[26px] font-medium leading-snug text-slate-200 max-w-[920px]"
              : "text-[29px] font-medium leading-snug text-slate-200"
          }
          style={{
            textShadow: "0 2px 14px rgba(0, 0, 0, 0.85)",
          }}
        >
          {scene.subheadline}
        </p>
      </div>
    </div>
  );
};
