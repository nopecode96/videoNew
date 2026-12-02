import React from "react";
import { interpolate } from "remotion";

export type CharacterPose =
  | "seated_bench"
  | "phone_gaze"
  | "seated_table"
  | "rooftop_wind"
  | "walk"
  | "dawn_hope"
  | "eerie_idle"
  | "present"
  | "explain";

export type CharacterHairStyle = "short" | "long" | "ponytail" | "hoodie";
export type CharacterProp = "none" | "phone" | "coffee" | "flashlight";

export interface CharacterRigProps {
  /** Root anchor X in parent SVG coordinates (base of hips/pelvis) */
  x: number;
  /** Root anchor Y in parent SVG coordinates (base of hips/pelvis) */
  y: number;
  /** Uniform scale multiplier (1.0 = ~230px tall standing rig) */
  scale?: number;
  /** Flip horizontally (-1 faces left, 1 faces right) */
  facing?: 1 | -1;
  /** Current Remotion frame */
  frame: number;
  /** Pose & acting animation preset */
  pose: CharacterPose;
  hairStyle?: CharacterHairStyle;
  bodyColor?: string;
  rimColor?: string;
  accentColor?: string;
  prop?: CharacterProp;
  /** Phase offset so paired characters do not move identically */
  phaseOffset?: number;
  /** Enables subtle glowing eye glints in horror/mist moods */
  eerieEyes?: boolean;
  /** Flat-illustration colours (optional; omitted = classic silhouette look) */
  skinColor?: string;
  hairColor?: string;
  /** Animate a simple mouth while the narrator speaks */
  talking?: boolean;
  /** Short beard (flat-colour mode) */
  beard?: boolean;
}

/** Clamp rotation angle within anatomical joint constraints (degrees). */
function clampJoint(deg: number, minDeg: number, maxDeg: number): number {
  return Math.max(minDeg, Math.min(maxDeg, deg));
}

