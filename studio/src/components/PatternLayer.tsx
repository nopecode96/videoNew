import React, { useMemo } from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { PatternVariant } from "../types/storyboard";

/**
 * PatternLayer: procedural SVG shapes & patterns (Rp 0, no assets).
 * Each scene receives a different `variant` + `seed` from content_filters.py,
 * so every scene in a video has its own shape language. Everything is
 * deterministic per frame (safe for Remotion's parallel rendering).
 */

function mulberry32(seed: number) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

interface Item {
  x: number;
  y: number;
  r: number;
  rot: number;
  sp: number;
  ph: number;
  c: number;
}

export interface PatternLayerProps {
  variant?: PatternVariant;
  seed?: number;
  colors: string[];
  opacity?: number;
}

export const PatternLayer: React.FC<PatternLayerProps> = ({
  variant = "dots_orbit",
  seed = 1,
  colors,
  opacity = 0.5,
}) => {
  const frame = useCurrentFrame();
  const { width: W, height: H } = useVideoConfig();
  const pal = colors.length ? colors : ["#F59E0B", "#38BDF8", "#F472B6"];

  const items = useMemo<Item[]>(() => {
    const rnd = mulberry32(seed);
    return Array.from({ length: 46 }, () => ({
      x: rnd() * W,
      y: rnd() * H,
      r: 6 + rnd() * 38,
      rot: rnd() * 360,
      sp: 0.4 + rnd() * 1.6,
      ph: rnd() * Math.PI * 2,
      c: Math.floor(rnd() * 3),
    }));
  }, [seed, W, H]);

  const col = (i: number) => pal[i % pal.length];
  const t = frame;
  let content: React.ReactNode = null;

  switch (variant) {
    case "dots_orbit":
      content = items.map((it, i) => {
        const a = it.ph + t * 0.012 * it.sp;
        return (
          <circle
            key={i}
            cx={it.x + Math.cos(a) * 40}
            cy={it.y + Math.sin(a) * 40}
            r={it.r * 0.45}
            fill={col(it.c)}
          />
        );
      });
      break;
    case "wave_bands":
      content = Array.from({ length: 7 }, (_, i) => {
        const y0 = (H / 7) * i + 60;
        const amp = 26 + i * 4;
        const ph = t * 0.04 + i;
        let d = `M 0 ${y0}`;
        for (let x = 0; x <= W; x += 60) {
          d += ` L ${x} ${y0 + Math.sin(x / 140 + ph) * amp}`;
        }
        return (
          <path key={i} d={d} fill="none" stroke={col(i)} strokeWidth={10 - i * 0.8} strokeLinecap="round" />
        );
      });
      break;
    case "triangle_rain":
      content = items.map((it, i) => {
        const y = ((it.y + t * 3 * it.sp) % (H + 120)) - 60;
        const s = it.r;
        return (
          <polygon
            key={i}
            points={`0,${-s} ${s * 0.87},${s / 2} ${-s * 0.87},${s / 2}`}
            transform={`translate(${it.x} ${y}) rotate(${it.rot + t * it.sp})`}
            fill={i % 3 === 0 ? "none" : col(it.c)}
            stroke={col(it.c)}
            strokeWidth={3}
          />
        );
      });
      break;
    case "halftone_burst": {
      const cx = items[0].x;
      const cy = items[0].y;
      const dots: React.ReactNode[] = [];
      const step = 54;
      for (let x = 0; x < W + step; x += step) {
        for (let y = 0; y < H + step; y += step) {
          const dist = Math.hypot(x - cx, y - cy);
          const wave = Math.sin(dist / 90 - t * 0.08);
          const r = Math.max(0, 4 + wave * 9 - dist / 260);
          if (r > 0.6) dots.push(<circle key={`${x}-${y}`} cx={x} cy={y} r={r} fill={col(Math.floor(dist / 300))} />);
        }
      }
      content = dots;
      break;
    }
    case "blob_drift":
      content = items.slice(0, 7).map((it, i) => {
        const k = t * 0.02 * it.sp + it.ph;
        const R = 120 + it.r * 4;
        const pts = Array.from({ length: 8 }, (_, j) => {
          const a = (j / 8) * Math.PI * 2;
          const rr = R * (0.78 + 0.22 * Math.sin(a * 3 + k + j));
          return [Math.cos(a) * rr, Math.sin(a) * rr];
        });
        let d = `M ${pts[0][0]} ${pts[0][1]}`;
        for (let j = 0; j < pts.length; j++) {
          const p1 = pts[(j + 1) % pts.length];
          const p0 = pts[j];
          d += ` Q ${p0[0] * 1.12} ${p0[1] * 1.12} ${(p0[0] + p1[0]) / 2} ${(p0[1] + p1[1]) / 2}`;
        }
        d += " Z";
        return (
          <path
            key={i}
            d={d}
            transform={`translate(${it.x + Math.sin(k) * 50} ${it.y + Math.cos(k) * 50})`}
            fill={col(i)}
            opacity={0.55}
          />
        );
      });
      break;
    case "confetti":
      content = items.map((it, i) => {
        const y = ((it.y + t * 4 * it.sp) % (H + 80)) - 40;
        const x = it.x + Math.sin(t / 14 + it.ph) * 30;
        return (
          <rect
            key={i}
            x={-it.r * 0.35}
            y={-it.r * 0.15}
            width={it.r * 0.7}
            height={it.r * 0.3}
            rx={3}
            transform={`translate(${x} ${y}) rotate(${it.rot + t * 6 * it.sp})`}
            fill={col(it.c)}
          />
        );
      });
      break;
    case "concentric_rings": {
      const cx = items[1].x;
      const cy = items[1].y;
      content = Array.from({ length: 12 }, (_, i) => {
        const r = ((i * 140 + t * 3) % 1700) + 20;
        return (
          <circle key={i} cx={cx} cy={cy} r={r} fill="none" stroke={col(i)} strokeWidth={8} strokeDasharray={i % 2 ? "24 18" : undefined} />
        );
      });
      break;
    }
    case "zigzag_stripes":
      content = Array.from({ length: 9 }, (_, i) => {
        const y0 = (H / 9) * i + ((t * 1.5) % (H / 9));
        let d = `M -40 ${y0}`;
        for (let x = 0, k = 0; x <= W + 80; x += 70, k++) d += ` L ${x} ${y0 + (k % 2 ? 34 : -34)}`;
        return <path key={i} d={d} fill="none" stroke={col(i)} strokeWidth={7} strokeLinejoin="round" />;
      });
      break;
    case "hex_grid": {
      const s = 70;
      const hexes: React.ReactNode[] = [];
      let n = 0;
      for (let row = 0; row * s * 1.5 < H + s; row++) {
        for (let c = 0; c * s * 1.73 < W + s; c++) {
          const x = c * s * 1.73 + (row % 2 ? s * 0.87 : 0);
          const y = row * s * 1.5;
          const pulse = 0.5 + 0.5 * Math.sin(t * 0.06 - (x + y) / 300);
          const pts = Array.from({ length: 6 }, (_, j) => {
            const a = (Math.PI / 3) * j + Math.PI / 6;
            return `${x + Math.cos(a) * s * 0.86},${y + Math.sin(a) * s * 0.86}`;
          }).join(" ");
          hexes.push(
            <polygon key={n++} points={pts} fill={pulse > 0.85 ? col(row + c) : "none"} stroke={col(row)} strokeWidth={2.5} opacity={0.35 + pulse * 0.5} />
          );
        }
      }
      content = hexes;
      break;
    }
    case "star_sparkle":
    default:
      content = items.map((it, i) => {
        const tw = 0.4 + 0.6 * Math.abs(Math.sin(t / (8 + it.sp * 6) + it.ph));
        const s = it.r * 0.7 * tw;
        return (
          <path
            key={i}
            d={`M 0 ${-s} Q 0 0 ${s} 0 Q 0 0 0 ${s} Q 0 0 ${-s} 0 Q 0 0 0 ${-s} Z`}
            transform={`translate(${it.x} ${it.y}) rotate(${it.rot})`}
            fill={col(it.c)}
            opacity={tw}
          />
        );
      });
  }

  return (
    <svg
      viewBox={`0 0 ${W} ${H}`}
      width={W}
      height={H}
      style={{ position: "absolute", inset: 0, opacity, pointerEvents: "none" }}
    >
      {content}
    </svg>
  );
};
