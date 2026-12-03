import React from "react";
import { Composition } from "remotion";
import timeline from "./data/timeline.json";
import { ManchesterDerbyVideo } from "./ManchesterDerbyVideo";

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="ManchesterDerbyVibe"
      component={ManchesterDerbyVideo}
      durationInFrames={timeline.totalFrames}
      fps={timeline.fps}
      width={1920}
      height={1080}
    />
  );
};
