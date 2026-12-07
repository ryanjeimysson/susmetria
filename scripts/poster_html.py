"""Versão HTML do pôster, com os mesmos números de dados/agregados (poster.json e modelos.json)."""
import json
from html import escape
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "entrega" / "SUSmetria_Poster.html"
URL = "https://susmetria.fture.tech"

d = json.loads((RAIZ / "dados" / "agregados" / "poster.json").read_text())
md = json.loads((RAIZ / "dados" / "agregados" / "modelos.json").read_text())
ML = md["modelos"]
RL = ML["Regressão logística"]
S, SR, CR, G = d["selecao"], d["sem_retorno"], d["com_retorno"], d["gradiente"]
a = d["ajustado"]["Internação prévia (≥1)"]
tp = d["taxa_previa"]
MV = d["motivo_reinternacao"]["grupos"]
MP = d["motivo_internacao_previa"]["grupos"]
cal = max(abs(x["previsto"] - x["observado"]) for x in RL["calibracao"])

br = lambda v: f"{v:,.0f}".replace(",", ".")
pc = lambda v: f"{v * 100:.1f}".replace(".", ",")
dec = lambda v: f"{v:.2f}".replace(".", ",")
d3 = lambda v: f"{v:.3f}".replace(".", ",")


def com_ic(g, v):
    return f"{pc(g[v])} <small>({pc(g['ic'][v][0])}–{pc(g['ic'][v][1])})</small>"


linhas_tabela = [("Pacientes (n)", br(SR["n"]), br(CR["n"])),
                 ("Idade mediana", f"{SR['idade_mediana']:.0f}", f"{CR['idade_mediana']:.0f}"),
                 ("Sexo feminino (%)", com_ic(SR, "fem"), com_ic(CR, "fem")),
                 ("Diabetes registrado* (%)", com_ic(SR, "dm"), com_ic(CR, "dm")),
                 ("Hipertensão registrada* (%)", com_ic(SR, "has"), com_ic(CR, "has")),
                 ("D. isquêmica registrada* (%)", com_ic(SR, "dic"), com_ic(CR, "dic")),
                 ("Internação prévia ≥1 (%)", com_ic(SR, "previas1"), com_ic(CR, "previas1"))]
tabela = "".join(f"<tr><td>{n}</td><td>{s}</td><td>{c}</td></tr>" for n, s, c in linhas_tabela)

maior = G["2+"]["taxa"]
gradiente = "".join(
    f"""<div class="barra{' alta' if g == '2+' else ''}"><span>{rot}</span>
      <div class="trilho"><i style="width:{100 * G[g]['taxa'] / maior:.1f}%"></i></div>
      <b>{pc(G[g]['taxa'])}%</b><small>n = {br(G[g]['n'])} · IC {pc(G[g]['ic'][0])}–{pc(G[g]['ic'][1])}{'' if g == '0' else f" · RR {dec(G[g]['rr'])}"}</small></div>"""
    for g, rot in [("0", "Nenhuma"), ("1", "Uma"), ("2+", "Duas ou mais")])


def motivos(grupos):
    itens = sorted(grupos.items(), key=lambda kv: (kv[0] == "Outros", -kv[1]["n"]))
    topo = max(v["pct"] for _, v in itens)
    return "".join(f"""<li><span>{escape(k)}</span><div class="trilho"><i style="width:{100 * v['pct'] / topo:.1f}%"></i></div><b>{pc(v['pct'])}%</b></li>"""
                   for k, v in itens)


ajust = "".join(f"<tr><td>{escape(k)}</td><td>{dec(v['or'])}</td><td>{dec(v['ic_inf'])}–{dec(v['ic_sup'])}</td></tr>"
                for k, v in d["ajustado"].items())

