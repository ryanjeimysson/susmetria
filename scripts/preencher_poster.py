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
      "Análise: proporções com IC 95% (Wilson), RR e regressão logística ajustada. Motivos: CID principal agrupado (proposta da mentoria inspirada no OPTIMIZE-HF; não validada). Modelos: RL, Random Forest e XGBoost, treino 2023, teste 2024.",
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

r = achar("Se a regressão for executada, preencher:"); limpar(r)
linha(r.x0, r.y0, f"Regressão logística (n = {br(S['final'])}):", 25, NAVY)
for ph, novo in [("Fator: [nome]", "Fator: internação prévia (≥1 em 365 dias)"), ("OR ajustado: [valor]", f"OR ajustado: {dec(a['or'])}"),
                 ("IC 95%: [limite inferior–superior]", f"IC 95%: {dec(a['ic_inf'])}–{dec(a['ic_sup'])}"),
                 ("Ajuste por: [variáveis incluídas]", "Ajuste por: idade, sexo, diabetes, HAS, DIC, região, ano")]:
    r = achar(ph); limpar(r)
    caixa((r.x0, r.y0, 1500, r.y1 + 2), novo, 26, NAVY, min_tam=20)

limpar((904, 2880, 1500, 2960))
caixa((904, 2880, 1500, 3030),
      f"1) {pc(d['taxa'])}% tiveram reinternação registrada em 30 dias ({br(S['reinternados'])} de {br(S['final'])}); {pc(MV['Insuficiência cardíaca (I50)']['pct'])}% voltaram por I50. "
      f"2) Internação prévia: {pc(tp['com'])}% vs {pc(tp['sem'])}%, diferença de {pc(d['dif_pp'])} p.p. (RR bruto {dec(d['rr_bruto'])}; OR ajustado {dec(a['or'])}). "
      f"3) Gradiente 0/1/2+: RR {dec(G['1']['rr'])} e {dec(G['2+']['rr'])}. 4) Modelos com AUC {d3(ML['Regressão logística']['auc'])} no teste de 2024: desempenho modesto.", 26, NAVY, min_tam=16)

# ---- retrato da afecção
trocar("Comorbidades investigadas", "Comorbidades registradas", 28, NAVY)
trocar("O dashboard apresentará perfil dos pacientes,", "O dashboard apresenta perfil dos pacientes,", 28, NAVY)
limpar((1642, 1530, 2270, 1600))
caixa((1642, 1532, 2270, 1604), "Recortes por idade, sexo e região (mapa por UF), com denominadores e definições explícitos.", 28, NAVY)
r = achar("[Inserir imagem do dashboard validado]"); limpar(r)
pg.insert_image(pymupdf.Rect(1642, 1613, 2270, 1613 + 628 * 328 / 2355), filename=str(RAIZ / "entrega" / "img" / "kpis.png"))
caixa((1642, 1712, 2270, 1782),
      f"Dashboard interativo (mesma coorte): {URL}", 24, NAVY, min_tam=18)

# ---- conclusão
limpar((1642, 2552, 2270, 2700))
caixa((1642, 2552, 2270, 2740),
      f"Na coorte analisada, {pc(d['taxa'])}% tiveram reinternação registrada em até 30 dias. Quem já vinha internando é o grupo de maior risco "
      f"({pc(G['2+']['taxa'])}% com duas ou mais internações prévias, contra {pc(G['0']['taxa'])}% sem nenhuma): marcador de gravidade, não causa. Os modelos discriminaram pouco (AUC {d3(ML['Regressão logística']['auc'])}). "
      f"Que dados (motivo das internações, gravidade clínica, seguimento ambulatorial) elevariam a discriminação de um modelo só com registros administrativos?", 28, BRANCO, min_tam=18)

