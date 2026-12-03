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
  SourceFootnote,
  SubtitleBar,
  SubtitleLine,
} from "../components/EditorialKit";

export const Scene5Courtroom: React.FC<{ subtitles: readonly SubtitleLine[] }> = ({
  subtitles,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const bgScale = interpolate(frame, [0, 932], [1.0, 1.1], {
    extrapolateRight: "clamp",
  });

  // 4 sequential legal stage bars racing against the June 10, 2027 (189 days) red wall
  // Scale: 0..280 days maps to 0..1460px; 189 days = 986px from track left
  const trackW = 1460;
  const maxDays = 280;
  const pxPerDay = trackW / maxDays;
  const wallX = 189 * pxPerDay; // ~985px

  const s1 = interpolate(frame, [55, 130], [0, 50.4], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const s2 = interpolate(frame, [135, 210], [0, 57.8], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const s3 = interpolate(frame, [215, 285], [0, 50.0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const s4 = interpolate(frame, [295, 385], [0, 96.0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  const spilloverPop = spring({
    frame: Math.max(0, frame - 395),
    fps,
    config: { damping: 12, stiffness: 150 },
  });

  const forkIn = spring({
    frame: Math.max(0, frame - 605),
    fps,
    config: { damping: 14, stiffness: 130 },
  });

  const stages = [
    { label: "上诉裁决", days: s1, max: 50.4, color: PALETTE.cityBlue, offset: 0 },
    { label: "量刑听证", days: s2, max: 57.8, color: "#4D8EC4", offset: 50.4 },
    { label: "量刑再上诉", days: s3, max: 50.0, color: PALETTE.gold, offset: 108.2 },
    { label: "高等法院第68条暂缓", days: s4, max: 96.0, color: PALETTE.utdRed, offset: 158.2 },
  ];

  return (
    <AbsoluteFill style={{ backgroundColor: PALETTE.ink, overflow: "hidden" }}>
      {/* Real Royal Courts of Justice, London photograph */}
      <Img
        src={staticFile("assets/royal_courts.jpg")}
        style={{
          position: "absolute",
          width: "100%",
          height: "100%",
          objectFit: "cover",
          transform: `scale(${bgScale})`,
          filter: "grayscale(0.65) brightness(0.28) contrast(1.12)",
        }}
      />

      <AbsoluteFill style={{ padding: "54px 96px" }}>
        <div style={{ fontFamily: FONT_SERIF, fontSize: 54, fontWeight: 900, color: "#FAF6EE" }}>
          伦敦法庭的“拖字诀”与赛季截止墙
        </div>
        <div style={{ fontFamily: FONT_SANS, fontSize: 23, color: PALETTE.textLightMuted, marginTop: 6 }}>
          从 2026年12月3日 到 2027年6月10日联赛席位注册截止，满打满算只有 189 天
        </div>

        {/* Animated Phase-Type Legal Timeline Racing Against the Red Cutoff Wall */}
        <div
          style={{
            marginTop: 34,
            backgroundColor: "rgba(14, 19, 24, 0.86)",
            borderRadius: 12,
            padding: "30px 44px 36px",
            border: "1.5px solid rgba(255,255,255,0.12)",
            position: "relative",
          }}
        >
          {/* Calendar month ticks */}
          <div
            style={{
              position: "relative",
              height: 30,
              marginBottom: 14,
              fontFamily: FONT_SANS,
              fontSize: 18,
              color: PALETTE.textLightMuted,
            }}
          >
            {[
              { lbl: "2026.12", d: 0 },
              { lbl: "2027.01 宣判", d: 51 },
              { lbl: "2027.03", d: 100 },
              { lbl: "2027.05", d: 156 },
              { lbl: "06.10 截止墙", d: 189 },
              { lbl: "2027.08 下季开赛", d: 252 },
            ].map((m) => (
              <span
                key={m.lbl}
                style={{
                  position: "absolute",
                  left: m.d === 189 ? m.d * pxPerDay + 8 : m.d * pxPerDay,
                  color: m.d === 189 ? PALETTE.utdRed : PALETTE.textLightMuted,
                  fontWeight: m.d === 189 ? 900 : 500,
                }}
              >
                {m.lbl}
              </span>
            ))}
          </div>

          {/* Track bar container */}
          <div
            style={{
              position: "relative",
              width: trackW,
              height: 92,
              backgroundColor: "rgba(255,255,255,0.06)",
              borderRadius: 8,
            }}
          >
            {stages.map((st) => (
              <div
                key={st.label}
                style={{
                  position: "absolute",
                  left: st.offset * pxPerDay,
                  top: 14,
                  width: Math.max(0, st.days * pxPerDay - 4),
                  height: 64,
                  backgroundColor: st.color,
                  borderRadius: 6,
                  display: "flex",
                  flexDirection: "column",
                  justifyContent: "center",
                  alignItems: "center",
                  overflow: "hidden",
                  color: st.color === PALETTE.gold || st.color === PALETTE.cityBlue ? "#10161D" : "#FFF",
                  fontFamily: FONT_SANS,
                  fontWeight: 800,
                  fontSize: 19,
                  whiteSpace: "nowrap",
                }}
              >
                {st.days > 18 && (
                  <>
                    <span>{st.label}</span>
                    <span style={{ fontSize: 15, opacity: 0.88 }}>~{Math.round(st.days)}天</span>
                  </>
                )}
              </div>
            ))}

            {/* Glowing Red Cutoff Wall at 189 Days */}
            <div
              style={{
                position: "absolute",
                left: wallX,
                top: -22,
                bottom: -22,
                width: 5,
                backgroundColor: PALETTE.utdRed,
                boxShadow: "0 0 24px rgba(214,40,40,0.95)",
              }}
            />
          </div>

          {/* Spillover Alert Badge */}
          <div
            style={{
              marginTop: 26,
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              opacity: spilloverPop,
              transform: `translateY(${(1 - spilloverPop) * 16}px)`,
            }}
          >
            <div style={{ fontFamily: FONT_SANS, fontSize: 24, color: "#FAF6EE" }}>
              基准情景下，只要律师团触发高院暂缓：总耗时轻松冲破 <b style={{ color: PALETTE.utdRed }}>250 天</b>
            </div>
            <div
              style={{
                backgroundColor: "rgba(214,40,40,0.22)",
                border: `2px solid ${PALETTE.utdRed}`,
                color: "#FFD1D6",
                fontFamily: FONT_SANS,
                fontSize: 24,
                fontWeight: 800,
                padding: "8px 22px",
                borderRadius: 8,
              }}
            >
              36.0% 概率拖延至 2027–28 赛季生效 → 明年无德比
            </div>
          </div>
        </div>

        {/* Bottom Panel: Rule B.6 Expulsion -> EFL Championship vs League Two Fork */}
        <div
          style={{
            marginTop: 28,
            opacity: forkIn,
            transform: `translateY(${(1 - forkIn) * 36}px)`,
            display: "flex",
            alignItems: "center",
            gap: 28,
          }}
        >
          <div
            style={{
              width: 470,
              backgroundColor: PALETTE.paperCard,
              color: PALETTE.textDark,
              borderRadius: 10,
              padding: "24px 28px",
              borderLeft: `8px solid ${PALETTE.gold}`,
              boxShadow: "0 18px 40px rgba(0,0,0,0.45)",
            }}
          >
            <div style={{ fontFamily: FONT_SANS, fontSize: 18, fontWeight: 700, color: PALETTE.textMuted }}>
              英超规则 B.6 · 会员驱逐条款
            </div>
            <div style={{ fontFamily: FONT_SERIF, fontSize: 29, fontWeight: 900, marginTop: 8 }}>
              就算 15/20 队投票驱逐曼城…
            </div>
            <div style={{ fontFamily: FONT_SANS, fontSize: 20, color: "#36404A", marginTop: 8, lineHeight: 1.45 }}>
              英超与 EFL 是两套独立机构，英超无权直接把球队“塞进”英冠！
            </div>
          </div>

          <div style={{ fontSize: 48, color: PALETTE.gold, fontWeight: 900 }}>➜</div>

          <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 16 }}>
            <div
              style={{
                backgroundColor: "rgba(29, 107, 78, 0.28)",
                border: `2px solid ${PALETTE.pitch}`,
                borderRadius: 10,
                padding: "16px 26px",
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                fontFamily: FONT_SANS,
                color: "#FAF6EE",
              }}
            >
              <div>
                <div style={{ fontSize: 25, fontWeight: 800 }}>路径 A：EFL 72 家俱乐部多数特批直入英冠</div>
                <div style={{ fontSize: 18, color: "#BCE3D4", marginTop: 3 }}>商业转播收益巨大，可促成英冠曼市德比</div>
              </div>
              <div style={{ fontSize: 40, fontWeight: 900, color: "#5CE0B3" }}>65%</div>
            </div>

            <div
              style={{
                backgroundColor: "rgba(214, 40, 40, 0.22)",
                border: `2px solid ${PALETTE.utdRed}`,
                borderRadius: 10,
                padding: "16px 26px",
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                fontFamily: FONT_SANS,
                color: "#FAF6EE",
              }}
            >
              <div>
                <div style={{ fontSize: 25, fontWeight: 800 }}>路径 B：按 EFL 默认章程从第四级别英乙起步</div>
                <div style={{ fontSize: 18, color: "#F7C2C7", marginTop: 3 }}>直接跳过英冠——就算曼联降级，明年照样碰不上！</div>
              </div>
              <div style={{ fontSize: 40, fontWeight: 900, color: PALETTE.utdRed }}>35%</div>
            </div>
          </div>
        </div>
      </AbsoluteFill>

      <Sequence from={370} durationInFrames={35}>
        <Audio src={staticFile("audio/low_impact.wav")} volume={0.7} />
      </Sequence>
      <Sequence from={605} durationInFrames={22}>
        <Audio src={staticFile("audio/swish_soft.wav")} volume={0.6} />
      </Sequence>

      <SubtitleBar lines={subtitles} darkTheme />
      <SourceFootnote text="来源：Premier League Handbook (Rule W.64 / B.6) · 英国《1996年仲裁法》第68条 · EFL 准入章程" darkTheme />
    </AbsoluteFill>
  );
};
