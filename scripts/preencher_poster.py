"""Preenche o pôster da organização com os números de dados/agregados/poster.json."""
import json
from pathlib import Path

import pymupdf

RAIZ = Path(__file__).resolve().parent.parent
MODELO = Path.home() / "Downloads" / "SUSmetria_Poster_Para_Preencher.pdf"
SAIDA = RAIZ / "entrega" / "SUSmetria_Poster_Preenchido.pdf"
URL = "https://susmetria.fture.tech"
FONTES = {"arial": "/System/Library/Fonts/Supplemental/Arial.ttf", "arialb": "/System/Library/Fonts/Supplemental/Arial Bold.ttf"}
MEDIDA = {k: pymupdf.Font(fontfile=v) for k, v in FONTES.items()}
NAVY, BRANCO, AZUL, VERMELHO = (1 / 255, 15 / 255, 64 / 255), (1, 1, 1), (166 / 255, 225 / 255, 1), (1, 77 / 255, 51 / 255)

d = json.loads((RAIZ / "dados" / "agregados" / "poster.json").read_text())
md = json.loads((RAIZ / "dados" / "agregados" / "modelos.json").read_text())
ML = md["modelos"]
d3 = lambda v: f"{v:.3f}".replace(".", ",")
br = lambda v: f"{v:,.0f}".replace(",", ".")
pc = lambda v: f"{v * 100:.1f}".replace(".", ",")
dec = lambda v: f"{v:.2f}".replace(".", ",")
a = d["ajustado"]["Internação prévia (≥1)"]
S, SR, CR = d["selecao"], d["sem_retorno"], d["com_retorno"]
tp = d["taxa_previa"]
G = d["gradiente"]
MV = d["motivo_reinternacao"]["grupos"]
cal = max(abs(x["previsto"] - x["observado"]) for x in ML["Regressão logística"]["calibracao"])

doc = pymupdf.open(MODELO)
pg = doc[0]
for k, v in FONTES.items():
    pg.insert_font(fontname=k, fontfile=v)


def limpar(*retangulos):
    for r in retangulos:
        pg.add_redact_annot(pymupdf.Rect(r) + (-1, -1, 1, 1), fill=False)
    pg.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE)


def achar(texto, abaixo_de=0, esquerda_de=99999):
    for r in pg.search_for(texto):
        if r.y0 >= abaixo_de and r.x0 < esquerda_de:
            return r
    raise SystemExit(f"não achei: {texto}")


def linha(x, topo, texto, tam, cor, fonte="arial"):
    pg.insert_text((x, topo + 0.905 * tam), texto, fontname=fonte, fontfile=FONTES[fonte], fontsize=tam, color=cor)


def quebrar(texto, tam, largura, fonte):
    linhas, atual = [], ""
    for p in texto.split():
        t = (atual + " " + p).strip()
        if MEDIDA[fonte].text_length(t, tam) <= largura or not atual:
            atual = t
        else:
            linhas.append(atual)
            atual = p
    return linhas + [atual]


def caixa(ret, texto, max_tam, cor, fonte="arial", min_tam=16, entrelinha=1.29):
    x0, y0, x1, y1 = ret
    tam = max_tam
    while tam > min_tam:
        ls = quebrar(texto, tam, x1 - x0, fonte)
        if len(ls) * tam * entrelinha - (entrelinha - 1.117) * tam <= y1 - y0 and all(
                MEDIDA[fonte].text_length(l, tam) <= x1 - x0 + 1 for l in ls):
            break
        tam -= 0.5
    for i, l in enumerate(quebrar(texto, tam, x1 - x0, fonte)):
        linha(x0, y0 + i * tam * entrelinha, l, tam, cor, fonte)
    return tam


def trocar(antigo, novo, tam, cor, fonte="arial", abaixo_de=0):
    r = achar(antigo, abaixo_de)
    limpar(r)
    linha(r.x0, r.y0, novo, tam, cor, fonte)


