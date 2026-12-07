import { useEffect, useRef, useState } from "react";
import { AZUL, TEAL, CLARO, LARANJA, numero, porcento, Contar, Cartao, Kpi, Colunas, Barras, Linhas, Rosca, Mapa, Roc, classeUf } from "./graficos";

const FAIXAS = ["18-39", "40-49", "50-59", "60-69", "70-79", "80+"];
const REGIOES = ["Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"];
const COMORBIDADES = ["Hipertensão", "Diabetes", "Doença isquêmica", "Cerebrovascular", "Obesidade"];
const FILTROS = [
  ["ano", "Ano da internação", ["2023", "2024"].map((v) => [v, v])],
  ["faixa", "Faixa etária", FAIXAS.map((v) => [v, v + " anos"])],
  ["sexo", "Sexo", [["FEMININO", "Feminino"], ["MASCULINO", "Masculino"]]],
  ["regiao", "Região de residência", REGIOES.map((v) => [v, v])],
];

/* contas sobre as células [pessoas, voltaram]; null = oculto */
const div = (a, b) => (a == null || !b ? null : a / b);
const n = (c) => (c == null ? null : Array.isArray(c) ? c[0] : c);
const taxa = (c) => (c == null ? null : div(c[1], c[0]));
const soma = (t) => Object.values(t).some((v) => v == null) ? null : Object.values(t).reduce((a, v) => a + n(v), 0);
const parte = (t, chave) => div(n(t[chave]), soma(t));
const detalhe = (c) => (c == null ? "" : `${numero(c[1])} de ${numero(c[0])} voltaram`);

function Titulo({ titulo, sub }) {
  return <div className="titulo"><h1>{titulo}</h1><p>{sub}</p></div>;
}

