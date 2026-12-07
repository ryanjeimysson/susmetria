import { useEffect, useState } from "react";

export const numero = (v) => Math.round(v).toLocaleString("pt-BR");
export const porcento = (v) => (v * 100).toLocaleString("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + "%";
export const AZUL = "var(--azul)", TEAL = "var(--teal)", CLARO = "var(--claro)", LARANJA = "var(--laranja)", NAVY = "var(--navy)";
const OCULTO = "oculto (grupo pequeno)";

/* Conta do valor anterior até o novo. */
export function Contar({ valor, formato = numero }) {
  const parado = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const [atual, setAtual] = useState(0);
  useEffect(() => {
    if (parado || valor == null) return setAtual(valor);
    let quadro, inicio;
    const de = atual ?? 0;
    const passo = (t) => {
      inicio ??= t;
      const p = Math.min((t - inicio) / 900, 1);
      setAtual(de + (valor - de) * (1 - (1 - p) ** 3));
      if (p < 1) quadro = requestAnimationFrame(passo);
    };
    quadro = requestAnimationFrame(passo);
    // se o navegador pausar a animação, o número certo aparece mesmo assim
    const garantia = setTimeout(() => { cancelAnimationFrame(quadro); setAtual(valor); }, 1100);
    return () => { cancelAnimationFrame(quadro); clearTimeout(garantia); };
  }, [valor, parado]);
  return valor == null ? "oculto" : formato(atual ?? 0);
}

/* Caixa que acompanha o mouse sobre qualquer elemento com data-dica. */
export function Dica() {
  const [dica, setDica] = useState(null);
  useEffect(() => {
    const mover = (e) => {
      const alvo = e.target.closest?.("[data-dica]");
      setDica(alvo ? { texto: alvo.dataset.dica, x: e.clientX, y: e.clientY } : null);
    };
    const sair = () => setDica(null);
    document.addEventListener("pointermove", mover);
    document.addEventListener("pointerdown", mover);
    addEventListener("scroll", sair, { passive: true });
    return () => {
      document.removeEventListener("pointermove", mover);
      document.removeEventListener("pointerdown", mover);
      removeEventListener("scroll", sair);
    };
  }, []);
  if (!dica) return null;
  const esquerda = dica.x > innerWidth - 260;
  return (
    <div className="dica" style={{ left: dica.x + (esquerda ? -14 : 14), top: dica.y + 14, transform: esquerda ? "translateX(-100%)" : "none" }}>
      {dica.texto}
    </div>
  );
}

export function Cartao({ titulo, sub, nota, className = "", children }) {
  return (
    <section className={`cartao ${className}`}>
      {titulo && <h3>{titulo}</h3>}
      {sub && <p className="sub">{sub}</p>}
      {children}
      {nota && <p className="nota">{nota}</p>}
    </section>
  );
}

export function Kpi({ rotulo, icone, valor, formato, legenda, cor = AZUL }) {
  return (
    <div className="cartao kpi">
      <span>{rotulo}</span>
      <i className={`icone fa-solid ${icone}`} style={{ color: cor }} />
      <b><Contar valor={valor} formato={formato} /></b>
      <small>{legenda}</small>
    </div>
  );
}

const Legenda = ({ series }) => (
  <div className="legenda">
    {series.map((s) => <span key={s.nome}><i style={{ background: s.cor }} />{s.nome}</span>)}
  </div>
);

/* Colunas verticais, uma ou mais séries. */
export function Colunas({ categorias, series, formato = numero, dica }) {
  const max = Math.max(1e-9, ...series.flatMap((s) => s.valores.map((v) => v ?? 0)));
  return (
    <>
      {series.length > 1 && <Legenda series={series} />}
      <div className="colunas">
        {categorias.map((c, i) => (
          <div className="grupo" key={c}>
            <div className="pilares">
              {series.map((s) => (
                <div className="pilar" key={s.nome}
                     data-dica={`${s.nome}\n${c}: ${s.valores[i] == null ? OCULTO : formato(s.valores[i])}${dica ? "\n" + dica(i) : ""}`}>
                  {series.length === 1 && <small>{s.valores[i] == null ? "oculto" : formato(s.valores[i])}</small>}
                  <i style={{ height: `${((s.valores[i] ?? 0) / max) * 160}px`, background: s.cor }} />
                </div>
              ))}
            </div>
            <span>{c}</span>
          </div>
        ))}
      </div>
    </>
  );
}

/* Barras horizontais; várias séries ficam agrupadas. */
export function Barras({ categorias, series, formato = porcento, dica }) {
  const max = Math.max(1e-9, ...series.flatMap((s) => s.valores.map((v) => v ?? 0)));
  return (
    <>
      {series.length > 1 && <Legenda series={series} />}
      <ul className="barras">
        {categorias.map((c, i) => (
          <li key={c}>
            <span>{c}</span>
            <div>
              {series.map((s) => (
                <div className="trilha" key={s.nome}
                     data-dica={`${c}\n${s.nome}: ${s.valores[i] == null ? OCULTO : formato(s.valores[i])}${dica ? "\n" + dica(i) : ""}`}>
                  <i style={{ width: `${((s.valores[i] ?? 0) / max) * 85}%`, background: s.cor }} />
                  <b>{s.valores[i] == null ? "oculto" : formato(s.valores[i])}</b>
                </div>
              ))}
            </div>
          </li>
        ))}
      </ul>
    </>
  );
}

/* Linhas no tempo; valores ocultos interrompem a linha. */
export function Linhas({ categorias, series, rotulo = (c) => c }) {
  const L = 900, A = 260, E = 52, B = 26;
  const [foco, setFoco] = useState(null);
  const max = Math.max(1, ...series.flatMap((s) => s.valores.map((v) => v ?? 0))) * 1.08;
  const x = (i) => E + (i * (L - E - 10)) / Math.max(1, categorias.length - 1);
  const y = (v) => A - B - (v / max) * (A - B - 12);
  const caminho = (vs) => vs.map((v, i) => (v == null ? "" : `${i === 0 || vs[i - 1] == null ? "M" : "L"}${x(i)},${y(v)}`)).join("");
  const passo = Math.ceil(categorias.length / 8);
  return (
    <>
      <Legenda series={series} />
      <svg className="linhas" viewBox={`0 0 ${L} ${A}`} onPointerLeave={() => setFoco(null)}>
        {[0, 0.25, 0.5, 0.75, 1].map((f) => (
          <g key={f}>
            <line x1={E} x2={L - 10} y1={y(max * f)} y2={y(max * f)} className="guia" />
            <text x={E - 8} y={y(max * f) + 4} textAnchor="end">{numero(max * f)}</text>
          </g>
        ))}
        {categorias.map((c, i) => i % passo === 0 && <text key={c} x={x(i)} y={A - 6} textAnchor="middle">{rotulo(c)}</text>)}
        {series.map((s) => <path key={s.nome + categorias.length + s.valores[0]} d={caminho(s.valores)} style={{ stroke: s.cor }} />)}
        {foco != null && series.map((s) => s.valores[foco] != null && <circle key={s.nome} cx={x(foco)} cy={y(s.valores[foco])} r="4.5" style={{ fill: s.cor }} />)}
        {categorias.map((c, i) => (
          <rect key={c} x={x(i) - (L - E) / categorias.length / 2} y="0" width={(L - E) / categorias.length} height={A - B}
                onPointerEnter={() => setFoco(i)}
                data-dica={`${rotulo(c)}\n${series.map((s) => `${s.nome}: ${s.valores[i] == null ? OCULTO : numero(s.valores[i])}`).join("\n")}`} />
        ))}
      </svg>
    </>
  );
}

export function Rosca({ partes }) {
  const total = partes.reduce((a, p) => a + (p.valor ?? 0), 0) || 1;
  let acumulado = 0;
  const fatias = partes.map((p) => {
    const de = acumulado;
    acumulado += ((p.valor ?? 0) / total) * 360;
    return `${p.cor} ${de}deg ${acumulado}deg`;
  });
  return (
    <div className="rosca">
      <div className="anel" style={{ background: `conic-gradient(${fatias.join(",")})` }} />
      <div className="legenda">
        {partes.map((p) => (
          <span key={p.nome} data-dica={`${p.nome}\n${p.valor == null ? OCULTO : numero(p.valor) + " pessoas"}`}>
            <i style={{ background: p.cor }} />{p.nome} {p.valor == null ? "oculto" : porcento(p.valor / total)}
          </span>
        ))}
      </div>
    </div>
  );
}

/* Mapa por estado: só ganha cor o estado cujo IC 95% exclui a média; o resto fica neutro. */
export const CORES_UF = { acima: "#E5484D", abaixo: "#1460E6", sem: "#C9D6E8", oculto: "#EEF1F5" };
export const classeUf = (l, media) => (l?.taxa == null ? "oculto" : l.ic_inf > media ? "acima" : l.ic_sup < media ? "abaixo" : "sem");

export function Mapa({ mapa, linhas, media }) {
  const porUf = Object.fromEntries(linhas.map((l) => [l.grupo, l]));
  const texto = { acima: "IC 95% acima da média", abaixo: "IC 95% abaixo da média", sem: "IC 95% inclui a média: diferença pode ser acaso" };
  return (
    <div className="mapa">
      <svg viewBox={`0 0 ${mapa.largura} ${mapa.altura}`} role="img" aria-label="Mapa da reinternação por estado">
        {Object.entries(mapa.estados).map(([uf, e]) => {
          const l = porUf[uf], c = classeUf(l, media);
          const dica = c === "oculto"
            ? `${uf}\nOculto: poucos casos`
            : `${uf}\n${porcento(l.taxa)} voltaram em 30 dias\n${numero(l.reint)} de ${numero(l.n)} pessoas\nIC 95%: ${porcento(l.ic_inf)} a ${porcento(l.ic_sup)}\n${texto[c]} (${porcento(media)})`;
          return <path key={uf} d={e.d} style={{ fill: CORES_UF[c] }} data-dica={dica} className="uf" />;
        })}
        {Object.entries(mapa.estados).map(([uf, e]) => {
          const c = classeUf(porUf[uf], media);
          return <text key={uf} x={e.x} y={e.y}
                       className={`sigla${["DF", "SE", "AL", "RN", "PB", "ES", "RJ"].includes(uf) ? " pequena" : ""}${c === "acima" || c === "abaixo" ? " clara" : ""}`}>{uf}</text>;
        })}
      </svg>
      <div className="legenda">
        <span><i style={{ background: CORES_UF.acima }} />Acima da média (IC 95% exclui {porcento(media)})</span>
        <span><i style={{ background: CORES_UF.abaixo }} />Abaixo da média (IC 95% exclui {porcento(media)})</span>
        <span><i style={{ background: CORES_UF.sem }} />Sem diferença clara</span>
        <span><i style={{ background: CORES_UF.oculto }} />oculto</span>
      </div>
    </div>
  );
}

/* Curva ROC: uma linha por modelo, diagonal = acaso. */
export function Roc({ modelos }) {
  const T = 300, M = 36;
  const x = (v) => M + v * (T - M - 20), y = (v) => T - M - v * (T - M - 8);
  return (
    <>
      <Legenda series={modelos} />
      <svg className="roc" viewBox={`0 0 ${T} ${T}`}>
        {[0, 0.25, 0.5, 0.75, 1].map((t) => (
          <g key={t}>
            <line x1={M} x2={x(1)} y1={y(t)} y2={y(t)} className="guia" />
            <text x={M - 6} y={y(t) + 4} textAnchor="end">{Math.round(t * 100)}%</text>
            <text x={x(t)} y={T - M + 16} textAnchor="middle">{Math.round(t * 100)}%</text>
          </g>
        ))}
        <line x1={x(0)} y1={y(0)} x2={x(1)} y2={y(1)} className="acaso" />
        {modelos.map((m) => (
          <path key={m.nome} d={m.pontos.map(([a, b], i) => `${i ? "L" : "M"}${x(a)},${y(b)}`).join("")} style={{ stroke: m.cor }}
                data-dica={`${m.nome}\nAUC ${m.auc.toFixed(3).replace(".", ",")}`} />
        ))}
        <text x={(M + T) / 2} y={T - 4} textAnchor="middle">Falsos positivos (1 − especificidade)</text>
        <text transform={`translate(10 ${(T - M) / 2}) rotate(-90)`} textAnchor="middle">Sensibilidade</text>
      </svg>
    </>
  );
}
