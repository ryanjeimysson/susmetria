import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "@fontsource/urbanist/400.css";
import "@fontsource/urbanist/500.css";
import "@fontsource/urbanist/600.css";
import "@fontsource/urbanist/700.css";
import "@fortawesome/fontawesome-free/css/all.min.css";
import logo from "./logo.svg";
import "./estilo.css";

// cores do design system
const AZUL = "var(--blue)", VERDE = "var(--green-text)", LIMA = "var(--green)", PERIGO = "var(--danger)", NAVY = "var(--navy)";
const numero = (v) => Math.trunc(v).toLocaleString("pt-BR");
const porcento = (v) => (v * 100).toLocaleString("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + "%";

const MENU = [
  ["visao", "fa-table-cells-large", "Visão geral"],
  ["perfis", "fa-users", "Perfis"],
  ["trajetorias", "fa-pills", "Remédios e tempo"],
  ["oportunidades", "fa-map-location-dot", "Regiões"],
  ["metodo", "fa-circle-question", "Método"],
];

const NOMES = { FEMININO: "Feminino", MASCULINO: "Masculino", BRANCA: "Branca", PARDA: "Parda", PRETA: "Preta",
  AMARELA: "Amarela", INDIGENA: "Indígena", "N/A": "Não informada" };

/* Conta de zero (ou do valor anterior) até o valor final. */
function Contar({ valor, formato = numero }) {
  const parado = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const [atual, setAtual] = useState(parado ? valor : 0);
  useEffect(() => {
    if (parado) return setAtual(valor);
    let quadro, inicio;
    const passo = (t) => {
      inicio ??= t;
      const p = Math.min((t - inicio) / 1200, 1);
      setAtual(valor * (1 - (1 - p) ** 3));
      if (p < 1) quadro = requestAnimationFrame(passo);
    };
    quadro = requestAnimationFrame(passo);
    return () => cancelAnimationFrame(quadro);
  }, [valor, parado]);
  return formato(atual);
}

/* Caixa que acompanha o mouse sobre qualquer elemento com data-dica. */
function Dica() {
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

function Rosca({ valor, cor, rotulo, detalhe }) {
  return (
    <div className="rosca" data-dica={detalhe}>
      <div className="anel" style={{ "--cor": cor, "--angulo": `${valor * 360}deg` }}>
        <b><Contar valor={valor} formato={porcento} /></b>
      </div>
      <span>{rotulo}</span>
    </div>
  );
}

/* Mapa por estado: cor = taxa de reinternação; cinza = oculto (poucos casos). */
const ESCALA = ["#DCE8FD", "#9DBEF7", "#5B90EE", "#1460E6", "#0B3E9A"];
const OCULTO = "var(--surface-alt)";
function Mapa({ mapa, linhas, media }) {
  const [foco, setFoco] = useState(null);
  const porUf = Object.fromEntries(linhas.map((l) => [l.grupo, l]));
  const taxas = linhas.filter((l) => l.taxa != null).map((l) => l.taxa);
  const min = Math.min(...taxas), max = Math.max(...taxas);
  const cor = (t) => (t == null ? OCULTO : ESCALA[Math.min(4, Math.floor(((t - min) / (max - min)) * 5))]);
  const faixa = (i) => porcento(min + ((max - min) * i) / 5);
  return (
    <div className="mapa">
      <svg viewBox={`0 0 ${mapa.largura} ${mapa.altura}`} role="img" aria-label="Mapa da reinternação por estado">
        {Object.entries(mapa.estados).map(([uf, e]) => {
          const l = porUf[uf];
          const dica = l?.taxa == null
            ? `${uf}\nOculto: poucos casos`
            : `${uf}\n${porcento(l.taxa)} voltaram em 30 dias\n${numero(l.reint)} de ${numero(l.n)} pessoas\n${l.taxa > media ? "Acima" : "Abaixo"} da média (${porcento(media)})`;
          return (
            <path key={uf} d={e.d} style={{ fill: cor(l?.taxa) }} data-dica={dica}
                  className={foco === uf ? "uf foco" : "uf"}
                  onPointerEnter={() => setFoco(uf)} onPointerLeave={() => setFoco(null)} />
          );
        })}
        {Object.entries(mapa.estados).map(([uf, e]) => (
          <text key={uf} x={e.x} y={e.y}
                className={`sigla${["DF", "SE", "AL", "RN", "PB", "ES", "RJ"].includes(uf) ? " pequena" : ""}${[ESCALA[3], ESCALA[4]].includes(cor(porUf[uf]?.taxa)) ? " clara" : ""}`}>{uf}</text>
        ))}
      </svg>
      <div className="escala">
        {ESCALA.map((c, i) => <span key={c}><i style={{ background: c }} />{faixa(i)} a {faixa(i + 1)}</span>)}
        <span><i style={{ background: OCULTO }} />oculto</span>
      </div>
    </div>
  );
}

function Cartao({ titulo, nota, largo, children }) {
  return (
    <section className={largo ? "cartao largo" : "cartao"}>
      <h3>{titulo}</h3>
      {children}
      {nota && <p className="nota">{nota}</p>}
    </section>
  );
}

/* Barras horizontais com intervalo de 95% e linha da média geral. */
function Taxas({ linhas, media, ordenar }) {
  let d = linhas.filter((l) => l.taxa != null);
  if (ordenar) d = [...d].sort((a, b) => b.taxa - a.taxa);
  const max = Math.max(...d.map((l) => l.ic_sup), media) * 1.05;
  const pos = (v) => `${(v / max) * 100}%`;
  return (
    <ul className="taxas">
      {d.map((l) => (
        <li key={l.grupo} data-dica={`${NOMES[l.grupo] ?? l.grupo}\n${porcento(l.taxa)} voltaram em 30 dias\n${numero(l.reint)} de ${numero(l.n)} pessoas\nIntervalo de 95%: ${porcento(l.ic_inf)} a ${porcento(l.ic_sup)}`}>
          <span className="rotulo">{NOMES[l.grupo] ?? l.grupo}</span>
          <span className="trilha">
            <i className="barra" style={{ width: pos(l.taxa) }} />
            <i className="intervalo" style={{ left: pos(l.ic_inf), width: pos(l.ic_sup - l.ic_inf) }} />
            <i className="media" style={{ left: pos(media) }} />
          </span>
          <b>{porcento(l.taxa)}</b>
        </li>
      ))}
    </ul>
  );
}

/* Colunas verticais, com uma ou mais séries. */
function Colunas({ categorias, series, formato = numero }) {
  const max = Math.max(...series.flatMap((s) => s.valores.map((v) => v ?? 0)));
  return (
    <>
      {series.length > 1 && (
        <div className="legenda">
          {series.map((s) => <span key={s.nome}><i style={{ background: s.cor }} />{s.nome}</span>)}
        </div>
      )}
      <div className="colunas">
        {categorias.map((c, i) => (
          <div className="grupo" key={c}>
            <div className="pilares">
              {series.map((s) => (
                <div className="pilar" key={s.nome}
                     data-dica={`${s.nome}\n${c}: ${s.valores[i] == null ? "oculto (grupo pequeno)" : formato(s.valores[i])}`}>
                  <small>{s.valores[i] == null ? "oculto" : formato(s.valores[i])}</small>
                  <i style={{ height: `${((s.valores[i] ?? 0) / max) * 150}px`, background: s.cor }} />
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

function App() {
  const [dados, setDados] = useState(null);
  const [erro, setErro] = useState(false);
  const [ativo, setAtivo] = useState("visao");

  useEffect(() => {
    fetch("/api/dados")
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then(setDados)
      .catch(() => setErro(true));
  }, []);

  useEffect(() => {
    if (!dados) return;
    const olho = new IntersectionObserver((itens) => itens.forEach((i) => {
      if (i.isIntersecting) { i.target.classList.add("visivel"); olho.unobserve(i.target); }
    }), { threshold: 0.15 });
    document.querySelectorAll(".cartao").forEach((c) => olho.observe(c));
    return () => olho.disconnect();
  }, [dados]);

  if (erro) return <p className="aviso">Não foi possível carregar os dados da API.</p>;
  if (!dados) return <p className="aviso">Carregando…</p>;

  const { resumo: r, perfis, contagens, remedios, mapa } = dados;
  const media = r.reinternados / r.elegiveis;
  const dim = (nome) => perfis.filter((p) => p.dimensao === nome);
  const contagem = (nome) => contagens.filter((c) => c.dimensao === nome);
  const drogas = [["Dapagliflozina", AZUL], ["Sacubitril-valsartana", VERDE]];
  const anos = [...new Set(contagem("Dapagliflozina").map((c) => String(c.grupo)))].sort();
  const regioes = ["Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"];

  const anterior = dim("Internação anterior");
  const com = anterior.find((l) => l.grupo === "Já tinha internação");
  const sem = anterior.find((l) => l.grupo === "Sem internação anterior");

  const kpis = [
    ["fa-users", AZUL, "#fff", "Pacientes internados por I50", r.pacientes, numero],
    ["fa-rotate-left", LIMA, "#012032", "Voltaram em até 30 dias", r.reinternados, numero],
    ["fa-percent", NAVY, "#fff", "Taxa de reinternação", media, porcento],
    ["fa-file-medical", PERIGO, "#fff", "Óbitos no primeiro episódio", r.obitos, numero],
  ];

  return (
    <>
      <nav className="lado">
        <img className="logo" src={logo} alt="Susmetria" />
        {MENU.map(([id, icone, nome]) => (
          <a key={id} href={`#${id}`} aria-label={nome}
             className={ativo === id ? "ativo" : ""} onClick={() => setAtivo(id)}>
            <i className={`fa-solid ${icone}`} /><span>{nome}</span>
          </a>
        ))}
      </nav>

      <Dica />
      <main>
        <header>
          <img className="logo-topo" src={logo} alt="Susmetria" />
          <div className="perfil">
            <span className="avatar">R</span><span><b>Ryan</b><small>Equipe Susmetria</small></span>
          </div>
        </header>

        <div className="pagina">
        <div className="conteudo">

        <div id="visao">
          <h1>Olá, Ryan</h1>
          <p className="pergunta">Quem volta ao hospital depois de internar por insuficiência cardíaca?</p>
          <div className="chips"><span className="chip">Insuficiência cardíaca (I50)</span><span className="chip">Coorte Nexus · SUS</span><span className="chip">2022 a 2025 · Brasil</span><span className="chip ok">Primeira versão · sem ajuste</span></div>
          <div className="kpis">
            {kpis.map(([icone, cor, tinta, rotulo, valor, formato]) => (
              <div className="cartao" key={rotulo}>
                <i className={`icone fa-solid ${icone}`} style={{ background: cor, color: tinta }} />
                <span>{rotulo}</span><b><Contar valor={valor} formato={formato} /></b>
              </div>
            ))}
          </div>
          <p className="nota">Taxa calculada sobre {numero(r.elegiveis)} pessoas que tiveram alta com vida até 01/12/2025.</p>
        </div>

        <h2 id="perfis">Perfis de vulnerabilidade</h2>
        <p className="nota">Percentual que voltou em 30 dias. Linha vermelha = média geral. Traço escuro = intervalo de 95%.</p>
        <div className="grade">
          <Cartao titulo="Internação anterior" nota="Só enxerga internações a partir de 2022."><Taxas linhas={dim("Internação anterior")} media={media} /></Cartao>
          <Cartao titulo="Passagem pela UTI"><Taxas linhas={dim("UTI")} media={media} /></Cartao>
          <Cartao titulo="Idade"><Taxas linhas={dim("Idade")} media={media} /></Cartao>
          <Cartao titulo="Sexo"><Taxas linhas={dim("Sexo")} media={media} /></Cartao>
          <Cartao titulo="Raça/cor" nota="N/A = não informada. Grupos pequenos foram ocultados."><Taxas linhas={dim("Raça/cor")} media={media} /></Cartao>
          <Cartao titulo="Com cada comorbidade registrada antes" nota="Só diagnóstico principal; falta de registro não significa ausência da doença.">
            <Taxas linhas={dim("Comorbidade isolada")} media={media} ordenar />
          </Cartao>
          <Cartao titulo="Combinações de comorbidades" largo><Taxas linhas={dim("Comorbidades")} media={media} ordenar /></Cartao>
        </div>

        <h2 id="trajetorias">Trajetórias e medicamentos</h2>
        <div className="grade">
          <Cartao titulo="Dias até a primeira volta" nota="Quem teve alta mais tarde foi acompanhado por menos tempo.">
            <Colunas categorias={contagem("intervalo").map((c) => c.grupo)}
                     series={[{ nome: "Pessoas", cor: AZUL, valores: contagem("intervalo").map((c) => c.n) }]} />
          </Cartao>
          <Cartao titulo="Pessoas com registro do remédio por ano" nota="Entre quem internou por I50. Dapagliflozina também é usada para diabetes.">
            <Colunas categorias={anos}
                     series={drogas.map(([nome, cor]) => ({ nome, cor, valores: anos.map((a) => contagem(nome).find((c) => String(c.grupo) === a)?.n) }))} />
          </Cartao>
        </div>

        <h2 id="oportunidades">Mapa de oportunidades</h2>
        <div className="grade">
          <Cartao titulo="Reinternação por região de residência"><Taxas linhas={dim("Região")} media={media} ordenar /></Cartao>
          <Cartao titulo="Registro de remédios por região" nota="Registro no SUS (APAC), não uso real.">
            <Colunas categorias={regioes} formato={porcento}
                     series={drogas.map(([nome, cor]) => ({ nome, cor, valores: regioes.map((g) => remedios.find((x) => x.dimensao === nome && x.grupo === g)?.taxa) }))} />
          </Cartao>
          <Cartao titulo="Mapa da reinternação por estado" nota="Passe o mouse para ver os detalhes. Estado de residência do paciente.">
            <Mapa mapa={mapa} linhas={dim("Estado")} media={media} />
          </Cartao>
          <Cartao titulo="Ranking por estado" nota="Estados com poucos casos foram ocultados. Intervalos largos = número instável.">
            <Taxas linhas={dim("Estado")} media={media} ordenar />
          </Cartao>
        </div>
        <div className="kpis dois">
          <div className="cartao"><b><Contar valor={r.diarias_mediana} /></b><span>diárias por episódio (mediana)</span></div>
          <div className="cartao"><b>R$ <Contar valor={r.valor_medio} /></b><span>valor médio por episódio</span></div>
        </div>

        <section className="cartao" id="metodo">
          <h2>Fontes e método</h2>
          <ul>
            <li>Entra o primeiro episódio com I50 de cada adulto no período. Nova entrada até 1 dia após a alta conta como o mesmo episódio.</li>
            <li>Reinternação = nova internação, por qualquer causa, de 2 a 30 dias após a alta. Mortes fora do hospital não aparecem.</li>
            <li>Comparações brutas: mostram associação, não causa, e não servem para decidir sobre um paciente.</li>
            <li>A coorte exige registros repetidos e não representa todos os usuários do SUS. Atenção básica não está incluída.</li>
            <li>Células com menos de 10 pessoas são ocultadas.</li>
          </ul>
          <p className="nota">
            Dados: Nexus Cardiometabólico — Study a thon Dasa Brasil 2026, Precision Data, versão 2026.11, sob Termos de Uso de Dados v1.0.
            Oliveira JCB, Sarmento TTR, Rocha DMUP, et al. Nexus: A Deterministic Linkage Framework for Constructing Longitudinal Real-World Data
            in Brazil's Public Health System. Pharmacoepidemiol Drug Saf. 2026;35(6):e70391. doi:10.1002/pds.70391
          </p>
        </section>
        </div>

        <aside className="lateral">
          <div className="cartao ficha">
            <div className="retrato"><i className="fa-solid fa-user-doctor" /></div>
            <h2>Ryan</h2>
            <span className="chip ok">Equipe Susmetria</span>
            <p className="nota">Study-a-thon Dasa Brasil 2026</p>
          </div>
          <div className="cartao destaque">
            <span>Principal diferença até agora</span>
            <b><Contar valor={com.taxa} formato={porcento} /></b>
            <p>voltaram em 30 dias entre quem já tinha internação, contra {porcento(sem.taxa)} entre os demais.</p>
            <small>Sem ajuste: é associação, não causa.</small>
          </div>
          <div className="cartao roscas">
            <Rosca valor={media} cor={LIMA} rotulo="voltaram em 30 dias" detalhe={`${numero(r.reinternados)} de ${numero(r.elegiveis)} pessoas`} />
            <Rosca valor={r.pct_uti} cor={AZUL} rotulo="passaram pela UTI" detalhe="Entre quem teve alta com vida" />
            <Rosca valor={r.obitos / r.pacientes} cor={PERIGO} rotulo="óbito no 1º episódio" detalhe={`${numero(r.obitos)} de ${numero(r.pacientes)} pessoas`} />
          </div>
        </aside>
        </div>
      </main>
    </>
  );
}

createRoot(document.getElementById("root")).render(<App />);
