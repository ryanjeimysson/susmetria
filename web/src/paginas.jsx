import { AZUL, TEAL, CLARO, LARANJA, numero, porcento, Contar, Cartao, Kpi, Colunas, Barras, Linhas, Rosca, Mapa } from "./graficos";

const FAIXAS = ["18-39", "40-49", "50-59", "60-69", "70-79", "80+"];
const REGIOES = ["Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"];
const COMORBIDADES = ["Hipertensão", "Diabetes", "Doença isquêmica", "Cerebrovascular", "Obesidade"];
const FILTROS = [
  ["ano", "Ano da internação", ["2022", "2023", "2024", "2025"].map((v) => [v, v])],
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

function Filtros({ filtro, setFiltro }) {
  const [campo, valor] = filtro.split(":");
  return (
    <div className="cartao filtros">
      {FILTROS.map(([id, nome, opcoes]) => (
        <label key={id}>{nome}
          <select value={campo === id ? valor : ""} onChange={(e) => setFiltro(e.target.value ? `${id}:${e.target.value}` : "todos")}>
            <option value="">Todos</option>
            {opcoes.map(([v, r]) => <option key={v} value={v}>{r}</option>)}
          </select>
        </label>
      ))}
      <button onClick={() => setFiltro("todos")} disabled={filtro === "todos"}>Limpar filtros</button>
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
        <Kpi rotulo="Pacientes analisados" icone="fa-users" valor={soma(s.obito)} legenda="adultos internados por I50" />
        <Kpi rotulo="Internações registradas" icone="fa-hospital" cor={TEAL} valor={s.episodios.total} legenda="episódios por insuficiência cardíaca" />
        <Kpi rotulo="Taxa de reinternação" icone="fa-rotate-left" cor={LARANJA} valor={taxa(total)} formato={porcento} legenda="em até 30 dias após a alta" />
        <Kpi rotulo="Mortalidade hospitalar" icone="fa-heart-crack" valor={parte(s.obito, "sim")} formato={porcento} legenda="no primeiro episódio" />
        <Kpi rotulo="Idade média" icone="fa-calendar" cor={TEAL} valor={s.idade_media} formato={(v) => v.toLocaleString("pt-BR", { maximumFractionDigits: 1 })} legenda="anos" />
      </div>

      <Cartao titulo="Evolução mensal" sub="Primeira internação de cada pessoa, pelo mês de entrada" nota="O começo de 2022 é alto porque junta quem já tinha a doença antes da base. Meses finais têm acompanhamento incompleto. Com filtro, meses com menos de 10 voltas não aparecem na linha de voltas.">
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
        <Cartao titulo="Comorbidades registradas" sub="% dos pacientes" nota="Só diagnóstico principal em meses anteriores: a presença real das doenças é bem maior.">
          <Barras categorias={COMORBIDADES} series={[{ nome: "Pacientes", cor: AZUL, valores: COMORBIDADES.map((c) => div(n(s["c_" + c].sim), n(total))) }]} />
        </Cartao>
        <Cartao titulo="Reinternação por região" sub="% que voltou em 30 dias">
          <Barras categorias={REGIOES} dica={(i) => detalhe(s.regiao[REGIOES[i]])}
                  series={[{ nome: "Reinternação", cor: TEAL, valores: REGIOES.map((r) => taxa(s.regiao[r])) }]} />
        </Cartao>
      </div>

      <h2>Principais observações</h2>
      <div className="grade tres">
        <Cartao className="obs"><em>DADO REAL · SEM AJUSTE</em><h3>Quem já tinha internado volta mais</h3>
          <p>{taxa(ant[0]) == null || taxa(ant[1]) == null ? "Grupo pequeno neste recorte." : `${porcento(taxa(ant[0]))} contra ${porcento(taxa(ant[1]))} entre quem não tinha internação anterior.`}</p></Cartao>
        <Cartao className="obs"><em>DADO REAL · SEM AJUSTE</em><h3>A UTI quase não muda</h3>
          <p>{taxa(s.f_uti.sim) == null || taxa(s.f_uti.nao) == null ? "Grupo pequeno neste recorte." : `${porcento(taxa(s.f_uti.sim))} com UTI e ${porcento(taxa(s.f_uti.nao))} sem UTI voltaram em 30 dias.`}</p></Cartao>
        <Cartao className="obs"><em>BRASIL · SEM AJUSTE</em><h3>Há diferença entre regiões</h3>
          <p>{porRegiao[0].grupo}: {porcento(porRegiao[0].taxa)}; {porRegiao.at(-1).grupo}: {porcento(porRegiao.at(-1).taxa)}. Média nacional: {porcento(media)}.</p></Cartao>
      </div>

      <h2>Quatro dimensões conectadas</h2>
      <div className="grade quatro">
        {[["perfis", "Perfil dos pacientes", "Quem são e o que carregam de histórico."],
          ["trajetorias", "Trajetórias assistenciais", "O caminho antes e depois da internação."],
          ["trajetorias", "Continuidade do tratamento", "Registros de medicamentos após a alta."],
          ["preditiva", "Inteligência preditiva", "Próxima etapa: modelos de risco."]].map(([id, t, d], i) => (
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
  const flags = [["f_multi", "2 ou mais comorbidades"], ["f_anterior", "Internação anterior"], ["f_uti", "Passou pela UTI"], ["f_remedio", "Registro de medicamento"], ["f_idoso", "70 anos ou mais"]];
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
    ["recorrente", "Histórico recorrente", "2 ou mais internações anteriores"],
    ["complexo", "Maior complexidade hospitalar", "passaram pela UTI"]];

  return (
    <>
      <Titulo titulo="Perfis de Vulnerabilidade" sub="Explore características clínicas e assistenciais associadas a diferentes padrões de desfecho hospitalar." />
      <Filtros filtro={filtro} setFiltro={setFiltro} />
      <div className="kpis">
        <Kpi rotulo="Múltiplas comorbidades" icone="fa-layer-group" valor={div(n(s.f_multi.sim), total)} formato={porcento} legenda="2 ou mais registradas" />
        <Kpi rotulo="Com histórico de internação" icone="fa-clock-rotate-left" cor={TEAL} valor={div(n(s.f_anterior.sim), total)} formato={porcento} legenda="desde 2022" />
        <Kpi rotulo="Com internação em UTI" icone="fa-bed-pulse" cor={LARANJA} valor={div(n(s.f_uti.sim), total)} formato={porcento} legenda="no episódio analisado" />
        <Kpi rotulo="3 ou mais internações antes" icone="fa-repeat" valor={div(n(s.f_tres.sim), total)} formato={porcento} legenda="desde 2022" />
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

      <h2>Continuidade do tratamento</h2>
      <Filtros filtro={filtro} setFiltro={setFiltro} />
      <div className="kpis">
        <Kpi rotulo="Dapagliflozina" icone="fa-pills" valor={div(n(s.dapa.sim), total)} formato={porcento} legenda="com registro após a alta" />
        <Kpi rotulo="Sacubitril-valsartana" icone="fa-capsules" cor={TEAL} valor={div(n(s.sacu.sim), total)} formato={porcento} legenda="com registro após a alta" />
        <Kpi rotulo="Mediana até o 1º registro" icone="fa-hourglass-half" cor={LARANJA} valor={s.mediana_sacu} formato={(v) => `${numero(v)} meses`}
             legenda={`sacubitril, novos usuários · dapagliflozina: ${s.mediana_dapa == null ? "oculto" : numero(s.mediana_dapa) + " meses"}`} />
        <Kpi rotulo="Pacientes com alta" icone="fa-door-open" valor={total} legenda="com vida, até 01/12/2025" />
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
      <p className="info"><i className="fa-solid fa-circle-info" />Isto não mede o efeito do remédio. Mortes fora do hospital não aparecem na base.</p>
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
      <Titulo titulo="Mapa de Oportunidades" sub="Visualize diferenças regionais e identifique padrões que merecem investigação." />
      <div className="grade">
        <Cartao titulo="Reinternação por estado" sub="Estado de residência · passe o mouse"><Mapa mapa={mapa} linhas={dim("Estado")} media={media} /></Cartao>
        <Cartao titulo="Ranking por estado" nota="Estados com poucos casos foram ocultados.">{barras(dim("Estado"))}</Cartao>
        <Cartao titulo="Reinternação por região">{barras(dim("Região"))}</Cartao>
        <Cartao titulo="Registro de remédios por região" nota="Registro no SUS (APAC), não uso real.">
          <Colunas categorias={REGIOES} formato={porcento}
                   series={[["Dapagliflozina", AZUL], ["Sacubitril-valsartana", TEAL]].map(([nome, cor]) => ({ nome, cor, valores: REGIOES.map((g) => remedios.find((x) => x.dimensao === nome && x.grupo === g)?.taxa) }))} />
        </Cartao>
      </div>
    </>
  );
}

export function Preditiva() {
  return (
    <>
      <Titulo titulo="Inteligência Preditiva" sub="Modelos de aprendizado de máquina para investigar padrões associados à reinternação hospitalar." />
      <p className="info"><i className="fa-solid fa-circle-info" />Esta página ainda está em construção: nenhum modelo foi treinado até agora.</p>
    </>
  );
}

export function Metodologia() {
  return (
    <>
      <Titulo titulo="Metodologia" sub="Definições dos indicadores e da base de dados." />
      <Cartao titulo="Definições">
        <ul>
          <li>Entra o primeiro episódio com I50 de cada adulto de 2022 a 2025. Nova entrada até 1 dia após a alta conta como o mesmo episódio.</li>
          <li>Reinternação: nova internação, por qualquer causa, de 2 a 30 dias após a alta. Elegível quem teve alta com vida até 01/12/2025.</li>
          <li>Mortalidade hospitalar: óbito no primeiro episódio. Mortes fora do hospital não aparecem.</li>
          <li>Comorbidades: diagnóstico principal em meses anteriores (o diagnóstico secundário vem vazio na base).</li>
          <li>Filtro de ano = ano da primeira internação. Os filtros são aplicados um por vez.</li>
          <li>Grupos com menos de 10 pessoas são ocultados, junto com o necessário para não serem deduzidos.</li>
        </ul>
      </Cartao>
      <Cartao titulo="Limites">
        <ul>
          <li>Comparações brutas: mostram associação, não causa, e não servem para decidir sobre um paciente.</li>
          <li>A coorte exige registros repetidos e não representa todos os usuários do SUS. Atenção básica não está incluída.</li>
        </ul>
      </Cartao>
      <Cartao titulo="Fonte">
        <p>Dados: Nexus Cardiometabólico — Study a thon Dasa Brasil 2026, Precision Data, versão 2026.11, sob Termos de Uso de Dados v1.0.</p>
        <p>Oliveira JCB, Sarmento TTR, Rocha DMUP, et al. Nexus: A Deterministic Linkage Framework for Constructing Longitudinal Real-World Data in Brazil's Public Health System. Pharmacoepidemiol Drug Saf. 2026;35(6):e70391. doi:10.1002/pds.70391</p>
      </Cartao>
    </>
  );
}
