import React from "react";
import {
  Audio,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { ThemeBackground } from "../components/ThemeBackground";
import { ThemeConfig } from "../themes/themeRegistry";
import { ChatMessage, SceneData } from "../types/storyboard";

interface Props {
  scene: SceneData;
  theme: ThemeConfig;
}

const DEFAULT_MESSAGES: ChatMessage[] = [
  { sender: "customer", text: "Kak, paket hampers masih ready?", time: "20:41" },
  { sender: "owner", text: "Ready kak! Mau varian yang mana?", time: "20:48" },
  { sender: "customer", text: "Harganya berapa & ongkirnya kak?", time: "20:49" },
  {
    sender: "owner",
    text: "Sebentar ya, aku cek dulu satu-satu...",
    time: "21:05",
  },
];

export const ChatSimScene: React.FC<Props> = ({ scene, theme }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const isLandscape = width > height;

  const messages = scene.chat_messages?.length
    ? scene.chat_messages
    : DEFAULT_MESSAGES;
  const accent = theme.accentColor;
  const stepFrames = 26;

  const activeTypingIdx = messages.findIndex((_, i) => {
    const start = i * stepFrames;
    return frame >= Math.max(0, start - 14) && frame < start;
  });

  const headerBlock = (
    <div>
      <span
        className="inline-block px-5 py-2 rounded-full text-[22px] font-bold uppercase tracking-wider mb-4"
        style={{
          backgroundColor: theme.cardBg,
          border: `1.5px solid ${accent}`,
          color: accent,
        }}
      >
        Simulasi Chat Masuk
      </span>
      <h2
        className="text-[52px] font-black leading-[1.12] mb-3"
        style={{ color: theme.primaryText }}
      >
        {scene.headline}
      </h2>
      <p
        className="text-[28px] font-medium mb-5"
        style={{ color: theme.secondaryText }}
      >
        {scene.subheadline}
      </p>

      {isLandscape && scene.bullets && scene.bullets.length > 0 && (
        <div className="flex flex-wrap gap-3">
          {scene.bullets.map((b, i) => (
            <div
              key={i}
              className="px-5 py-3 rounded-2xl text-[22px] font-bold"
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

  const chatCard = (
    <div
      className="flex-1 rounded-[36px] overflow-hidden flex flex-col"
      style={{
        backgroundColor: theme.isLight ? "#FFFFFF" : "#0B141A",
        border: `2px solid ${theme.cardBorder}`,
        boxShadow: theme.isLight
          ? "0 24px 50px rgba(15, 23, 42, 0.14)"
          : "0 24px 60px rgba(0, 0, 0, 0.6)",
        height: isLandscape ? 700 : undefined,
      }}
    >
      <div
        className="px-7 py-5 flex items-center justify-between"
        style={{
          backgroundColor: theme.isLight ? "#F1F5F9" : "#1F2C34",
          borderBottom: `1px solid ${theme.cardBorder}`,
        }}
      >
        <div className="flex items-center gap-4">
          <div className="w-14 h-14 rounded-full bg-emerald-500/20 border border-emerald-500/40 flex items-center justify-center text-[28px]">
            💬
          </div>
          <div>
            <div
              className="text-[26px] font-bold"
              style={{ color: theme.isLight ? "#0F172A" : "#FFFFFF" }}
            >
              Percakapan Masuk
            </div>
            <div className="text-[19px] text-emerald-500 font-semibold">
              {activeTypingIdx >= 0 ? "sedang mengetik..." : "online"}
            </div>
          </div>
        </div>
        <div className="px-4 py-1.5 rounded-full bg-red-500/15 border border-red-500/40 text-red-500 text-[19px] font-bold">
          Real-Time
        </div>
      </div>

      <div className="flex-1 p-7 flex flex-col justify-start gap-4">
        {messages.map((msg, idx) => {
          const appearFrame = idx * stepFrames;
          if (frame < appearFrame) {
            return null;
          }
          const spr = spring({
            frame: frame - appearFrame,
            fps,
            config: { damping: 14, stiffness: 180 },
          });
          const isCustomer = msg.sender === "customer";

          const bubbleBg = isCustomer
            ? theme.isLight
              ? "#F1F5F9"
              : "#202C33"
            : theme.isLight
            ? "#DCFCE7"
            : "#005C4B";

          const bubbleText = theme.isLight ? "#0F172A" : "#FFFFFF";
          const timeColor = theme.isLight ? "#64748B" : "#CBD5E1";

          return (
            <div
              key={idx}
              style={{
                display: "flex",
                justifyContent: isCustomer ? "flex-start" : "flex-end",
                opacity: spr,
                transform: `translateY(${interpolate(spr, [0, 1], [24, 0])}px) scale(${interpolate(spr, [0, 1], [0.92, 1])})`,
              }}
            >
              <div
                style={{
                  maxWidth: "82%",
                  padding: "18px 24px",
                  borderRadius: 24,
                  borderTopLeftRadius: isCustomer ? 6 : 24,
                  borderTopRightRadius: isCustomer ? 24 : 6,
                  backgroundColor: bubbleBg,
                  border: `1px solid ${theme.cardBorder}`,
                  boxShadow: "0 8px 20px rgba(0,0,0,0.12)",
                }}
              >
                <p
                  className="text-[26px] font-semibold leading-snug mb-1"
                  style={{ color: bubbleText }}
                >
                  {msg.text}
                </p>
                <div
                  className="text-right text-[17px]"
                  style={{ color: timeColor }}
                >
                  {msg.time} {!isCustomer ? "✓✓" : ""}
                </div>
              </div>
            </div>
          );
        })}

        {activeTypingIdx >= 0 && (
          <div className="flex justify-start">
            <div
              className="px-6 py-4 rounded-2xl flex items-center gap-2.5"
              style={{
                backgroundColor: theme.isLight ? "#F1F5F9" : "#202C33",
              }}
            >
              {[0, 1, 2].map((dot) => {
                const bounce = Math.abs(Math.sin((frame + dot * 5) / 4)) * -8;
                return (
                  <span
                    key={dot}
                    className="w-3.5 h-3.5 rounded-full bg-slate-400"
                    style={{ transform: `translateY(${bounce}px)` }}
                  />
                );
              })}
            </div>
          </div>
        )}
      </div>
    </div>
  );

  return (
    <div
      className="relative w-full h-full overflow-hidden"
      style={{ fontFamily: theme.fontFamily }}
    >
      <ThemeBackground theme={theme} />

      {messages.map((_, idx) => {
        const startFrame = Math.max(1, idx * stepFrames);
        return (
          <Sequence key={`pop-${idx}`} from={startFrame} durationInFrames={20}>
            <Audio src={staticFile("sfx/pop.wav")} volume={0.65} />
          </Sequence>
        );
      })}

      {isLandscape ? (
        <div
          style={{
            position: "absolute",
            top: 132,
            bottom: 165,
            left: 80,
            right: 80,
            display: "grid",
            gridTemplateColumns: "0.9fr 1.1fr",
            alignItems: "center",
            gap: 48,
          }}
        >
          {headerBlock}
          {chatCard}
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
            gap: 24,
          }}
        >
          {headerBlock}
          {chatCard}
        </div>
      )}
    </div>
  );
};
