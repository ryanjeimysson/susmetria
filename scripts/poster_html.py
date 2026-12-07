"""Versão HTML do pôster: mesmo texto, mesma ordem e mesmo visual do PDF (scripts/preencher_poster.py)."""
import json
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
AG = d["ajustado_grupos"]
og = lambda k: dec(AG[f"Internação prévia por {k} (SIH)"]["or"])

br = lambda v: f"{v:,.0f}".replace(",", ".")
pc = lambda v: f"{v * 100:.1f}".replace(".", ",")
dec = lambda v: f"{v:.2f}".replace(".", ",")
d3 = lambda v: f"{v:.3f}".replace(".", ",")
com_ic = lambda g, v: f"{pc(g[v])} <small>({pc(g['ic'][v][0])}–{pc(g['ic'][v][1])})</small>"

tabela = "".join(f"<tr><td>{n}</td><td>{s}</td><td>{c}</td></tr>" for n, s, c in [
    ("Pacientes (n)", br(SR["n"]), br(CR["n"])),
    ("Idade mediana", f"{SR['idade_mediana']:.0f}", f"{CR['idade_mediana']:.0f}"),
    ("Sexo feminino (%)", com_ic(SR, "fem"), com_ic(CR, "fem")),
    ("Acomp. DM (SIA)* (%)", com_ic(SR, "dm"), com_ic(CR, "dm")),
    ("Acomp. HAS (SIA)* (%)", com_ic(SR, "has"), com_ic(CR, "has")),
    ("Acomp. DIC (SIA)* (%)", com_ic(SR, "dic"), com_ic(CR, "dic")),
    ("Int. prévia ≥1 (SIH)", com_ic(SR, "previas1"), com_ic(CR, "previas1"))])

gradiente = "".join(
    f"""<div class="barra{' alta' if g == '2+' else ''}"><span>{rot}</span>
      <div><i style="width:{75 * G[g]['taxa'] / G['2+']['taxa']:.1f}%"></i><b>{pc(G[g]['taxa'])}%</b></div>
      <small>n = {br(G[g]['n'])} · IC 95% {pc(G[g]['ic'][0])}–{pc(G[g]['ic'][1])}{'' if g == '0' else f" · RR {dec(G[g]['rr'])}"}</small></div>"""
    for g, rot in [("0", "Nenhuma"), ("1", "Uma"), ("2+", "Duas ou mais")])

ALTURAS = [10, 16, 26, 12, 30, 18, 8, 22, 36, 14, 20, 28, 12, 18, 40, 10, 24, 16, 30, 12, 20, 34, 14, 22, 44,
           18, 12, 26, 16, 32, 10, 22, 18, 28, 12, 36, 20, 14, 26, 10, 30, 16, 22, 12, 18]
onda = "".join(f'<i class="{"r" if k == 24 else ""}" style="height:{h}px"></i>' for k, h in enumerate(ALTURAS))

