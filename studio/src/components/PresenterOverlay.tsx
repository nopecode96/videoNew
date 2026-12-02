import React from "react";
import { spring, useCurrentFrame, useVideoConfig } from "remotion";
import { CharacterPose, CharacterRig2D } from "./CharacterRig2D";
import { CastMember } from "../types/storyboard";

/**
 * Small animated presenter that pops into a corner of promo scenes
 * (hook + CTA) so product/website ads also carry a character. SVG only.
 */
export const PresenterOverlay: React.FC<{
  member: CastMember;
  pose?: string;
  accentColor: string;
}> = ({ member, pose, accentColor }) => {
  const frame = useCurrentFrame();
  const { fps, width: W, height: H } = useVideoConfig();
  const portrait = H > W;
  const pop = spring({ frame: frame - 8, fps, config: { damping: 13, stiffness: 120 } });

  // Portrait: bottom-right of the content zone (above subtitles, y <= 1480)
  // Landscape: bottom-left above the subtitle band.
  const size = portrait ? 420 : 380;
  const left = portrait ? W - size - 30 : 40;
  const top = portrait ? 1480 - size : H - 165 - size;
  const validPose: CharacterPose =
    pose === "explain" || pose === "phone_gaze" || pose === "walk" ? (pose as CharacterPose) : "present";

  return (
    <div
      style={{
        position: "absolute",
        left,
        top,
        width: size,
        height: size,
        transform: `translateY(${(1 - pop) * 160}px) scale(${0.6 + pop * 0.4})`,
        transformOrigin: "bottom center",
        opacity: Math.min(1, pop * 1.4),
        pointerEvents: "none",
      }}
    >
      <svg viewBox="0 0 300 300" width={size} height={size}>
        <circle cx="150" cy="178" r="118" fill={accentColor} opacity="0.92" />
        <circle cx="150" cy="178" r="118" fill="none" stroke="#FFFFFF" strokeWidth="6" />
        <defs>
          <clipPath id="presenter-clip">
            <circle cx="150" cy="178" r="118" />
            <rect x="0" y="0" width="300" height="178" />
          </clipPath>
        </defs>
        <g clipPath="url(#presenter-clip)">
          <CharacterRig2D
            x={150}
            y={244}
            scale={1.12}
            facing={-1}
            frame={frame}
            pose={validPose}
            hairStyle={member.hair_style}
            bodyColor={member.outfit_color}
            rimColor="#FFFFFF"
            accentColor={accentColor}
            skinColor={member.skin_color}
            hairColor={member.hair_color}
            beard={member.beard}
            talking
            prop={validPose === "phone_gaze" ? "phone" : "none"}
          />
        </g>
      </svg>
    </div>
  );
};
