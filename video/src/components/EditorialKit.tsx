import React from "react";
import {
  AbsoluteFill,
  Img,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

export const PALETTE = {
  ink: "#0E1318",
  inkSoft: "#171F27",
  paper: "#F3ECE0",
  paperCard: "#FAF6EE",
  paperDark: "#E4DAC8",
  textDark: "#14191F",
  textMuted: "#55606E",
  textLight: "#F5F2EB",
  textLightMuted: "#AAB4C0",
  cityBlue: "#6CABDD",
  cityDeep: "#1C5A8E",
  utdRed: "#D62828",
  utdDeep: "#8E1218",
  gold: "#E9B44C",
  pitch: "#1D6B4E",
} as const;

export const FONT_SANS = '"Noto Sans CJK SC", "WenQuanYi Zen Hei", sans-serif';
export const FONT_SERIF = '"Noto Serif CJK SC", "Noto Sans CJK SC", serif';

export interface SubtitleLine {
  text: string;
  startFrame: number;
  endFrame: number;
}

/**
 * Clean Vibe知识大赏 bottom subtitle bar: crisp, high-contrast, never cluttered,
 * synced strictly to each narrated sentence's exact frame span.
 */
export const SubtitleBar: React.FC<{
  lines: readonly SubtitleLine[];
  darkTheme?: boolean;
}> = ({ lines, darkTheme = true }) => {
  const frame = useCurrentFrame();
  const active = lines.find((l) => frame >= l.startFrame - 2 && frame <= l.endFrame + 4);
  if (!active) return null;

  const localF = frame - active.startFrame;
  const opacity = interpolate(
    frame,
    [active.startFrame - 2, active.startFrame + 5, active.endFrame - 4, active.endFrame + 4],
    [0, 1, 1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );
  const ty = interpolate(localF, [0, 7], [10, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        position: "absolute",
        left: 0,
        right: 0,
        bottom: 44,
        display: "flex",
        justifyContent: "center",
        padding: "0 120px",
        pointerEvents: "none",
        zIndex: 50,
        opacity,
        transform: `translateY(${ty}px)`,
      }}
    >
      <div
        style={{
          backgroundColor: darkTheme ? "rgba(10, 14, 18, 0.84)" : "rgba(20, 25, 31, 0.88)",
          color: "#F8F6F0",
          fontFamily: FONT_SANS,
          fontSize: 33,
          fontWeight: 600,
          lineHeight: 1.42,
          letterSpacing: "0.02em",
          padding: "12px 28px",
          borderRadius: 10,
          textAlign: "center",
          maxWidth: 1480,
          boxShadow: "0 10px 30px rgba(0,0,0,0.35)",
          borderBottom: "3px solid rgba(233, 180, 76, 0.72)",
        }}
      >
        {active.text}
      </div>
    </div>
  );
};

/**
 * Authentic Vibe知识大赏 source attribution footnote in bottom-right corner.
 */
export const SourceFootnote: React.FC<{ text: string; darkTheme?: boolean }> = ({
  text,
  darkTheme = true,
}) => (
  <div
    style={{
      position: "absolute",
      right: 36,
      bottom: 14,
      fontFamily: FONT_SANS,
      fontSize: 16,
      color: darkTheme ? "rgba(220, 226, 234, 0.55)" : "rgba(40, 48, 58, 0.55)",
      letterSpacing: "0.02em",
      zIndex: 40,
    }}
  >
    {text}
  </div>
);

/**
 * Tactile newspaper / film-grain backdrop (lightweight SVG pattern, fast CPU render).
 */
export const EditorialBackdrop: React.FC<{
  theme?: "dark" | "paper" | "pitch";
}> = ({ theme = "dark" }) => {
  const bg =
    theme === "paper"
      ? `radial-gradient(circle at 30% 20%, #FAF5EC 0%, ${PALETTE.paper} 65%, #E7DEC9 100%)`
      : theme === "pitch"
      ? "radial-gradient(circle at 50% 45%, #163327 0%, #0D1E17 70%, #08120E 100%)"
      : `radial-gradient(circle at 50% 35%, #1A232D 0%, ${PALETTE.ink} 72%, #080B0E 100%)`;

  const gridStroke =
    theme === "paper" ? "rgba(20,25,31,0.045)" : "rgba(255,255,255,0.035)";

  return (
    <AbsoluteFill style={{ background: bg }}>
      <svg width="1920" height="1080" style={{ position: "absolute", inset: 0, opacity: 0.9 }}>
        <defs>
          <pattern id={`grid-${theme}`} width="64" height="64" patternUnits="userSpaceOnUse">
            <path d="M 64 0 L 0 0 0 64" fill="none" stroke={gridStroke} strokeWidth="1" />
          </pattern>
        </defs>
        <rect width="1920" height="1080" fill={`url(#grid-${theme})`} />
      </svg>
    </AbsoluteFill>
  );
};

/**
 * Archival newspaper/documentary photo card with organic tilt, paper border,
 * drop shadow, and smooth Ken Burns camera push-in.
 */
export const PhotoCard: React.FC<{
  src: string;
  caption?: string;
  width: number;
  height: number;
  rotate?: number;
  delay?: number;
  objectPosition?: string;
  accentColor?: string;
  style?: React.CSSProperties;
}> = ({
  src,
  caption,
  width,
  height,
  rotate = 0,
  delay = 0,
  objectPosition = "center 20%",
  accentColor,
  style,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = spring({
    frame: Math.max(0, frame - delay),
    fps,
    config: { damping: 16, stiffness: 130, mass: 0.9 },
  });
  const kenBurns = interpolate(frame - delay, [0, 320], [1.0, 1.09], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        width,
        backgroundColor: "#FAF6EE",
        padding: 10,
        paddingBottom: caption ? 42 : 10,
        borderRadius: 4,
        boxShadow: "0 22px 50px rgba(0,0,0,0.42)",
        transform: `scale(${0.86 + 0.14 * pop}) rotate(${rotate}deg) translateY(${(1 - pop) * 32}px)`,
        opacity: pop,
        position: "relative",
        borderTop: accentColor ? `5px solid ${accentColor}` : undefined,
        ...style,
      }}
    >
      <div style={{ width: "100%", height, overflow: "hidden", backgroundColor: "#14191F" }}>
        <Img
          src={staticFile(src)}
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
            objectPosition,
            transform: `scale(${kenBurns})`,
          }}
        />
      </div>
      {caption && (
        <div
          style={{
            position: "absolute",
            left: 14,
            right: 14,
            bottom: 9,
            fontFamily: FONT_SANS,
            fontSize: 18,
            fontWeight: 700,
            color: "#1B222C",
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
          }}
        >
          <span>{caption}</span>
        </div>
      )}
    </div>
  );
};
