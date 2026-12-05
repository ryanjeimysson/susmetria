"""Dashboard SUSmetria: reinternação em 30 dias por insuficiência cardíaca (Nexus, só agregados)."""
import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DADOS = Path(__file__).parent / "dados" / "agregados"

st.set_page_config(page_title="SUSmetria", layout="wide")

AZUL, VERMELHO, AMARELO, VERDE, TINTA = "#005CA9", "#D9434E", "#F2B705", "#00995D", "#0B1F33"
NOME_PERFIL, PAPEL_PERFIL = "Ryan", "Equipe SUSmetria"

st.markdown("""<style>
@import url("https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.2/css/all.min.css");
.block-container {padding: 1.5rem 1.5rem 3rem 7rem; max-width: 1500px;}
[data-testid="stHeader"], [data-testid="stSidebar"] {display:none;}
.trilho {position:fixed; left:1rem; top:1rem; bottom:1rem; width:4.2rem; background:#0B1F33;
         border-radius:2.2rem; z-index:1000; display:flex; flex-direction:column;
         align-items:center; padding:.8rem 0; gap:.5rem;}
.trilho a {display:grid; place-items:center; width:2.8rem; height:2.8rem; border-radius:50%;
           color:#fff !important; font-size:1.05rem; text-decoration:none;}
.trilho a:hover, .trilho a.ativo {background:#005CA9;}
.trilho .fim {margin-top:auto;}
.marca {font-size:1.35rem; font-weight:700; color:#005CA9;}
.marca i {color:#00995D; margin-right:.5rem;}
.perfil {display:flex; align-items:center; justify-content:flex-end; gap:.7rem; margin-bottom:.4rem;}
.bola {display:grid; place-items:center; width:2.8rem; height:2.8rem; border-radius:50%;
       background:#fff; color:#0B1F33;}
.avatar {background:#005CA9; color:#fff; font-weight:700;}
.perfil b {display:block; line-height:1.2;} .perfil small {color:#5B6B7C;}
.ficha {text-align:center;}
.ficha .retrato {width:7rem; height:7rem; margin:.6rem auto; border-radius:50%; display:grid;
                 place-items:center; font-size:2.8rem; color:#fff;
                 background:linear-gradient(135deg,#005CA9,#00995D);}
.mini {background:#F2F2F4; border-radius:14px; padding:.7rem .9rem; margin-bottom:.6rem;}
.mini b {font-size:1.6rem; display:block;} .mini span {font-size:.8rem; color:#5B6B7C;}
[class*="st-key-card"] {background:#fff; border-radius:20px; padding:1.1rem 1.25rem;}
.kpi {background:#fff; border-radius:20px; padding:1rem 1.1rem; margin-bottom:.4rem; min-height:11rem;}
.kpi i {display:grid; place-items:center; width:40px; height:40px; border-radius:50%;
        font-style:normal; font-weight:700; color:#fff; margin-bottom:.7rem;}
.kpi span {display:block; font-size:.82rem; color:#55546A;}
.kpi b {font-size:1.75rem; font-weight:600; color:#0B1F33;}
.selo {display:inline-block; background:#CFE3F5; color:#0B1F33; border-radius:99px;
       padding:.15rem .7rem; font-size:.8rem;}
.destaque {font-size:1.9rem; font-weight:600; line-height:1.2; margin:.2rem 0 .6rem;}
</style>""", unsafe_allow_html=True)


def numero(valor):
    return f"{int(valor):,}".replace(",", ".")


def porcento(valor):
    return f"{valor:.1%}".replace(".", ",")


def estilizar(fig, altura):
    fig.update_layout(height=altura, margin=dict(l=0, r=0, t=10, b=0), showlegend=False,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(color=TINTA), hoverlabel=dict(bgcolor=TINTA, font_color="#fff"))
    fig.update_xaxes(automargin=True)
    return fig



if not (DADOS / "resumo.json").exists():
    st.warning("Rode scripts/agregar_nexus.py antes de abrir o dashboard.")
    st.stop()
r = json.loads((DADOS / "resumo.json").read_text())
perfis = pd.read_csv(DADOS / "perfis.csv")
contagens = pd.read_csv(DADOS / "contagens.csv")
remedios = pd.read_csv(DADOS / "remedios_regiao.csv")
geral = r["reinternados"] / r["elegiveis"]

