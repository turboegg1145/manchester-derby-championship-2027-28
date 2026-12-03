import React from "react";
import { AbsoluteFill, Audio, Sequence, staticFile } from "remotion";
import timeline from "./data/timeline.json";
import { Scene1Hook } from "./scenes/Scene1Hook";
import { Scene2Crisis } from "./scenes/Scene2Crisis";
import { Scene3Paradox } from "./scenes/Scene3Paradox";
import { Scene4UnitedXG } from "./scenes/Scene4UnitedXG";
import { Scene5Courtroom } from "./scenes/Scene5Courtroom";
import { Scene6Crowding } from "./scenes/Scene6Crowding";
import { Scene7Results } from "./scenes/Scene7Results";
import { Scene8Outro } from "./scenes/Scene8Outro";

const SCENE_COMPONENTS: Record<string, React.FC<{ subtitles: any }>> = {
  scene1_hook: Scene1Hook,
  scene2_crisis: Scene2Crisis,
  scene3_paradox: Scene3Paradox,
  scene4_united_xg: Scene4UnitedXG,
  scene5_courtroom: Scene5Courtroom,
  scene6_crowding: Scene6Crowding,
  scene7_results: Scene7Results,
  scene8_outro: Scene8Outro,
};

export const ManchesterDerbyVideo: React.FC = () => {
  return (
    <AbsoluteFill style={{ backgroundColor: "#0E1318" }}>
      {/* Continuous Authentic 开智小曲 (We Never) BGM ducked cleanly below sports voiceover */}
      <Audio src={staticFile("audio/bgm.mp3")} volume={0.22} />

      {timeline.scenes.map((sc) => {
        const Comp = SCENE_COMPONENTS[sc.id];
        return (
          <Sequence
            key={sc.id}
            from={sc.startFrame}
            durationInFrames={sc.durationInFrames}
            name={sc.id}
          >
            <Audio src={staticFile(sc.audio)} volume={1.0} />
            <Comp subtitles={sc.subtitles} />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
