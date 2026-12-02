import React, { useMemo } from "react";
import { AbsoluteFill, Audio, Series, staticFile, useVideoConfig } from "remotion";
import { BrandWatermark } from "./components/BrandWatermark";
import { KaraokeSubtitle } from "./components/KaraokeSubtitle";
import { PatternLayer } from "./components/PatternLayer";
import { PresenterOverlay } from "./components/PresenterOverlay";
import { CharacterScene } from "./scenes/CharacterScene";
import { TopProgressBar } from "./components/TopProgressBar";
import { ChatSimScene } from "./scenes/ChatSimScene";
import { ComicMotionScene } from "./scenes/ComicMotionScene";
import { DeviceMockupScene } from "./scenes/DeviceMockupScene";
import { DynamicAdScene } from "./scenes/DynamicAdScene";
import { GenerativeArtScene } from "./scenes/GenerativeArtScene";
import { KineticHookScene } from "./scenes/KineticHookScene";
import { ProductHeroScene } from "./scenes/ProductHeroScene";
import { SplitCompareScene } from "./scenes/SplitCompareScene";
import { StatChartScene } from "./scenes/StatChartScene";
import { StoryScene2D } from "./scenes/StoryScene2D";
import { ThemeConfig, getThemeById } from "./themes/themeRegistry";
import { SceneData, StoryboardData, SubtitlesData } from "./types/storyboard";

export type MainVideoProps = {
  [key: string]: unknown;
  storyboard: StoryboardData;
  subtitles: SubtitlesData;
};

const renderScene = (
  scene: SceneData,
  theme: ThemeConfig,
  storyboard: StoryboardData,
  sceneIndex: number
) => {
  if (scene.scene_type === "comic_motion") {
    return <ComicMotionScene scene={scene} theme={theme} />;
  }

  if (scene.scene_type === "character_story") {
    return (
      <CharacterScene
        scene={scene}
        theme={theme}
        storyboard={storyboard}
        sceneIndex={sceneIndex}
      />
    );
  }

  if (
    scene.scene_type === "dynamic_ad" ||
    Boolean(scene.promo_layout)
  ) {
    return (
      <DynamicAdScene
        scene={scene}
        theme={theme}
        hasProductCutout={storyboard.has_product_cutout}
        hasMockup={storyboard.has_mockup}
        promoBadge={storyboard.promo_badge}
        priceLabel={storyboard.price_label}
      />
    );
  }

  if (
    scene.scene_type === "generative_art" ||
    (scene.scene_type === "story_2d" &&
      (Boolean(scene.custom_svg) || Boolean(scene.layout_variant)))
  ) {
    return (
      <GenerativeArtScene
        scene={scene}
        theme={theme}
        isHorror={storyboard.is_horror}
        defaultMood={storyboard.story_mood}
      />
    );
  }

  switch (scene.scene_type) {
    case "kinetic_hook":
      return <KineticHookScene scene={scene} theme={theme} />;
    case "story_2d":
      return (
        <StoryScene2D
          scene={scene}
          theme={theme}
          hasProductCutout={storyboard.has_product_cutout}
          isHorror={storyboard.is_horror}
          defaultMood={storyboard.story_mood}
        />
      );
    case "product_hero":
      return (
        <ProductHeroScene
          scene={scene}
          theme={theme}
          hasProductCutout={storyboard.has_product_cutout}
          hasMockup={storyboard.has_mockup}
        />
      );
    case "chat_sim":
      return <ChatSimScene scene={scene} theme={theme} />;
    case "device_mockup":
      return (
        <DeviceMockupScene
          scene={scene}
          theme={theme}
          hasMockup={storyboard.has_mockup}
        />
      );
    case "split_compare":
      return <SplitCompareScene scene={scene} theme={theme} />;
    case "stat_chart":
      return <StatChartScene scene={scene} theme={theme} />;
    default:
      return (
        <StoryScene2D
          scene={scene}
          theme={theme}
          hasProductCutout={storyboard.has_product_cutout}
          isHorror={storyboard.is_horror}
          defaultMood={storyboard.story_mood}
        />
      );
  }
};

