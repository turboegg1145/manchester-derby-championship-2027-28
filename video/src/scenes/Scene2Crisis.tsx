import React from "react";
import {
  AbsoluteFill,
  Audio,
  OffthreadVideo,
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
  PhotoCard,
  SourceFootnote,
  SubtitleBar,
  SubtitleLine,
} from "../components/EditorialKit";

export const Scene2Crisis: React.FC<{ subtitles: readonly SubtitleLine[] }> = ({
  subtitles,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const leftIn = spring({
    frame: Math.max(0, frame - 90),
    fps,
    config: { damping: 16, stiffness: 115 },
  });
  const score1In = spring({
    frame: Math.max(0, frame - 265),
    fps,
    config: { damping: 12, stiffness: 180 },
  });
  const score2In = spring({
    frame: Math.max(0, frame - 315),
    fps,
    config: { damping: 12, stiffness: 180 },
  });

  const rightIn = spring({
    frame: Math.max(0, frame - 410),
    fps,
    config: { damping: 16, stiffness: 115 },
  });
  const stampIn = spring({
    frame: Math.max(0, frame - 545),
    fps,
    config: { damping: 10, stiffness: 210, mass: 0.7 },
  });

  const dividerH = interpolate(frame, [20, 80], [0, 860], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const bottomRows = [
    { pos: 17, name: "富勒姆", p: 12, gd: "-3", pts: 11, hl: false },
    { pos: 18, name: "桑德兰", p: 13, gd: "-12", pts: 9, hl: false },
    { pos: 19, name: "曼联", p: 13, gd: "-14", pts: 8, hl: true },
    { pos: 20, name: "水晶宫", p: 13, gd: "-17", pts: 7, hl: false },
  ];

  return (
    <AbsoluteFill>
      <EditorialBackdrop theme="dark" />

      {/* Center vertical editorial divider */}
      <div
        style={{
          position: "absolute",
          left: 959,
          top: 64,
          width: 2,
          height: dividerH,
          backgroundColor: "rgba(255,255,255,0.16)",
        }}
      />

      {/* LEFT HALF: MANCHESTER UNITED SPORTING CRISIS */}
      <div
        style={{
          position: "absolute",
          left: 48,
          top: 56,
          width: 870,
          height: 860,
          opacity: leftIn,
          transform: `translateX(${(1 - leftIn) * -40}px)`,
        }}
      >
        <div style={{ display: "flex", alignItems: "baseline", gap: 16, marginBottom: 22 }}>
          <div
            style={{
              width: 14,
              height: 40,
              backgroundColor: PALETTE.utdRed,
              borderRadius: 2,
            }}
          />
          <div
            style={{
              fontFamily: FONT_SERIF,
              fontSize: 48,
              fontWeight: 900,
              color: "#FAF6EE",
            }}
          >
            曼联：球场上的自由落体
          </div>
        </div>

        {/* Real Old Trafford video clip + Pochettino deadpan portrait */}
        <div style={{ display: "flex", gap: 24, alignItems: "flex-start" }}>
          <div
            style={{
              width: 280,
              height: 440,
              backgroundColor: "#FAF6EE",
              padding: 8,
              paddingBottom: 38,
              borderRadius: 4,
              boxShadow: "0 18px 40px rgba(0,0,0,0.45)",
              borderTop: `5px solid ${PALETTE.utdRed}`,
              position: "relative",
              transform: "rotate(-1.5deg)",
            }}
          >
            <div style={{ width: "100%", height: "100%", overflow: "hidden", backgroundColor: "#000" }}>
              <OffthreadVideo
                src={staticFile("assets/old_trafford_portrait.mp4")}
                muted
                style={{ width: "100%", height: "100%", objectFit: "cover" }}
              />
            </div>
            <div
              style={{
                position: "absolute",
                bottom: 8,
                left: 12,
                fontFamily: FONT_SANS,
                fontSize: 16,
                fontWeight: 700,
                color: "#1B222C",
              }}
            >
              老特拉福德实景 · 降级警报
            </div>
          </div>

          <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 18 }}>
            <PhotoCard
              src="assets/pochettino.jpg"
              caption="波切蒂诺 · 2026年11月18日救火上任"
              width={530}
              height={240}
              rotate={1.2}
              delay={145}
              objectPosition="center 16%"
              accentColor={PALETTE.utdRed}
            />

            {/* Real MW13 Relegation Zone Mini-Table */}
            <div
              style={{
                backgroundColor: "rgba(250,246,238,0.96)",
                borderRadius: 6,
                padding: "14px 20px",
                boxShadow: "0 14px 32px rgba(0,0,0,0.35)",
              }}
            >
              <div
                style={{
                  fontFamily: FONT_SANS,
                  fontSize: 17,
                  fontWeight: 800,
                  color: PALETTE.textMuted,
                  marginBottom: 8,
                  display: "flex",
                  justifyContent: "space-between",
                }}
              >
                <span>2026–27 英超第13轮积分榜（末尾）</span>
                <span>净胜球 / 积分</span>
              </div>
              {bottomRows.map((r) => (
                <div
                  key={r.pos}
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    padding: "6px 10px",
                    borderRadius: 4,
                    marginBottom: 3,
                    backgroundColor: r.hl ? PALETTE.utdRed : r.pos >= 18 ? "rgba(214,40,40,0.10)" : "transparent",
                    color: r.hl ? "#FFF" : "#182028",
                    fontFamily: FONT_SANS,
                    fontSize: 21,
                    fontWeight: r.hl ? 900 : 600,
                  }}
                >
                  <span>
                    {r.pos}. {r.name}
                    {r.hl ? "（1胜 5平 7负）" : ""}
                  </span>
                  <span style={{ fontVariantNumeric: "tabular-nums" }}>
                    {r.gd} &nbsp;/&nbsp; <b>{r.pts}分</b>
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Brutal 3-game Pochettino losing streak + Opta 32.94% -> 39.42% breaking alert */}
        <div style={{ display: "flex", flexDirection: "column", gap: 12, marginTop: 18 }}>
          <div style={{ display: "flex", gap: 14 }}>
            <div
              style={{
                flex: 1,
                backgroundColor: "#261215",
                border: `2px solid ${PALETTE.utdRed}`,
                borderRadius: 6,
                padding: "9px 14px",
                opacity: score1In,
                transform: `scale(${0.85 + 0.15 * score1In})`,
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
              }}
            >
              <span style={{ fontFamily: FONT_SANS, fontSize: 19, color: "#F5C2C7" }}>客战利物浦</span>
              <span style={{ fontFamily: FONT_SANS, fontSize: 30, fontWeight: 900, color: PALETTE.utdRed }}>0 - 4</span>
            </div>
            <div
              style={{
                flex: 1,
                backgroundColor: "#261215",
                border: `2px solid ${PALETTE.utdRed}`,
                borderRadius: 6,
                padding: "9px 14px",
                opacity: score1In,
                transform: `scale(${0.85 + 0.15 * score1In})`,
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
              }}
            >
              <span style={{ fontFamily: FONT_SANS, fontSize: 19, color: "#F5C2C7" }}>主战布伦特福德</span>
              <span style={{ fontFamily: FONT_SANS, fontSize: 30, fontWeight: 900, color: PALETTE.utdRed }}>0 - 4</span>
            </div>
            <div
              style={{
                flex: 1,
                backgroundColor: "#261215",
                border: `2px solid ${PALETTE.utdRed}`,
                borderRadius: 6,
                padding: "9px 14px",
                opacity: score2In,
                transform: `scale(${0.85 + 0.15 * score2In})`,
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
              }}
            >
              <span style={{ fontFamily: FONT_SANS, fontSize: 19, color: "#F5C2C7" }}>客战纽卡斯尔</span>
              <span style={{ fontFamily: FONT_SANS, fontSize: 30, fontWeight: 900, color: PALETTE.utdRed }}>1 - 2</span>
            </div>
          </div>

          <div
            style={{
              backgroundColor: "rgba(233,180,76,0.14)",
              border: `2px solid ${PALETTE.gold}`,
              borderRadius: 6,
              padding: "10px 18px",
              opacity: score2In,
              transform: `translateY(${(1 - score2In) * 12}px)`,
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              fontFamily: FONT_SANS,
            }}
          >
            <span style={{ fontSize: 21, fontWeight: 800, color: PALETTE.gold }}>
              Opta 超级计算机（12月3日更新）：曼联降级概率飙升
            </span>
            <span style={{ fontSize: 26, fontWeight: 900, color: "#FAF6EE", fontVariantNumeric: "tabular-nums" }}>
              32.94% → <span style={{ color: PALETTE.utdRed }}>39.42%</span>
            </span>
          </div>
        </div>
      </div>

      {/* RIGHT HALF: MANCHESTER CITY 114/115 REGULATORY BOMB */}
      <div
        style={{
          position: "absolute",
          right: 48,
          top: 56,
          width: 870,
          height: 860,
          opacity: rightIn,
          transform: `translateX(${(1 - rightIn) * 40}px)`,
        }}
      >
        <div style={{ display: "flex", alignItems: "baseline", gap: 16, marginBottom: 22 }}>
          <div
            style={{
              width: 14,
              height: 40,
              backgroundColor: PALETTE.cityBlue,
              borderRadius: 2,
            }}
          />
          <div
            style={{
              fontFamily: FONT_SERIF,
              fontSize: 48,
              fontWeight: 900,
              color: "#FAF6EE",
            }}
          >
            曼城：法庭里的定时核弹
          </div>
        </div>

        <div style={{ display: "flex", gap: 22 }}>
          <PhotoCard
            src="assets/haaland.jpg"
            caption="哈兰德 11球领跑射手榜 · 曼城暂列第2 (26分)"
            width={430}
            height={360}
            rotate={-1.2}
            delay={430}
            objectPosition="center 12%"
            accentColor={PALETTE.cityBlue}
          />
          <PhotoCard
            src="assets/maresca.jpg"
            caption="马雷斯卡接班瓜帅 · 裁决后8轮场均跌至1.38分"
            width={410}
            height={360}
            rotate={1.6}
            delay={450}
            objectPosition="center 12%"
            accentColor={PALETTE.cityBlue}
          />
        </div>

        {/* Official Sept 29 Guilty Verdict Newspaper Clipping */}
        <div
          style={{
            marginTop: 28,
            backgroundColor: PALETTE.paperCard,
            borderRadius: 6,
            padding: "24px 30px",
            boxShadow: "0 24px 55px rgba(0,0,0,0.5)",
            borderTop: `6px solid ${PALETTE.gold}`,
            position: "relative",
            transform: `scale(${0.86 + 0.14 * stampIn}) rotate(-0.8deg)`,
            opacity: stampIn,
          }}
        >
          <div style={{ fontFamily: FONT_SANS, fontSize: 18, fontWeight: 700, color: PALETTE.textMuted }}>
            PREMIER LEAGUE OFFICIAL STATEMENT · 2026年9月29日
          </div>
          <div
            style={{
              fontFamily: FONT_SERIF,
              fontSize: 44,
              fontWeight: 900,
              color: "#14191F",
              marginTop: 8,
              lineHeight: 1.2,
            }}
          >
            115 项财务指控中 <span style={{ color: PALETTE.utdRed }}>114 项成立</span>
          </div>
          <div
            style={{
              display: "flex",
              gap: 24,
              marginTop: 16,
              fontFamily: FONT_SANS,
              fontSize: 22,
              fontWeight: 700,
              color: "#2C3540",
            }}
          >
            <span>虚假赞助与隐匿成本：&gt; 9 亿英镑</span>
            <span>·</span>
            <span>10月1日上诉，量刑待决</span>
          </div>

          {/* Heavy Red Rubber Stamp */}
          <div
            style={{
              position: "absolute",
              right: 18,
              top: 14,
              border: `4px solid ${PALETTE.utdRed}`,
              color: PALETTE.utdRed,
              fontFamily: FONT_SANS,
              fontSize: 24,
              fontWeight: 900,
              padding: "4px 14px",
              borderRadius: 6,
              transform: `rotate(8deg) scale(${1.35 - 0.35 * stampIn})`,
              opacity: 0.92,
            }}
          >
            GUILTY · 114/115
          </div>
        </div>
      </div>

      {/* Synced SFX */}
      <Sequence from={265} durationInFrames={20}>
        <Audio src={staticFile("audio/pulse_tap.wav")} volume={0.65} />
      </Sequence>
      <Sequence from={315} durationInFrames={20}>
        <Audio src={staticFile("audio/pulse_tap.wav")} volume={0.65} />
      </Sequence>
      <Sequence from={545} durationInFrames={35}>
        <Audio src={staticFile("audio/low_impact.wav")} volume={0.8} />
      </Sequence>

      <SubtitleBar lines={subtitles} darkTheme />
      <SourceFootnote text="来源：Premier League 官方声明 (2026.09.29) · 2026-27 英超第13轮积分榜" darkTheme />
    </AbsoluteFill>
  );
};