/* Menu de escolha próprio (no lugar do menu nativo do sistema). */
function Escolha({ nome, valor, opcoes, aoEscolher }) {
  const [aberto, setAberto] = useState(false);
  const raiz = useRef(null);
  const todas = [["", "Todos"], ...opcoes];
  const atual = todas.find(([v]) => v === valor) ?? todas[0];
  useEffect(() => {
    if (!aberto) return;
    const fora = (e) => !raiz.current?.contains(e.target) && setAberto(false);
    document.addEventListener("pointerdown", fora);
    return () => document.removeEventListener("pointerdown", fora);
  }, [aberto]);
  const tecla = (e) => {
    const itens = [...raiz.current.querySelectorAll("[role=option]")];
    const i = itens.indexOf(document.activeElement);
    if (e.key === "Escape") { setAberto(false); raiz.current.querySelector("button").focus(); }
    else if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      if (!aberto) return setAberto(true);
      itens[(i + (e.key === "ArrowDown" ? 1 : -1) + itens.length) % itens.length]?.focus();
    }
  };
  return (
    <div className="escolha" ref={raiz} onKeyDown={tecla}>
      <span>{nome}</span>
      <button type="button" aria-haspopup="listbox" aria-expanded={aberto} onClick={() => setAberto(!aberto)}>
        {atual[1]}<i className="fa-solid fa-chevron-down" />
      </button>
      {aberto && (
        <ul role="listbox" aria-label={nome}>
          {todas.map(([v, r]) => (
            <li key={v} role="option" tabIndex={-1} aria-selected={v === valor} autoFocus={v === valor}
                ref={(el) => v === valor && el?.focus()}
                onClick={() => { aoEscolher(v); setAberto(false); }}
                onKeyDown={(e) => e.key === "Enter" && (aoEscolher(v), setAberto(false))}>
              {r}{v === valor && <i className="fa-solid fa-check" />}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function Filtros({ filtro, setFiltro }) {
  const [campo, valor] = filtro.split(":");
  return (
    <div className="cartao filtros">
      {FILTROS.map(([id, nome, opcoes]) => (
        <Escolha key={id} nome={nome} valor={campo === id ? valor : ""} opcoes={opcoes}
                 aoEscolher={(v) => setFiltro(v ? `${id}:${v}` : "todos")} />
      ))}
      <button className="limpar" onClick={() => setFiltro("todos")} disabled={filtro === "todos"}>Limpar filtros</button>
      <small>Um filtro por vez, para não expor grupos pequenos.</small>
    </div>
  );
}

const MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];
const mesCurto = (m) => `${MESES[+m.slice(5) - 1]}/${m.slice(2, 4)}`;

export function VisaoGeral({ dados, filtro, setFiltro }) {
  const s = dados.segmentos[filtro];
  const [campo, valor] = filtro.split(":");
  const mensal = campo === "ano"
    ? Object.keys(dados.segmentos.todos.mensal).filter((m) => m.startsWith(valor))
    : Object.keys(s.mensal);
  const fonte = campo === "ano" ? dados.segmentos.todos : s;
  const total = s.elegiveis.total;
  const media = dados.resumo.reinternados / dados.resumo.elegiveis;
  const ant = [s.f_anterior.sim, s.f_anterior.nao];
  const porRegiao = dados.perfis.filter((p) => p.dimensao === "Região" && p.taxa != null).sort((a, b) => b.taxa - a.taxa);

  return (
    <>
      <Titulo titulo="Panorama Cardiovascular" sub="Uma visão integrada das internações, reinternações e trajetórias assistenciais de pacientes com insuficiência cardíaca." />
      <Filtros filtro={filtro} setFiltro={setFiltro} />
      <div className="kpis cinco">
        <Kpi rotulo="Pacientes analisados" icone="fa-users" valor={soma(s.obito)} legenda="adultos na coorte: 1ª internação por I50, 2023–2024" />
        <Kpi rotulo="Internações registradas" icone="fa-hospital" cor={TEAL} valor={s.episodios.total} legenda="episódios por insuficiência cardíaca" />
        <Kpi rotulo="Taxa de reinternação" icone="fa-rotate-left" cor={LARANJA} valor={taxa(total)} formato={porcento} legenda={total?.[1] != null ? `${numero(total[1])} reinternações entre ${numero(total[0])} com alta viva` : "2 a 30 dias após a alta"} />
        <Kpi rotulo="Mortalidade hospitalar" icone="fa-heart-crack" valor={parte(s.obito, "sim")} formato={porcento} legenda="no primeiro episódio" />
        <Kpi rotulo="Idade média" icone="fa-calendar" cor={TEAL} valor={s.idade_media} formato={(v) => v.toLocaleString("pt-BR", { maximumFractionDigits: 1 })} legenda="anos" />
      </div>

      <Cartao titulo="Evolução mensal" sub="Primeira internação de cada pessoa, pelo mês de entrada" nota="Só entram as primeiras internações por I50 de 2023 e 2024, todas com 30 dias de acompanhamento. Com filtro, meses com menos de 10 voltas não aparecem na linha de voltas.">
        <Linhas categorias={mensal} rotulo={mesCurto}
                series={[{ nome: "Primeiras internações", cor: AZUL, valores: mensal.map((m) => fonte.mensal[m]) },
                         { nome: "Voltaram em 30 dias", cor: TEAL, valores: mensal.map((m) => fonte.mensal_volta[m]) }]} />
      </Cartao>

      <div className="grade dois-um">
        <Cartao titulo="Pacientes por faixa etária" sub="Quem teve alta com vida">
          <Colunas categorias={FAIXAS} dica={(i) => detalhe(s.faixa[FAIXAS[i]])}
                   series={[{ nome: "Pessoas", cor: AZUL, valores: FAIXAS.map((f) => n(s.faixa[f])) }]} />
        </Cartao>
        <Cartao titulo="Distribuição por sexo">
          <Rosca partes={[{ nome: "Feminino", cor: TEAL, valor: n(s.sexo.FEMININO) }, { nome: "Masculino", cor: AZUL, valor: n(s.sexo.MASCULINO) }]} />
        </Cartao>
      </div>

      <div className="grade">
        <Cartao titulo="Acompanhamento especializado* (SIA)" sub="% dos pacientes com registro ambulatorial do grupo" nota="*CID principal em registro ambulatorial (SIA) nos 365 dias anteriores, sim/não: mostra quem é tratado no SUS especializado por aquilo (APAC, procedimento), não é prevalência; a presença real das doenças é bem maior.">
          <Barras categorias={COMORBIDADES} series={[{ nome: "Pacientes", cor: AZUL, valores: COMORBIDADES.map((c) => div(n(s["c_" + c].sim), n(total))) }]} />
        </Cartao>
        <Cartao titulo="Reinternação por região" sub="% que voltou em 30 dias">
          <Barras categorias={REGIOES} dica={(i) => detalhe(s.regiao[REGIOES[i]])}
                  series={[{ nome: "Reinternação", cor: TEAL, valores: REGIOES.map((r) => taxa(s.regiao[r])) }]} />
        </Cartao>
      </div>

      <h2>Principais observações</h2>
      <p className="nota">Dois denominadores: a coorte tem {numero(dados.resumo.pacientes)} pacientes (todos com a 1ª internação por I50). Destes, {numero(dados.resumo.elegiveis)} tiveram alta com vida e 30 dias de acompanhamento; é sobre eles que se mede a reinternação ({numero(dados.resumo.reinternados)} no total). Reinternação = nova internação de 2 a 30 dias após a alta; entradas com até 1 dia de intervalo contam como o mesmo episódio.</p>

      <div className="grade tres">
        <Cartao className="obs"><em>DADO REAL · SEM AJUSTE</em><h3>Quem já vinha internando é o grupo de maior risco</h3>
          <p>{taxa(ant[0]) == null || taxa(ant[1]) == null ? "Grupo pequeno neste recorte." : `${porcento(taxa(ant[0]))} contra ${porcento(taxa(ant[1]))} entre quem não tinha internação anterior (diferença de ${(100 * (taxa(ant[0]) - taxa(ant[1]))).toLocaleString("pt-BR", { maximumFractionDigits: 1 })} p.p.). Sugere um marcador de gravidade, não uma causa.`}</p></Cartao>
        <Cartao className="obs"><em>DADO REAL · SEM AJUSTE</em><h3>Reinternação parecida com e sem UTI</h3>
          <p>{taxa(s.f_uti.sim) == null || taxa(s.f_uti.nao) == null ? "Grupo pequeno neste recorte." : `Proporções próximas entre os grupos: ${porcento(taxa(s.f_uti.sim))} com UTI e ${porcento(taxa(s.f_uti.nao))} sem UTI tiveram reinternação em 30 dias.`}</p></Cartao>
        <Cartao className="obs"><em>COORTE · SEM AJUSTE</em><h3>Há diferença entre regiões</h3>
          <p>{porRegiao[0].grupo}: {porcento(porRegiao[0].taxa)}; {porRegiao.at(-1).grupo}: {porcento(porRegiao.at(-1).taxa)}. Média da coorte analisada: {porcento(media)}.</p></Cartao>
      </div>

      <h2>Quatro dimensões conectadas</h2>
      <div className="grade quatro">
        {[["perfis", "Perfil dos pacientes", "Quem são e o que carregam de histórico."],
          ["trajetorias", "Trajetórias assistenciais", "O caminho antes e depois da internação."],
          ["trajetorias", "Continuidade do tratamento", "Registros de medicamentos após a alta."],
          ["preditiva", "Inteligência preditiva", "Modelos de risco e o desempenho deles."]].map(([id, t, d], i) => (
          <a className="cartao passo" href={`#/${id}`} key={t}><b>{i + 1}</b><h3>{t}</h3><p>{d}</p></a>
        ))}
      </div>
    </>
  );
}

export function Perfis({ dados, filtro, setFiltro }) {
  const s = dados.segmentos[filtro];
  const total = n(s.elegiveis.total);
  const voltou = s.elegiveis.total?.[1];
  const linhasMatriz = Object.entries(s.combinacao).sort((a, b) => (n(b[1]) ?? 0) - (n(a[1]) ?? 0));
  const media = taxa(s.elegiveis.total);
  const flags = [["f_multi", "2 ou mais comorbidades"], ["f_anterior", "Internação prévia (365 dias)"], ["f_uti", "Passou pela UTI"], ["f_remedio", "Registro de medicamento"], ["f_idoso", "70 anos ou mais"]];
  const entre = (t, comVolta) => {
    if (!t.sim || voltou == null) return null;
    return comVolta ? div(t.sim[1], voltou) : div(t.sim[0] - t.sim[1], total - voltou);
  };
  const ant = ["0", "1", "2", "3+"];
  const perm = ["0-2", "3-5", "6-10", "11-20", "21+"];
  const somaPerm = (u) => perm.map((p) => {
    const cs = u.map((x) => s.permanencia[`${p}|${x}`]);
    return cs.some((c) => c == null) ? null : cs[0] + (cs[1] ?? 0);
  });
  const pct = (vs) => { const t = vs.reduce((a, v) => a + (v ?? 0), 0); return vs.map((v) => div(v, t)); };
  const perfis = [["idosos", "Idosos com múltiplas comorbidades", "70 anos ou mais e 2+ registradas"],
    ["recorrente", "Histórico recorrente", "2 ou mais internações nos 365 dias antes"],
    ["complexo", "Maior complexidade hospitalar", "passaram pela UTI"]];

  return (
    <>
      <Titulo titulo="Perfis de Vulnerabilidade" sub="Explore características clínicas e assistenciais associadas a diferentes padrões de desfecho hospitalar." />
      <Filtros filtro={filtro} setFiltro={setFiltro} />
      <div className="kpis">
        <Kpi rotulo="Múltiplas comorbidades" icone="fa-layer-group" valor={div(n(s.f_multi.sim), total)} formato={porcento} legenda="2 ou mais registradas" />
        <Kpi rotulo="Com histórico de internação" icone="fa-clock-rotate-left" cor={TEAL} valor={div(n(s.f_anterior.sim), total)} formato={porcento} legenda="nos 365 dias antes" />
        <Kpi rotulo="Com internação em UTI" icone="fa-bed-pulse" cor={LARANJA} valor={div(n(s.f_uti.sim), total)} formato={porcento} legenda="no episódio analisado" />
        <Kpi rotulo="3 ou mais internações antes" icone="fa-repeat" valor={div(n(s.f_tres.sim), total)} formato={porcento} legenda="nos 365 dias antes" />
      </div>

      <Cartao titulo="Matriz de comorbidades" sub="Combinações registradas junto da insuficiência cardíaca. Laranja = acima da média do recorte.">
        <div className="rolagem">
          <table>
            <thead><tr><th>IC</th><th>HAS</th><th>DM</th><th>DIC</th><th>Frequência</th><th>Pacientes</th><th>Reinternação</th></tr></thead>
            <tbody>
              {linhasMatriz.map(([nome, c]) => (
                <tr key={nome} data-dica={`${nome}\n${c == null ? "oculto (grupo pequeno)" : detalhe(c)}`}>
                  {[true, nome.includes("Hipertensão"), nome.includes("Diabetes"), nome.includes("isquêmica")].map((v, i) => <td key={i}><span className={v ? "ponto sim" : "ponto"} /></td>)}
                  <td className="freq"><i style={{ width: `${(div(n(c), total) ?? 0) * 100}%` }} /></td>
                  <td>{c == null ? "oculto" : numero(c[0])}</td>
                  <td className={taxa(c) > media ? "alto" : ""}>{c == null ? "oculto" : porcento(taxa(c))}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Cartao>

      <Cartao titulo="Com vs. sem reinternação" sub="% de cada grupo que tinha a característica">
        <Barras categorias={flags.map((f) => f[1])}
                series={[{ nome: "Voltou em 30 dias", cor: LARANJA, valores: flags.map(([f]) => entre(s[f], true)) },
                         { nome: "Não voltou", cor: CLARO, valores: flags.map(([f]) => entre(s[f], false)) }]} />
      </Cartao>

      <div className="grade tres">
        <Cartao titulo="Reinternação por faixa etária">
          <Colunas categorias={FAIXAS} formato={porcento} dica={(i) => detalhe(s.faixa[FAIXAS[i]])}
                   series={[{ nome: "Reinternação", cor: AZUL, valores: FAIXAS.map((f) => taxa(s.faixa[f])) }]} />
        </Cartao>
        <Cartao titulo="Reinternação por internações anteriores">
          <Colunas categorias={ant} formato={porcento} dica={(i) => detalhe(s.anteriores[ant[i]])}
                   series={[{ nome: "Reinternação", cor: TEAL, valores: ant.map((a) => taxa(s.anteriores[a])) }]} />
        </Cartao>
        <Cartao titulo="Tempo de internação (dias)" sub="% dentro de cada grupo">
          <Colunas categorias={perm} formato={porcento}
                   series={[{ nome: "Pacientes", cor: AZUL, valores: pct(somaPerm(["sim", "nao"])) },
                            { nome: "Com UTI", cor: TEAL, valores: pct(somaPerm(["sim"])) }]} />
        </Cartao>
      </div>

      <h2>Perfis identificados</h2>
      <div className="grade tres">
        {perfis.map(([id, nome, regra]) => {
          const c = s["perfil_" + id].sim;
          return (
            <Cartao key={id} className="obs">
              <em>{regra}</em><h3>{nome}</h3>
              <dl>
                <dt>Pacientes</dt><dd><Contar valor={n(c)} /></dd>
                <dt>Idade média</dt><dd>{s["idade_" + id]?.toLocaleString("pt-BR") ?? "oculto"}</dd>
                <dt>Reinternação 30 dias</dt><dd><Contar valor={taxa(c)} formato={porcento} /></dd>
              </dl>
            </Cartao>
          );
        })}
      </div>
      <p className="info"><i className="fa-solid fa-circle-info" />Os grupos se sobrepõem e as comparações são brutas: indicam associação, não causa, e não servem para decidir sobre um paciente.</p>
    </>
  );
}

const ETAPAS = [["antes", "Primeiro registro"], ["antes", "Comorbidades"], ["antes", "Consultas"], ["hosp", "Internação por IC"],
  ["hosp", "Alta"], ["depois", "Registro de medicamento"], ["atencao", "Nova internação"]];
const ESPERAS = ["Mesmo mês", "1 mês", "2 meses", "3 meses", "4-6", "Mais de 6"];

export function Trajetorias({ dados, filtro, setFiltro }) {
  const s = dados.segmentos[filtro];
  const [campo, valor] = filtro.split(":");
  const total = n(s.elegiveis.total);
  const fonte = campo === "ano" ? dados.segmentos.todos : s;
  const tris = Object.keys(fonte.tri_dapa).filter((t) => campo !== "ano" || t.startsWith(valor));
  const curva = (g) => {
    let acc = 0, falta = false;
    const vals = ["1", "3", "6", "12", "não"].map((m) => s.curva[`${g}|${m}`]);
    const t = vals.some((v) => v == null) ? null : vals.reduce((a, v) => a + v, 0);
    return vals.slice(0, 4).map((v) => { falta ||= v == null; acc += v ?? 0; return falta ? null : div(acc, t); });
  };
  return (
    <>
      <Titulo titulo="Trajetórias Assistenciais" sub="Compreenda o caminho percorrido pelos pacientes antes e depois de uma internação." />
      <section className="jornada">
        <em>EXEMPLO ILUSTRATIVO — NÃO É UM PACIENTE REAL</em>
        <h3>Como é uma trajetória</h3>
        <ol>{ETAPAS.map(([tipo, nome]) => <li key={nome} className={tipo}><i />{nome}</li>)}</ol>
        <div className="legenda">
          {[["antes", "Antes"], ["hosp", "Hospitalização"], ["depois", "Após a alta"], ["atencao", "Ponto de atenção"]].map(([c, r]) => <span key={c} className={c}><i />{r}</span>)}
        </div>
      </section>

      {dados.poster && (<>
        <h2>Motivo das internações</h2>
        <div className="grade">
          {[["motivo_reinternacao", "Por que voltaram (reinternação em 30 dias)", "internações de retorno (uma por paciente)"],
            ["motivo_internacao_previa", "Internações nos 365 dias anteriores (SIH)", "internações, não pacientes: quem internou três vezes conta três"]].map(([k, t, unidade]) => {
            const m = dados.poster[k];
            const gs = Object.entries(m.grupos).sort((a, b) => (a[0] === "Outros") - (b[0] === "Outros") || b[1].n - a[1].n);
            return (
              <Cartao key={k} titulo={t} sub={`CID principal agrupado · ${numero(m.total)} ${unidade}`}
                      nota={`Coorte toda, sem filtro. Grupos com menos de 10 vão para Outros. Mais comuns em Outros: ${m.outros_top.map((o) => `${o.cid} ${o.nome} (${porcento(o.pct)})`).join("; ")}.`}>
                <Barras categorias={gs.map(([g]) => g)} dica={(i) => `${numero(gs[i][1].n)} internações`}
                        series={[{ nome: "% das internações", cor: AZUL, valores: gs.map(([, v]) => v.pct) }]} />
              </Cartao>
            );
          })}
        </div>
        <Cartao titulo="Histórico de 365 dias por grupo clínico (preditores)" sub="Internação prévia só do SIH · acompanhamento especializado só do SIA (sim/não)"
                nota={`SIH = motivo de uma internação (evento clínico). SIA = justificativa de cobrança de procedimento ou remédio de alto custo (ex.: N18 da diálise, I50 da dispensação de sacubitril): mostra que a pessoa é tratada no SUS especializado por aquilo, não que adoeceu naquele mês. Por isso o SIA entra como sim/não, nunca como contagem. Reinternação = % de quem tinha o registro que voltou em 30 dias. OR ajustado por idade, sexo, ano, região e todos os grupos da tabela com 50+ expostos. Células com menos de 10 ocultas (—). Média da coorte: ${porcento(dados.poster.taxa)}.`}>
          <div className="rolar"><table className="tabela-uf tabela-grupos"><thead>
            <tr><th rowSpan="2">Grupo</th><th colSpan="3">Internação prévia (SIH)</th><th colSpan="3">Acompanhamento especializado (SIA)</th></tr>
            <tr><th>Pacientes</th><th>Reinternação</th><th>OR ajustado (IC 95%)</th><th>Pacientes</th><th>Reinternação</th><th>OR ajustado (IC 95%)</th></tr></thead>
            <tbody>{dados.poster.tabela_cids.map((t) => {
              const cel = (f) => { const l = dados.poster.por_grupo.find((x) => x.grupo === t.grupo && x.fonte === f);
                if (!l?.n) return [<td key="a">—</td>, <td key="b">—</td>, <td key="c">—</td>];
                const o = l.or_ajustado, sig = o && (o.ic_inf > 1 || o.ic_sup < 1);
                return [<td key="a">{numero(l.n)} <small>({porcento(l.prevalencia)})</small></td>, <td key="b">{porcento(l.taxa)}</td>,
                        <td key="c" className={sig ? (o.or > 1 ? "sig-alto" : "sig-baixo") : ""}>{o ? `${d2(o.or)} (${d2(o.ic_inf)}–${d2(o.ic_sup)})` : "—"}</td>]; };
              return <tr key={t.grupo}><td>{t.grupo}</td>{cel("SIH")}{cel("SIA")}</tr>; })}</tbody></table></div>
        </Cartao>
        <Cartao titulo="Tabela de grupos clínicos de CID-10" sub="Fechada e publicada antes de rodar a associação · mutuamente exclusivos, nesta ordem (o primeiro que casar vence)"
                nota="Aplicada ao CID principal. Grupos do histórico de 365 dias são preditores; grupos do motivo da reinternação só descrevem o desfecho. Síndrome edemigênica é limitação declarada: o edema pode ser cardíaco, renal ou de volemia, e o grupo reflete o CID declarado no atendimento, não um esclarecimento diagnóstico que o registro não consegue dar.">
          <table className="tabela-uf"><thead><tr><th>#</th><th>Grupo</th><th>CIDs</th></tr></thead>
            <tbody>{dados.poster.tabela_cids.map((t) => <tr key={t.ordem}><td>{t.ordem}</td><td>{t.grupo}</td><td>{t.cids}</td></tr>)}
              <tr><td>—</td><td>Outros</td><td>demais códigos</td></tr></tbody></table>
        </Cartao>
        <p className="info"><i className="fa-solid fa-circle-info" />O desfecho é reinternação por qualquer causa: no Medicare, só 35,2% das reinternações em 30 dias após IC foram pela própria IC (Dharmarajan et al., JAMA 2013). Os grupos clínicos foram definidos com a mentoria antes da análise, inspirados nos precipitantes do OPTIMIZE-HF (Fonarow et al., 2008); não são uma classificação validada. O CID principal indica o motivo registrado, não garante a causa real.</p>
      </>)}

      <h2>Continuidade do tratamento</h2>
      <Filtros filtro={filtro} setFiltro={setFiltro} />
      <div className="kpis">
        <Kpi rotulo="Dapagliflozina" icone="fa-pills" valor={div(n(s.dapa.sim), total)} formato={porcento} legenda="com registro após a alta" />
        <Kpi rotulo="Sacubitril-valsartana" icone="fa-capsules" cor={TEAL} valor={div(n(s.sacu.sim), total)} formato={porcento} legenda="com registro após a alta" />
        <Kpi rotulo="Mediana até o 1º registro" icone="fa-hourglass-half" cor={LARANJA} valor={s.mediana_sacu} formato={(v) => `${numero(v)} meses`}
             legenda={`sacubitril, novos usuários · dapagliflozina: ${s.mediana_dapa == null ? "oculto" : numero(s.mediana_dapa) + " meses"}`} />
        <Kpi rotulo="Pacientes com alta" icone="fa-door-open" valor={total} legenda="com vida e 30 dias de seguimento" />
      </div>

      <Cartao titulo="Registros de medicamentos ao longo do tempo" sub="Pessoas com registro em cada trimestre" nota="Registro no SUS (APAC), não uso real. Dapagliflozina também é usada para diabetes.">
        <Linhas categorias={tris} rotulo={(t) => `${t.slice(5)}º tri/${t.slice(2, 4)}`}
                series={[{ nome: "Dapagliflozina", cor: AZUL, valores: tris.map((t) => fonte.tri_dapa[t]) },
                         { nome: "Sacubitril-valsartana", cor: TEAL, valores: tris.map((t) => fonte.tri_sacu[t]) }]} />
      </Cartao>

      <div className="grade">
        <Cartao titulo="Tempo entre a alta e o primeiro registro" sub="Quem não tinha registro antes" nota="A data ambulatorial é só o mês, por isso não há contagem em dias.">
          <Colunas categorias={ESPERAS}
                   series={[{ nome: "Dapagliflozina", cor: AZUL, valores: ESPERAS.map((e) => s.espera_dapa[e]) },
                            { nome: "Sacubitril-valsartana", cor: TEAL, valores: ESPERAS.map((e) => s.espera_sacu[e]) }]} />
        </Cartao>
        <Cartao titulo="Comparação de trajetórias entre grupos" sub="% acumulada que internou de novo (qualquer causa)" nota="Grupo definido na alta: registro de um dos remédios até o mês da alta. Só altas até 2024. Sem ajuste: os grupos são diferentes entre si.">
          <Colunas categorias={["1 mês", "3 meses", "6 meses", "12 meses"]} formato={porcento}
                   series={[{ nome: "Com registro", cor: AZUL, valores: curva("sim") },
                            { nome: "Sem registro", cor: CLARO, valores: curva("nao") }]} />
        </Cartao>
      </div>
      <p className="info"><i className="fa-solid fa-circle-info" />Isto não mede o efeito do remédio. Quem recebe o remédio pode ser o paciente mais acompanhado (viés de indicação), e compras fora do SUS não aparecem. Mortes fora do hospital não aparecem na base.</p>
    </>
  );
}

export function Oportunidades({ dados }) {
  const { perfis, remedios, mapa, resumo: r } = dados;
  const media = r.reinternados / r.elegiveis;
  const dim = (nome) => perfis.filter((p) => p.dimensao === nome && p.taxa != null).sort((a, b) => b.taxa - a.taxa);
  const barras = (linhas) => (
    <Barras categorias={linhas.map((l) => l.grupo)} dica={(i) => `${numero(linhas[i].reint)} de ${numero(linhas[i].n)} voltaram\nIntervalo de 95%: ${porcento(linhas[i].ic_inf)} a ${porcento(linhas[i].ic_sup)}`}
            series={[{ nome: "Reinternação", cor: AZUL, valores: linhas.map((l) => l.taxa) }]} />
  );
  return (
    <>
      <Titulo titulo="Variação regional" sub="Visualize diferenças regionais e identifique padrões que merecem investigação." />
      <p className="info"><i className="fa-solid fa-circle-info" />O mapa gera hipóteses; não mostra onde intervir. A diferença entre estados pode refletir a cobertura do pareamento da Nexus, e não só a assistência.</p>
      <Cartao titulo="Reinternação por estado" sub="Estado de residência · passe o mouse no mapa"
              nota={`Estados com menos de 10 casos ficam ocultos (${perfis.filter((p) => p.dimensao === "Estado" && p.taxa == null).map((p) => p.grupo).join(", ")}). Cor só quando o IC 95% exclui a média; a estimativa pontual sozinha (ex.: MA, PA) não basta. Linha tracejada = média da coorte (${porcento(media)}). IC 95% de Wilson.`}>
        <div className="mapa-estados">
          <Mapa mapa={mapa} linhas={dim("Estado")} media={media} />
          <div className="coluna-uf"><div className="lista-uf">
            <table className="tabela-uf">
              <thead><tr><th>UF</th><th>n</th><th>Taxa</th><th>IC 95%</th></tr></thead>
              <tbody>{(() => { const est = dim("Estado"); const max = est[0]?.taxa || 1; return est.map((l) => (
                <tr key={l.grupo} className={classeUf(l, media)}>
                  <td>{l.grupo}</td><td>{numero(l.n)}</td>
                  <td className="taxa-barra"><span><i style={{ width: `${(100 * l.taxa) / max}%` }} /><b style={{ left: `${(100 * media) / max}%` }} /></span>{porcento(l.taxa)}</td>
                  <td>{porcento(l.ic_inf)}–{porcento(l.ic_sup)}</td>
                </tr>)); })()}</tbody>
            </table>
          </div>
          <p className="legenda-uf">
            <span><i className="vermelho" />IC 95% acima da média ({porcento(media)})</span>
            <span><i className="azul" />IC 95% abaixo da média</span>
            <span><i className="neutro" />IC 95% inclui a média</span>
            <small>Só ganha cor o estado cujo IC 95% exclui {porcento(media)}. Com ~20 estados comparados, algum pode sair diferente por acaso.</small>
          </p></div>
        </div>
      </Cartao>
      <div className="grade">
        <Cartao titulo="Reinternação por região">{barras(dim("Região"))}</Cartao>
        <Cartao titulo="Registro de remédios por região" nota="Registro no SUS (APAC), não uso real nem prescrição.">
          <Colunas categorias={REGIOES} formato={porcento}
                   series={[["Dapagliflozina", AZUL], ["Sacubitril-valsartana", TEAL]].map(([nome, cor]) => ({ nome, cor, valores: REGIOES.map((g) => remedios.find((x) => x.dimensao === nome && x.grupo === g)?.taxa) }))} />
        </Cartao>
      </div>
      <Cartao titulo="Como ler esta aba" sub="Limitações antes de comparar reinternação e remédios por região">
        <ol className="limites">
          <li><b>Falácia ecológica.</b> Região que registra mais remédio e reinterna menos não mostra que o paciente tratado reinternou menos.</li>
          <li><b>Não sabemos quem deveria receber.</b> O sacubitril-valsartana é indicado sobretudo na IC com fração de ejeção reduzida (coração que bombeia mal, medido no ecocardiograma). A dapagliflozina serve à IC com qualquer fração de ejeção, mas também ao diabetes e à doença renal. Sem ecocardiograma na base, não dá para contar os elegíveis nem afirmar subuso.</li>
          <li><b>APAC é acesso, não prescrição.</b> Depende de laudo, cadastro e farmácia do componente especializado. Diferença entre regiões pode ser burocracia ou oferta; compra fora do SUS não aparece.</li>
          <li><b>Viés de indicação.</b> Quem consegue APAC costuma ser seguido em ambulatório especializado, o que por si só já reduz reinternação.</li>
          <li><b>Estimativa pontual engana.</b> MA (19,5%) e PA (19,0%) parecem os piores, mas os IC 95% incluem a média. Com ~20 estados, algum sai diferente por acaso; por isso só colorimos quem tem IC que exclui a média.</li>
          <li><b>Cobertura do pareamento.</b> Diferença regional pode refletir onde a Nexus conseguiu parear mais registros.</li>
        </ol>
      </Cartao>
    </>
  );
}

const d2 = (v) => v.toFixed(2).replace(".", ",");
const d3 = (v) => v.toFixed(3).replace(".", ",");

export function Preditiva({ dados }) {
  const m = dados.modelos;
  if (!m) return <><Titulo titulo="Inteligência Preditiva" sub="Modelos de aprendizado de máquina para investigar padrões associados à reinternação hospitalar." /><p className="info"><i className="fa-solid fa-circle-info" />Resultados dos modelos indisponíveis.</p></>;
  const nomes = Object.keys(m.modelos);
  const cores = [AZUL, TEAL, LARANJA];
  const ref = m.modelos["Regressão logística"];
  const decis = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10"];
  const shap = m.importancia_shap.slice(0, 8);
  return (
    <>
      <Titulo titulo="Inteligência Preditiva" sub="Modelos que estimam a probabilidade de reinternação em até 30 dias, com validação em um ano posterior ao do treino." />
      <div className="kpis">
        <Kpi rotulo="Pacientes usados para ensinar o modelo (2023)" icone="fa-dumbbell" valor={m.n_treino} legenda={`${numero(m.reint_treino)} reinternações`} />
        <Kpi rotulo="Pacientes usados para conferir o modelo (2024)" icone="fa-vial" cor={TEAL} valor={m.n_teste} legenda={`${numero(m.reint_teste)} reinternações · pessoas diferentes das de 2023`} />
        <Kpi rotulo="Discriminação do modelo (AUC)" icone="fa-chart-line" cor={LARANJA} valor={Math.max(...nomes.map((n) => m.modelos[n].auc))} formato={d3} legenda="AUC: 0,5 = acaso · 1,0 = discriminação perfeita" />
        <Kpi rotulo="Só internação prévia" icone="fa-clock-rotate-left" valor={m.auc_so_internacao_previa} formato={d3} legenda="AUC de uma regra simples" />
      </div>

      <p className="info"><i className="fa-solid fa-triangle-exclamation" />
        O desempenho foi modesto (AUC perto de 0,58). A AUC não é percentual de acerto: ela mede a chance de o modelo dar risco maior a quem reinternou do que a quem não reinternou (0,5 = acaso). Aqui a capacidade de separar os dois grupos é limitada. Com dados administrativos, sem exames nem gravidade clínica, isso é esperado.
        Não servem para decidir sobre um paciente. Validação temporal interna, não externa.</p>

      <Cartao titulo="Como o modelo se saiu com os pacientes de 2024" sub="Modelos treinados só com 2023. Intervalo de 95% do AUC por reamostragem.">
        <div className="rolagem">
          <table>
            <thead><tr><th>Modelo</th><th>AUC (IC 95%)</th><th>AUPRC</th><th>Brier</th><th>Sensibilidade</th><th>Especificidade</th><th>Precisão</th><th>F1</th></tr></thead>
            <tbody>
              {nomes.map((n) => { const v = m.modelos[n]; return (
                <tr key={n}><td><b>{n}</b></td><td>{d3(v.auc)} ({d3(v.auc_ic[0])}–{d3(v.auc_ic[1])})</td><td>{d3(v.auprc)}</td><td>{d3(v.brier)}</td>
                  <td>{porcento(v.sensibilidade)}</td><td>{porcento(v.especificidade)}</td><td>{porcento(v.precisao)}</td><td>{d3(v.f1)}</td></tr>); })}
            </tbody>
          </table>
        </div>
        <p className="nota">Sensibilidade, especificidade, precisão e F1 usam alerta nos 20% de maior risco. Reinternação no teste: {porcento(m.prevalencia_teste)} (AUPRC de um acaso = esse valor). Brier de referência (sem modelo): {d3(m.brier_referencia)}.</p>
      </Cartao>

      <div className="grade">
        <Cartao titulo="Curva ROC" sub="Quanto mais acima da diagonal, melhor">
          <Roc modelos={nomes.map((n, i) => ({ nome: n, cor: cores[i], auc: m.modelos[n].auc, pontos: m.modelos[n].roc }))} />
        </Cartao>
        <Cartao titulo="Calibração (regressão logística)" sub="Risco previsto x observado, por décimo de risco" nota="Cada décimo tem cerca de 920 pacientes. Barras próximas indicam melhor calibração nesta amostra.">
          <Colunas categorias={decis} formato={porcento}
                   series={[{ nome: "Previsto", cor: CLARO, valores: ref.calibracao.map((c) => c.previsto) }, { nome: "Observado", cor: AZUL, valores: ref.calibracao.map((c) => c.observado) }]} />
        </Cartao>
      </div>

      <Cartao titulo="O que mais pesa nas previsões (SHAP, XGBoost)" sub="Média do impacto absoluto de cada variável" nota="Importância no modelo não significa que a variável causa a reinternação.">
        <Barras categorias={shap.map((s) => s.variavel)} formato={d3} series={[{ nome: "Impacto médio", cor: TEAL, valores: shap.map((s) => s.valor) }]} />
      </Cartao>

      <Cartao titulo="Como foi feito">
        <ul>
          <li>Mesma coorte do restante do painel: primeira internação por I50 em 2023–2024, adultos com alta viva e 30 dias de observação.</li>
          <li>Variáveis: idade, sexo, diabetes, hipertensão e doença isquêmica registradas nos 365 dias antes, internações prévias, atendimentos ambulatoriais, UTI, dias de internação, região e raça/cor. Nada posterior à alta.</li>
          <li>Treino em 2023 e teste em 2024; cada paciente aparece uma só vez. Modelos: regressão logística (referência), Random Forest e XGBoost, sem ajuste fino no teste.</li>
          <li>O modelo estima probabilidade, não diz com certeza quem será reinternado. O desfecho é a reinternação registrada na base.</li>
        </ul>
      </Cartao>
    </>
  );
}

export function Metodologia() {
  return (
    <>
      <Titulo titulo="Metodologia" sub="Definições dos indicadores e da base de dados." />
      <Cartao titulo="Definições">
        <ul>
          <li>Entra a primeira internação por I50 de cada adulto entre janeiro de 2023 e dezembro de 2024, com alta viva e 30 dias de observação. Nova entrada até 1 dia após a alta conta como o mesmo episódio.</li>
          <li>Reinternação: nova internação, por qualquer causa, de 2 a 30 dias após a alta. </li>
          <li>Mortalidade hospitalar: óbito no primeiro episódio. Mortes fora do hospital não aparecem.</li>
          <li>Histórico de 365 dias, separado por fonte: internação prévia por grupo só do SIH (motivo da internação); acompanhamento especializado por grupo só do SIA, como sim/não (a APAC mensal infla contagens). Só diagnóstico principal; o secundário vem vazio na base. Grupos pela tabela clínica de CID fechada antes da análise (aba Trajetórias).</li>
          <li>Filtro de ano = ano da internação de referência (2023 ou 2024). Os filtros são aplicados um por vez.</li>
          <li>Grupos com menos de 10 pessoas são ocultados, junto com o necessário para não serem deduzidos.</li>
        </ul>
      </Cartao>
      <Cartao titulo="Limites">
        <ul>
          <li>Comparações brutas: mostram associação, não causa, e não servem para decidir sobre um paciente.</li>
          <li>A coorte exige registros repetidos e não representa todos os usuários do SUS. Atenção básica não está incluída.</li>
          <li>Desfecho por qualquer causa: não dá para saber com certeza por que o paciente reinternou (o CID principal é só o motivo registrado).</li>
          <li>Acompanhamento especializado (SIA) não é prevalência: no SIA o CID principal justifica a cobrança de procedimento ou remédio de alto custo, e a Nexus pareia sobretudo cobranças de alta complexidade (diálise, oncologia, remédio de alto custo); o diagnóstico secundário vem vazio. Diabetes (~5%) e hipertensão (~4,5%) mostram sub-registro: no registro BREATHE, 70,8% dos internados por IC tinham hipertensão e 34% diabetes (Albuquerque et al., 2015).</li>
          <li>Motivos das internações: CID principal agrupado em IC, pneumonia/infecção respiratória, DPOC, isquemia, arritmia, doença renal, hipertensão, infecção urinária/sepse, diabetes, AVC e outros. Proposta da mentoria inspirada no OPTIMIZE-HF; não é classificação validada.</li>
          <li>A Nexus usa pareamento determinístico (CEP, data de nascimento e sexo) só com pares únicos e é enriquecida de cuidado especializado; serve para trajetórias, não para inferência populacional (Oliveira et al., 2026). Diferenças entre regiões podem refletir cobertura do pareamento, não risco.</li>
          <li>Remédios: só registro no SUS (APAC), definido na alta. Não mede efeito: quem recebe pode ser o paciente mais acompanhado (viés de indicação), e compras fora do SUS não aparecem.</li>
          <li>A tabela de motivos do ano anterior conta internações, não pacientes. Síndrome edemigênica (J81, R60, E87.7, N17–N19) é limitação declarada: o edema pode ser cardíaco, renal ou de volemia, e o registro não esclarece.</li>
          <li>A base começa em 01/01/2022, então quem internou em 2023 tem os 365 dias de histórico completos.</li>
          <li>A Nexus não tem o SIM (óbitos) vinculado: quem morre após a alta conta como "sem reinternação", então a taxa de 14,4% está subestimada.</li>
          <li>Internação prévia sugere gravidade e cronicidade: "quem já vinha internando é o grupo de maior risco", não "internar antes causa reinternação".</li>
        </ul>
      </Cartao>
      <Cartao titulo="Fonte">
        <p>Dados: Nexus Cardiometabólico — Study a thon Dasa Brasil 2026, Precision Data, versão 2026.11, sob Termos de Uso de Dados v1.0.</p>
        <p>Oliveira JCB, Sarmento TTR, Rocha DMUP, et al. Nexus: A Deterministic Linkage Framework for Constructing Longitudinal Real-World Data in Brazil's Public Health System. Pharmacoepidemiol Drug Saf. 2026;35(6):e70391. doi:10.1002/pds.70391</p>
      </Cartao>
    </>
  );
}