html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SUSmetria · Reinternação em 30 dias após internação por insuficiência cardíaca</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Urbanist:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>
  :root {{ --tinta:#012032; --verde:#B4FA73; --azul:#1460E6; --cinza:#5B6B7A; --linha:#E3E8EE; --fundo:#F5F7FA; --alerta:#E5484D; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--fundo); color:var(--tinta); font:16px/1.5 Urbanist, system-ui, sans-serif; }}
  .poster {{ max-width:1280px; margin:0 auto; padding:32px; }}
  header.capa {{ background:var(--tinta); color:#fff; border-radius:24px; padding:40px 44px; position:relative; overflow:hidden; }}
  header.capa::after {{ content:""; position:absolute; right:-80px; top:-80px; width:280px; height:280px; border-radius:50%; background:var(--verde); opacity:.18; }}
  .etiqueta {{ color:var(--verde); font-weight:700; letter-spacing:.08em; font-size:13px; text-transform:uppercase; }}
  h1 {{ font-size:40px; line-height:1.15; margin:12px 0 18px; max-width:980px; }}
  .autores {{ font-size:18px; font-weight:600; }}
  .autores small {{ display:block; color:#A9C6FF; font-weight:500; font-size:15px; margin-top:4px; }}
  .mensagem {{ margin:24px 0; background:#fff; border-left:8px solid var(--verde); border-radius:16px; padding:22px 28px; box-shadow:0 1px 2px #0001; }}
  .mensagem em {{ font-style:normal; color:var(--azul); font-weight:700; font-size:13px; letter-spacing:.06em; text-transform:uppercase; }}
  .mensagem p {{ margin:6px 0 0; font-size:20px; font-weight:600; }}
  .grade {{ display:grid; grid-template-columns:repeat(3, 1fr); gap:20px; }}
  .col {{ display:flex; flex-direction:column; gap:20px; }}
  section {{ background:#fff; border-radius:18px; padding:22px 24px; box-shadow:0 1px 2px #0001; }}
  h2 {{ display:flex; align-items:center; gap:10px; font-size:21px; margin:0 0 12px; }}
  h2 b {{ display:grid; place-items:center; width:32px; height:32px; border-radius:50%; background:var(--tinta); color:var(--verde); font-size:15px; flex:none; }}
  h3 {{ font-size:15px; margin:18px 0 8px; }}
  p {{ margin:0 0 10px; }}
  ul.limpa {{ margin:0; padding-left:18px; }} ul.limpa li {{ margin-bottom:6px; }}
  .kpis {{ display:grid; grid-template-columns:repeat(3, 1fr); gap:10px; margin:12px 0; }}
  .kpi {{ background:var(--tinta); color:#fff; border-radius:14px; padding:12px 14px; }}
  .kpi small {{ display:block; color:#A9C6FF; font-size:12px; }} .kpi b {{ font-size:26px; color:var(--verde); }}
  .fluxo div {{ display:flex; justify-content:space-between; border-bottom:1px solid var(--linha); padding:6px 0; }}
  .fluxo small {{ color:var(--cinza); display:block; padding:4px 0 6px; }}
  table {{ width:100%; border-collapse:collapse; font-size:14px; }}
  th, td {{ padding:6px 4px; border-bottom:1px solid var(--linha); text-align:right; }}
  th:first-child, td:first-child {{ text-align:left; }}
  th {{ color:var(--cinza); font-weight:600; }}
  td small {{ color:var(--cinza); }}
  .nota {{ color:var(--cinza); font-size:12.5px; margin-top:6px; }}
  .barra {{ display:grid; grid-template-columns:96px 1fr 56px; align-items:center; gap:8px; margin:8px 0 0; }}
  .barra small {{ grid-column:2 / 4; color:var(--cinza); font-size:12px; margin-top:-4px; }}
  .trilho {{ background:var(--fundo); border-radius:6px; height:16px; overflow:hidden; }}
  .trilho i {{ display:block; height:100%; background:var(--azul); border-radius:6px; }}
  .barra.alta .trilho i {{ background:var(--alerta); }}
  ol.motivos {{ list-style:none; margin:0; padding:0; font-size:13px; }}
  ol.motivos li {{ display:grid; grid-template-columns:1.3fr 1fr 44px; gap:8px; align-items:center; margin:5px 0; }}
  ol.motivos b {{ text-align:right; }}
  .destaque {{ background:#F0FFE3; border-radius:14px; padding:14px 16px; }}
  .conclusao {{ background:var(--tinta); color:#fff; }}
  .conclusao h2 b {{ background:var(--verde); color:var(--tinta); }}
  .conclusao .pergunta {{ color:var(--verde); font-weight:600; }}
  .modelos div {{ display:flex; justify-content:space-between; border-bottom:1px solid var(--linha); padding:5px 0; font-size:14px; }}
  .refs {{ font-size:12.5px; color:var(--cinza); }} .refs li {{ margin-bottom:5px; }}
  a {{ color:var(--azul); font-weight:600; }}
  footer {{ margin-top:24px; text-align:center; color:var(--cinza); font-size:13px; }}
  @media (max-width: 1000px) {{ .grade {{ grid-template-columns:1fr; }} h1 {{ font-size:30px; }} }}
  @media print {{ body {{ background:#fff; }} .poster {{ padding:0; }} section, .mensagem {{ box-shadow:none; border:1px solid var(--linha); }} }}
</style>
</head>
<body>
<main class="poster">
  <header class="capa">
    <div class="etiqueta">Study-a-thon Dasa Brasil 2026 · Time 15 — SUSmetria</div>
    <h1>Reinternação em 30 dias após internação por insuficiência cardíaca: internação prévia como marcador de risco na coorte Nexus</h1>
    <div class="autores">Ryan Jeimysson e Isabelly Viana<small>FIAP · Dados: Nexus Cardiometabólico, versão 2026.11</small></div>
  </header>

  <div class="mensagem"><em>Mensagem principal</em>
    <p>{pc(d['taxa'])}% de {br(S['final'])} adultos com alta após internação por IC tiveram reinternação registrada em até 30 dias.
    Quem havia internado no ano anterior reinternou mais ({pc(tp['com'])}% contra {pc(tp['sem'])}%; OR ajustado {dec(a['or'])}; IC 95% {dec(a['ic_inf'])}–{dec(a['ic_sup'])}):
    um grupo de maior risco, provavelmente com doença mais avançada, e não um fator a corrigir.</p>
  </div>

  <div class="grade">
    <div class="col">
      <section><h2><b>1</b>Contexto</h2>
        <p>Registros vinculados do SIA/SUS e do SIH/SUS permitem examinar o histórico assistencial anterior à internação por insuficiência cardíaca e os retornos após a alta. Este estudo investigou perfis associados à reinternação na coorte Nexus.</p>
      </section>
      <section><h2><b>2</b>Pergunta de pesquisa</h2>
        <p>Quais características demográficas, comorbidades registradas e padrões prévios de utilização estão associados à reinternação por qualquer causa em até 30 dias após a alta de adultos internados por insuficiência cardíaca na coorte Nexus?</p>
      </section>
      <section><h2><b>3</b>Dados e métodos</h2>
        <ul class="limpa">
          <li><b>Plano:</b> coorte retrospectiva com pacientes e eventos vinculados por patient_id.</li>
          <li><b>Referência:</b> primeira internação por I50 (ou subcategoria) em 2023–2024; adultos com alta viva, datas válidas e 30 dias completos de observação.</li>
          <li><b>Histórico de 365 dias</b> (base desde 01/01/2022): diabetes, hipertensão e doença isquêmica registradas e número de internações anteriores.</li>
          <li><b>Desfecho:</b> nova internação por qualquer causa entre 2 e 30 dias após a alta (entrada até 1 dia depois da alta = mesma internação); atendimento_id distintos.</li>
          <li><b>Análise:</b> proporções com IC 95% (Wilson), RR e regressão logística ajustada. Motivos: CID principal agrupado (proposta da mentoria inspirada no OPTIMIZE-HF³; não validada).</li>
          <li><b>Modelos:</b> regressão logística, Random Forest e XGBoost; treino 2023, teste 2024 (pacientes distintos).</li>
          <li>Só dados agregados; células com menos de 10 pessoas suprimidas.</li>
        </ul>
      </section>
    </div>

    <div class="col">
      <section><h2><b>4</b>Resultados</h2>
        <div class="kpis">
          <div class="kpi"><small>Coorte final</small><b>{br(S['final'])}</b></div>
          <div class="kpi"><small>Reinternação 2–30 dias</small><b>{pc(d['taxa'])}%</b></div>
          <div class="kpi"><small>Idade mediana</small><b>{d['idade_mediana']:.0f}</b></div>
        </div>
        <h3>Seleção dos pacientes</h3>
        <div class="fluxo">
          <div><span>Pacientes com internação por I50</span><b>{br(S['n_com_i50'])}</b></div>
          <small>Excluídos: {br(S['excluidos_total'])} — óbito durante a internação ({br(S['excluidos']['obito_hospitalar'])}); menos de 30 dias de observação ({S['excluidos']['sem_30_dias_de_observacao']})</small>
          <div><span>População final com alta viva</span><b>{br(S['final'])}</b></div>
          <div><span>Com reinternação em 30 dias</span><b>{br(S['reinternados'])}</b></div>
        </div>
        <h3>Comparação entre grupos</h3>
        <table><thead><tr><th>Característica</th><th>Sem retorno</th><th>Com retorno</th></tr></thead><tbody>{tabela}</tbody></table>
        <p class="nota">% (IC 95% de Wilson). *CID principal em registro ambulatorial ou hospitalar nos 365 dias anteriores: não é prevalência.</p>
        <h3>Associações ajustadas (regressão logística, n = {br(S['final'])})</h3>
        <table><thead><tr><th>Fator</th><th>OR</th><th>IC 95%</th></tr></thead><tbody>{ajust}</tbody></table>
        <p class="nota">Medida absoluta: {pc(tp['com'])}% contra {pc(tp['sem'])}%, diferença de {pc(d['dif_pp'])} p.p. (RR bruto {dec(d['rr_bruto'])}; OR bruto {dec(d['or_bruto'])}).</p>
      <div class="modelos"><h3>Modelos preditivos (treino 2023, teste 2024)</h3>
        <div><span>Regressão logística (AUC, IC 95%)</span><b>{d3(RL['auc'])} ({d3(RL['auc_ic'][0])}–{d3(RL['auc_ic'][1])})</b></div>
        <div><span>Random Forest · XGBoost</span><b>{d3(ML['Random Forest']['auc'])} · {d3(ML['XGBoost']['auc'])}</b></div>
        <div><span>Só internação prévia</span><b>{d3(md['auc_so_internacao_previa'])}</b></div>
        <div><span>Brier (sem modelo)</span><b>{d3(RL['brier'])} ({d3(md['brier_referencia'])})</b></div>
        <p class="nota">Calibração por décimo: diferença máxima de {pc(cal)} p.p. AUC não é % de acerto (0,5 = acaso): separa pouco os grupos. Não serve para decisão individual.</p>
      </div>

      </section>
      <section class="destaque"><h2><b>★</b>Síntese dos achados</h2>
        <ul class="limpa">
          <li>{pc(d['taxa'])}% tiveram reinternação registrada em 30 dias ({br(S['reinternados'])} de {br(S['final'])}); {pc(MV['Insuficiência cardíaca (I50)']['pct'])}% voltaram por I50.</li>
          <li>Internação prévia: {pc(tp['com'])}% vs {pc(tp['sem'])}%, diferença de {pc(d['dif_pp'])} p.p. (OR ajustado {dec(a['or'])}).</li>
          <li>Gradiente 0 / 1 / 2+: {pc(G['0']['taxa'])}%, {pc(G['1']['taxa'])}% e {pc(G['2+']['taxa'])}% (RR {dec(G['1']['rr'])} e {dec(G['2+']['rr'])}).</li>
          <li>Modelos com AUC {d3(RL['auc'])} no teste de 2024: desempenho modesto.</li>
        </ul>
      </section>
    </div>

    <div class="col">
      <section><h2><b>5</b>Retrato da afecção</h2>
        <p><b>Insuficiência cardíaca</b> — CID-10 I50 e subcategorias. Registro* (CID principal, SIA/SIH, 365 dias): diabetes (E10–E14), hipertensão (I10–I15) e doença isquêmica (I20–I25).</p>
        <h3>Reinternação em 30 dias por número de internações prévias (365 dias)</h3>
        {gradiente}
        <p class="nota">Associação, não causa. Dose-resposta: reforça a leitura de marcador de gravidade, mas continua sendo associação. IC 95% de Wilson; RR contra quem não tinha internação prévia.</p>

        <h3>Por que voltaram (CID principal da reinternação)</h3>
        <ol class="motivos">{motivos(MV)}</ol>
        <h3>Internações nos 365 dias anteriores</h3>
        <ol class="motivos">{motivos(MP)}</ol>
        <p class="nota">Agrupamento proposto pela mentoria, inspirado nos precipitantes do OPTIMIZE-HF; não é classificação validada. Grupos com menos de 10 vão para Outros.</p>
        <p>Dashboard interativo (mesma coorte): <a href="{URL}">{URL.replace('https://', '')}</a></p>
      </section>
      <section><h2><b>6</b>Discussão e limitações</h2>
        <ul class="limpa">
          <li>Desfecho por qualquer causa: no Medicare, só 35,2% das reinternações após IC foram pela própria IC¹; aqui, {pc(MV['Insuficiência cardíaca (I50)']['pct'])}% (CID principal registrado).</li>
          <li>Comorbidades = CID principal em 365 dias, sem diagnóstico secundário nem atenção básica: não é prevalência (no BREATHE, 70,8% tinham HAS e 34% DM²).</li>
          <li>Sem SIM: óbito após a alta conta como sem reinternação, então os {pc(d['taxa'])}% tendem a estar subestimados.</li>
          <li>Nexus é coorte selecionada (pareamento determinístico, enriquecida de cuidado especializado); diferenças entre regiões podem refletir cobertura do pareamento.</li>
          <li>Associação, não causa.</li>
        </ul>
      </section>
      <section class="conclusao"><h2><b>7</b>Conclusão</h2>
        <p>Na coorte analisada, {pc(d['taxa'])}% tiveram reinternação registrada em até 30 dias. Quem já vinha internando é o grupo de maior risco ({pc(G['2+']['taxa'])}% com duas ou mais internações prévias, contra {pc(G['0']['taxa'])}% sem nenhuma), o que sugere um marcador de gravidade, não uma causa. Os modelos discriminaram pouco (AUC {d3(RL['auc'])}).</p>
        <p class="pergunta">Que dados (motivo das internações, gravidade clínica, seguimento ambulatorial) elevariam a discriminação de um modelo construído só com registros administrativos?</p>
      </section>
      <section><h2><b>8</b>Referências</h2>
        <ol class="refs">
          <li>Precision Data. Guia Nexus Cardiometabólico. Versão 2026.11.</li>
          <li>Oliveira JCB et al. Nexus: a deterministic linkage framework… Pharmacoepidemiol Drug Saf. 2026;35(6):e70391. doi:10.1002/pds.70391.</li>
          <li>¹ Dharmarajan K et al. JAMA. 2013;309(4):355-63. doi:10.1001/jama.2012.216476.</li>
          <li>² Albuquerque DC et al. Arq Bras Cardiol. 2015;104(6):433-42. doi:10.5935/abc.20150031.</li>
          <li>³ Fonarow GC et al. Arch Intern Med. 2008;168(8):847-54. doi:10.1001/archinte.168.8.847.</li>
        </ol>
      </section>
    </div>
  </div>

  <footer>Dados: Nexus Cardiometabólico — Study a thon Dasa Brasil 2026, Precision Data, versão 2026.11, sob Termos de Uso de Dados v1.0. Totais agregados; grupos com menos de 10 pessoas ocultados.</footer>
</main>
</body>
</html>
"""
SAIDA.write_text(html)
print("ok", SAIDA)