# ---- capa
r = achar("cardíaca: perfis e"); limpar((r.x0, r.y0, 2290, r.y1))
t2 = "cardíaca: internação prévia como marcador de risco na coorte Nexus"
tam = 72
while MEDIDA["arialb"].text_length(t2, tam) > 2290 - r.x0: tam -= 1
linha(r.x0, r.y0 + (72 - tam) * 0.9, t2, tam, BRANCO, "arialb")
trocar("[Nomes dos integrantes]", "Ryan Jeimysson e Isabelly Viana", 34, BRANCO)
r1 = achar("[Instituições confirmadas]"); r2 = achar("· Versão para preenchimento")
limpar(r1, r2)
linha(r1.x0, r1.y0, "FIAP · Dados: Nexus Cardiometabólico, versão 2026.11", 26, AZUL)
trocar("Mensagem principal — preencher após a análise", "Mensagem principal", 30, VERMELHO, "arialb")
r = achar("[Inserir o achado principal")
limpar((r.x0, r.y0, 2050, r.y1))
caixa((310, 799, 2040, 905),
      f"{pc(d['taxa'])}% de {br(S['final'])} adultos com alta após internação por IC tiveram reinternação registrada em até 30 dias. "
      f"Quem havia internado no ano anterior reinternou mais ({pc(tp['com'])}% contra {pc(tp['sem'])}%; OR ajustado {dec(a['or'])}; IC 95% {dec(a['ic_inf'])}–{dec(a['ic_sup'])}): "
      f"um grupo de maior risco, provavelmente com doença mais avançada, e não um fator a corrigir.",
      38, NAVY, "arialb")

# ---- contexto
trocar("investigará", "investigou", 28, NAVY)

# ---- métodos
limpar((130, 2694, 745, 2833), (130, 2849, 745, 2988))
caixa((130, 2694, 745, 2838),
      "Desfecho: nova internação por qualquer causa entre 2 e 30 dias após a alta (entrada até 1 dia depois da alta = mesma internação). Contados atendimento_id distintos.",
      28, NAVY)
caixa((130, 2849, 745, 2992),
      "Análise: proporções com IC 95% (Wilson), RR e regressão logística ajustada. Motivos: CID principal agrupado (proposta da mentoria inspirada no OPTIMIZE-HF³; não validada). Modelos: RL, Random Forest e XGBoost, treino 2023, teste 2024.",
      28, NAVY)

r = achar("Histórico de 365 dias"); limpar((r.x0, r.y0, 745, 2680))
caixa((130, 2576, 745, 2684), "Histórico de 365 dias (base desde 01/01/2022): diabetes, hipertensão e doença isquêmica registradas e número de internações anteriores.", 28, NAVY, min_tam=22)

# ---- resultados
limpar((886, 1128, 1500, 1200))
caixa((886, 1130, 1500, 1205), "Primeira internação por I50 em 2023–2024, adultos com alta viva.", 28, NAVY)
for ph, v in [("[n]", br(S["final"])), ("[%]", pc(d["taxa"]) + "%"), ("[anos]", f"{d['idade_mediana']:.0f}")]:
    r = achar(ph, 1290)
    limpar(r)
    linha(r.x0, r.y0, v, 38, AZUL, "arialb")
r = achar("[n]", 1470); limpar(r); linha(r.x0, r.y0, br(S["n_com_i50"]), 26, NAVY)
r = achar("Excluídos: [n] — motivos: [preencher]"); limpar(r)
caixa((904, 1535, 1500, 1590),
      f"Excluídos: {br(S['excluidos_total'])} — óbito durante a internação ({br(S['excluidos']['obito_hospitalar'])}); menos de 30 dias de observação ({S['excluidos']['sem_30_dias_de_observacao']})",
      23, NAVY, min_tam=20)
r = achar("[n]", 1590); limpar(r); linha(r.x0, r.y0, br(S["final"]), 26, NAVY)
r = achar("[n]", 1650); limpar(r); linha(r.x0, r.y0, br(S["reinternados"]), 26, NAVY)

com_ic = lambda g, v: f"{pc(g[v])} ({pc(g['ic'][v][0])}–{pc(g['ic'][v][1])})"
linhas_tabela = [(1950, br(SR["n"]), br(CR["n"])), (2004, f"{SR['idade_mediana']:.0f}", f"{CR['idade_mediana']:.0f}")] + [
    (y, com_ic(SR, v), com_ic(CR, v)) for y, v in [(2058, "fem"), (2112, "dm"), (2166, "has"), (2220, "dic"), (2274, "previas1")]]
