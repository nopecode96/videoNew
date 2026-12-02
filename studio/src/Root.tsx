import "./index.css";
import React from "react";
import { CalculateMetadataFunction, Composition, staticFile } from "remotion";
import { MainVideo, MainVideoProps } from "./MainVideo";
import { StoryboardData, SubtitlesData } from "./types/storyboard";

const FALLBACK_STORYBOARD: StoryboardData = {
  title: "Faceless Video Factory v2",
  source_url: "",
  brand_name: "etalase.online",
  format: "tiktok",
  fps: 30,
  width: 1080,
  height: 1920,
  total_duration_frames: 180,
  has_mockup: false,
  has_product_cutout: false,
  scenes: [
    {
      id: "scene_01",
      scene_type: "kinetic_hook",
      narration: "Jalankan pipeline Python untuk mengisi konten video.",
      headline: "Faceless Video Factory v2",
      subheadline: "Universal Multi-Format & Multi-Niche Video Engine",
      bullets: ["TikTok 9:16", "YouTube 16:9"],
      theme_color: "#F59E0B",
      duration_frames: 180,
      start_frame: 0,
    },
  ],
};

const FALLBACK_SUBTITLES: SubtitlesData = {
  voice: "id-ID-ArdiNeural",
  rate: "+8%",
  fps: 30,
  total_duration_ms: 6000,
  words: [],
};

const calculateMetadata: CalculateMetadataFunction<MainVideoProps> = async ({
  props,
}) => {
  try {
    const [sbRes, subRes] = await Promise.all([
      fetch(staticFile("data/storyboard.json")),
      fetch(staticFile("data/subtitles.json")),
    ]);

    if (!sbRes.ok) {
      return {
        durationInFrames: props.storyboard.total_duration_frames || 180,
        fps: 30,
        width: 1080,
        height: 1920,
        props,
      };
    }

    const storyboard: StoryboardData = await sbRes.json();
    const subtitles: SubtitlesData = subRes.ok
      ? await subRes.json()
      : FALLBACK_SUBTITLES;

    const totalFrames = Math.max(
      storyboard.total_duration_frames ||
        storyboard.scenes.reduce((acc, s) => acc + (s.duration_frames || 90), 0),
      30
    );

    const isYouTube = storyboard.format === "youtube";
    const width = storyboard.width || (isYouTube ? 1920 : 1080);
    const height = storyboard.height || (isYouTube ? 1080 : 1920);

    return {
      durationInFrames: totalFrames,
      fps: storyboard.fps || 30,
      width,
      height,
      props: {
        storyboard,
        subtitles,
      },
    };
  } catch {
    return {
      durationInFrames: 180,
      fps: 30,
      width: 1080,
      height: 1920,
      props,
    };
  }
};

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="MainVideo"
      component={MainVideo}
      durationInFrames={180}
      fps={30}
      width={1080}
      height={1920}
      defaultProps={{
        storyboard: FALLBACK_STORYBOARD,
        subtitles: FALLBACK_SUBTITLES,
      }}
      calculateMetadata={calculateMetadata}
    />
  );
};