/** Compute smooth blink openness [0.1..1.0] driven strictly by frame count. */
function getBlinkScaleY(frame: number, phaseOffset: number): number {
  const cycle = Math.floor(frame + phaseOffset * 37) % 108;
  if (cycle >= 96 && cycle <= 104) {
    // 8-frame blink curve: close -> hold -> open
    return interpolate(cycle, [96, 100, 104], [1, 0.08, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
  }
  return 1;
}

/**
 * Hierarchical 2D SVG Character Rig following OpenMontage rigging conventions:
 * - Explicit coordinate-space pivots for root -> torso -> neck/head -> shoulders -> elbows -> hips
 * - Clamped joint constraints so limbs stay connected and natural
 * - Deterministic frame-driven breathing, eye blinks, secondary hair/scarf follow-through
 */
export const CharacterRig2D: React.FC<CharacterRigProps> = ({
  x,
  y,
  scale = 1,
  facing = 1,
  frame,
  pose,
  hairStyle = "short",
  bodyColor = "#0B0E1A",
  rimColor = "#94A3B8",
  accentColor = "#F97316",
  prop = "none",
  phaseOffset = 0,
  eerieEyes = false,
  skinColor,
  hairColor,
  talking = false,
  beard = false,
}) => {
  const hair = hairColor ?? bodyColor;
  const face = skinColor ?? bodyColor;
  const f = frame + phaseOffset * 18;
  const breatheY = Math.sin(f / 15) * 2.4;
  const blinkY = getBlinkScaleY(frame, phaseOffset);

  // Compute clamped joint kinematics per acting beat
  let bodyTilt = Math.sin(f / 28) * 1.6;
  let headAngle = Math.sin(f / 26) * 4.5;
  let shoulderFront = 8 + Math.sin(f / 20) * 3;
  let elbowFront = -18 + Math.cos(f / 18) * 4;
  let shoulderBack = -6 - Math.sin(f / 20) * 2.5;
  let elbowBack = -12;
  let legFront = 0;
  let legBack = 0;
  let walkBob = 0;
  let scarfWave = Math.sin(f / 11) * 8;

  switch (pose) {
    case "seated_bench": {
      bodyTilt = Math.sin(f / 32) * 2.0 - 2;
      headAngle = Math.sin(f / 34) * 7.5;
      shoulderFront = -22 + Math.sin(f / 24) * 5;
      elbowFront = -36 + Math.cos(f / 22) * 5;
      shoulderBack = 14;
      elbowBack = -18;
      legFront = -68;
      legBack = -56;
      break;
    }
    case "phone_gaze": {
      bodyTilt = -5 + Math.sin(f / 26) * 1.5;
      headAngle = 12 + Math.sin(f / 24) * 4;
      shoulderFront = -54 + Math.sin(f / 18) * 4;
      elbowFront = -62 + Math.cos(f / 16) * 4;
      shoulderBack = -18;
      elbowBack = -32;
      break;
    }
    case "seated_table": {
      bodyTilt = Math.sin(f / 28) * 2.5;
      headAngle = Math.sin(f / 22) * 6;
      shoulderFront = -34 + Math.sin(f / 19) * 8;
      elbowFront = -44 + Math.cos(f / 19) * 6;
      shoulderBack = -12;
      elbowBack = -28;
      legFront = -70;
      legBack = -70;
      break;
    }
    case "rooftop_wind": {
      bodyTilt = 2 + Math.sin(f / 24) * 1.5;
      headAngle = -11 + Math.sin(f / 30) * 4;
      shoulderFront = 10 + Math.sin(f / 18) * 3;
      elbowFront = -20;
      shoulderBack = -8;
      elbowBack = -15;
      scarfWave = Math.sin(f / 9) * 14 + 10;
      break;
    }
    case "walk": {
      const stride = Math.sin(f / 6.5);
      walkBob = Math.abs(stride) * -7;
      bodyTilt = 4 + Math.sin(f / 6.5) * 1.5;
      headAngle = -2 + Math.cos(f / 13) * 3;
      legFront = stride * 24;
      legBack = -stride * 24;
      shoulderFront = -stride * 22;
      elbowFront = -20 - Math.max(0, stride) * 14;
      shoulderBack = stride * 22;
      elbowBack = -20 - Math.max(0, -stride) * 14;
      scarfWave = Math.sin(f / 6) * 10 + 12;
      break;
    }
    case "dawn_hope": {
      bodyTilt = interpolate(Math.min(frame, 90), [0, 90], [4, -3]);
      headAngle = interpolate(Math.min(frame, 90), [0, 90], [6, -10]);
      shoulderFront = 12 - Math.sin(f / 24) * 4;
      elbowFront = -14;
      shoulderBack = -10;
      elbowBack = -12;
      break;
    }
    case "present": {
      // Open-palm presenter gesture towards the viewer / content
      bodyTilt = Math.sin(f / 30) * 1.5;
      headAngle = -4 + Math.sin(f / 24) * 5;
      shoulderFront = -62 + Math.sin(f / 14) * 10;
      elbowFront = -30 + Math.cos(f / 12) * 8;
      shoulderBack = 6;
      elbowBack = -10;
      break;
    }
    case "explain": {
      // Both hands counting / explaining points
      bodyTilt = Math.sin(f / 22) * 2.2;
      headAngle = Math.sin(f / 18) * 6;
      shoulderFront = -40 + Math.sin(f / 10) * 14;
      elbowFront = -70 + Math.cos(f / 10) * 12;
      shoulderBack = -34 + Math.cos(f / 11) * 12;
      elbowBack = -60 + Math.sin(f / 9) * 10;
      break;
    }
    case "eerie_idle": {
      // Unnatural subtle horror twitch every ~45 frames
      const twitch = frame % 45 < 5 ? Math.sin(frame * 2.4) * 12 : Math.sin(f / 25) * 3;
      bodyTilt = Math.sin(f / 32) * 2;
      headAngle = twitch;
      shoulderFront = 6 + Math.sin(f / 30) * 2;
      elbowFront = -8;
      shoulderBack = -6;
      elbowBack = -8;
      break;
    }
  }

  bodyTilt = clampJoint(bodyTilt, -12, 12);
  headAngle = clampJoint(headAngle, -18, 18);
  shoulderFront = clampJoint(shoulderFront, -80, 65);
  elbowFront = clampJoint(elbowFront, -95, 10);
  shoulderBack = clampJoint(shoulderBack, -70, 65);
  elbowBack = clampJoint(elbowBack, -90, 10);

  const phonePulse = interpolate(Math.sin(f / 8), [-1, 1], [0.65, 1]);
  const rootTransform = `translate(${x}, ${y + walkBob}) scale(${facing * scale}, ${scale})`;

  return (
    <g transform={rootTransform}>
      {/* Layer 10: Legs (Hip Pivots at ±14, -4) */}
      {(pose === "walk" || pose === "dawn_hope" || pose === "rooftop_wind" || pose === "eerie_idle" || pose === "seated_bench" || pose === "seated_table" || pose === "present" || pose === "explain" || pose === "phone_gaze") && (
        <g>
          {/* Back Leg */}
          <g transform={`rotate(${legBack}, -10, -4)`}>
            <path
              d="M -16 -4 L -18 52 L -14 96 L 2 96 L -2 50 L -2 -4 Z"
              fill={bodyColor}
              stroke={rimColor}
              strokeWidth="1.4"
              strokeOpacity="0.28"
            />
          </g>
          {/* Front Leg */}
          <g transform={`rotate(${legFront}, 10, -4)`}>
            <path
              d="M 2 -4 L 4 52 L 6 96 L 22 96 L 18 50 L 16 -4 Z"
              fill={bodyColor}
              stroke={rimColor}
              strokeWidth="1.6"
              strokeOpacity="0.35"
            />
          </g>
        </g>
      )}

      {/* Layer 20: Breathing Torso Pivot (Pelvis Pivot 0, 0) */}
      <g transform={`translate(0, ${breatheY}) rotate(${bodyTilt}, 0, 0)`}>
        {/* Back Arm (Shoulder Pivot: -24, -104) */}
        <g transform={`rotate(${shoulderBack}, -24, -104)`}>
          <path
            d="M -29 -108 C -36 -86 -34 -68 -27 -56 L -15 -58 C -17 -74 -17 -92 -18 -106 Z"
            fill={bodyColor}
          />
          {/* Back Forearm (Elbow Pivot: -22, -58) */}
          <g transform={`rotate(${elbowBack}, -22, -58)`}>
            <path
              d="M -27 -60 C -29 -42 -26 -24 -22 -14 C -17 -12 -12 -15 -12 -22 L -15 -58 Z"
              fill={bodyColor}
            />
          </g>
        </g>

        {/* Secondary Motion: Flowing Scarf / Coat Collar */}
        {(pose === "rooftop_wind" || pose === "walk") && !skinColor && (
          <path
            d={`M -10 -116 Q ${-52 - scarfWave * 0.6} ${-102 + scarfWave * 0.35} ${-86 - scarfWave} ${-76 + scarfWave * 0.6}`}
            fill="none"
            stroke={accentColor}
            strokeWidth="11"
            strokeLinecap="round"
            opacity="0.9"
          />
        )}

        {/* Torso Silhouette + Coat/Hoodie Collar */}
        <path
          d="M -28 2 L -31 -86 C -31 -112 -18 -122 0 -122 C 18 -122 31 -112 31 -86 L 28 2 Z"
          fill={bodyColor}
          stroke={rimColor}
          strokeWidth="1.8"
          strokeOpacity="0.42"
        />
        {/* Neck */}
        <rect x="-9" y="-134" width="18" height="20" rx="7" fill={face} />

        {/* Layer 30: Head Rig (Neck Pivot: 0, -132) */}
        <g transform={`rotate(${headAngle}, 0, -132)`}>
          {/* Hair / Hood Back Layer */}
          {hairStyle === "long" && (
            <path
              d={`M -34 -168 C -42 -140 -42 -114 ${-34 - scarfWave * 0.25} -94 L -12 -98 L 18 -134 Z`}
              fill={hair}
              stroke={rimColor}
              strokeWidth="1.2"
              strokeOpacity="0.3"
            />
          )}
          {hairStyle === "ponytail" && (
            <path
              d={`M -26 -166 Q ${-56 - scarfWave * 0.4} ${-150 + scarfWave * 0.25} ${-62 - scarfWave * 0.6} ${-116 + scarfWave * 0.35}`}
              fill="none"
              stroke={hair}
              strokeWidth="16"
              strokeLinecap="round"
            />
          )}
          {hairStyle === "hoodie" && (
            <path
              d="M -38 -154 C -40 -198 32 -204 36 -156 C 36 -134 18 -124 -8 -124 C -28 -124 -38 -134 -38 -154 Z"
              fill={bodyColor}
              stroke={rimColor}
              strokeWidth="1.6"
              strokeOpacity="0.35"
            />
          )}

          {/* Cranium / Face Contour */}
          <circle
            cx="0"
            cy="-160"
            r="30"
            fill={face}
            stroke={rimColor}
            strokeWidth="1.8"
            strokeOpacity="0.45"
          />

          {/* Short Hair Crest */}
          {hairStyle === "short" && (
            <path
              d="M -29 -166 C -26 -194 20 -196 29 -166 C 14 -176 -12 -176 -29 -166 Z"
              fill={hair}
            />
          )}
          {/* Fringe for long / ponytail hair when using flat colours */}
          {skinColor && (hairStyle === "long" || hairStyle === "ponytail") && (
            <path
              d="M -31 -160 C -34 -198 30 -200 31 -164 C 18 -178 -4 -184 -31 -160 Z"
              fill={hair}
            />
          )}
          {skinColor && beard && (
            <path d="M -22 -152 C -18 -128 26 -126 30 -150 C 22 -138 -12 -138 -22 -152 Z" fill={hair} opacity="0.9" />
          )}
          {/* Mouth (talking) */}
          {skinColor && (
            <ellipse
              cx="10"
              cy="-144"
              rx="5"
              ry={talking ? 1.2 + Math.abs(Math.sin(f / 3.2)) * 3.4 : 1.2}
              fill="#7F1D1D"
              opacity="0.85"
            />
          )}

          {/* Expressive Blinking Eyes / Rim Gaze */}
          <g transform={`translate(14, -162) scale(1, ${blinkY})`}>
            <ellipse
              cx="-4"
              cy="0"
              rx="3.2"
              ry="3.6"
              fill={eerieEyes ? "#EF4444" : skinColor ? "#1F2937" : rimColor}
              opacity={eerieEyes ? 0.9 : skinColor ? 1 : 0.72}
            />
            <ellipse
              cx="8"
              cy="0"
              rx="2.8"
              ry="3.4"
              fill={eerieEyes ? "#EF4444" : skinColor ? "#1F2937" : rimColor}
              opacity={eerieEyes ? 0.9 : skinColor ? 1 : 0.72}
            />
          </g>
        </g>

        {/* Layer 40: Front Arm + Attached Hand Prop (Shoulder Pivot: 24, -104) */}
        <g transform={`rotate(${shoulderFront}, 24, -104)`}>
          <path
            d="M 18 -108 C 29 -92 31 -72 28 -58 L 16 -58 C 16 -74 15 -90 12 -106 Z"
            fill={bodyColor}
            stroke={rimColor}
            strokeWidth="1.4"
            strokeOpacity="0.32"
          />
          {/* Forearm (Elbow Pivot: 22, -58) */}
          <g transform={`rotate(${elbowFront}, 22, -58)`}>
            <path
              d="M 16 -60 L 28 -58 C 31 -38 29 -22 25 -12 C 20 -8 14 -11 14 -18 L 16 -58 Z"
              fill={bodyColor}
              stroke={rimColor}
              strokeWidth="1.5"
              strokeOpacity="0.38"
            />

            {/* Hand Props */}
            {prop === "phone" && (
              <g transform="translate(22, -16) rotate(12)">
                <ellipse
                  cx="10"
                  cy="-10"
                  rx="24"
                  ry="24"
                  fill="#38BDF8"
                  opacity={0.18 * phonePulse}
                />
                <rect
                  x="2"
                  y="-22"
                  width="14"
                  height="24"
                  rx="3.5"
                  fill="#38BDF8"
                  stroke="#BAE6FD"
                  strokeWidth="1.5"
                  opacity={0.92 * phonePulse}
                />
              </g>
            )}
            {prop === "coffee" && (
              <g transform="translate(20, -14)">
                <rect
                  x="0"
                  y="-16"
                  width="18"
                  height="18"
                  rx="4"
                  fill="#1E293B"
                  stroke={accentColor}
                  strokeWidth="1.5"
                />
                <path
                  d={`M 6 -20 Q ${4 + Math.sin(f / 8) * 3} -28 8 -34`}
                  fill="none"
                  stroke="#E2E8F0"
                  strokeWidth="2"
                  strokeLinecap="round"
                  opacity="0.6"
                />
              </g>
            )}
            {prop === "flashlight" && (
              <g transform="translate(22, -14)">
                <polygon
                  points="10,-6 150,-55 150,45"
                  fill="#FEF08A"
                  opacity="0.16"
                />
                <rect x="0" y="-8" width="18" height="8" rx="2" fill="#475569" />
              </g>
            )}
          </g>
        </g>
      </g>
    </g>
  );
};
