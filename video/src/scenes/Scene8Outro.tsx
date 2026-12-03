import React from "react";
import {
  AbsoluteFill,
  Audio,
  Img,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import {
  FONT_SANS,
  FONT_SERIF,
  PALETTE,
  PhotoCard,
  SourceFootnote,
  SubtitleBar,
  SubtitleLine,
} from "../components/EditorialKit";

export const Scene8Outro: React.FC<{ subtitles: readonly SubtitleLine[] }> = ({
  subtitles,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const bgScale = interpolate(frame, [0, 589], [1.02, 1.12], {
    extrapolateRight: "clamp",
  });

  // Spinning golden clock hands (playful Made in Heaven wink!)
  const clockAngle = interpolate(frame, [0, 210], [0, 960], {
    extrapolateRight: "clamp",
  });
  const part1Out = interpolate(frame, [195, 225], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const finalIn = spring({
    frame: Math.max(0, frame - 220),
    fps,
    config: { damping: 14, stiffness: 120 },
  });

  const milestones = [
    { date: "2027.01.23", title: "曼城上诉宣判", color: PALETTE.cityBlue },
    { date: "2027.02.01", title: "英超冬窗关闭", color: PALETTE.gold },
    { date: "2027.03.20", title: "伊蒂哈德曼市德比", color: PALETTE.utdRed },
    { date: "2027.05.30", title: "英超收官日开奖", color: "#5CE0B3" },
  ];

  return (
    <AbsoluteFill style={{ backgroundColor: PALETTE.ink, overflow: "hidden" }}>
      {/* Packed EFL Championship Play-off Final real stadium photo */}
      <Img
        src={staticFile("assets/championship.jpg")}
        style={{
          position: "absolute",
          width: "100%",
          height: "100%",
          objectFit: "cover",
          transform: `scale(${bgScale})`,
          filter: "brightness(0.32) contrast(1.08)",
        }}
      />

      {/* Part 1 (0..220): Spinning clock + Pucci joke */}
      {frame < 230 && (
        <AbsoluteFill
          style={{
            opacity: part1Out,
            justifyContent: "center",
            alignItems: "center",
            paddingBottom: 60,
          }}
        >
          <svg width="210" height="210" viewBox="0 0 210 210" style={{ marginBottom: 24 }}>
            <circle cx="105" cy="105" r="92" fill="rgba(14,19,24,0.8)" stroke={PALETTE.gold} strokeWidth="6" />
            {Array.from({ length: 12 }, (_, i) => {
              const a = (i * 30 * Math.PI) / 180;
              return (
                <line
                  key={i}
                  x1={105 + 74 * Math.sin(a)}
                  y1={105 - 74 * Math.cos(a)}
                  x2={105 + 84 * Math.sin(a)}
                  y2={105 - 84 * Math.cos(a)}
                  stroke={PALETTE.gold}
                  strokeWidth="4"
                />
              );
            })}
            {/* Fast spinning hour/minute hands */}
            <line
              x1="105"
              y1="105"
              x2="105"
              y2="34"
              stroke="#FAF6EE"
              strokeWidth="5"
              strokeLinecap="round"
              transform={`rotate(${clockAngle} 105 105)`}
            />
            <line
              x1="105"
              y1="105"
              x2="105"
              y2="52"
              stroke={PALETTE.utdRed}
              strokeWidth="7"
              strokeLinecap="round"
              transform={`rotate(${clockAngle / 4} 105 105)`}
            />
            <circle cx="105" cy="105" r="7" fill={PALETTE.gold} />
          </svg>

          <div
            style={{
              fontFamily: FONT_SERIF,
              fontSize: 64,
              fontWeight: 900,
              color: "#FAF6EE",
              textShadow: "0 10px 30px rgba(0,0,0,0.65)",
            }}
          >
            开不了“天堂制造”，那就一起等现实开奖
          </div>
        </AbsoluteFill>
      )}

      {/* Part 2 (220..589): Haaland vs Bruno cards + 2027 watch milestones + 5.43% closing */}
      {frame >= 218 && (
        <AbsoluteFill
          style={{
            opacity: finalIn,
            justifyContent: "center",
            alignItems: "center",
            padding: "48px 86px 120px",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 54 }}>
            <PhotoCard
              src="assets/haaland.jpg"
              caption="曼城 · 法庭见分晓"
              width={320}
              height={360}
              rotate={-3}
              delay={230}
              objectPosition="center 12%"
              accentColor={PALETTE.cityBlue}
            />

            <div style={{ textAlign: "center", maxWidth: 880 }}>
              <div
                style={{
                  fontFamily: FONT_SERIF,
                  fontSize: 132,
                  fontWeight: 900,
                  color: PALETTE.gold,
                  lineHeight: 1.0,
                  textShadow: "0 12px 40px rgba(0,0,0,0.65)",
                }}
              >
                5.43%
              </div>
              <div
                style={{
                  fontFamily: FONT_SERIF,
                  fontSize: 44,
                  fontWeight: 900,
                  color: "#FAF6EE",
                  marginTop: 12,
                }}
              >
                2027–28 英冠曼市德比 · 备好瓜子等开奖
              </div>

              {/* 4 Key 2027 Date Milestones */}
              <div
                style={{
                  display: "grid",
                  gridTemplateColumns: "1fr 1fr",
                  gap: 16,
                  marginTop: 34,
                }}
              >
                {milestones.map((m, idx) => {
                  const mp = spring({
                    frame: Math.max(0, frame - (265 + idx * 18)),
                    fps,
                    config: { damping: 14, stiffness: 130 },
                  });
                  return (
                    <div
                      key={m.date}
                      style={{
                        backgroundColor: "rgba(14,19,24,0.86)",
                        borderLeft: `6px solid ${m.color}`,
                        borderRadius: 8,
                        padding: "14px 22px",
                        textAlign: "left",
                        opacity: mp,
                        transform: `translateY(${(1 - mp) * 20}px)`,
                      }}
                    >
                      <div style={{ fontFamily: FONT_SANS, fontSize: 20, fontWeight: 800, color: m.color }}>
                        {m.date}
                      </div>
                      <div style={{ fontFamily: FONT_SANS, fontSize: 24, fontWeight: 700, color: "#FAF6EE", marginTop: 2 }}>
                        {m.title}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            <PhotoCard
              src="assets/bruno.jpg"
              caption="曼联 · 球场见真章"
              width={320}
              height={360}
              rotate={3}
              delay={242}
              objectPosition="center 12%"
              accentColor={PALETTE.utdRed}
            />
          </div>
        </AbsoluteFill>
      )}

      <Sequence from={225} durationInFrames={30}>
        <Audio src={staticFile("audio/low_impact.wav")} volume={0.75} />
      </Sequence>

      <SubtitleBar lines={subtitles} darkTheme />
      <SourceFootnote text="完整 17 页 HMDS-JRLM 论文与开源仿真代码已同步发布 · 配乐：We Never (开智小曲)" darkTheme />
    </AbsoluteFill>
  );
};
