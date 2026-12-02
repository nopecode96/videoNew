import { Config } from "@remotion/cli/config";
import { enableTailwind } from "@remotion/tailwind";

Config.setVideoImageFormat("jpeg");
Config.setOverwriteOutput(true);
Config.setCodec("h264");
// Optimal concurrency for Apple Silicon M1 (8-core CPU)
Config.setConcurrency(4);
Config.overrideWebpackConfig(enableTailwind);
