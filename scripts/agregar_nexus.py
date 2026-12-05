"""Gera as tabelas agregadas (insuficiência cardíaca, I50) usadas pelo dashboard.

Termos de Uso Nexus v1.0: só saem totais; células com menos de 10 pessoas são suprimidas.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds

RAIZ = Path(__file__).resolve().parent.parent
PASTA, SAIDA = RAIZ / "dados" / "nexus", RAIZ / "dados" / "agregados"
MINIMO = 10

UF = {"11": "RO", "12": "AC", "13": "AM", "14": "RR", "15": "PA", "16": "AP", "17": "TO",
      "21": "MA", "22": "PI", "23": "CE", "24": "RN", "25": "PB", "26": "PE", "27": "AL",
      "28": "SE", "29": "BA", "31": "MG", "32": "ES", "33": "RJ", "35": "SP", "41": "PR",
      "42": "SC", "43": "RS", "50": "MS", "51": "MT", "52": "GO", "53": "DF"}
REGIAO = {"1": "Norte", "2": "Nordeste", "3": "Sudeste", "4": "Sul", "5": "Centro-Oeste"}
COMORBIDADES = {"I10-I15": "Hipertensão", "E10-E14": "Diabetes", "I20-I25": "Doença isquêmica",
                "I60-I69": "Cerebrovascular", "E65-E68": "Obesidade"}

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

primeiro = ep[ep["ic"]].sort_values("entrada").drop_duplicates("patient_id")
primeiro = primeiro[primeiro["idade"].between(18, 130)]
base = primeiro[~primeiro["obito"] & (primeiro["saida"] <= "2025-12-01")].copy()

pares = base[["patient_id", "saida"]].merge(ep[["patient_id", "entrada"]], on="patient_id")
pares["dias"] = (pares["entrada"] - pares["saida"]).dt.days
retorno = pares[pares["dias"] >= 2].groupby("patient_id")["dias"].min()
base["dias_retorno"] = base["patient_id"].map(retorno)
base["reint"] = base["dias_retorno"] <= 30

codigo = base["munpac"].astype(str).str[:2]
base["uf"] = codigo.map(UF).fillna("Não informada")
base["regiao"] = codigo.where(codigo.isin(UF.keys())).str[:1].map(REGIAO).fillna("Não informada")
base["faixa"] = pd.cut(base["idade"], [17, 39, 49, 59, 69, 79, 130],
                       labels=["18-39", "40-49", "50-59", "60-69", "70-79", "80+"]).astype(str)
base["uti_grupo"] = np.where(base["uti"] > 0, "Passou pela UTI", "Sem UTI")
base["anterior"] = np.where(base["ordem"] > 0, "Já tinha internação", "Sem internação anterior")

# comorbidades: diagnóstico principal registrado em mês anterior ao da internação
hist = eventos.to_table(
    columns=["patient_id", "dt_atend", "grupo_cardiometabolico"],
    filter=ds.field("patient_id").isin(ic) & ds.field("grupo_cardiometabolico").isin(list(COMORBIDADES)),
).to_pandas()
hist = hist.merge(base[["patient_id", "entrada"]], on="patient_id")
hist = hist[pd.to_datetime(hist["dt_atend"]) < hist["entrada"].dt.to_period("M").dt.to_timestamp()]
for grupo, nome in COMORBIDADES.items():
    base[nome] = base["patient_id"].isin(hist.loc[hist["grupo_cardiometabolico"] == grupo, "patient_id"])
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
