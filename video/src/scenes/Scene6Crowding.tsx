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
import { DEDUCTION_CURVE } from "../data/realData";
import {
  EditorialBackdrop,
  FONT_SANS,
  FONT_SERIF,
  PALETTE,
  SourceFootnote,
  SubtitleBar,
  SubtitleLine,
} from "../components/EditorialKit";

export const Scene6Crowding: React.FC<{ subtitles: readonly SubtitleLine[] }> = ({
  subtitles,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // PART A (0..645): Physical 3 Relegation Chairs -> Man City -60pt boulder SMASHES into Seat #20!
  const partAOut = interpolate(frame, [620, 650], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const smashSpring = spring({
    frame: Math.max(0, frame - 220),
    fps,
    config: { damping: 11, stiffness: 185, mass: 1.1 },
  });
  const afterImpact = interpolate(frame, [245, 360], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Live animated numbers shifting on impact!
  const safeLinePts = interpolate(afterImpact, [0, 1], [36.87, 34.16]);
  const munRelPct = interpolate(afterImpact, [0, 1], [25.05, 15.66]);
  const seat20Shake =
    frame >= 220 && frame <= 240
      ? Math.sin((frame - 220) * 1.9) * (1 - (frame - 220) / 20) * 14
      : 0;

  // PART B (640..1133): Live Drawn SVG Deduction Response Curve (d = 0..90)
  const partBIn = interpolate(frame, [640, 670], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const drawProg = interpolate(frame, [675, 920], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const cw = 1140;
  const ch = 560;
  const pL = 82;
  const pR = 44;
  const pT = 36;
  const pB = 64;
  const mx = (d: number) => pL + (d / 90) * (cw - pL - pR);
  const my = (pct: number) => pT + ((105 - pct) / 108) * (ch - pT - pB);

  const visibleIdx = Math.max(1, Math.floor(drawProg * (DEDUCTION_CURVE.length - 1)) + 1);
  const sliced = DEDUCTION_CURVE.slice(0, visibleIdx);
  const toPath = (getter: (row: (typeof DEDUCTION_CURVE)[number]) => number) =>
    sliced.map((r, i) => `${i === 0 ? "M" : "L"} ${mx(r.d).toFixed(1)} ${my(getter(r)).toFixed(1)}`).join(" ");

  const gapPoly =
    sliced.length > 1
      ? [
          ...sliced.map((r) => `${mx(r.d).toFixed(1)},${my(r.pNaive).toFixed(1)}`),
          ...[...sliced].reverse().map((r) => `${mx(r.d).toFixed(1)},${my(r.pDerby).toFixed(1)}`),
        ].join(" ")
      : "";

  return (
    <AbsoluteFill>
      <EditorialBackdrop theme="pitch" />

      {/* PART A: THE 3 PHYSICAL RELEGATION SLOTS */}
      {frame < 660 && (
        <AbsoluteFill style={{ opacity: partAOut, padding: "54px 96px", transform: `translateY(${seat20Shake}px)` }}>
          <div style={{ fontFamily: FONT_SERIF, fontSize: 56, fontWeight: 900, color: "#FAF6EE" }}>
            最反直觉的物理法则：降级名额挤出效应
          </div>
          <div style={{ fontFamily: FONT_SANS, fontSize: 24, color: "#B8D4C7", marginTop: 6 }}>
            英超铁打不动只降 3 队 —— 当曼城被重扣锁死一个坑位，反而顺手拉了曼联一把
          </div>

          {/* Live Top Gauges: Survival Line & Man United Relegation Rate */}
          <div style={{ display: "flex", gap: 36, marginTop: 34 }}>
            <div
              style={{
                flex: 1,
                backgroundColor: "rgba(10,18,14,0.82)",
                borderRadius: 12,
                padding: "24px 34px",
                border: "1.5px solid rgba(255,255,255,0.14)",
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
              }}
            >
              <div>
                <div style={{ fontFamily: FONT_SANS, fontSize: 22, color: "#A9C4B8" }}>
                  第 17 名保级安全线（均值）
                </div>
                <div style={{ fontFamily: FONT_SANS, fontSize: 19, color: PALETTE.gold, marginTop: 6 }}>
                  {afterImpact > 0.5 ? "曼城占坑后，安全线直接下降 2.70 分！" : "正常 3 个降级名额状态"}
                </div>
              </div>
              <div
                style={{
                  fontFamily: FONT_SERIF,
                  fontSize: 72,
                  fontWeight: 900,
                  color: PALETTE.gold,
                  fontVariantNumeric: "tabular-nums",
                }}
              >
                {safeLinePts.toFixed(2)}<span style={{ fontSize: 28 }}> 分</span>
              </div>
            </div>

            <div
              style={{
                flex: 1,
                backgroundColor: "rgba(10,18,14,0.82)",
                borderRadius: 12,
                padding: "24px 34px",
                border: `2px solid ${afterImpact > 0.5 ? "#5CE0B3" : PALETTE.utdRed}`,
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
              }}
            >
              <div>
                <div style={{ fontFamily: FONT_SANS, fontSize: 22, color: "#A9C4B8" }}>
                  曼联条件降级概率
                </div>
                <div
                  style={{
                    fontFamily: FONT_SANS,
                    fontSize: 19,
                    color: afterImpact > 0.5 ? "#5CE0B3" : "#F8B4B8",
                    marginTop: 6,
                    fontWeight: 700,
                  }}
                >
                  {afterImpact > 0.5 ? "相对骤降 37.5%（挤出因子 κ = 0.627）" : "曼城留在英超时的原始风险"}
                </div>
              </div>
              <div
                style={{
                  fontFamily: FONT_SERIF,
                  fontSize: 72,
                  fontWeight: 900,
                  color: afterImpact > 0.5 ? "#5CE0B3" : PALETTE.utdRed,
                  fontVariantNumeric: "tabular-nums",
                }}
              >
                {munRelPct.toFixed(1)}%
              </div>
            </div>
          </div>

          {/* 3 Giant Physical Relegation Slots */}
          <div style={{ display: "flex", gap: 44, marginTop: 56, justifyContent: "center" }}>
            {[18, 19, 20].map((slot) => {
              const isOccupied = slot === 20;
              const dropY = isOccupied ? interpolate(smashSpring, [0, 1], [-420, 0]) : 0;
              return (
                <div
                  key={slot}
                  style={{
                    width: 480,
                    height: 360,
                    borderRadius: 14,
                    backgroundColor: "rgba(10, 18, 14, 0.72)",
                    border: `3px dashed ${isOccupied && smashSpring > 0.7 ? PALETTE.cityBlue : "rgba(214,40,40,0.65)"}`,
                    position: "relative",
                    display: "flex",
                    flexDirection: "column",
                    justifyContent: "center",
                    alignItems: "center",
                  }}
                >
                  <div
                    style={{
                      fontFamily: FONT_SERIF,
                      fontSize: 64,
                      fontWeight: 900,
                      color: "rgba(255,255,255,0.22)",
                    }}
                  >
                    第 {slot} 名
                  </div>
                  <div
                    style={{
                      fontFamily: FONT_SANS,
                      fontSize: 24,
                      color: "rgba(255,255,255,0.45)",
                      marginTop: 10,
                    }}
                  >
                    {slot === 18
                      ? "原本挤在边缘的球队（曼联高发位）"
                      : slot === 19
                      ? "水晶宫 / 伊普斯维奇争夺位"
                      : "空余降级坑位"}
                  </div>

                  {/* Falling Sky-Blue Man City -60pt Block Smashing Seat 20 */}
                  {isOccupied && frame >= 218 && (
                    <div
                      style={{
                        position: "absolute",
                        inset: 14,
                        borderRadius: 10,
                        backgroundColor: PALETTE.cityBlue,
                        color: "#0C1824",
                        display: "flex",
                        flexDirection: "column",
                        justifyContent: "center",
                        alignItems: "center",
                        boxShadow: "0 24px 60px rgba(0,0,0,0.65)",
                        transform: `translateY(${dropY}px)`,
                      }}
                    >
                      <div style={{ fontFamily: FONT_SANS, fontSize: 28, fontWeight: 900 }}>曼城 MAN CITY</div>
                      <div style={{ fontFamily: FONT_SERIF, fontSize: 82, fontWeight: 900, lineHeight: 1.05, margin: "6px 0" }}>
                        -60 分
                      </div>
                      <div
                        style={{
                          backgroundColor: "#0C1824",
                          color: PALETTE.cityBlue,
                          fontFamily: FONT_SANS,
                          fontSize: 22,
                          fontWeight: 800,
                          padding: "6px 18px",
                          borderRadius: 6,
                        }}
                      >
                        强行锁死 1 个降级名额！
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </AbsoluteFill>
      )}

      {/* PART B: LIVE ANIMATED SVG DEDUCTION-RESPONSE CROWDING CURVE */}
      {frame >= 635 && (
        <AbsoluteFill style={{ opacity: partBIn, padding: "48px 72px" }}>
          <div style={{ fontFamily: FONT_SERIF, fontSize: 50, fontWeight: 900, color: "#FAF6EE", marginBottom: 16 }}>
            把扣分从 0 分拉到 90 分：两条曲线彻底分道扬镳
          </div>

          <div style={{ display: "flex", gap: 36, alignItems: "flex-start" }}>
            <div
              style={{
                backgroundColor: "rgba(12, 18, 22, 0.88)",
                borderRadius: 12,
                padding: 20,
                border: "1.5px solid rgba(255,255,255,0.12)",
              }}
            >
              <svg width={cw} height={ch}>
                {/* Gridlines */}
                {[0, 20, 40, 60, 80, 100].map((p) => (
                  <g key={`y-${p}`}>
                    <line x1={pL} y1={my(p)} x2={cw - pR} y2={my(p)} stroke="rgba(255,255,255,0.09)" strokeWidth="1.2" />
                    <text x={pL - 14} y={my(p) + 6} textAnchor="end" fontSize="18" fill="#A5B4C2" fontFamily={FONT_SANS}>
                      {p}%
                    </text>
                  </g>
                ))}
                {[0, 20, 40, 60, 80].map((d) => (
                  <g key={`x-${d}`}>
                    <line x1={mx(d)} y1={pT} x2={mx(d)} y2={ch - pB} stroke="rgba(255,255,255,0.09)" strokeWidth="1.2" />
                    <text x={mx(d)} y={ch - pB + 28} textAnchor="middle" fontSize="18" fill="#A5B4C2" fontFamily={FONT_SANS}>
                      {d === 0 ? "0分" : `-${d}分`}
                    </text>
                  </g>
                ))}

                {/* 40-pt Tipping Line */}
                <line x1={mx(40)} y1={pT} x2={mx(40)} y2={ch - pB} stroke={PALETTE.gold} strokeWidth="2" strokeDasharray="7 6" />
                <text x={mx(40) - 12} y={pT + 26} textAnchor="end" fontSize="19" fontWeight="800" fill={PALETTE.gold} fontFamily={FONT_SANS}>
                  40分 = 曼城50.9%临界悬崖
                </text>

                {/* Shaded Gold Independence Overestimation Gap */}
                {gapPoly && <polygon points={gapPoly} fill="rgba(233,180,76,0.24)" />}

                {/* Curves */}
                <path d={toPath((r) => r.pMci)} fill="none" stroke={PALETTE.cityBlue} strokeWidth="5" strokeLinecap="round" />
                <path d={toPath((r) => r.pNaive)} fill="none" stroke={PALETTE.gold} strokeWidth="4" strokeDasharray="10 7" />
                <path d={toPath((r) => r.pMun)} fill="none" stroke={PALETTE.utdRed} strokeWidth="5" strokeLinecap="round" />
                <path d={toPath((r) => r.pDerby)} fill="none" stroke="#5CE0B3" strokeWidth="6" strokeLinecap="round" />

                {/* End labels once curve finishes */}
                {drawProg > 0.85 && (
                  <g fontFamily={FONT_SANS} fontWeight="800" fontSize="20">
                    <text x={mx(72)} y={my(93)} fill={PALETTE.cityBlue}>曼城进英冠 → 100%</text>
                    <text x={mx(63)} y={my(29)} fill={PALETTE.gold}>朴素独立乘积 → 25.1%</text>
                    <text x={mx(61)} y={my(9)} fill="#5CE0B3">真实德比上限 → 15.7%</text>
                  </g>
                )}

                <text x={cw / 2 + 20} y={ch - 12} textAnchor="middle" fontSize="19" fontWeight="700" fill="#D5DEE6" fontFamily={FONT_SANS}>
                  曼城 2026–27 赛季单季确定性扣分额度 d
                </text>
              </svg>
            </div>

            {/* Right Callout Cards */}
            <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 24 }}>
              <div
                style={{
                  backgroundColor: PALETTE.paperCard,
                  color: PALETTE.textDark,
                  borderRadius: 10,
                  padding: "26px 30px",
                  borderTop: `6px solid #1D6B4E`,
                }}
              >
                <div style={{ fontFamily: FONT_SANS, fontSize: 20, fontWeight: 700, color: PALETTE.textMuted }}>
                  哪怕明天直接扣曼城 100 分
                </div>
                <div style={{ fontFamily: FONT_SERIF, fontSize: 74, fontWeight: 900, color: PALETTE.pitch, margin: "8px 0" }}>
                  15.66%
                </div>
                <div style={{ fontFamily: FONT_SANS, fontSize: 21, fontWeight: 700, color: "#2D3748", lineHeight: 1.45 }}>
                  这就是明年英冠曼市德比的硬天花板——剩下两个坑大概率留给水晶宫与伊普斯维奇
                </div>
              </div>

              <div
                style={{
                  backgroundColor: "rgba(233,180,76,0.16)",
                  border: `2px solid ${PALETTE.gold}`,
                  borderRadius: 10,
                  padding: "24px 30px",
                  color: "#FAF6EE",
                }}
              >
                <div style={{ fontFamily: FONT_SANS, fontSize: 22, fontWeight: 800, color: PALETTE.gold }}>
                  直接相乘会高估多少？
                </div>
                <div style={{ fontFamily: FONT_SERIF, fontSize: 64, fontWeight: 900, margin: "6px 0" }}>
                  +38.0%
                </div>
                <div style={{ fontFamily: FONT_SANS, fontSize: 20, color: "#E6DFD1", lineHeight: 1.45 }}>
                  独立性偏差比 IBR = 1.38x，这就是为什么庄家绝不会按 4/5 × 5/1 去开双降赔率
                </div>
              </div>
            </div>
          </div>
        </AbsoluteFill>
      )}

      <Sequence from={220} durationInFrames={35}>
        <Audio src={staticFile("audio/low_impact.wav")} volume={0.9} />
      </Sequence>
      <Sequence from={650} durationInFrames={24}>
        <Audio src={staticFile("audio/swish_soft.wav")} volume={0.6} />
      </Sequence>

      <SubtitleBar lines={subtitles} darkTheme />
      <SourceFootnote text="来源：HMDS-JRLM 确定性扣分响应仿真（每档 N = 30,000 次全赛程耦合轨迹）" darkTheme />
    </AbsoluteFill>
  );
};
