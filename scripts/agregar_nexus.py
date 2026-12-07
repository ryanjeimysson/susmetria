"""Gera as tabelas agregadas (insuficiência cardíaca, I50) usadas pelo dashboard.

Coorte (igual à do pôster): primeira internação por I50 em 2023–2024, histórico de 365 dias.
Termos de Uso Nexus v1.0: só saem totais; células com menos de 10 pessoas são suprimidas.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds

from grupos_cid import agrupar

RAIZ = Path(__file__).resolve().parent.parent
PASTA, SAIDA = RAIZ / "dados" / "nexus", RAIZ / "dados" / "agregados"
MINIMO = 10

UF = {"11": "RO", "12": "AC", "13": "AM", "14": "RR", "15": "PA", "16": "AP", "17": "TO",
      "21": "MA", "22": "PI", "23": "CE", "24": "RN", "25": "PB", "26": "PE", "27": "AL",
      "28": "SE", "29": "BA", "31": "MG", "32": "ES", "33": "RJ", "35": "SP", "41": "PR",
      "42": "SC", "43": "RS", "50": "MS", "51": "MT", "52": "GO", "53": "DF"}
REGIAO = {"1": "Norte", "2": "Nordeste", "3": "Sudeste", "4": "Sul", "5": "Centro-Oeste"}
COMORBIDADES = {"Hipertensão": "Hipertensão", "Diabetes e complicações": "Diabetes", "Coronariana": "Doença isquêmica",
                "Cerebrovascular": "Cerebrovascular", "Obesidade": "Obesidade"}

eventos = ds.dataset([str(p) for p in sorted(PASTA.glob("eventos_*.parquet"))])
sih = ds.field("base") == "sih_sp"

ic = eventos.to_table(columns=["patient_id"],
                      filter=sih & pc.starts_with(ds.field("cidpri"), "I50")).column("patient_id").unique()

linhas = eventos.to_table(
    columns=["patient_id", "atendimento_id", "dt_atend", "dt_saida_inter", "cidpri", "morte",
             "nu_idade", "nm_sexo", "nm_racacor", "munpac", "qt_diarias", "qt_diarias_uti",
             "val_tot_internacao"],
    filter=sih & ds.field("patient_id").isin(ic),
).to_pandas().drop_duplicates("atendimento_id")
linhas["entrada"] = pd.to_datetime(linhas["dt_atend"], errors="coerce")
linhas["saida"] = pd.to_datetime(linhas["dt_saida_inter"], errors="coerce")
linhas["ic"] = linhas["cidpri"].str.startswith("I50")
linhas["obito"] = linhas["morte"] == "Com óbito"
for c in ["nu_idade", "qt_diarias", "qt_diarias_uti", "val_tot_internacao"]:
    linhas[c] = pd.to_numeric(linhas[c], errors="coerce")
linhas = linhas.dropna(subset=["entrada", "saida"]).sort_values(["patient_id", "entrada", "saida"])

# junta transferências/continuações: nova entrada até 1 dia após a saída anterior
anterior = linhas.groupby("patient_id")["saida"].cummax().groupby(linhas["patient_id"]).shift()
linhas["episodio"] = (anterior.isna() | (linhas["entrada"] > anterior + pd.Timedelta(days=1))).cumsum()
ep = linhas.groupby("episodio").agg(
    patient_id=("patient_id", "first"), entrada=("entrada", "min"), saida=("saida", "max"),
    ic=("ic", "max"), obito=("obito", "max"), idade=("nu_idade", "first"), sexo=("nm_sexo", "first"),
    raca=("nm_racacor", "first"), munpac=("munpac", "first"), diarias=("qt_diarias", "sum"),
    uti=("qt_diarias_uti", "sum"), valor=("val_tot_internacao", "sum"))
ep["ordem"] = ep.groupby("patient_id").cumcount()

janela = ep[ep["ic"] & ep["entrada"].between("2023-01-01", "2024-12-31")]
primeiro = janela.sort_values("entrada").drop_duplicates("patient_id")
primeiro = primeiro[primeiro["idade"].between(18, 130)]
base = primeiro[~primeiro["obito"] & (primeiro["saida"] <= pd.Timestamp("2025-12-01") - pd.Timedelta(days=30))].copy()

pares = base[["patient_id", "saida"]].merge(ep[["patient_id", "entrada"]], on="patient_id")
pares["dias"] = (pares["entrada"] - pares["saida"]).dt.days
retorno = pares[pares["dias"] >= 2].groupby("patient_id")["dias"].min()
prev = base[["patient_id", "entrada"]].merge(ep[["patient_id", "entrada", "saida"]], on="patient_id", suffixes=("", "_prev"))
prev = prev[(prev["saida"] < prev["entrada"]) & (prev["entrada_prev"] >= prev["entrada"] - pd.Timedelta(days=365))]
base["previas"] = base["patient_id"].map(prev.groupby("patient_id").size()).fillna(0).astype(int)
base["dias_retorno"] = base["patient_id"].map(retorno)
base["reint"] = base["dias_retorno"] <= 30

codigo = base["munpac"].astype(str).str[:2]
base["uf"] = codigo.map(UF).fillna("Não informada")
base["regiao"] = codigo.where(codigo.isin(UF.keys())).str[:1].map(REGIAO).fillna("Não informada")
base["faixa"] = pd.cut(base["idade"], [17, 39, 49, 59, 69, 79, 130],
                       labels=["18-39", "40-49", "50-59", "60-69", "70-79", "80+"]).astype(str)
base["uti_grupo"] = np.where(base["uti"] > 0, "Passou pela UTI", "Sem UTI")
base["anterior"] = np.where(base["previas"] > 0, "Já tinha internação", "Sem internação anterior")

# comorbidades: só SIA (acompanhamento especializado, sim/não), CID principal em mês anterior ao da internação,
# agrupado pela tabela clínica (scripts/grupos_cid.py); obesidade E65–E68 fora da tabela
hist = eventos.to_table(columns=["patient_id", "dt_atend", "cidpri"],
                        filter=(ds.field("base") != "sih_sp") & ds.field("patient_id").isin(ic)).to_pandas()
hist = hist[hist["cidpri"] != "000"].merge(base[["patient_id", "entrada"]], on="patient_id")
data_h = pd.to_datetime(hist["dt_atend"], errors="coerce")
hist = hist[(data_h >= hist["entrada"] - pd.Timedelta(days=365)) & (data_h < hist["entrada"].dt.to_period("M").dt.to_timestamp())]
hist["grupo"] = agrupar(hist["cidpri"])
hist.loc[hist["cidpri"].str[:3].between("E65", "E68"), "grupo"] = "Obesidade"
for grupo, nome in COMORBIDADES.items():
    base[nome] = base["patient_id"].isin(hist.loc[hist["grupo"] == grupo, "patient_id"])
tres = ["Hipertensão", "Diabetes", "Doença isquêmica"]
base["combinacao"] = base[tres].apply(
    lambda r: " + ".join(c for c in tres if r[c]) or "Nenhuma das três registrada", axis=1)


def esconder(t, pequenas):
    """Impede deduzir células ocultas pelo total: o conjunto oculto tem 2+ células e soma 10+."""
    while pequenas.any() and not pequenas.all():
        ocultas = t[pequenas]
        valores = ["n", "reint"] if "reint" in t else ["n"]
        if len(ocultas) >= 2 and (ocultas[valores].sum() >= MINIMO).all():
            break
        pequenas.loc[t.loc[~pequenas, "n"].idxmin()] = True
    return pequenas


def taxa(coluna, dimensao, dados=None):
    t = (base if dados is None else dados).groupby(coluna)["reint"].agg(n="size", reint="sum").reset_index()
    t = t.rename(columns={coluna: "grupo"}).astype({"n": float, "reint": float})
    pequena = (t.n < MINIMO) | (t.reint < MINIMO) | (t.n - t.reint < MINIMO)
    # estados somam o total da região: a proteção é feita dentro de cada região
    sigla_regiao = {sigla: cod[0] for cod, sigla in UF.items()}
    blocos = t.grupo.map(sigla_regiao).fillna("-") if coluna == "uf" else pd.Series("-", index=t.index)
    for _, indices in t.groupby(blocos).groups.items():
        pequena.loc[indices] = esconder(t.loc[indices], pequena.loc[indices].copy())
    t.loc[pequena, ["n", "reint"]] = np.nan
    p, z = t.reint / t.n, 1.96
    centro = (p + z**2 / (2 * t.n)) / (1 + z**2 / t.n)
    margem = z * np.sqrt(p * (1 - p) / t.n + z**2 / (4 * t.n**2)) / (1 + z**2 / t.n)
    return t.assign(dimensao=dimensao, taxa=p, ic_inf=centro - margem, ic_sup=centro + margem)


perfis = [taxa(c, d) for c, d in [
    ("faixa", "Idade"), ("sexo", "Sexo"), ("raca", "Raça/cor"), ("uti_grupo", "UTI"),
    ("anterior", "Internação anterior"), ("combinacao", "Comorbidades"),
    ("regiao", "Região"), ("uf", "Estado")]]
for nome in COMORBIDADES.values():
    com = base[base[nome]]
    perfis.append(taxa(nome, "Comorbidade isolada", com.assign(**{nome: nome})))

SAIDA.mkdir(parents=True, exist_ok=True)
pd.concat(perfis).to_csv(SAIDA / "perfis.csv", index=False)


def contagens(serie, dimensao):
    t = serie.value_counts(sort=False).rename_axis("grupo").reset_index(name="n").astype({"n": float})
    t.loc[esconder(t, t.n < MINIMO), "n"] = np.nan
    return t.assign(dimensao=dimensao)


intervalo = pd.cut(base["dias_retorno"], [1, 7, 14, 30, 90, 180, 365, 99999],
                   labels=["2-7", "8-14", "15-30", "31-90", "91-180", "181-365", "mais de 365"])
tabelas = [contagens(intervalo.dropna(), "intervalo")]

# remédios (APAC) entre as pessoas internadas por I50
apac = eventos.to_table(
    columns=["patient_id", "dt_atend", "nm_proc_id"],
    filter=(ds.field("base") == "sia_am") & ds.field("patient_id").isin(ic),
).to_pandas()
apac = apac[apac["patient_id"].isin(base["patient_id"])]
apac["ano"] = pd.to_datetime(apac["dt_atend"]).dt.year.astype(str)
regioes = []
for chave, nome in [("DAPAGLIFLOZINA", "Dapagliflozina"), ("SACUBITRIL", "Sacubitril-valsartana")]:
    m = apac[apac["nm_proc_id"].str.contains(chave, na=False)]
    por_ano = m.drop_duplicates(["patient_id", "ano"])["ano"]
    tabelas.append(contagens(por_ano, nome))
    r = taxa("regiao", nome, base.assign(reint=base["patient_id"].isin(m["patient_id"])))
    regioes.append(r)
pd.concat(tabelas).to_csv(SAIDA / "contagens.csv", index=False)
pd.concat(regioes).to_csv(SAIDA / "remedios_regiao.csv", index=False)

pd.Series({
    "pacientes": len(primeiro), "obitos": int(primeiro["obito"].sum()), "elegiveis": len(base),
    "reinternados": int(base["reint"].sum()), "pct_uti": float((base["uti"] > 0).mean()),
    "diarias_mediana": float(base["diarias"].median()), "valor_medio": float(base["valor"].mean()),
}).to_json(SAIDA / "resumo.json")
print((SAIDA / "resumo.json").read_text())
print(pd.concat(perfis)[["dimensao", "grupo", "n", "reint", "taxa"]].to_string(index=False))
print(pd.concat(tabelas).to_string(index=False))


# ---------------------------------------------------------------------------
# Páginas com filtro (dashboard). Só um filtro por vez: cada tabela é uma
# matriz (valor do filtro x categoria) protegida nas linhas E nas colunas.
# ---------------------------------------------------------------------------
def proteger(n, e=None):
    """Oculta células pequenas e complementares para nada ser deduzido por subtração."""
    n = n.astype(float)
    partes = [n] if e is None else [n, e.astype(float), n - e]
    oculta = np.zeros(n.shape, bool)
    for p in partes:
        oculta |= (n.values > 0) & (p.values < MINIMO)
    mudou = True
    while mudou:
        mudou = False
        for eixo in (0, 1):
            for i in range(n.shape[eixo]):
                linha = (i, slice(None)) if eixo == 0 else (slice(None), i)
                h = oculta[linha]
                if not h.any():
                    continue
                if h.sum() >= 2 and all(p.values[linha][h].sum() >= MINIMO for p in partes):
                    continue
                livres = np.where(~h & (n.values[linha] > 0))[0]
                if len(livres):
                    j = livres[np.argmin(n.values[linha][livres])]
                    oculta[(i, j) if eixo == 0 else (j, i)] = True
                    mudou = True
    return oculta


FAIXAS = ["18-39", "40-49", "50-59", "60-69", "70-79", "80+"]
REGIOES = ["Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"]
ANOS = ["2023", "2024"]
FILTROS = {"ano": ANOS, "faixa": FAIXAS, "sexo": ["FEMININO", "MASCULINO"], "regiao": REGIOES}


def atributos(d):
    cod = d["munpac"].astype(str).str[:2]
    return d.assign(
        ano=d["entrada"].dt.year.astype(str),
        faixa=pd.cut(d["idade"], [17, 39, 49, 59, 69, 79, 130], labels=FAIXAS).astype(str),
        regiao=cod.where(cod.isin(UF.keys())).str[:1].map(REGIAO).fillna("Não informada"))


# remédios: meses com registro (APAC) por pessoa
meses_rem = {}
for chave, nome in [("DAPAGLIFLOZINA", "dapa"), ("SACUBITRIL", "sacu")]:
    m = apac[apac["nm_proc_id"].str.contains(chave, na=False)]
    meses_rem[nome] = pd.DataFrame({"patient_id": m["patient_id"],
                                    "mes": pd.to_datetime(m["dt_atend"]).dt.to_period("M")}).drop_duplicates()

b = atributos(base)
mes_alta = b.set_index("patient_id")["saida"].dt.to_period("M")


def depois_da_alta(t):
    """Meses entre a alta e o primeiro registro, só para quem não tinha registro antes."""
    alta = t["patient_id"].map(mes_alta)
    t = t[alta.notna()].assign(alta=alta[alta.notna()])
    antes = set(t.loc[t["mes"] < t["alta"], "patient_id"])
    novos = t[(t["mes"] >= t["alta"]) & ~t["patient_id"].isin(antes)]
    novos = novos.sort_values("mes").drop_duplicates("patient_id")
    return pd.Series((novos["mes"].astype("int64") - novos["alta"].astype("int64")).values,
                     index=novos["patient_id"])


espera = {k: depois_da_alta(v) for k, v in meses_rem.items()}
todos_rem = pd.concat(meses_rem.values())
ja = todos_rem[todos_rem["mes"] <= todos_rem["patient_id"].map(mes_alta)]["patient_id"]

anteriores = b["previas"]
qtd_comorb = b[list(COMORBIDADES.values())].sum(axis=1)
sim = lambda c: np.where(c, "sim", "nao")
b = b.assign(
    f_multi=sim(qtd_comorb >= 2), f_anterior=sim(anteriores > 0), f_uti=sim(b["uti"] > 0),
    f_tres=sim(anteriores >= 3), f_remedio=sim(b["patient_id"].isin(ja)), f_idoso=sim(b["idade"] >= 70),
    anteriores=np.select([anteriores == 0, anteriores == 1, anteriores == 2], ["0", "1", "2"], "3+"),
    permanencia=pd.cut(b["diarias"], [-1, 2, 5, 10, 20, 1e9],
                       labels=["0-2", "3-5", "6-10", "11-20", "21+"]).astype(str),
    mes=b["entrada"].dt.strftime("%Y-%m"),
    dapa=sim(b["patient_id"].isin(espera["dapa"].index) | b["patient_id"].isin(
        meses_rem["dapa"].loc[meses_rem["dapa"]["mes"] >= meses_rem["dapa"]["patient_id"].map(mes_alta), "patient_id"])),
    sacu=sim(b["patient_id"].isin(meses_rem["sacu"].loc[
        meses_rem["sacu"]["mes"] >= meses_rem["sacu"]["patient_id"].map(mes_alta), "patient_id"])))
for nome in COMORBIDADES.values():
    b["c_" + nome] = sim(b[nome])

ordem_faixa = lambda s: pd.cut(s, [-1, 0, 1, 2, 3, 6, 1e9],
                               labels=["Mesmo mês", "1 mês", "2 meses", "3 meses", "4-6", "Mais de 6"])
for k, serie in espera.items():
    b["espera_" + k] = ordem_faixa(b["patient_id"].map(serie)).astype(str)

longo = b[b["saida"] <= "2024-12-31"]  # 12 meses de acompanhamento possíveis
longo = longo.assign(volta=pd.cut(longo["dias_retorno"], [1, 30, 90, 180, 365],
                                  labels=["1", "3", "6", "12"]).astype(object).fillna("não"))

p = atributos(primeiro)
p["f_obito"] = sim(p["obito"])
todos_ep = atributos(ep[ep["ic"] & ep["idade"].between(18, 130) & ep["entrada"].between("2023-01-01", "2024-12-31")])
todos_ep["um"] = "total"

perfil_ids = {
    "idosos": b[(b["idade"] >= 70) & (qtd_comorb >= 2)]["patient_id"],
    "recorrente": b[anteriores >= 2]["patient_id"],
    "complexo": b[b["uti"] > 0]["patient_id"],
}

segmentos = {"todos": {}}
segmentos.update({f"{f}:{v}": {} for f, vs in FILTROS.items() for v in vs})


def tabela_seg(nome, dados, coluna, categorias, taxa_reint=False, filtros=FILTROS):
    for f in [None, *filtros]:
        if f is None:
            chaves, grupo, linhas_ = ["todos"], pd.Series("todos", index=dados.index), ["todos"]
        else:
            chaves = [f"{f}:{v}" for v in FILTROS[f]]
            grupo = dados[f]
            linhas_ = FILTROS[f] + sorted(set(grupo.dropna()) - set(FILTROS[f]))
        n = pd.crosstab(grupo, dados[coluna]).reindex(index=linhas_, columns=categorias, fill_value=0)
        e = None
        if taxa_reint:
            m = dados["reint"].astype(bool)
            e = pd.crosstab(grupo[m], dados.loc[m, coluna]).reindex(index=linhas_, columns=categorias, fill_value=0)
        oculta = proteger(n, e)
        for i, chave in enumerate(chaves):
            out = {}
            for j, c in enumerate(categorias):
                if oculta[i, j]:
                    out[c] = None
                elif e is None:
                    out[c] = int(n.iat[i, j])
                else:
                    out[c] = [int(n.iat[i, j]), int(e.iat[i, j])]
            segmentos[chave][nome] = out


tabela_seg("obito", p, "f_obito", ["sim", "nao"])
tabela_seg("episodios", todos_ep, "um", ["total"])
b["um"] = "total"
tabela_seg("elegiveis", b, "um", ["total"], True)
sem_ano = {k: v for k, v in FILTROS.items() if k != "ano"}  # por ano, o site recorta "todos"
# mensal: duas contagens separadas, para um mês com poucas voltas não esconder o total
meses = sorted(b["mes"].unique())
tabela_seg("mensal", b, "mes", meses, False, sem_ano)
tabela_seg("mensal_volta", b[b["reint"].astype(bool)], "mes", meses, False, sem_ano)
for seg in segmentos.values():
    for m, v in seg.get("mensal_volta", {}).items():
        total_mes = seg["mensal"][m]
        if v is not None and (total_mes is None or 0 < total_mes - v < MINIMO):
            seg["mensal_volta"][m] = None
tabela_seg("faixa", b, "faixa", FAIXAS, True)
tabela_seg("sexo", b, "sexo", ["FEMININO", "MASCULINO"], True)
tabela_seg("regiao", b, "regiao", REGIOES, True)
tabela_seg("combinacao", b, "combinacao", sorted(b["combinacao"].unique()), True)
for nome in COMORBIDADES.values():
    tabela_seg("c_" + nome, b, "c_" + nome, ["sim", "nao"], True)
for f in ["multi", "anterior", "uti", "tres", "remedio", "idoso"]:
    tabela_seg("f_" + f, b, "f_" + f, ["sim", "nao"], True)
tabela_seg("anteriores", b, "anteriores", ["0", "1", "2", "3+"], True)
b["perm_uti"] = b["permanencia"] + "|" + b["f_uti"]
tabela_seg("permanencia", b, "perm_uti",
           [f"{a}|{u}" for a in ["0-2", "3-5", "6-10", "11-20", "21+"] for u in ["sim", "nao"]])
for k in ["dapa", "sacu"]:
    tabela_seg(k, b, k, ["sim", "nao"])
    tabela_seg("espera_" + k, b, "espera_" + k,
               ["Mesmo mês", "1 mês", "2 meses", "3 meses", "4-6", "Mais de 6", "nan"])
longo = longo.assign(curva=longo["f_remedio"] + "|" + longo["volta"].astype(str))
tabela_seg("curva", longo, "curva", [f"{r}|{v}" for r in ["sim", "nao"] for v in ["1", "3", "6", "12", "não"]])
for nome, ids in perfil_ids.items():
    tabela_seg("perfil_" + nome, b.assign(x=sim(b["patient_id"].isin(ids))), "x", ["sim", "nao"], True)

# registros de remédio por trimestre
rem = []
for k, t in meses_rem.items():
    t = t.assign(tri=t["mes"].dt.to_timestamp().dt.to_period("Q").astype(str))
    rem.append(t.drop_duplicates(["patient_id", "tri"]).assign(remedio=k))
rem = pd.concat(rem).merge(b[["patient_id", "faixa", "sexo", "regiao"]], on="patient_id")
tris = sorted(rem["tri"].unique())
for k in ["dapa", "sacu"]:
    tabela_seg("tri_" + k, rem[rem["remedio"] == k], "tri", tris, False, sem_ano)

# médias e medianas (só de grupos com 10+ pessoas)
for chave, saida_ in segmentos.items():
    f, _, v = chave.partition(":")
    recorte = lambda d: d if chave == "todos" else d[d[f] == v]
    s, sp = recorte(b), recorte(p)
    saida_["idade_media"] = round(float(sp["idade"].mean()), 1) if len(sp) >= MINIMO else None
    for k in ["dapa", "sacu"]:
        e = s["patient_id"].map(espera[k]).dropna()
        saida_["mediana_" + k] = float(e.median()) if len(e) >= MINIMO else None
    for nome, ids in perfil_ids.items():
        g = s[s["patient_id"].isin(ids)]
        saida_["idade_" + nome] = round(float(g["idade"].mean()), 1) if len(g) >= MINIMO else None

import json
(SAIDA / "segmentos.json").write_text(json.dumps(segmentos, ensure_ascii=False, separators=(",", ":")))
t = segmentos["todos"]
print({k: t[k] for k in ["obito", "episodios", "elegiveis", "f_multi", "f_tres", "dapa", "sacu", "curva",
                          "espera_dapa", "mediana_dapa", "mediana_sacu", "idade_media", "perfil_idosos"]})
ocultas = sum(v is None for s in segmentos.values() for t in s.values() if isinstance(t, dict) for v in t.values())
print("segmentos", len(segmentos), "células ocultas", ocultas)