html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SUSmetria · Pôster · Study-a-thon 2026</title>
<style>
  :root {{ --navy:#010F40; --ceu:#A6E1FF; --fundo:#A9DDF7; --claro:#EAF5FC; --vermelho:#FF4D33; --azul:#1460E6; --rosa:#FFF1EC; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--fundo); color:var(--navy); font:16px/1.4 Arial, Helvetica, sans-serif; }}
  .poster {{ max-width:1240px; margin:0 auto; background:var(--fundo); }}
  header {{ background:var(--navy); color:#fff; padding:40px 44px 34px; position:relative; }}
  .etiqueta {{ color:var(--vermelho); font-weight:700; font-size:14px; }}
  h1 {{ font-size:34px; line-height:1.2; margin:14px 0 34px; }}
  .autores {{ font-size:17px; }} .afil {{ color:var(--ceu); font-size:13px; margin-top:6px; }}
  .onda {{ position:absolute; right:44px; bottom:34px; display:flex; gap:3px; align-items:center; height:44px; }}
  .onda i {{ width:2px; background:var(--ceu); border-radius:2px; }} .onda i.r {{ background:var(--vermelho); }}
  .conteudo {{ padding:30px 44px 36px; }}
  .mensagem {{ background:#fff; border-radius:14px; padding:22px 26px; display:flex; gap:22px; align-items:flex-start; margin-bottom:28px; }}
  .alerta {{ flex:none; width:58px; height:58px; border-radius:50%; background:var(--vermelho); color:#fff; display:grid; place-items:center; font:700 30px Arial; }}
  .mensagem em {{ font-style:normal; color:var(--vermelho); font-weight:700; }} .mensagem p {{ margin:4px 0 0; font-weight:700; font-size:16px; }}
  .grade {{ display:grid; grid-template-columns:repeat(3,1fr); gap:28px; align-items:start; }}
  .col {{ display:flex; flex-direction:column; gap:28px; }}
  section {{ background:#fff; border-radius:14px; padding:22px 22px 24px; }}
  h2 {{ display:flex; align-items:center; gap:12px; font-size:22px; margin:0 0 16px; }}
  h2 b {{ width:38px; height:38px; border-radius:50%; background:var(--navy); color:#fff; display:grid; place-items:center; font-size:16px; flex:none; }}
  .escuro {{ background:var(--navy); color:#fff; }} .escuro h2 b {{ background:var(--vermelho); }}
  p {{ margin:0 0 8px; font-size:14.5px; }}
  .kpis {{ display:grid; grid-template-columns:repeat(3,1fr); gap:6px; margin:14px 0; }}
  .kpi {{ background:var(--navy); color:#fff; border-radius:8px; padding:8px 10px 10px; font-size:12px; }}
  .kpi b {{ display:block; color:var(--ceu); font-size:22px; margin-top:12px; }}
  .bloco {{ background:var(--claro); border-radius:10px; padding:12px 14px; margin-top:14px; }}
  .bloco h3 {{ font-size:15px; margin:0 0 8px; }}
  .bloco p {{ font-size:13.5px; margin:0 0 6px; }}
  table {{ width:100%; border-collapse:collapse; font-size:12.5px; }}
  th {{ text-align:left; padding:3px 0 6px; }} td {{ padding:5px 0; }}
  td small {{ font-size:10.5px; }}
  p.nota, .bloco p.nota, .lista p.nota {{ font-size:11px; margin-top:6px; }}
  .modelos {{ font-size:11.5px; line-height:1.4; margin-top:10px; }} .modelos b {{ font-size:12.5px; }}
  .sintese {{ background:var(--rosa); }} .sintese h3 {{ color:var(--vermelho); }}
  .lista p {{ margin:0 0 6px; font-size:14.5px; }}
  .barra {{ display:grid; grid-template-columns:100px 1fr; gap:2px 10px; margin-top:10px; font-size:12.5px; align-items:center; }}
  .barra div {{ display:flex; align-items:center; gap:6px; }}
  .barra i {{ height:16px; background:var(--azul); }} .barra.alta i {{ background:var(--vermelho); }}
  .barra b {{ font-size:14px; white-space:nowrap; }} .barra small {{ grid-column:2; font-size:10.5px; }}
  .grafico h3 {{ font-size:14.5px; margin:16px 0 4px; }}
  .refs {{ font-size:11px; line-height:1.35; }}
  a {{ color:inherit; }}
  footer {{ background:var(--navy); color:#fff; padding:22px 44px; font-size:13px; }}
  @media (max-width:980px) {{ .grade {{ grid-template-columns:1fr; }} .onda {{ display:none; }} h1 {{ font-size:26px; }} }}
</style>
</head>
<body>
<div class="poster">
  <header>
    <div class="etiqueta">STUDY-A-THON 2026 · TIME 15 — SUSmetria</div>
    <h1>Reinternação em 30 dias após internação por insuficiência cardíaca: internação prévia como marcador de risco na coorte Nexus</h1>
    <div class="autores">Ryan Jeimysson e Isabelly Viana</div>
    <div class="afil">FIAP · Dados: Nexus Cardiometabólico, versão 2026.11</div>
    <div class="onda">{onda}</div>
  </header>

  <div class="conteudo">
    <div class="mensagem"><div class="alerta">!</div><div><em>Mensagem principal</em>
      <p>{pc(d['taxa'])}% de {br(S['final'])} adultos com alta após internação por IC tiveram reinternação registrada em 30 dias.
      Quem internou no ano anterior reinternou mais ({pc(tp['com'])}% vs {pc(tp['sem'])}%; OR ajustado {dec(a['or'])}; IC 95% {dec(a['ic_inf'])}–{dec(a['ic_sup'])}):
      um grupo de maior risco, provavelmente com doença mais avançada.</p></div></div>

    <div class="grade">
      <div class="col">
        <section><h2><b>1</b>Contexto</h2>
          <p>Registros vinculados do SIA/SUS e do SIH/SUS mostram o histórico antes da internação por IC e os retornos após a alta. Este estudo investigou perfis associados à reinternação.</p>
        </section>
        <section><h2><b>2</b>Pergunta de pesquisa</h2>
          <p>Quais características demográficas, comorbidades registradas e padrões prévios de utilização estão associados à reinternação por qualquer causa em até 30 dias após a alta de adultos internados por insuficiência cardíaca na coorte Nexus?</p>
        </section>
        <section><h2><b>3</b>Dados e métodos</h2>
          <p>Coorte retrospectiva (SIA/SIH vinculados por patient_id). Inclusão: primeira internação por I50 em 2023–2024, adultos, alta viva e 30 dias de observação.
          Histórico: 365 dias antes (base desde 01/01/2022). Desfecho: nova internação por qualquer causa 2–30 dias após a alta (≤1 dia = mesma internação).
          Internação prévia: SIH; acompanhamento: SIA (sim/não). Análise: IC 95% (Wilson), RR, regressão logística; CID principal em 12 grupos clínicos pré-definidos (OPTIMIZE-HF³).
          Modelos: RL, Random Forest e XGBoost (treino 2023, teste 2024). Só dados agregados; células &lt;10 suprimidas.</p>
        </section>
      </div>

      <div class="col">
        <section><h2><b>4</b>Resultados</h2>
          <p>Adultos com alta viva, 2023–2024.</p>
          <div class="kpis">
            <div class="kpi">Coorte final<b>{br(S['final'])}</b></div>
            <div class="kpi">Reinternação ≤ 30 dias<b>{pc(d['taxa'])}%</b></div>
            <div class="kpi">Idade mediana<b>{d['idade_mediana']:.0f}</b></div>
          </div>
          <div class="bloco"><h3>1&nbsp; Seleção dos pacientes</h3>
            <p>Pacientes com internação por I50: {br(S['n_com_i50'])}</p>
            <p style="font-size:12px">Excluídos: {br(S['excluidos_total'])} — óbito durante a internação ({br(S['excluidos']['obito_hospitalar'])}); menos de 30 dias de observação ({S['excluidos']['sem_30_dias_de_observacao']})</p>
            <p>População final com alta viva: {br(S['final'])}</p>
            <p>Com reinternação em 30 dias: {br(S['reinternados'])}</p>
          </div>
          <div class="bloco"><h3>2&nbsp; Comparação entre grupos</h3>
            <table><thead><tr><th>Característica</th><th>Sem retorno</th><th>Com retorno</th></tr></thead><tbody>{tabela}</tbody></table>
            <p class="nota">% (IC 95% Wilson). *SIA em 365 d, sim/não: não é prevalência.</p>
          </div>
          <div class="bloco"><h3>3&nbsp; Associações ajustadas e modelos</h3>
            <p>Internação prévia (≥1, SIH): OR ajustado {dec(a['or'])} (IC 95% {dec(a['ic_inf'])}–{dec(a['ic_sup'])}), por idade, sexo, DM/HAS/DIC (SIA), região e ano. Por grupo (SIH): IC {og('IC')}; edema {og('Edema')}; infecção {og('Infecção')}; DIC {og('DIC')}.</p>
            <div class="modelos"><b>Modelos preditivos (treino 2023, teste 2024)</b><br>
              Regressão logística: AUC {d3(RL['auc'])} (IC 95% {d3(RL['auc_ic'][0])}–{d3(RL['auc_ic'][1])})<br>
              RF {d3(ML['Random Forest']['auc'])} · XGBoost {d3(ML['XGBoost']['auc'])} · só internação prévia {d3(md['auc_so_internacao_previa'])}<br>
              Calibração: Brier {d3(RL['brier'])} (sem modelo {d3(md['brier_referencia'])}).<br>
              AUC 0,5 = acaso: modesta; não serve para decisão individual.</div>
          </div>
          <div class="bloco sintese"><h3>Síntese dos achados</h3>
            <p>Diferença absoluta de {pc(d['dif_pp'])} p.p. (RR bruto {dec(d['rr_bruto'])}); gradiente 0/1/2+ com RR {dec(G['1']['rr'])} e {dec(G['2+']['rr'])};
            {pc(MV['Insuficiência cardíaca']['pct'])}% das reinternações foram por IC; AUC {d3(RL['auc'])} (modesta).</p>
          </div>
        </section>
      </div>

      <div class="col">
        <section class="lista grafico"><h2><b>5</b>Retrato da afecção</h2>
          <p>INSUFICIÊNCIA CARDÍACA</p><p>CID-10 I50 e subcategorias</p><p>Acompanhamento SIA (sim/não, 365 d)</p>
          <p>Diabetes: E10–E14, E16.0–E16.2</p><p>Hipertensão: I10, I12, I15</p><p>Coronariana: I20–I25</p>
          <h3>Reinternação em 30 dias por número de internações prévias (SIH, 365 dias)</h3>
          {gradiente}
          <p class="nota" style="margin-top:12px">Associação, não causa (IC 95% de Wilson; RR contra nenhuma). Dashboard interativo: <a href="{URL}">{URL}</a></p>
        </section>
        <section><h2><b>6</b>Discussão e limitações</h2>
          <p>Reinternações: IC {pc(MV['Insuficiência cardíaca']['pct'])}%, infecção {pc(MV['Infecciosas']['pct'])}%, coronariana {pc(MV['Coronariana']['pct'])}%, edema {pc(MV['Síndrome edemigênica']['pct'])}% (cardíaco, renal ou volêmico); no Medicare, IC 35,2%¹.
          SIA é cobrança de alta complexidade, não prevalência (BREATHE: HAS 70,8%, DM 34%²).
          Sem SIM, óbito após a alta conta como sem reinternação: {pc(d['taxa'])}% tende a estar subestimado.
          A Nexus é coorte selecionada; diferenças regionais podem refletir o pareamento.</p>
        </section>
        <section class="escuro"><h2><b>7</b>Conclusão</h2>
          <p>{pc(d['taxa'])}% tiveram reinternação registrada em 30 dias. Quem já vinha internando é o grupo de maior risco
          ({pc(G['2+']['taxa'])}% com 2+ internações prévias vs {pc(G['0']['taxa'])}%), o que sugere um marcador de gravidade, não uma causa.
          Os modelos discriminaram pouco (AUC {d3(RL['auc'])}). Que dados (motivo das internações, gravidade clínica, seguimento ambulatorial) elevariam essa discriminação?</p>
        </section>
        <section><h2><b>8</b>Referências</h2>
          <p class="refs">Precision Data. Guia Nexus Cardiometabólico, v. 2026.11. Oliveira JCB et al. Pharmacoepidemiol Drug Saf 2026;35(6):e70391. doi:10.1002/pds.70391.
          ¹Dharmarajan K et al. JAMA 2013;309(4):355-63. doi:10.1001/jama.2012.216476. ²Albuquerque DC et al. Arq Bras Cardiol 2015;104(6):433-42. doi:10.5935/abc.20150031.
          ³Fonarow GC et al. Arch Intern Med 2008;168(8):847-54. doi:10.1001/archinte.168.8.847.
          Dados: Nexus Cardiometabólico — Study a thon Dasa Brasil 2026, Precision Data, versão 2026.11, sob Termos de Uso de Dados v1.0.</p>
        </section>
      </div>
    </div>
  </div>
  <footer>Study-a-thon 2026 · Dados públicos do DATASUS</footer>
</div>
</body>
</html>
"""
SAIDA.write_text(html)
print("ok", SAIDA)