export const MainVideo: React.FC<MainVideoProps> = ({
  storyboard,
  subtitles,
}) => {
  const { durationInFrames, fps } = useVideoConfig();
  const theme = getThemeById(storyboard.theme_id, storyboard.custom_palette);
  const presenter = (storyboard.cast || []).find((c) => c.role !== "ghost");

  const rawTrack =
    storyboard.audio_profile?.ambience_track || storyboard.ambient_sound || "";
  const ambienceTrack =
    rawTrack && rawTrack !== "none"
      ? rawTrack.endsWith(".wav")
        ? rawTrack
        : `${rawTrack}.wav`
      : "";
  const hasAmbient = Boolean(ambienceTrack) && storyboard.scenes.length > 0;

  // Dynamic volume ducking curve:
  // 0.11 when narrator is speaking, smoothly rising to 0.24 during breathing pauses,
  // with 15-frame fade-in and 30-frame fade-out.
  const duckingCurve = useMemo(() => {
    const total = Math.max(durationInFrames, 1);
    const curve = new Float32Array(total);
    const words = subtitles.words || [];
    let smoothed = 0.24;

    for (let f = 0; f < total; f++) {
      const ms = (f / fps) * 1000;
      let isSpeaking = false;
      for (let i = 0; i < words.length; i++) {
        const w = words[i];
        if (ms >= w.start_ms - 90 && ms <= w.end_ms + 90) {
          isSpeaking = true;
          break;
        }
      }
      const target = isSpeaking ? 0.11 : 0.24;
      smoothed = smoothed + 0.22 * (target - smoothed);

      const fadeIn = Math.min(1, f / 15);
      const fadeOut = Math.min(1, Math.max(0, (total - 1 - f) / 30));
      curve[f] = smoothed * fadeIn * fadeOut;
    }
    return curve;
  }, [durationInFrames, fps, subtitles.words]);

  return (
    <AbsoluteFill
      style={{
        backgroundColor: theme.isLight ? "#FAF8F5" : "#090B10",
        fontFamily: theme.fontFamily,
      }}
    >
      {storyboard.scenes.length > 0 && (
        <Audio src={staticFile("assets/voiceover.mp3")} volume={1.0} />
      )}
      {hasAmbient && (
        <Audio
          src={staticFile(`sfx/${ambienceTrack}`)}
          loop
          volume={(f) => {
            const idx = Math.min(Math.max(Math.round(f), 0), duckingCurve.length - 1);
            return duckingCurve[idx] ?? 0.14;
          }}
        />
      )}

      <Series>
        {storyboard.scenes.map((scene, idx) => (
          <Series.Sequence
            key={scene.id}
            durationInFrames={Math.max(scene.duration_frames, 30)}
          >
            <AbsoluteFill>
              {idx > 0 && (
                <Audio
                  src={staticFile(`sfx/${scene.sfx || "whoosh"}.wav`)}
                  volume={
                    storyboard.mode === "comic_story" || scene.scene_type === "comic_motion"
                      ? 0.2
                      : 0.42
                  }
                />
              )}
              {renderScene(scene, theme, storyboard, idx)}
              {/* Per-scene shape/pattern accent on non-character scenes */}
              {scene.pattern_variant && scene.scene_type !== "character_story" && (
                <PatternLayer
                  variant={scene.pattern_variant}
                  seed={scene.pattern_seed}
                  colors={[theme.accentColor, theme.secondaryAccent]}
                  opacity={0.14}
                />
              )}
              {scene.character_overlay && presenter && (
                <PresenterOverlay
                  member={presenter}
                  pose={scene.character_poses?.[presenter.id]}
                  accentColor={theme.accentColor}
                />
              )}
            </AbsoluteFill>
          </Series.Sequence>
        ))}
      </Series>

      <TopProgressBar theme={theme} />
      {storyboard.mode !== "storytelling" &&
        storyboard.mode !== "comic_story" &&
        !(storyboard.content_type === "tips" && !storyboard.brand_name) && (
        <BrandWatermark
          brandName={storyboard.brand_name || "etalase.online"}
          theme={theme}
          promoBadge={storyboard.promo_badge}
        />
      )}
      <KaraokeSubtitle words={subtitles.words || []} theme={theme} />
    </AbsoluteFill>
  );
};
