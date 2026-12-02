import React, { useMemo } from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { ThemeConfig } from "../themes/themeRegistry";
import { WordTimestamp } from "../types/storyboard";

interface KaraokeSubtitleProps {
  words: WordTimestamp[];
  theme: ThemeConfig;
}

interface WordChunk {
  words: WordTimestamp[];
  start_ms: number;
  end_ms: number;
}

export const KaraokeSubtitle: React.FC<KaraokeSubtitleProps> = ({
  words,
  theme,
}) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const isLandscape = width > height;
  const currentMs = (frame / fps) * 1000;

  const maxWords = isLandscape ? 9 : 6;
  const maxChars = isLandscape ? 58 : 34;

  const chunks = useMemo<WordChunk[]>(() => {
    const result: WordChunk[] = [];
    let current: WordTimestamp[] = [];
    let charCount = 0;

    for (const w of words) {
      const nextChars =
        charCount + w.word.length + (current.length > 0 ? 1 : 0);
      const sceneChanged =
        current.length > 0 && current[current.length - 1].scene_id !== w.scene_id;

      if (
        current.length > 0 &&
        (sceneChanged || current.length >= maxWords || nextChars > maxChars)
      ) {
        result.push({
          words: current,
          start_ms: current[0].start_ms,
          end_ms: current[current.length - 1].end_ms,
        });
        current = [];
        charCount = 0;
      }

      current.push(w);
      charCount += w.word.length + (current.length > 1 ? 1 : 0);
    }

    if (current.length > 0) {
      result.push({
        words: current,
        start_ms: current[0].start_ms,
        end_ms: current[current.length - 1].end_ms,
      });
    }
    return result;
  }, [words, maxWords, maxChars]);

  const activeChunk = chunks.find((c, idx) => {
    const nextStart = chunks[idx + 1]?.start_ms ?? Infinity;
    const tailGrace = Math.min(c.end_ms + 220, nextStart);
    return currentMs >= c.start_ms - 40 && currentMs <= tailGrace;
  });

  if (!activeChunk) {
    return null;
  }

  const styleMode = theme.subtitleStyle;
  const baseFontSize = isLandscape ? 34 : 44;

  const containerStyle: React.CSSProperties =
    styleMode === "stroke"
      ? {
          maxWidth: isLandscape ? 1420 : 940,
          padding: "10px 20px",
          backgroundColor: "transparent",
          textAlign: "center",
          lineHeight: 1.3,
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "center",
          gap: "8px 16px",
        }
      : styleMode === "highlight_box"
      ? {
          maxWidth: isLandscape ? 1420 : 920,
          padding: isLandscape ? "14px 28px" : "18px 28px",
          borderRadius: 22,
          backgroundColor: theme.isLight
            ? "rgba(255, 255, 255, 0.94)"
            : "rgba(15, 23, 42, 0.90)",
          border: `2px solid ${theme.cardBorder}`,
          boxShadow: theme.isLight
            ? "0 14px 34px rgba(15, 23, 42, 0.16)"
            : "0 14px 34px rgba(0, 0, 0, 0.5)",
          textAlign: "center",
          lineHeight: 1.32,
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "center",
          alignItems: "center",
          gap: "8px 12px",
        }
      : {
          maxWidth: isLandscape ? 1420 : 920,
          padding: isLandscape ? "14px 28px" : "18px 30px",
          borderRadius: 22,
          backgroundColor: "rgba(9, 11, 18, 0.86)",
          border: `1.5px solid ${theme.cardBorder}`,
          boxShadow: "0 14px 36px rgba(0, 0, 0, 0.55)",
          textAlign: "center",
          lineHeight: 1.3,
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "center",
          gap: "8px 14px",
        };

  return (
    <div
      style={{
        position: "absolute",
        bottom: isLandscape ? 36 : 190,
        left: isLandscape ? 140 : 72,
        right: isLandscape ? 140 : 72,
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        zIndex: 45,
        pointerEvents: "none",
        fontFamily: theme.fontFamily,
      }}
    >
      <div style={containerStyle}>
        {activeChunk.words.map((w, i) => {
          const isActive =
            currentMs >= w.start_ms - 25 && currentMs <= w.end_ms + 40;
          const isSpoken = currentMs > w.end_ms + 40;

          if (styleMode === "highlight_box") {
            return (
              <span
                key={`${w.start_ms}-${i}`}
                style={{
                  fontSize: isLandscape ? 34 : 42,
                  fontWeight: isActive ? 900 : 800,
                  padding: isActive ? "3px 14px" : "3px 4px",
                  borderRadius: 12,
                  backgroundColor: isActive ? theme.accentColor : "transparent",
                  color: isActive
                    ? "#FFFFFF"
                    : theme.isLight
                    ? isSpoken
                      ? theme.primaryText
                      : theme.secondaryText
                    : isSpoken
                    ? "#F8FAFC"
                    : "#CBD5E1",
                  transform: isActive ? "scale(1.06)" : "scale(1)",
                  display: "inline-block",
                }}
              >
                {w.word}
              </span>
            );
          }

          if (styleMode === "stroke") {
            return (
              <span
                key={`${w.start_ms}-${i}`}
                style={{
                  fontSize: baseFontSize + 4,
                  fontWeight: 900,
                  color: isActive
                    ? theme.accentColor
                    : isSpoken
                    ? "#FFFFFF"
                    : "#CBD5E1",
                  transform: isActive ? "scale(1.1)" : "scale(1)",
                  display: "inline-block",
                  WebkitTextStroke: "3px #020617",
                  paintOrder: "stroke fill",
                  textShadow: isActive
                    ? `0 0 22px ${theme.accentColor}, 0 4px 0 #000000`
                    : "0 4px 0 #000000, 0 6px 16px rgba(0, 0, 0, 0.95)",
                }}
              >
                {w.word}
              </span>
            );
          }

          return (
            <span
              key={`${w.start_ms}-${i}`}
              style={{
                fontSize: baseFontSize,
                fontWeight: isActive ? 900 : 800,
                color: isActive
                  ? theme.secondaryAccent
                  : isSpoken
                  ? "#F8FAFC"
                  : "#CBD5E1",
                transform: isActive ? "scale(1.06)" : "scale(1)",
                display: "inline-block",
                textShadow:
                  "0 3px 0 #000000, 0 5px 14px rgba(0, 0, 0, 0.95)",
              }}
            >
              {w.word}
            </span>
          );
        })}
      </div>
    </div>
  );
};
