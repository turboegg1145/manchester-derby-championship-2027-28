import React from "react";
import {
  AbsoluteFill,
  Audio,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import {
  EditorialBackdrop,
  FONT_SANS,
  FONT_SERIF,
  PALETTE,
  SourceFootnote,
  SubtitleBar,
  SubtitleLine,
} from "../components/EditorialKit";

export const Scene3Paradox: React.FC<{ subtitles: readonly SubtitleLine[] }> = ({
  subtitles,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const card1 = spring({ frame: Math.max(0, frame - 90), fps, config: { damping: 14, stiffness: 140 } });
  const card2 = spring({ frame: Math.max(0, frame - 165), fps, config: { damping: 14, stiffness: 140 } });
  const naive = spring({ frame: Math.max(0, frame - 245), fps, config: { damping: 13, stiffness: 150 } });
  const slashProgress = interpolate(frame, [385, 412], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const realTicket = spring({
    frame: Math.max(0, frame - 425),
    fps,
    config: { damping: 12, stiffness: 150 },
  });

  return (
    <AbsoluteFill>
      <EditorialBackdrop theme="paper" />

      {/* Top editorial headline on archival paper */}
      <div
        style={{
          position: "absolute",
          top: 56,
          left: 0,
          right: 0,
          textAlign: "center",
        }}
      >
        <div
          style={{
            fontFamily: FONT_SERIF,
            fontSize: 60,
            fontWeight: 900,
            color: PALETTE.textDark,
          }}
        >
          威廉希尔的“算术悖论”
        </div>
        <div
          style={{
            fontFamily: FONT_SANS,
            fontSize: 24,
            color: PALETTE.textMuted,
            marginTop: 6,
          }}
        >
          2026年11月30日真实开盘赔率拆解
        </div>
      </div>

      {/* Physical betting slip equation row */}
      <div
        style={{
          position: "absolute",
          top: 215,
          left: 90,
          right: 90,
          display: "flex",
          justifyContent: "center",
          alignItems: "center",
          gap: 34,
        }}
      >
        {/* Ticket 1: Man City 4/5 */}
        <div
          style={{
            width: 390,
            backgroundColor: "#FFFDF9",
            borderRadius: 8,
            padding: "28px 30px",
            boxShadow: "0 18px 40px rgba(20,25,31,0.15)",
            borderTop: `8px solid ${PALETTE.cityBlue}`,
            transform: `scale(${0.8 + 0.2 * card1}) rotate(-1.5deg)`,
            opacity: card1,
            textAlign: "center",
          }}
        >
          <div style={{ fontFamily: FONT_SANS, fontSize: 24, fontWeight: 700, color: PALETTE.cityDeep }}>
            曼城单边降级赔率
          </div>
          <div style={{ fontFamily: FONT_SERIF, fontSize: 84, fontWeight: 900, color: "#14191F", margin: "10px 0" }}>
            4 / 5
          </div>
          <div
            style={{
              display: "inline-block",
              backgroundColor: "rgba(108,171,221,0.22)",
              color: PALETTE.cityDeep,
              fontFamily: FONT_SANS,
              fontSize: 26,
              fontWeight: 800,
              padding: "6px 18px",
              borderRadius: 6,
            }}
          >
            隐含概率 55.6%
          </div>
        </div>

        {/* Multiply symbol */}
        <div
          style={{
            fontFamily: FONT_SANS,
            fontSize: 64,
            fontWeight: 900,
            color: PALETTE.textMuted,
            opacity: card2,
          }}
        >
          ×
        </div>

        {/* Ticket 2: Man United 5/1 */}
        <div
          style={{
            width: 390,
            backgroundColor: "#FFFDF9",
            borderRadius: 8,
            padding: "28px 30px",
            boxShadow: "0 18px 40px rgba(20,25,31,0.15)",
            borderTop: `8px solid ${PALETTE.utdRed}`,
            transform: `scale(${0.8 + 0.2 * card2}) rotate(1.3deg)`,
            opacity: card2,
            textAlign: "center",
          }}
        >
          <div style={{ fontFamily: FONT_SANS, fontSize: 24, fontWeight: 700, color: PALETTE.utdRed }}>
            曼联单边降级赔率
          </div>
          <div style={{ fontFamily: FONT_SERIF, fontSize: 84, fontWeight: 900, color: "#14191F", margin: "10px 0" }}>
            5 / 1
          </div>
          <div
            style={{
              display: "inline-block",
              backgroundColor: "rgba(214,40,40,0.14)",
              color: PALETTE.utdRed,
              fontFamily: FONT_SANS,
              fontSize: 26,
              fontWeight: 800,
              padding: "6px 18px",
              borderRadius: 6,
            }}
          >
            隐含概率 16.7%
          </div>
        </div>

        {/* Equals */}
        <div
          style={{
            fontFamily: FONT_SANS,
            fontSize: 64,
            fontWeight: 900,
            color: PALETTE.textMuted,
            opacity: naive,
          }}
        >
          =
        </div>

        {/* Naive Product (Crossed out dramatically!) */}
        <div
          style={{
            width: 410,
            backgroundColor: "#FFFDF9",
            borderRadius: 8,
            padding: "28px 30px",
            boxShadow: "0 18px 40px rgba(20,25,31,0.15)",
            border: "2.5px dashed #8B95A1",
            transform: `scale(${0.8 + 0.2 * naive})`,
            opacity: naive,
            textAlign: "center",
            position: "relative",
          }}
        >
          <div style={{ fontFamily: FONT_SANS, fontSize: 24, fontWeight: 700, color: PALETTE.textMuted }}>
            直觉独立相乘
          </div>
          <div style={{ fontFamily: FONT_SERIF, fontSize: 84, fontWeight: 900, color: "#2D3748", margin: "10px 0" }}>
            9.3%
          </div>
          <div style={{ fontFamily: FONT_SANS, fontSize: 24, fontWeight: 700, color: PALETTE.textMuted }}>
            约合 10 / 1 赔率？
          </div>

          {/* Animated Red Cross-Out X */}
          {slashProgress > 0 && (
            <svg
              width="410"
              height="240"
              style={{ position: "absolute", left: 0, top: 0, pointerEvents: "none" }}
            >
              <line
                x1="36"
                y1="28"
                x2={36 + 338 * Math.min(1, slashProgress * 2)}
                y2={28 + 184 * Math.min(1, slashProgress * 2)}
                stroke={PALETTE.utdRed}
                strokeWidth="12"
                strokeLinecap="round"
              />
              {slashProgress > 0.5 && (
                <line
                  x1="374"
                  y1="28"
                  x2={374 - 338 * Math.min(1, (slashProgress - 0.5) * 2)}
                  y2={28 + 184 * Math.min(1, (slashProgress - 0.5) * 2)}
                  stroke={PALETTE.utdRed}
                  strokeWidth="12"
                  strokeLinecap="round"
                />
              )}
            </svg>
          )}
        </div>
      </div>

      {/* Bottom Real William Hill 40/1 Archival Slip */}
      <div
        style={{
          position: "absolute",
          top: 565,
          left: 0,
          right: 0,
          display: "flex",
          justifyContent: "center",
          opacity: realTicket,
          transform: `translateY(${(1 - realTicket) * 60}px) scale(${0.9 + 0.1 * realTicket})`,
        }}
      >
        <div
          style={{
            width: 1120,
            backgroundColor: "#14191F",
            color: "#FAF6EE",
            borderRadius: 12,
            padding: "32px 54px",
            boxShadow: "0 26px 65px rgba(20,25,31,0.34)",
            borderLeft: `10px solid ${PALETTE.gold}`,
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
          }}
        >
          <div>
            <div style={{ fontFamily: FONT_SANS, fontSize: 22, color: PALETTE.gold, fontWeight: 700 }}>
              WILLIAM HILL 实盘特设盘口 · 双曼2026-27同时降入英冠
            </div>
            <div style={{ fontFamily: FONT_SERIF, fontSize: 38, fontWeight: 900, marginTop: 8 }}>
              为什么比直接相乘砍掉了近四分之三？
            </div>
            <div style={{ fontFamily: FONT_SANS, fontSize: 22, color: PALETTE.textLightMuted, marginTop: 8 }}>
              背后藏着三层反直觉的真实机制：xG 均值回归 · 法庭停时拖延 · 三名额挤出效应
            </div>
          </div>

          <div style={{ textAlign: "right", minWidth: 270 }}>
            <div
              style={{
                fontFamily: FONT_SERIF,
                fontSize: 96,
                fontWeight: 900,
                color: PALETTE.gold,
                lineHeight: 1.0,
              }}
            >
              40 / 1
            </div>
            <div style={{ fontFamily: FONT_SANS, fontSize: 26, fontWeight: 700, color: "#FAF6EE", marginTop: 6 }}>
              仅 2.44% 隐含概率
            </div>
          </div>
        </div>
      </div>

      {/* Synced SFX */}
      <Sequence from={90} durationInFrames={18}>
        <Audio src={staticFile("audio/pulse_tap.wav")} volume={0.55} />
      </Sequence>
      <Sequence from={165} durationInFrames={18}>
        <Audio src={staticFile("audio/pulse_tap.wav")} volume={0.55} />
      </Sequence>
      <Sequence from={385} durationInFrames={22}>
        <Audio src={staticFile("audio/swish_soft.wav")} volume={0.7} />
      </Sequence>
      <Sequence from={425} durationInFrames={35}>
        <Audio src={staticFile("audio/low_impact.wav")} volume={0.8} />
      </Sequence>

      <SubtitleBar lines={subtitles} darkTheme={false} />
      <SourceFootnote text="来源：William Hill News (2026.11.30) · Oddschecker 英超降级盘口" darkTheme={false} />
    </AbsoluteFill>
  );
};
