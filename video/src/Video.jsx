import { AbsoluteFill, Audio, Img, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig, Easing } from "remotion";
import cenas from "./cenas.json";

export const FPS = 30;
const NAVY = "#012032", VERDE = "#B4FA73", FONTE = "Urbanist, 'Helvetica Neue', Arial, sans-serif";
const f = (s) => Math.round(s * FPS);
const dur = (c) => f(c.fim - c.ini + 0.3);
export const duracaoTotal = () => cenas.reduce((t, c) => t + dur(c), 0);

const Fade = ({ children, total }) => {
  const q = useCurrentFrame();
  const o = interpolate(q, [0, 8, total - 6, total], [0, 1, 1, 1], { extrapolateRight: "clamp" });
  return <AbsoluteFill style={{ opacity: o }}>{children}</AbsoluteFill>;
};

const Capa = ({ titulo, sub }) => {
  const q = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({ frame: q, fps, config: { damping: 18 } });
  return (
    <AbsoluteFill style={{ background: NAVY, alignItems: "center", justifyContent: "center", fontFamily: FONTE, color: "#fff" }}>
      <div style={{ transform: `translateY(${(1 - s) * 40}px)`, opacity: s, textAlign: "center", marginTop: -120 }}>
        <Img src={staticFile("logo.svg")} style={{ width: 760 }} />
        <div style={{ fontSize: 60, fontWeight: 700, marginTop: 40 }}>{titulo}</div>
        <div style={{ fontSize: 36, color: VERDE, marginTop: 18 }}>{sub}</div>
      </div>
    </AbsoluteFill>
  );
};

const Tela = ({ c, total }) => {
  const q = useCurrentFrame();
  const { fps } = useVideoConfig();
  const y = interpolate(q, [10, total - 10], [c.de, c.ate], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.inOut(Easing.cubic) });
  const s = spring({ frame: q - 18, fps, config: { damping: 14 } });
  return (
    <AbsoluteFill style={{ background: "#fff", overflow: "hidden" }}>
      <Img src={staticFile(c.imagem)} style={{ width: 1920, position: "absolute", top: -y, left: 0 }} />
      {/* menu lateral e cabeçalho fixos, como no navegador */}
      <div style={{ position: "absolute", left: 0, top: 0, width: 1920, height: 70, overflow: "hidden" }}>
        <Img src={staticFile(c.id + "_topo.png")} style={{ width: 1920 }} />
      </div>
      <div style={{ position: "absolute", left: 0, top: 0, width: 318, height: 1080, overflow: "hidden" }}>
        <Img src={staticFile(c.id + "_topo.png")} style={{ width: 1920 }} />
      </div>
      {c.destaque && (
        <div style={{ position: "absolute", right: 70, ...(c.posDestaque === "baixo" ? { bottom: 200 } : { top: 90 }), background: VERDE, color: NAVY, fontFamily: FONTE, fontWeight: 800,
          fontSize: 54, padding: "20px 38px", borderRadius: 999, boxShadow: "0 12px 40px rgba(1,32,50,.25)",
          transform: `scale(${s})`, opacity: Math.min(1, s) }}>{c.destaque}</div>
      )}
    </AbsoluteFill>
  );
};

const Legenda = ({ texto }) => (
  <div style={{ position: "absolute", left: 0, right: 0, bottom: 44, display: "flex", justifyContent: "center" }}>
    <div style={{ maxWidth: 1600, background: "rgba(1,32,50,.93)", color: "#fff", fontFamily: FONTE, fontSize: 38, fontWeight: 600,
      lineHeight: 1.3, padding: "20px 36px", borderRadius: 22, textAlign: "center" }}>{texto}</div>
  </div>
);

const Progresso = ({ total }) => {
  const q = useCurrentFrame();
  return <div style={{ position: "absolute", top: 0, left: 0, height: 8, width: `${(q / total) * 100}%`, background: VERDE }} />;
};

export const Video = () => {
  const total = duracaoTotal();
  let t = 0;
  return (
    <AbsoluteFill style={{ background: NAVY }}>
      {cenas.map((c) => {
        const d = dur(c), ini = t;
        t += d;
        return (
          <Sequence key={c.id} from={ini} durationInFrames={d}>
            <Fade total={d}>
              {c.imagem ? <Tela c={c} total={d} /> : <Capa {...c.capa} />}
              {c.legenda && <Legenda texto={c.legenda} />}
            </Fade>
            <Audio src={staticFile("isabelly.wav")} startFrom={f(c.ini)} endAt={f(c.fim)} />
          </Sequence>
        );
      })}
      <Audio src={staticFile("musica.wav")} volume={0.13} />
      <Progresso total={total} />
    </AbsoluteFill>
  );
};
