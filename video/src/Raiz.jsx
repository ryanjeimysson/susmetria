import { Composition } from "remotion";
import { Video, FPS, duracaoTotal } from "./Video";

export const Raiz = () => (
  <Composition id="SUSmetria" component={Video} durationInFrames={duracaoTotal()} fps={FPS} width={1920} height={1080} />
);
