"""Dashboard SUSmetria: infarto (CID I21) em residentes de SP, internações SUS."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

DADOS = Path(__file__).parent / "dados" / "tratado" / "sih"
COLUNAS = ["N_AIH", "IDENT", "DIAG_PRINC", "MUNIC_RES", "MUNIC_MOV", "CNES",
           "IDADE", "SEXO", "MORTE", "PROC_REA", "DT_INTER"]
# Angioplastias coronarianas (SIGTAP 04.06.03.00x). Validar a lista no SIGTAP.
PREFIXO_ANGIOPLASTIA = "04060300"
MIN_INFARTOS_SEDE = 50  # internações/ano atendidas, para o município ser candidato
MIN_ANGIOPLASTIAS = 10  # por ano com dados, para contar o hospital como ofertante

st.set_page_config(page_title="SUSmetria", layout="wide")


@st.cache_data
def carregar(arquivos: tuple):
    df = pd.concat((pd.read_parquet(a, columns=COLUNAS) for a in arquivos), ignore_index=True)
    df = df[df.DIAG_PRINC.str.startswith("I21") & (df.IDENT.astype(str) == "1")]
    df = df[df.MUNIC_RES.str.startswith("35")].drop_duplicates("N_AIH")
    df["ano"] = df.DT_INTER.str[:4].astype(int)
    df = df[df.ano >= 2022].copy()
    df["obito"] = df.MORTE.astype(int)
    df["angioplastia"] = df.PROC_REA.str.startswith(PREFIXO_ANGIOPLASTIA)
    df["fora"] = df.MUNIC_RES != df.MUNIC_MOV
    return df


@st.cache_data
def geografia():
    """Nomes, contornos e centro geométrico de cada município (chave: 6 dígitos, como no SUS)."""
    pasta = DADOS.parents[1] / "ibge"
    nomes = {str(m["id"])[:6]: m["nome"] for m in json.loads((pasta / "municipios.json").read_text())}
    malha = json.loads((pasta / "malha_sp.geojson").read_text())
    centros = {}
    for f in malha["features"]:
        codigo = f["properties"]["codarea"][:6]
        f["id"] = codigo
        g = f["geometry"]
        poligonos = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        # O Plotly exige contorno externo no sentido horário (e buracos no anti-horário).
        for poligono in poligonos:
            for i, anel in enumerate(poligono):
                x, y = np.array(anel).T
                anti_horario = (x[:-1] * y[1:] - x[1:] * y[:-1]).sum() > 0
                if anti_horario == (i == 0):
                    anel.reverse()
        partes = []
        for poligono in poligonos:
            x, y = np.array(poligono[0]).T
            cruz = x[:-1] * y[1:] - x[1:] * y[:-1]
            area = cruz.sum() / 2
            partes.append((abs(area), ((x[:-1] + x[1:]) * cruz).sum() / (6 * area),
                           ((y[:-1] + y[1:]) * cruz).sum() / (6 * area)))
        _, lon, lat = max(partes)
        centros[codigo] = (lat, lon)
    return nomes, malha, pd.DataFrame.from_dict(centros, orient="index", columns=["lat", "lon"])


def distancias(origem: pd.DataFrame, destino: pd.DataFrame):
    """Matriz de distâncias em linha reta (haversine), em km."""
    a, b = np.radians(origem.values), np.radians(destino.values)
    dlat = a[:, None, 0] - b[None, :, 0]
    dlon = a[:, None, 1] - b[None, :, 1]
    h = np.sin(dlat / 2) ** 2 + np.cos(a[:, None, 0]) * np.cos(b[None, :, 0]) * np.sin(dlon / 2) ** 2
    return pd.DataFrame(12742 * np.arcsin(np.sqrt(h)), index=origem.index, columns=destino.index)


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
    return fig


arquivos = tuple(str(a) for a in sorted(DADOS.glob("*.parquet")))
if not arquivos:
    st.warning("Ainda não há dados tratados. Rode scripts/baixar_dados.py.")
    st.stop()
df = carregar(arquivos)

st.markdown("""<nav class="trilho">
<a class="ativo" href="#visao" title="Visão geral"><i class="fa-solid fa-table-cells-large"></i></a>
<a href="#mapa" title="Mapa do acesso"><i class="fa-solid fa-map-location-dot"></i></a>
<a href="#simulacao" title="Simulação"><i class="fa-solid fa-hospital"></i></a>
<a href="#municipios" title="Municípios"><i class="fa-solid fa-city"></i></a>
<a class="fim" href="#metodo" title="Fontes e método"><i class="fa-solid fa-circle-question"></i></a>
</nav>""", unsafe_allow_html=True)

topo_esq, topo_dir = st.columns([3, 1], vertical_alignment="center")
topo_esq.markdown('<div class="marca"><i class="fa-solid fa-heart-pulse"></i>SUSmetria</div>',
                  unsafe_allow_html=True)
topo_dir.markdown(f'''<div class="perfil"><span class="bola"><i class="fa-solid fa-gear"></i></span>
<span class="bola"><i class="fa-regular fa-bell"></i></span>
<span class="bola avatar">{NOME_PERFIL[0]}</span>
<span><b>{NOME_PERFIL}</b><small>{PAPEL_PERFIL}</small></span></div>''', unsafe_allow_html=True)

todos_anos = sorted(int(a) for a in df.ano.unique())
anos = st.session_state.get("anos", todos_anos)
d = df[df.ano.isin(anos)]
if d.empty:
    st.info("Selecione ao menos um ano.")
    st.stop()

# Hospital que de fato faz angioplastia pelo SUS (ainda não cruzado com o CNES).
por_hospital = df[df.angioplastia].groupby(["CNES", "MUNIC_MOV"]).size()
ofertantes = por_hospital[por_hospital >= MIN_ANGIOPLASTIAS * df.ano.nunique()]
municipios_com_oferta = set(ofertantes.index.get_level_values("MUNIC_MOV"))
d = d.assign(local_com_oferta=d.MUNIC_RES.isin(municipios_com_oferta))

nomes, malha, centros = geografia()
ofertas = centros[centros.index.isin(municipios_com_oferta)]
por_mun = (d.groupby("MUNIC_RES")
           .agg(casos=("N_AIH", "size"), angioplastia=("angioplastia", "mean"),
                mortalidade=("obito", "mean")))
mun = centros.join(por_mun).fillna({"casos": 0})
mun["municipio"] = mun.index.map(nomes)
mun["distancia_km"] = distancias(centros, ofertas).min(axis=1)


def simular(raio):
    descobertos = mun[(mun.distancia_km > raio) & (mun.casos > 0)]
    atendidos = df.groupby("MUNIC_MOV").size() / df.ano.nunique()
    sedes = set(atendidos[atendidos >= MIN_INFARTOS_SEDE].index) - municipios_com_oferta
    candidatos = centros[centros.index.isin(sedes)]
    alcance = distancias(centros.loc[descobertos.index], candidatos) <= raio
    ganho = alcance.mul(descobertos.casos, axis=0).sum()
    top = ganho[ganho > 0].sort_values(ascending=False).head(10)
    tabela = pd.DataFrame({
        "Município candidato": top.index.map(nomes),
        "Internações que passariam a ter acesso": top.astype(int).values,
        "Municípios beneficiados": alcance[top.index].sum().values,
    })
    return descobertos.casos.sum(), tabela


principal, lateral = st.columns([3, 1], gap="medium")

with principal:
    titulo, filtro = st.columns([3, 1], vertical_alignment="bottom")
    titulo.header(f"Olá, {NOME_PERFIL}", anchor="visao")
    titulo.caption("O caminho do infarto no SUS paulista")
    with filtro.popover("Período", icon=":material/calendar_month:"):
        st.multiselect("Ano da internação", todos_anos, default=todos_anos, key="anos")
    st.caption(f"SIH/SUS, CID I21, residentes de SP. {len(arquivos)} arquivos mensais carregados.")
    if len(arquivos) < 51:
        st.warning("Dados PARCIAIS: o download ainda não terminou. Não use estes números na análise.")

    cartoes = (("fa-heart-pulse", AZUL, "Internações por infarto", numero(len(d))),
               ("fa-file-medical", VERMELHO, "Mortalidade hospitalar", porcento(d.obito.mean())),
               ("fa-route", AMARELO, "Internados fora do município", porcento(d.fora.mean())),
               ("fa-stethoscope", VERDE, "Com angioplastia", porcento(d.angioplastia.mean())))
    for coluna, (icone, cor, rotulo, valor) in zip(st.columns(4), cartoes):
        coluna.markdown(f'<div class="kpi"><i style="background:{cor}"><em class="fa-solid {icone}"></em></i>'
                        f'<span>{rotulo}</span><b>{valor}</b></div>', unsafe_allow_html=True)

    with st.container(key="card_mensal"):
        st.markdown("**Internações por mês**")
        mensal = d.groupby(d.DT_INTER.str[:6]).size()
        mensal.index = pd.to_datetime(mensal.index, format="%Y%m")
        resumo, grafico = st.columns([1, 4])
        resumo.markdown(f'<div class="mini"><b>{numero(d.angioplastia.sum())}</b><span>angioplastias</span></div>'
                        f'<div class="mini"><b>{numero(d.obito.sum())}</b><span>óbitos no hospital</span></div>',
                        unsafe_allow_html=True)
        fig = px.area(x=mensal.index, y=mensal.values, labels={"x": "", "y": ""})
        fig.update_traces(line_color=AZUL, fillcolor="rgba(0,92,169,.12)")
        estilizar(fig, 260).update_xaxes(automargin=True, showgrid=False)
        fig.update_yaxes(automargin=True, gridcolor="#ECECF2")
        grafico.plotly_chart(fig, theme=None)
        st.caption("Os meses finais podem estar incompletos por atraso no processamento das AIH.")

    comp = d.groupby("local_com_oferta")[["angioplastia", "obito"]].mean()
    comp.index = comp.index.map({True: "Com oferta", False: "Sem oferta"})
    for coluna, campo, titulo, cor, chave in (
            (0, "angioplastia", "Acesso à angioplastia", AZUL, "card_acesso"),
            (1, "obito", "Mortalidade hospitalar", VERMELHO, "card_obito")):
        if coluna == 0:
            colunas = st.columns(2)
        with colunas[coluna], st.container(key=chave):
            st.markdown(f"**{titulo}**")
            st.caption("Por oferta no município de residência")
            fig = px.bar(x=comp.index, y=comp[campo], text=[porcento(v) for v in comp[campo]],
                         labels={"x": "", "y": ""})
            fig.update_traces(marker_color=cor, marker_cornerradius=10, width=.5)
            fig.update_yaxes(visible=False, rangemode="tozero")
            st.plotly_chart(estilizar(fig, 230), theme=None)
    st.caption("Comparação bruta, sem ajuste por idade, sexo ou gravidade. "
               "Quem morre antes de internar não aparece aqui.")

with lateral:
    with st.container(key="card_raio"):
        st.markdown("**Distância-alvo**")
        raio = st.slider("Distância-alvo em linha reta (km)", 20, 150, 50, 5)
    sem_acesso, ranking = simular(raio)
    with st.container(key="card_destaque"):
        st.markdown("**Maior alcance na simulação**")
        if ranking.empty:
            st.write("Com essa distância, não há município candidato.")
        else:
            primeiro = ranking.iloc[0]
            st.markdown(f'<div class="destaque">{primeiro.iloc[0]}</div>'
                        f'<span class="selo">{numero(primeiro.iloc[1])} internações alcançadas</span>',
                        unsafe_allow_html=True)
            st.caption(f"{primeiro.iloc[2]} municípios passariam a ter oferta a até {raio} km. "
                       "Soma dos anos selecionados.")
    with st.container(key="card_ficha"):
        st.markdown(f'''<div class="ficha"><div class="retrato"><i class="fa-solid fa-user-doctor"></i></div>
<div class="destaque">{NOME_PERFIL}</div><span class="selo">{PAPEL_PERFIL}</span>
<p><small>Maratona DATASUS · doenças cardiovasculares · envio até 07/12, 17h</small></p></div>''',
                    unsafe_allow_html=True)
    with st.container(key="card_longe"):
        st.markdown(f"**A mais de {raio} km da oferta**")
        st.markdown(f'<div class="destaque">{numero(sem_acesso)}</div>'
                    f'<span class="selo">{porcento(sem_acesso / len(d))} das internações</span>',
                    unsafe_allow_html=True)

with st.container(key="card_mapa"):
    st.subheader("Mapa do acesso", anchor="mapa")
    opcoes = {"Distância até a oferta (km)": "distancia_km", "% com angioplastia": "angioplastia"}
    escolha = st.radio("Colorir por", list(opcoes), horizontal=True)
    mapa = px.choropleth(mun.reset_index(names="codigo"), geojson=malha, locations="codigo",
                         color=opcoes[escolha], hover_name="municipio",
                         hover_data={"codigo": False, "casos": True, "distancia_km": ":.0f",
                                     "angioplastia": ":.1%"},
                         color_continuous_scale=["#E3F0FB", AZUL, "#002B52"],
                         labels={opcoes[escolha]: escolha})
    mapa.update_geos(fitbounds="locations", visible=False, bgcolor="rgba(0,0,0,0)")
    mapa.update_layout(height=520, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(mapa, theme=None)
    st.caption("Municípios sem preenchimento não têm internações no período (na cor de angioplastia). "
               "Municípios com poucos casos têm percentuais instáveis.")

with st.container(key="card_simulacao"):
    st.subheader("Onde um novo serviço alcançaria mais pacientes?", anchor="simulacao")
    st.dataframe(ranking, hide_index=True)
    st.caption(f"Candidatos: municípios sem oferta que já atendem ao menos {MIN_INFARTOS_SEDE} infartos/ano. "
               "Cada linha é um cenário isolado (as linhas não se somam). Distância entre centros dos "
               "municípios, não é tempo de viagem. Não considera capacidade, custo, equipe, ofertas de "
               "estados vizinhos nem estima vidas salvas.")

with st.container(key="card_municipios"):
    st.subheader("Municípios sem oferta com mais casos", anchor="municipios")
    tabela = (mun[~mun.index.isin(municipios_com_oferta)]
              .sort_values("casos", ascending=False).head(25)
              [["municipio", "casos", "distancia_km", "angioplastia", "mortalidade"]])
    tabela.columns = ["Município", "Casos", "Distância (km)", "Angioplastia", "Mortalidade"]
    st.dataframe(tabela.style.format({"Casos": "{:.0f}", "Distância (km)": "{:.0f}",
                                      "Angioplastia": "{:.1%}", "Mortalidade": "{:.1%}"}),
                 hide_index=True)
    st.subheader("Fontes e método", anchor="metodo")
    st.caption("SIH/SUS (DATASUS) e malha municipal (IBGE).")
    st.caption(f"Oferta = hospital com ao menos {MIN_ANGIOPLASTIAS} angioplastias/ano no SIH.")