st.markdown("""<nav class="trilho">
<a class="ativo" href="#visao" title="Visão geral"><i class="fa-solid fa-table-cells-large"></i></a>
<a href="#perfis" title="Perfis"><i class="fa-solid fa-users"></i></a>
<a href="#trajetorias" title="Trajetórias e remédios"><i class="fa-solid fa-pills"></i></a>
<a href="#oportunidades" title="Mapa de oportunidades"><i class="fa-solid fa-map-location-dot"></i></a>
<a class="fim" href="#metodo" title="Fontes e método"><i class="fa-solid fa-circle-question"></i></a>
</nav>""", unsafe_allow_html=True)

esq, dir_ = st.columns([3, 1], vertical_alignment="center")
esq.markdown('<div class="marca"><i class="fa-solid fa-heart-pulse"></i>SUSmetria</div>', unsafe_allow_html=True)
dir_.markdown(f'''<div class="perfil"><span class="bola avatar">{NOME_PERFIL[0]}</span>
<span><b>{NOME_PERFIL}</b><small>{PAPEL_PERFIL}</small></span></div>''', unsafe_allow_html=True)

st.header("Quem volta ao hospital?", anchor="visao")
st.caption("Insuficiência cardíaca (I50) · coorte Nexus, SUS, 2022 a 2025 · Brasil · primeira versão, dados sem ajuste")

cartoes = (("fa-users", AZUL, "Pacientes internados por I50", numero(r["pacientes"])),
           ("fa-rotate-left", AMARELO, "Voltaram em até 30 dias", numero(r["reinternados"])),
           ("fa-percent", VERDE, "Taxa de reinternação", porcento(geral)),
           ("fa-file-medical", VERMELHO, "Óbitos no primeiro episódio", numero(r["obitos"])))
for col, (icone, cor, rotulo, valor) in zip(st.columns(4), cartoes):
    col.markdown(f'<div class="kpi"><i style="background:{cor}"><em class="fa-solid {icone}"></em></i>'
                 f'<span>{rotulo}</span><b>{valor}</b></div>', unsafe_allow_html=True)
st.caption(f"Taxa calculada sobre {numero(r['elegiveis'])} pessoas que tiveram alta com vida até 01/12/2025.")


def barras(dados, cor=AZUL, altura=300, intervalo=True, referencia=None, ordenar=False):
    d = dados.dropna(subset=["taxa"])
    if ordenar:
        d = d.sort_values("taxa")
    erro = dict(type="data", symmetric=False, array=d.ic_sup - d.taxa,
                arrayminus=d.taxa - d.ic_inf, color=TINTA, thickness=1) if intervalo else None
    fig = go.Figure(go.Bar(x=d.taxa, y=d.grupo.astype(str), orientation="h", marker_color=cor, error_x=erro,
                           customdata=d[["reint", "n"]],
                           hovertemplate="%{y}: %{x:.1%}<br>%{customdata[0]:.0f} de %{customdata[1]:.0f}<extra></extra>"))
    estilizar(fig, altura).update_xaxes(tickformat=".0%", rangemode="tozero", gridcolor="#ECECF2")
    fig.update_yaxes(automargin=True, type="category")
    if referencia:
        fig.add_vline(x=referencia, line_dash="dot", line_color=VERMELHO)
    return fig


def cartao(coluna, chave, titulo, figura, nota=None):
    with coluna, st.container(key=chave):
        st.markdown(f"**{titulo}**")
        st.plotly_chart(figura, theme=None, key=f"g_{chave}")
        if nota:
            st.caption(nota)


def dim(nome):
    return perfis[perfis.dimensao == nome]


st.subheader("Perfis de vulnerabilidade", anchor="perfis")
st.caption("Percentual que voltou em 30 dias. Linha pontilhada = média geral. Traço = intervalo de 95%.")
a, b = st.columns(2)
cartao(a, "card_anterior", "Internação anterior", barras(dim("Internação anterior"), referencia=geral, altura=200),
       "Só enxerga internações a partir de 2022.")
cartao(b, "card_uti", "Passagem pela UTI", barras(dim("UTI"), referencia=geral, altura=200))
a, b = st.columns(2)
cartao(a, "card_idade", "Idade", barras(dim("Idade").iloc[::-1], referencia=geral))
cartao(b, "card_sexo", "Sexo", barras(dim("Sexo"), referencia=geral))
a, b = st.columns(2)
cartao(a, "card_raca", "Raça/cor", barras(dim("Raça/cor"), referencia=geral),
       "N/A = não informada. Grupos pequenos foram ocultados.")