limpar(*[(1181, y, 1250, y + 28) for y, _, _ in linhas_tabela], *[(1334, y, 1403, y + 28) for y, _, _ in linhas_tabela])
for y, sem, com in linhas_tabela:
    linha(1160, y + 2, sem, 18, NAVY)
    linha(1330, y + 2, com, 18, NAVY)
for antigo, novo in [("Diabetes (%)", "Diabetes reg.* (%)"), ("Hipertensão (%)", "Hipertensão reg.* (%)"), ("Doença isquêmica (%)", "D. isquêmica reg.* (%)")]:
    trocar(antigo, novo, 22, NAVY)
linha(904, 2318, "% (IC 95% Wilson). *CID principal (SIA/SIH) em 365 d: não é prevalência.", 18, NAVY)
trocar("Internações prévias", "Internação prévia ≥1", 24, NAVY)

limpar(*[achar(t) for t in ["Se a regressão for executada, preencher:", "Fator: [nome]", "OR ajustado: [valor]",
                              "IC 95%: [limite inferior–superior]", "Ajuste por: [variáveis incluídas]"]])
trocar("3  Associações ajustadas", "3  Associações ajustadas e modelos", 28, NAVY, "arialb")
caixa((904, 2492, 1500, 2580),
      f"Regressão logística (n = {br(S['final'])}): internação prévia (≥1 em 365 d), OR ajustado {dec(a['or'])} (IC 95% {dec(a['ic_inf'])}–{dec(a['ic_sup'])}); "
      "ajuste por idade, sexo, diabetes, HAS, DIC, região e ano.", 23, NAVY, min_tam=18)
linha(904, 2600, "Modelos preditivos (treino 2023, teste 2024)", 22, NAVY, "arialb")
linha(904, 2630, f"Regressão logística: AUC {d3(ML['Regressão logística']['auc'])} (IC 95% {d3(ML['Regressão logística']['auc_ic'][0])}–{d3(ML['Regressão logística']['auc_ic'][1])})", 19, NAVY)
linha(904, 2654, f"RF {d3(ML['Random Forest']['auc'])} · XGBoost {d3(ML['XGBoost']['auc'])} · só internação prévia {d3(md['auc_so_internacao_previa'])}", 19, NAVY)
linha(904, 2678, f"Calibração: Brier {d3(ML['Regressão logística']['brier'])} vs {d3(md['brier_referencia'])} sem modelo; décimos até {pc(cal)} p.p.", 19, NAVY)
linha(904, 2702, "AUC não é % de acerto (0,5 = acaso): separa pouco os grupos;", 19, NAVY)
linha(904, 2726, "desempenho modesto, não serve para decisão individual.", 19, NAVY)

limpar((904, 2880, 1500, 2960))
caixa((904, 2880, 1500, 3030),
      f"1) {pc(d['taxa'])}% tiveram reinternação registrada em 30 dias ({br(S['reinternados'])} de {br(S['final'])}); {pc(MV['Insuficiência cardíaca (I50)']['pct'])}% voltaram por I50. "
      f"2) Internação prévia: {pc(tp['com'])}% vs {pc(tp['sem'])}%, diferença de {pc(d['dif_pp'])} p.p. (RR bruto {dec(d['rr_bruto'])}; OR ajustado {dec(a['or'])}). "
      f"3) Gradiente 0/1/2+: RR {dec(G['1']['rr'])} e {dec(G['2+']['rr'])}. 4) Modelos com AUC {d3(ML['Regressão logística']['auc'])} no teste de 2024: desempenho modesto.", 26, NAVY, min_tam=16)

# ---- retrato da afecção
trocar("Comorbidades investigadas", "Registro* (CID principal, SIA/SIH, 365 d)", 26, NAVY)
limpar(achar("O dashboard apresentará perfil dos pacientes,"), (1642, 1447, 2270, 1610),
       achar("[Inserir imagem do dashboard validado]"))