# ---- modelos preditivos (espaço livre do cartão 2)
caixa_fundo = pymupdf.Rect(112, 1960, 760, 2116)
forma = pg.new_shape()
forma.draw_rect(caixa_fundo, radius=0.08)
forma.finish(fill=(234 / 255, 245 / 255, 252 / 255), color=None)
forma.commit()
linha(130, 1968, "Modelos preditivos (treino 2023, teste 2024)", 25, NAVY, "arialb")
linha(130, 1998, f"Regressão logística: AUC {d3(ML['Regressão logística']['auc'])} (IC 95% {d3(ML['Regressão logística']['auc_ic'][0])}–{d3(ML['Regressão logística']['auc_ic'][1])})", 20, NAVY)
linha(130, 2022, f"RF {d3(ML['Random Forest']['auc'])} · XGBoost {d3(ML['XGBoost']['auc'])} · só internação prévia {d3(md['auc_so_internacao_previa'])}", 20, NAVY)
linha(130, 2046, f"Calibração: Brier {d3(ML['Regressão logística']['brier'])} vs {d3(md['brier_referencia'])} sem modelo; décimos até {pc(cal)} p.p.", 20, NAVY)
linha(130, 2070, "AUC não é % de acerto (0,5 = acaso): separa pouco os grupos.", 20, NAVY)
linha(130, 2094, "Desempenho modesto; não serve para decisão individual.", 20, NAVY)

# ---- discussão e limitações
limpar((1642, 2005, 2270, 2242))
caixa((1642, 2005, 2262, 2335),
      f"Desfecho por qualquer causa: no Medicare, só 35,2% das reinternações após IC foram pela própria IC¹; aqui, {pc(MV['Insuficiência cardíaca (I50)']['pct'])}% (CID principal registrado). "
      "Comorbidades = CID principal em 365 d, sem diagnóstico secundário nem atenção básica: não é prevalência (no BREATHE, 70,8% tinham HAS e 34% DM²). "
      f"Sem SIM: óbito após a alta conta como sem reinternação, então os {pc(d['taxa'])}% tendem a estar subestimados. "
      "Nexus é coorte selecionada (pareamento determinístico, enriquecida de cuidado especializado); diferenças entre regiões podem refletir cobertura do pareamento. "
      "Base desde 01/01/2022. Associação, não causa.", 22, NAVY, min_tam=16, entrelinha=1.22)

# ---- figura: gradiente por número de internações prévias (espaço livre do cartão 1)
linha(130, 1360, "Reinternação em 30 dias por nº de internações prévias (365 d)", 22, NAVY, "arialb")
for i, (g, rot) in enumerate([("0", "Nenhuma"), ("1", "Uma"), ("2+", "Duas ou mais")]):
    y = 1390 + i * 29
    v = G[g]
    linha(130, y, rot, 20, NAVY)
    larg = 220 * v["taxa"] / G["2+"]["taxa"]
    forma = pg.new_shape(); forma.draw_rect(pymupdf.Rect(280, y + 1, 280 + larg, y + 23))
    forma.finish(fill=VERMELHO if g == "2+" else (20 / 255, 96 / 255, 230 / 255), color=None); forma.commit()
    linha(288 + larg, y, f"{pc(v['taxa'])}%  (n = {br(v['n'])}" + (")" if g == "0" else f"; RR {dec(v['rr'])})"), 18, NAVY)
linha(130, 1480, "IC 95%: " + " · ".join(f"{pc(G[g]['ic'][0])}–{pc(G[g]['ic'][1])}" for g in ["0", "1", "2+"]), 17, NAVY)

# ---- referências e fonte dos dados (exigência dos Termos de Uso)
limpar((1642, 2950, 2270, 3070))
caixa((1642, 2955, 2262, 3125),
      "Precision Data. Guia Nexus Cardiometabólico, v. 2026.11. Oliveira JCB et al. Pharmacoepidemiol Drug Saf 2026;35(6):e70391. doi:10.1002/pds.70391. "
      "¹Dharmarajan K et al. JAMA 2013;309(4):355-63. ²Albuquerque DC et al. Arq Bras Cardiol 2015;104(6):433-42. Fonarow GC et al. Arch Intern Med 2008;168(8):847-54. "
      "Dados: Nexus Cardiometabólico — Study a thon Dasa Brasil 2026, Precision Data, versão 2026.11, sob Termos de Uso de Dados v1.0.", 19, NAVY, min_tam=14, entrelinha=1.2)

SAIDA.parent.mkdir(exist_ok=True)
doc.save(SAIDA, garbage=3, deflate=True)
pg.get_pixmap(dpi=40).save(str(SAIDA.with_suffix(".png")))
print("ok", SAIDA)
