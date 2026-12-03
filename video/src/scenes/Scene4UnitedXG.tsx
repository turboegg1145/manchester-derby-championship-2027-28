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
import { ABLATION_STEPS, STANDINGS_2627 } from "../data/realData";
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

export const Scene4UnitedXG: React.FC<{ subtitles: readonly SubtitleLine[] }> = ({
  subtitles,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Part 1 (0..255): 10-year base rate visual (13 teams <=8pts -> 10 drop, 3 survive)
  const part1Out = interpolate(frame, [230, 260], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Part 2 (250..938): Live 20-club GD vs xGD scatter + Right-hand 4-stage ablation collapse
  const part2In = interpolate(frame, [250, 280], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Scatter coordinate helpers (xGD in [-13, 12], GD in [-19, 18])
  const chartW = 860;
  const chartH = 590;
  const padL = 70;
  const padR = 30;
  const padT = 36;
  const padB = 58;
  const mapX = (xgd: number) => padL + ((xgd + 13) / 25) * (chartW - padL - padR);
  const mapY = (gd: number) => padT + ((18 - gd) / 37) * (chartH - padT - padB);

  const arrowGrow = interpolate(frame, [380, 445], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const ablationIn = spring({
    frame: Math.max(0, frame - 615),
    fps,
    config: { damping: 16, stiffness: 120 },
  });

  const histDots = Array.from({ length: 13 }, (_, idx) => {
    const survived = idx >= 10;
    const drop = spring({
      frame: Math.max(0, frame - (45 + idx * 8)),
      fps,
      config: { damping: 14, stiffness: 120 },
    });
    return { idx, survived, drop };
  });

  return (
    <AbsoluteFill>
      <EditorialBackdrop theme="paper" />

      {/* PART 1: Historical 10/13 Relegation Cliff */}
      {frame < 270 && (
        <AbsoluteFill style={{ opacity: part1Out, padding: "64px 110px" }}>
          <div style={{ fontFamily: FONT_SERIF, fontSize: 56, fontWeight: 900, color: PALETTE.textDark }}>
            过去十年，前 13 轮 ≤ 8 分的 13 支英超球队
          </div>
          <div style={{ fontFamily: FONT_SANS, fontSize: 26, color: PALETTE.textMuted, marginTop: 8 }}>
            只看积分榜的话，历史基率触目惊心：10 支降级（76.9%），仅 3 支逃生
          </div>

          <div
            style={{
              marginTop: 72,
              position: "relative",
              height: 490,
              backgroundColor: "#FAF6EE",
              borderRadius: 12,
              border: "2px solid #D9CEB8",
              padding: "36px 48px",
              boxShadow: "0 18px 42px rgba(20,25,31,0.10)",
            }}
          >
            {/* Dashed Survival Line */}
            <div
              style={{
                position: "absolute",
                left: 40,
                right: 40,
                top: 215,
                borderTop: `3px dashed ${PALETTE.utdRed}`,
              }}
            />
            <div
              style={{
                position: "absolute",
                right: 52,
                top: 174,
                fontFamily: FONT_SANS,
                fontSize: 22,
                fontWeight: 800,
                color: PALETTE.utdRed,
              }}
            >
              英超保级生死线
            </div>

            <div style={{ display: "flex", justifyContent: "space-between", marginTop: 18 }}>
              {histDots.map(({ idx, survived, drop }) => {
                const yTarget = survived ? 52 : 258;
                const yCur = interpolate(drop, [0, 1], [110, yTarget]);
                return (
                  <div
                    key={idx}
                    style={{
                      display: "flex",
                      flexDirection: "column",
                      alignItems: "center",
                      transform: `translateY(${yCur}px)`,
                      opacity: drop,
                    }}
                  >
                    <div
                      style={{
                        width: 66,
                        height: 66,
                        borderRadius: "50%",
                        backgroundColor: survived ? PALETTE.pitch : PALETTE.utdRed,
                        color: "#FFF",
                        fontFamily: FONT_SANS,
                        fontSize: 24,
                        fontWeight: 900,
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        boxShadow: "0 10px 22px rgba(0,0,0,0.18)",
                      }}
                    >
                      {survived ? "活" : "降"}
                    </div>
                  </div>
                );
              })}
            </div>

            <div
              style={{
                position: "absolute",
                left: 48,
                bottom: 28,
                fontFamily: FONT_SANS,
                fontSize: 24,
                fontWeight: 700,
                color: PALETTE.textDark,
              }}
            >
              仅有的 3 支逃生者：<span style={{ color: PALETTE.pitch }}>17/18 水晶宫 · 18/19 南安普顿 · 21/22 纽卡斯尔</span>（全靠名帅救火或顶配班底）
            </div>
          </div>
        </AbsoluteFill>
      )}

      {/* PART 2: Live 20-Club xGD vs GD Scatter + 4-Step Channel Ablation */}
      {frame >= 245 && (
        <AbsoluteFill style={{ opacity: part2In, padding: "48px 66px" }}>
          <div style={{ fontFamily: FONT_SERIF, fontSize: 50, fontWeight: 900, color: PALETTE.textDark, marginBottom: 18 }}>
            揭开积分榜表象：曼联的 <span style={{ color: PALETTE.utdRed }}>-9.24 球</span> 运气黑洞与三通道修正
          </div>

          <div style={{ display: "flex", gap: 40, alignItems: "flex-start" }}>
            {/* Left: Animated SVG GD vs xGD Scatter */}
            <div
              style={{
                backgroundColor: "#FFFDF9",
                borderRadius: 10,
                padding: 18,
                boxShadow: "0 16px 38px rgba(20,25,31,0.12)",
                border: "1.5px solid #DED4C0",
              }}
            >
              <svg width={chartW} height={chartH}>
                {/* Axes & Grid */}
                {[-10, -5, 0, 5, 10].map((v) => (
                  <g key={`gx-${v}`}>
                    <line x1={mapX(v)} y1={padT} x2={mapX(v)} y2={chartH - padB} stroke="#EAE2D2" strokeWidth="1.2" />
                    <text x={mapX(v)} y={chartH - padB + 24} textAnchor="middle" fontSize="16" fill="#64707D" fontFamily={FONT_SANS}>
                      {v > 0 ? `+${v}` : v}
                    </text>
                  </g>
                ))}
                {[-15, -10, -5, 0, 5, 10, 15].map((v) => (
                  <g key={`gy-${v}`}>
                    <line x1={padL} y1={mapY(v)} x2={chartW - padR} y2={mapY(v)} stroke="#EAE2D2" strokeWidth="1.2" />
                    <text x={padL - 12} y={mapY(v) + 5} textAnchor="end" fontSize="16" fill="#64707D" fontFamily={FONT_SANS}>
                      {v > 0 ? `+${v}` : v}
                    </text>
                  </g>
                ))}

                {/* Theoretical Equilibrium Diagonal GD = xGD */}
                <line
                  x1={mapX(-13)}
                  y1={mapY(-13)}
                  x2={mapX(12)}
                  y2={mapY(12)}
                  stroke="#7D8896"
                  strokeWidth="2.2"
                  strokeDasharray="8 6"
                />
                <line x1={mapX(-12.2)} y1={mapY(15.2)} x2={mapX(-9.8)} y2={mapY(15.2)} stroke="#7D8896" strokeWidth="2.4" strokeDasharray="6 4" />
                <text x={mapX(-9.3)} y={mapY(14.7)} fontSize="17" fill="#5A6674" fontWeight="700" fontFamily={FONT_SANS}>
                  正常发挥线 (GD = xGD)
                </text>

                {/* All 20 Real Clubs */}
                {STANDINGS_2627.map((c, idx) => {
                  const isMun = c.team === "Man United";
                  const isMci = c.team === "Man City";
                  const p = spring({
                    frame: Math.max(0, frame - (265 + idx * 3)),
                    fps,
                    config: { damping: 14, stiffness: 150 },
                  });
                  const cx = mapX(c.xgd);
                  const cy = mapY(c.gd);
                  const r = isMun ? 14 : isMci ? 12 : 7.5;
                  const fill = isMun ? PALETTE.utdRed : isMci ? PALETTE.cityBlue : "#2D3B49";
                  return (
                    <g key={c.team} opacity={p}>
                      <circle cx={cx} cy={cy} r={r * p} fill={fill} stroke="#FFF" strokeWidth="2.5" />
                      {(isMun || isMci || c.team === "Arsenal" || c.team === "Crystal Palace" || c.team === "Hull" || c.team === "Ipswich") && (
                        <text
                          x={cx + (isMun ? 18 : isMci ? -16 : 12)}
                          y={cy + (isMun ? 6 : -10)}
                          textAnchor={isMci ? "end" : "start"}
                          fontSize={isMun || isMci ? 21 : 16}
                          fontWeight={isMun || isMci ? 900 : 600}
                          fill={fill}
                          fontFamily={FONT_SANS}
                        >
                          {c.zh}
                        </text>
                      )}
                    </g>
                  );
                })}

                {/* Pulsing Vertical Red Chasm Arrow for Man United (-4.76 down to -14) */}
                {arrowGrow > 0 && (
                  <g>
                    <line
                      x1={mapX(-4.76)}
                      y1={mapY(-4.76)}
                      x2={mapX(-4.76)}
                      y2={mapY(-4.76) + (mapY(-14) - mapY(-4.76) - 16) * arrowGrow}
                      stroke={PALETTE.utdRed}
                      strokeWidth="5"
                    />
                    <rect
                      x={mapX(-12.4)}
                      y={mapY(-3.2)}
                      width={318}
                      height={92}
                      rx={8}
                      fill="#FDEDEC"
                      stroke={PALETTE.utdRed}
                      strokeWidth="2.2"
                      opacity={arrowGrow}
                    />
                    <text
                      x={mapX(-12.4) + 16}
                      y={mapY(-3.2) + 34}
                      fontSize="21"
                      fontWeight="900"
                      fill={PALETTE.utdRed}
                      fontFamily={FONT_SANS}
                      opacity={arrowGrow}
                    >
                      运气缺口 -9.24 球！
                    </text>
                    <text
                      x={mapX(-12.4) + 16}
                      y={mapY(-3.2) + 66}
                      fontSize="17"
                      fontWeight="700"
                      fill="#3B1D20"
                      fontFamily={FONT_SANS}
                      opacity={arrowGrow}
                    >
                      xG 21.8 (第6) · xGA 26.6 (倒数第2)
                    </text>
                  </g>
                )}

                {/* Axis Titles */}
                <text x={chartW / 2 + 20} y={chartH - 10} textAnchor="middle" fontSize="18" fontWeight="700" fill="#2A333E" fontFamily={FONT_SANS}>
                  预期净胜球 xGD（2026-27 前13轮实测）
                </text>
                <text
                  x={22}
                  y={chartH / 2}
                  textAnchor="middle"
                  fontSize="18"
                  fontWeight="700"
                  fill="#2A333E"
                  fontFamily={FONT_SANS}
                  transform={`rotate(-90 22 ${chartH / 2})`}
                >
                  实际净胜球 GD
                </text>
              </svg>
            </div>

            {/* Right Column: Bruno Photo + 4-Step Channel Fusion Bar Collapse */}
            <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 22 }}>
              <div style={{ display: "flex", gap: 20, alignItems: "center" }}>
                <PhotoCard
                  src="assets/bruno.jpg"
                  caption="B费 · 曼联进攻仍居英超前六"
                  width={290}
                  height={230}
                  rotate={1.5}
                  delay={310}
                  objectPosition="center 12%"
                  accentColor={PALETTE.utdRed}
                />
                <div
                  style={{
                    flex: 1,
                    backgroundColor: "#14191F",
                    color: "#FAF6EE",
                    borderRadius: 10,
                    padding: "22px 24px",
                    boxShadow: "0 14px 30px rgba(0,0,0,0.22)",
                  }}
                >
                  <div style={{ fontFamily: FONT_SANS, fontSize: 19, color: PALETTE.gold, fontWeight: 700 }}>
                    攻守分裂的真相
                  </div>
                  <div style={{ fontFamily: FONT_SANS, fontSize: 24, fontWeight: 800, marginTop: 10, lineHeight: 1.5 }}>
                    进攻端：场均 1.68 xG<br />
                    防守端：<span style={{ color: PALETTE.utdRed }}>场均 2.04 xGA</span><br />
                    净实力排英超第 12 名
                  </div>
                </div>
              </div>

              {/* 4-Stage Channel Fusion Relegation Bar Collapse */}
              <div
                style={{
                  backgroundColor: "#FFFDF9",
                  borderRadius: 10,
                  padding: "22px 28px",
                  border: "1.5px solid #DED4C0",
                  boxShadow: "0 16px 36px rgba(20,25,31,0.12)",
                  opacity: ablationIn,
                  transform: `translateY(${(1 - ablationIn) * 28}px)`,
                }}
              >
                <div style={{ fontFamily: FONT_SERIF, fontSize: 28, fontWeight: 900, color: PALETTE.textDark, marginBottom: 16 }}>
                  逐层注入真实信息后，曼联降级概率大幅回归
                </div>
                {ABLATION_STEPS.map((st, idx) => {
                  const barP = spring({
                    frame: Math.max(0, frame - (635 + idx * 32)),
                    fps,
                    config: { damping: 15, stiffness: 110 },
                  });
                  const isFinal = idx === ABLATION_STEPS.length - 1;
                  return (
                    <div key={st.label} style={{ marginBottom: idx < 3 ? 14 : 0 }}>
                      <div
                        style={{
                          display: "flex",
                          justifyContent: "space-between",
                          fontFamily: FONT_SANS,
                          fontSize: 20,
                          fontWeight: isFinal ? 900 : 700,
                          color: isFinal ? PALETTE.pitch : "#2A333E",
                          marginBottom: 4,
                        }}
                      >
                        <span>
                          {st.label}
                          {idx === 2 && (
                            <span
                              style={{
                                marginLeft: 10,
                                fontSize: 15,
                                fontWeight: 800,
                                backgroundColor: "rgba(214,40,40,0.12)",
                                color: PALETTE.utdRed,
                                padding: "2px 8px",
                                borderRadius: 4,
                              }}
                            >
                              贴近 Opta 39.4%
                            </span>
                          )}
                        </span>
                        <span>
                          曼联降级 <b>{st.munRel.toFixed(1)}%</b>（期望终分 {st.expPts}）
                        </span>
                      </div>
                      <div
                        style={{
                          width: "100%",
                          height: 22,
                          backgroundColor: "#EAE2D2",
                          borderRadius: 6,
                          overflow: "hidden",
                        }}
                      >
                        <div
                          style={{
                            width: `${(st.munRel / 58) * 100 * barP}%`,
                            height: "100%",
                            backgroundColor: isFinal ? PALETTE.pitch : idx === 0 ? PALETTE.utdRed : "#C97A40",
                            borderRadius: 6,
                          }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </AbsoluteFill>
      )}

      <Sequence from={380} durationInFrames={25}>
        <Audio src={staticFile("audio/swish_soft.wav")} volume={0.6} />
      </Sequence>
      <Sequence from={730} durationInFrames={25}>
        <Audio src={staticFile("audio/pulse_tap.wav")} volume={0.6} />
      </Sequence>

      <SubtitleBar lines={subtitles} darkTheme={false} />
      <SourceFootnote text="来源：Football-Data.co.uk 2026-27 全部129场实测 HxG/AxG 及 Betfair 闭盘赔率" darkTheme={false} />
    </AbsoluteFill>
  );
};
