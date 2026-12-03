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
import { SUMMARY_METRICS } from "../data/realData";
import {
  EditorialBackdrop,
  FONT_SANS,
  FONT_SERIF,
  PALETTE,
  PhotoCard,
  SourceFootnote,
  SubtitleBar,
  SubtitleLine,
} from "../components/EditorialKit";

export const Scene7Results: React.FC<{ subtitles: readonly SubtitleLine[] }> = ({
  subtitles,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Part A (0..480): Scenario probability towers vs William Hill 40/1
  const partAOut = interpolate(frame, [455, 485], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Part B (480..937): 1.2M Second-order Sobol variance shock — Pochettino = 68.5%!
  const partBIn = interpolate(frame, [480, 510], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const bars = [
    { label: "保守情景", sub: "司法拖延 / 分期扣分", val: SUMMARY_METRICS.conservativeDerby, color: PALETTE.pitch, delay: 40 },
    { label: "威廉希尔 40/1", sub: "11月30日真实盘口", val: SUMMARY_METRICS.williamHillImplied, color: PALETTE.gold, delay: 95 },
    { label: "基准情景", sub: "HMDS-JRLM 核心估值", val: SUMMARY_METRICS.baselineDerby, color: PALETTE.utdRed, delay: 150, hero: true },
    { label: "严厉情景", sub: "快速单季重扣 / 驱逐", val: SUMMARY_METRICS.aggressiveDerby, color: PALETTE.cityBlue, delay: 215 },
  ];

  return (
    <AbsoluteFill>
      <EditorialBackdrop theme="paper" />

      {/* PART A: 100,000-Simulation Scenario Towers */}
      {frame < 495 && (
        <AbsoluteFill style={{ opacity: partAOut, padding: "54px 96px" }}>
          <div style={{ fontFamily: FONT_SERIF, fontSize: 54, fontWeight: 900, color: PALETTE.textDark }}>
            十万次全赛程耦合仿真：最终概率全景
          </div>
          <div style={{ fontFamily: FONT_SANS, fontSize: 24, color: PALETTE.textMuted, marginTop: 6 }}>
            90% 二阶贝叶斯认知可信区间：[3.06%, 8.99%] · 9 赛季 2,250 场历史回测降级 AUC = 0.940
          </div>

          <div
            style={{
              marginTop: 52,
              height: 540,
              backgroundColor: "#FFFDF9",
              borderRadius: 12,
              border: "1.5px solid #DED4C0",
              padding: "46px 76px 38px",
              boxShadow: "0 20px 48px rgba(20,25,31,0.12)",
              display: "flex",
              alignItems: "flex-end",
              justifyContent: "space-around",
            }}
          >
            {bars.map((b) => {
              const p = spring({
                frame: Math.max(0, frame - b.delay),
                fps,
                config: { damping: 14, stiffness: 120 },
              });
              const h = (b.val / 10.0) * 355 * p;
              return (
                <div
                  key={b.label}
                  style={{
                    display: "flex",
                    flexDirection: "column",
                    alignItems: "center",
                    width: 280,
                  }}
                >
                  <div
                    style={{
                      fontFamily: FONT_SERIF,
                      fontSize: b.hero ? 58 : 44,
                      fontWeight: 900,
                      color: b.color,
                      marginBottom: 10,
                      opacity: p,
                    }}
                  >
                    {b.val.toFixed(2)}%
                  </div>
                  <div
                    style={{
                      width: b.hero ? 190 : 155,
                      height: Math.max(8, h),
                      backgroundColor: b.color,
                      borderRadius: "10px 10px 0 0",
                      boxShadow: b.hero ? "0 16px 38px rgba(214,40,40,0.34)" : "0 10px 24px rgba(0,0,0,0.12)",
                      border: b.hero ? "3px solid #14191F" : undefined,
                    }}
                  />
                  <div
                    style={{
                      marginTop: 16,
                      fontFamily: FONT_SANS,
                      fontSize: b.hero ? 28 : 24,
                      fontWeight: 900,
                      color: PALETTE.textDark,
                    }}
                  >
                    {b.label}
                  </div>
                  <div
                    style={{
                      fontFamily: FONT_SANS,
                      fontSize: 18,
                      color: PALETTE.textMuted,
                      marginTop: 4,
                    }}
                  >
                    {b.sub}
                  </div>
                </div>
              );
            })}
          </div>
        </AbsoluteFill>
      )}

      {/* PART B: THE BIG TWIST — POCHETTINO DRIVES 68.5% OF TOTAL VARIANCE! */}
      {frame >= 475 && (
        <AbsoluteFill style={{ opacity: partBIn, padding: "54px 86px" }}>
          <div style={{ fontFamily: FONT_SERIF, fontSize: 52, fontWeight: 900, color: PALETTE.textDark }}>
            最大的意外：真正决定命运的人，不在法庭
          </div>
          <div style={{ fontFamily: FONT_SANS, fontSize: 23, color: PALETTE.textMuted, marginTop: 6 }}>
            120 万条二阶贝叶斯蒙特卡洛轨迹 · 一阶 Sobol 方差贡献拆解（线性解释度 95.2%）
          </div>

          <div style={{ display: "flex", gap: 48, marginTop: 38, alignItems: "center" }}>
            <PhotoCard
              src="assets/pochettino.jpg"
              caption="毛里西奥·波切蒂诺 · 独占 68.5% 悬念"
              width={450}
              height={520}
              rotate={-1.6}
              delay={500}
              objectPosition="center 14%"
              accentColor={PALETTE.utdRed}
            />

            <div
              style={{
                flex: 1,
                backgroundColor: "#FFFDF9",
                borderRadius: 12,
                padding: "34px 40px",
                border: "1.5px solid #DED4C0",
                boxShadow: "0 20px 46px rgba(20,25,31,0.12)",
              }}
            >
              <div style={{ fontFamily: FONT_SERIF, fontSize: 32, fontWeight: 900, color: PALETTE.textDark, marginBottom: 26 }}>
                谁左右了英冠曼市德比的最终概率？
              </div>

              {SUMMARY_METRICS.sobol.map((item, idx) => {
                const barP = spring({
                  frame: Math.max(0, frame - (535 + idx * 24)),
                  fps,
                  config: { damping: 14, stiffness: 115 },
                });
                const isTop = idx === 0;
                return (
                  <div key={item.name} style={{ marginBottom: idx < 4 ? 22 : 0 }}>
                    <div
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "baseline",
                        marginBottom: 7,
                        fontFamily: FONT_SANS,
                      }}
                    >
                      <span
                        style={{
                          fontSize: isTop ? 27 : 22,
                          fontWeight: isTop ? 900 : 700,
                          color: isTop ? PALETTE.utdRed : "#2A333E",
                        }}
                      >
                        {item.name}
                      </span>
                      <span
                        style={{
                          fontSize: isTop ? 36 : 24,
                          fontWeight: 900,
                          color: item.color,
                          fontVariantNumeric: "tabular-nums",
                        }}
                      >
                        {item.pct.toFixed(1)}%
                      </span>
                    </div>
                    <div
                      style={{
                        width: "100%",
                        height: isTop ? 34 : 22,
                        backgroundColor: "#EAE2D2",
                        borderRadius: 8,
                        overflow: "hidden",
                      }}
                    >
                      <div
                        style={{
                          width: `${(item.pct / 74) * 100 * barP}%`,
                          height: "100%",
                          backgroundColor: item.color,
                          borderRadius: 8,
                        }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </AbsoluteFill>
      )}

      <Sequence from={150} durationInFrames={30}>
        <Audio src={staticFile("audio/pulse_tap.wav")} volume={0.65} />
      </Sequence>
      <Sequence from={535} durationInFrames={35}>
        <Audio src={staticFile("audio/low_impact.wav")} volume={0.8} />
      </Sequence>

      <SubtitleBar lines={subtitles} darkTheme={false} />
      <SourceFootnote text="来源：HMDS-JRLM 基准 100,000 次仿真及 120×10,000 二阶贝叶斯 Sobol 方差分解" darkTheme={false} />
    </AbsoluteFill>
  );
};
