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

export const Scene1Hook: React.FC<{ subtitles: readonly SubtitleLine[] }> = ({
  subtitles,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const bgScale = interpolate(frame, [0, 612], [1.02, 1.15], {
    extrapolateRight: "clamp",
  });

  // Phase 1 (0..220): Big provocative editorial question over Wembley split Derby photo
  const titlePop = spring({ frame, fps, config: { damping: 15, stiffness: 120 } });
  const phase1Out = interpolate(frame, [200, 230], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Phase 2 (215..420): Data tape & real stadium archival cards
  const phase2In = interpolate(frame, [215, 240], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const phase2Out = interpolate(frame, [395, 422], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const simCount = Math.round(
    interpolate(frame, [235, 385], [0, 100000], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    })
  );
  const matchCount = Math.round(
    interpolate(frame, [225, 340], [0, 3929], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    })
  );

  // Phase 3 (415..612): Big kinetic 5.43% reveal
  const revSpring = spring({
    frame: Math.max(0, frame - 418),
    fps,
    config: { damping: 12, stiffness: 150, mass: 0.85 },
  });
  const pctVal = interpolate(frame, [418, 475], [0, 5.43], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill style={{ backgroundColor: PALETTE.ink, overflow: "hidden" }}>
      {/* Real Wembley Manchester Derby split-crowd photo */}
      <Img
        src={staticFile("assets/manchester_derby.jpg")}
        style={{
          position: "absolute",
          width: "100%",
          height: "100%",
          objectFit: "cover",
          transform: `scale(${bgScale})`,
          filter: "brightness(0.42) contrast(1.08) saturate(1.1)",
        }}
      />

      {/* Subtle split red/blue stadium atmosphere gradient */}
      <AbsoluteFill
        style={{
          background:
            "linear-gradient(105deg, rgba(108,171,221,0.34) 0%, rgba(14,19,24,0.68) 48%, rgba(214,40,40,0.36) 100%)",
        }}
      />

      {/* Phase 1: Provocative hook headline */}
      <AbsoluteFill
        style={{
          justifyContent: "center",
          alignItems: "center",
          opacity: phase1Out,
          transform: `scale(${0.92 + 0.08 * titlePop})`,
          paddingBottom: 70,
        }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 20,
            marginBottom: 24,
          }}
        >
          <span
            style={{
              backgroundColor: PALETTE.cityBlue,
              color: "#0C151F",
              fontFamily: FONT_SANS,
              fontSize: 26,
              fontWeight: 800,
              padding: "6px 20px",
              borderRadius: 4,
            }}
          >
            曼城
          </span>
          <span
            style={{
              color: PALETTE.gold,
              fontFamily: FONT_SERIF,
              fontSize: 34,
              fontWeight: 700,
            }}
          >
            VS
          </span>
          <span
            style={{
              backgroundColor: PALETTE.utdRed,
              color: "#FFF",
              fontFamily: FONT_SANS,
              fontSize: 26,
              fontWeight: 800,
              padding: "6px 20px",
              borderRadius: 4,
            }}
          >
            曼联
          </span>
        </div>

        <div
          style={{
            fontFamily: FONT_SERIF,
            fontSize: 108,
            fontWeight: 900,
            color: "#FAF6EE",
            textAlign: "center",
            lineHeight: 1.15,
            textShadow: "0 12px 40px rgba(0,0,0,0.65)",
            letterSpacing: "0.02em",
          }}
        >
          明年英冠，曼市德比？
        </div>

        <div
          style={{
            marginTop: 26,
            fontFamily: FONT_SANS,
            fontSize: 28,
            color: PALETTE.gold,
            backgroundColor: "rgba(14,19,24,0.72)",
            padding: "8px 26px",
            borderRadius: 999,
            border: "1.5px solid rgba(233,180,76,0.5)",
          }}
        >
          上一次同处次级联赛：1974–75 赛季（距今 52 年）
        </div>
      </AbsoluteFill>

      {/* Phase 2: Real archival stadium cards + live data counter */}
      {frame >= 210 && frame <= 430 && (
        <AbsoluteFill
          style={{
            opacity: phase2In * phase2Out,
            justifyContent: "center",
            alignItems: "center",
            paddingBottom: 60,
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 56 }}>
            <PhotoCard
              src="assets/etihad_crowd.jpg"
              caption="伊蒂哈德球场 · 2026年12月"
              width={440}
              height={280}
              rotate={-3}
              delay={220}
              accentColor={PALETTE.cityBlue}
            />

            <div
              style={{
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                gap: 24,
                minWidth: 460,
              }}
            >
              <div
                style={{
                  backgroundColor: "rgba(14,19,24,0.85)",
                  padding: "22px 36px",
                  borderRadius: 10,
                  borderLeft: `6px solid ${PALETTE.gold}`,
                  width: "100%",
                  textAlign: "center",
                }}
              >
                <div style={{ fontFamily: FONT_SANS, fontSize: 22, color: PALETTE.textLightMuted }}>
                  2016–2026 英超实测样本
                </div>
                <div
                  style={{
                    fontFamily: FONT_SANS,
                    fontSize: 68,
                    fontWeight: 900,
                    color: "#FAF6EE",
                    fontVariantNumeric: "tabular-nums",
                  }}
                >
                  {matchCount.toLocaleString()} 场
                </div>
              </div>

              <div
                style={{
                  backgroundColor: "rgba(14,19,24,0.85)",
                  padding: "22px 36px",
                  borderRadius: 10,
                  borderLeft: `6px solid ${PALETTE.utdRed}`,
                  width: "100%",
                  textAlign: "center",
                }}
              >
                <div style={{ fontFamily: FONT_SANS, fontSize: 22, color: PALETTE.textLightMuted }}>
                  全赛程 × 司法耦合蒙特卡洛仿真
                </div>
                <div
                  style={{
                    fontFamily: FONT_SANS,
                    fontSize: 68,
                    fontWeight: 900,
                    color: PALETTE.gold,
                    fontVariantNumeric: "tabular-nums",
                  }}
                >
                  {simCount.toLocaleString()} 次
                </div>
              </div>
            </div>

            <PhotoCard
              src="assets/old_trafford.jpg"
              caption="老特拉福德球场 · 2026年12月"
              width={440}
              height={280}
              rotate={3}
              delay={232}
              accentColor={PALETTE.utdRed}
            />
          </div>
        </AbsoluteFill>
      )}

      {/* Phase 3: Giant 5.43% editorial stamp reveal */}
      {frame >= 415 && (
        <AbsoluteFill
          style={{
            justifyContent: "center",
            alignItems: "center",
            paddingBottom: 60,
            opacity: revSpring,
            transform: `scale(${0.7 + 0.3 * revSpring})`,
          }}
        >
          <div
            style={{
              backgroundColor: "rgba(14, 19, 24, 0.88)",
              padding: "44px 86px",
              borderRadius: 14,
              border: `3px solid ${PALETTE.gold}`,
              boxShadow: "0 30px 80px rgba(0,0,0,0.65)",
              textAlign: "center",
            }}
          >
            <div
              style={{
                fontFamily: FONT_SANS,
                fontSize: 30,
                color: PALETTE.textLightMuted,
                marginBottom: 8,
              }}
            >
              2027–28 赛季英冠上演曼市德比
            </div>
            <div
              style={{
                fontFamily: FONT_SERIF,
                fontSize: 184,
                fontWeight: 900,
                color: PALETTE.gold,
                lineHeight: 1.05,
                fontVariantNumeric: "tabular-nums",
                textShadow: "0 8px 32px rgba(233,180,76,0.35)",
              }}
            >
              {pctVal.toFixed(2)}%
            </div>
            <div
              style={{
                marginTop: 14,
                fontFamily: FONT_SANS,
                fontSize: 34,
                fontWeight: 700,
                color: "#FAF6EE",
              }}
            >
              约等于 <span style={{ color: PALETTE.utdRed }}>1 / 18</span> —— 远不是天方夜谭
            </div>
          </div>
        </AbsoluteFill>
      )}

      {/* Crisp SFX hits synced to visual reveals */}
      <Sequence from={218} durationInFrames={25}>
        <Audio src={staticFile("audio/swish_soft.wav")} volume={0.45} />
      </Sequence>
      <Sequence from={418} durationInFrames={35}>
        <Audio src={staticFile("audio/low_impact.wav")} volume={0.75} />
      </Sequence>

      <SubtitleBar lines={subtitles} darkTheme />
      <SourceFootnote text="数据截面：2026年12月3日（英超第13轮赛毕） · 实测样本：Football-Data.co.uk" darkTheme />
    </AbsoluteFill>
  );
};
