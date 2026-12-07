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
      f"{pc(d['taxa'])}% de {br(S['final'])} adultos com alta após internação por IC tiveram reinternação registrada em 30 dias. "
      f"Quem internou no ano anterior reinternou mais ({pc(tp['com'])}% vs {pc(tp['sem'])}%; OR ajustado {dec(a['or'])}; IC 95% {dec(a['ic_inf'])}–{dec(a['ic_sup'])}): "
      f"um grupo de maior risco, provavelmente com doença mais avançada.",
      38, NAVY, "arialb")

# ---- contexto
r = achar("Registros vinculados do SIA"); limpar((r.x0, r.y0, 750, r.y0 + 215))
caixa((r.x0, r.y0, 745, r.y0 + 215), "Registros vinculados do SIA/SUS e do SIH/SUS mostram o histórico antes da internação por IC e os retornos após a alta. Este estudo investigou perfis associados à reinternação.", 28, NAVY)

# ---- métodos (bloco único, enxuto)
limpar((125, 2335, 750, 3075))
caixa((130, 2340, 745, 3080),
      "Coorte retrospectiva (SIA/SIH vinculados por patient_id). Inclusão: primeira internação por I50 em 2023–2024, adultos, alta viva e 30 dias de observação. "
      "Histórico: 365 dias antes (base desde 01/01/2022). Desfecho: nova internação por qualquer causa 2–30 dias após a alta (≤1 dia = mesma internação). "
      "Internação prévia: SIH; acompanhamento: SIA (sim/não). Análise: IC 95% (Wilson), RR, regressão logística; CID principal em 12 grupos clínicos pré-definidos (OPTIMIZE-HF³). "
      "Modelos: RL, Random Forest e XGBoost (treino 2023, teste 2024). Só dados agregados; células <10 suprimidas.", 28, NAVY, min_tam=20, entrelinha=1.3)

# ---- resultados
limpar((886, 1128, 1500, 1200))
caixa((886, 1130, 1500, 1205), "Adultos com alta viva, 2023–2024.", 28, NAVY)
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
for antigo, novo in [("Diabetes (%)", "Acomp. DM (SIA)* (%)"), ("Hipertensão (%)", "Acomp. HAS (SIA)* (%)"), ("Doença isquêmica (%)", "Acomp. DIC (SIA)* (%)")]:
    trocar(antigo, novo, 22, NAVY)
linha(904, 2318, "% (IC 95% Wilson). *SIA em 365 d, sim/não: não é prevalência.", 18, NAVY)
trocar("Internações prévias", "Int. prévia ≥1 (SIH)", 22, NAVY)

limpar(*[achar(t) for t in ["Se a regressão for executada, preencher:", "Fator: [nome]", "OR ajustado: [valor]",
                              "IC 95%: [limite inferior–superior]", "Ajuste por: [variáveis incluídas]"]])
trocar("3  Associações ajustadas", "3  Associações ajustadas e modelos", 28, NAVY, "arialb")
AG = d["ajustado_grupos"]
og = lambda k: dec(AG[f"Internação prévia por {k} (SIH)"]["or"])
caixa((904, 2488, 1500, 2592),
      f"Internação prévia (≥1, SIH): OR ajustado {dec(a['or'])} (IC 95% {dec(a['ic_inf'])}–{dec(a['ic_sup'])}), por idade, sexo, DM/HAS/DIC (SIA), região e ano. "
      f"Por grupo (SIH): IC {og('IC')}; edema {og('Edema')}; infecção {og('Infecção')}; DIC {og('DIC')}.", 21, NAVY, min_tam=16, entrelinha=1.22)
linha(904, 2600, "Modelos preditivos (treino 2023, teste 2024)", 22, NAVY, "arialb")
linha(904, 2630, f"Regressão logística: AUC {d3(ML['Regressão logística']['auc'])} (IC 95% {d3(ML['Regressão logística']['auc_ic'][0])}–{d3(ML['Regressão logística']['auc_ic'][1])})", 19, NAVY)
linha(904, 2654, f"RF {d3(ML['Random Forest']['auc'])} · XGBoost {d3(ML['XGBoost']['auc'])} · só internação prévia {d3(md['auc_so_internacao_previa'])}", 19, NAVY)
linha(904, 2678, f"Calibração: Brier {d3(ML['Regressão logística']['brier'])} (sem modelo {d3(md['brier_referencia'])}).", 19, NAVY)
linha(904, 2702, "AUC 0,5 = acaso: modesta; não serve para decisão individual.", 19, NAVY)

limpar((904, 2880, 1500, 2960))
caixa((904, 2880, 1500, 3030),
      f"Diferença absoluta de {pc(d['dif_pp'])} p.p. (RR bruto {dec(d['rr_bruto'])}); gradiente 0/1/2+ com RR {dec(G['1']['rr'])} e {dec(G['2+']['rr'])}; "
      f"{pc(MV['Insuficiência cardíaca']['pct'])}% das reinternações foram por IC; AUC {d3(ML['Regressão logística']['auc'])} (modesta).", 26, NAVY, min_tam=16)

# ---- retrato da afecção
trocar("Comorbidades investigadas", "Acompanhamento SIA (sim/não, 365 d)", 26, NAVY)
trocar("Diabetes: E10–E14", "Diabetes: E10–E14, E16.0–E16.2", 26, NAVY)
trocar("Hipertensão: I10–I15", "Hipertensão: I10, I12, I15", 26, NAVY)
trocar("Doença isquêmica: I20–I25", "Coronariana: I20–I25", 26, NAVY)
limpar(achar("O dashboard apresentará perfil dos pacientes,"), (1642, 1447, 2270, 1610),
       achar("[Inserir imagem do dashboard validado]"))
linha(1642, 1420, "Reinternação em 30 dias por número de", 25, NAVY, "arialb")
linha(1642, 1450, "internações prévias (SIH, 365 dias)", 25, NAVY, "arialb")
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
      f"{pc(d['taxa'])}% tiveram reinternação registrada em 30 dias. Quem já vinha internando é o grupo de maior risco "
      f"({pc(G['2+']['taxa'])}% com 2+ internações prévias vs {pc(G['0']['taxa'])}%), o que sugere um marcador de gravidade, não uma causa. "
      f"Os modelos discriminaram pouco (AUC {d3(ML['Regressão logística']['auc'])}). Que dados (motivo das internações, gravidade clínica, seguimento ambulatorial) elevariam essa discriminação?", 28, BRANCO, min_tam=18)

# ---- discussão e limitações
limpar((1642, 2005, 2270, 2242))
caixa((1642, 2005, 2262, 2335),
      f"Reinternações: IC {pc(MV['Insuficiência cardíaca']['pct'])}%, infecção {pc(MV['Infecciosas']['pct'])}%, coronariana {pc(MV['Coronariana']['pct'])}%, edema {pc(MV['Síndrome edemigênica']['pct'])}% (cardíaco, renal ou volêmico); no Medicare, IC 35,2%¹. "
      "SIA é cobrança de alta complexidade, não prevalência (BREATHE: HAS 70,8%, DM 34%²). "
      f"Sem SIM, óbito após a alta conta como sem reinternação: {pc(d['taxa'])}% tende a estar subestimado. "
      "A Nexus é coorte selecionada; diferenças regionais podem refletir o pareamento.", 24, NAVY, min_tam=16, entrelinha=1.25)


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