linha(1642, 1420, "Reinternação em 30 dias por número de", 25, NAVY, "arialb")
linha(1642, 1450, "internações prévias (365 dias)", 25, NAVY, "arialb")
for i, (g, rot) in enumerate([("0", "Nenhuma"), ("1", "Uma"), ("2+", "Duas ou mais")]):
    y = 1500 + i * 64
    v = G[g]
    linha(1642, y, rot, 22, NAVY)
    larg = 330 * v["taxa"] / G["2+"]["taxa"]
    forma = pg.new_shape(); forma.draw_rect(pymupdf.Rect(1810, y - 2, 1810 + larg, y + 28))
    forma.finish(fill=VERMELHO if g == "2+" else (20 / 255, 96 / 255, 230 / 255), color=None); forma.commit()
    linha(1818 + larg, y, f"{pc(v['taxa'])}%", 24, NAVY, "arialb")
    linha(1810, y + 32, f"n = {br(v['n'])} · IC 95% {pc(v['ic'][0])}–{pc(v['ic'][1])}" + ("" if g == "0" else f" · RR {dec(v['rr'])}"), 17, NAVY)
caixa((1642, 1700, 2262, 1782), f"Associação, não causa (IC 95% de Wilson; RR contra nenhuma). Dashboard interativo: {URL}", 20, NAVY, min_tam=16)

# ---- conclusão
limpar((1642, 2552, 2270, 2700))
caixa((1642, 2552, 2270, 2740),
      f"Na coorte analisada, {pc(d['taxa'])}% tiveram reinternação registrada em até 30 dias. Quem já vinha internando é o grupo de maior risco "
      f"({pc(G['2+']['taxa'])}% com duas ou mais internações prévias, contra {pc(G['0']['taxa'])}% sem nenhuma), o que sugere um marcador de gravidade, não uma causa. Os modelos discriminaram pouco (AUC {d3(ML['Regressão logística']['auc'])}). "
      f"Que dados (motivo das internações, gravidade clínica, seguimento ambulatorial) elevariam a discriminação de um modelo só com registros administrativos?", 28, BRANCO, min_tam=18)

# ---- discussão e limitações
limpar((1642, 2005, 2270, 2242))
caixa((1642, 2005, 2262, 2335),
      f"Desfecho por qualquer causa: no Medicare, só 35,2% das reinternações após IC foram pela própria IC¹; aqui, {pc(MV['Insuficiência cardíaca (I50)']['pct'])}% (CID principal registrado). "
      "Comorbidades = CID principal em 365 d, sem diagnóstico secundário nem atenção básica: não é prevalência (no BREATHE, 70,8% tinham HAS e 34% DM²). "
      f"Sem SIM: óbito após a alta conta como sem reinternação, então os {pc(d['taxa'])}% tendem a estar subestimados. "
      "Nexus é coorte selecionada (pareamento determinístico, enriquecida de cuidado especializado); diferenças entre regiões podem refletir cobertura do pareamento. "
      "Base desde 01/01/2022. Associação, não causa.", 22, NAVY, min_tam=16, entrelinha=1.22)


# ---- referências e fonte dos dados (exigência dos Termos de Uso)
limpar((1642, 2950, 2270, 3070))
caixa((1642, 2955, 2262, 3125),
      "Precision Data. Guia Nexus Cardiometabólico, v. 2026.11. Oliveira JCB et al. Pharmacoepidemiol Drug Saf 2026;35(6):e70391. doi:10.1002/pds.70391. "
      "¹Dharmarajan K et al. JAMA 2013;309(4):355-63. doi:10.1001/jama.2012.216476. ²Albuquerque DC et al. Arq Bras Cardiol 2015;104(6):433-42. doi:10.5935/abc.20150031. "
      "³Fonarow GC et al. Arch Intern Med 2008;168(8):847-54. doi:10.1001/archinte.168.8.847. "
      "Dados: Nexus Cardiometabólico — Study a thon Dasa Brasil 2026, Precision Data, versão 2026.11, sob Termos de Uso de Dados v1.0.", 19, NAVY, min_tam=14, entrelinha=1.2)

SAIDA.parent.mkdir(exist_ok=True)
doc.save(SAIDA, garbage=3, deflate=True)
pg.get_pixmap(dpi=40).save(str(SAIDA.with_suffix(".png")))
print("ok", SAIDA)