cartao(b, "card_comorb", "Com cada comorbidade registrada antes",
       barras(dim("Comorbidade isolada"), referencia=geral, ordenar=True),
       "Só diagnóstico principal; a falta de registro não significa ausência da doença.")
with st.container(key="card_combos"):
    st.markdown("**Combinações de comorbidades**")
    st.plotly_chart(barras(dim("Comorbidades"), referencia=geral, ordenar=True, altura=340), theme=None, key="g_combos")

st.subheader("Trajetórias e medicamentos", anchor="trajetorias")
a, b = st.columns(2)
inter = contagens[contagens.dimensao == "intervalo"]
fig = go.Figure(go.Bar(x=inter.grupo, y=inter.n, marker_color=AZUL))
estilizar(fig, 300).update_xaxes(type="category", title="dias após a alta")
fig.update_yaxes(gridcolor="#ECECF2", automargin=True)
cartao(a, "card_intervalo", "Quando acontece a primeira volta", fig,
       "Pessoas com nova internação observada. Quem teve alta mais tarde foi acompanhado por menos tempo.")
fig = go.Figure()
for nome, cor in [("Dapagliflozina", AZUL), ("Sacubitril-valsartana", VERDE)]:
    s = contagens[contagens.dimensao == nome].sort_values("grupo")
    fig.add_bar(x=s.grupo.astype(str), y=s.n, name=nome, marker_color=cor)
estilizar(fig, 300).update_layout(showlegend=True, legend=dict(orientation="h", y=1.15))
fig.update_xaxes(type="category")
fig.update_yaxes(gridcolor="#ECECF2", automargin=True)
cartao(b, "card_remedios", "Pessoas com registro do remédio por ano", fig,
       "Entre quem internou por I50 em algum momento. Dapagliflozina também é usada para diabetes.")

st.subheader("Mapa de oportunidades", anchor="oportunidades")
a, b = st.columns(2)
cartao(a, "card_regiao", "Reinternação por região de residência",
       barras(dim("Região"), referencia=geral, ordenar=True))
fig = go.Figure()
for nome, cor in [("Dapagliflozina", AZUL), ("Sacubitril-valsartana", VERDE)]:
    s = remedios[remedios.dimensao == nome]
    fig.add_bar(x=s.grupo, y=s.taxa, name=nome, marker_color=cor)
estilizar(fig, 300).update_layout(showlegend=True, legend=dict(orientation="h", y=1.15))
fig.update_yaxes(tickformat=".0%", gridcolor="#ECECF2", automargin=True)
cartao(b, "card_remreg", "Registro de remédios por região", fig, "Registro no SUS (APAC), não uso real.")
with st.container(key="card_uf"):
    st.markdown("**Reinternação por estado**")
    st.plotly_chart(barras(dim("Estado"), referencia=geral, ordenar=True, altura=620), theme=None, key="g_uf")
    st.caption("Estados com poucos casos foram ocultados. Intervalos largos = número instável.")
a, b, c = st.columns(3)
for col, rotulo, valor in [(a, "passaram pela UTI", porcento(r["pct_uti"])),
                           (b, "diárias por episódio (mediana)", numero(r["diarias_mediana"])),
                           (c, "valor médio por episódio", "R$ " + numero(r["valor_medio"]))]:
    col.markdown(f'<div class="mini" style="background:#fff"><b>{valor}</b><span>{rotulo}</span></div>',
                 unsafe_allow_html=True)

with st.container(key="card_metodo"):
    st.subheader("Fontes e método", anchor="metodo")
    st.markdown("""
- Entra o primeiro episódio com I50 de cada adulto no período. Nova entrada até 1 dia após a alta conta como o mesmo episódio.
- Reinternação = nova internação, por qualquer causa, de 2 a 30 dias após a alta. Mortes fora do hospital não aparecem.
- Comparações brutas: mostram associação, não causa, e não servem para decidir sobre um paciente.
- A coorte exige registros repetidos e não representa todos os usuários do SUS. Atenção básica não está incluída.
- Células com menos de 10 pessoas são ocultadas.

Dados: Nexus Cardiometabólico — Study a thon Dasa Brasil 2026, Precision Data, versão 2026.11, sob Termos de Uso de Dados v1.0.
Oliveira JCB, Sarmento TTR, Rocha DMUP, et al. *Pharmacoepidemiology and Drug Safety.* 2026;35(6):e70391. doi:10.1002/pds.70391
""")
