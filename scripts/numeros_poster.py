"""Números do pôster (coorte do modelo da organização): primeira internação por I50 em 2023–2024.

Termos Nexus v1.0: só saem totais e estimativas agregadas (nada por paciente).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds

RAIZ = Path(__file__).resolve().parent.parent
PASTA, SAIDA = RAIZ / "dados" / "nexus", RAIZ / "dados" / "agregados" / "poster.json"
REGIAO = {"1": "Norte", "2": "Nordeste", "3": "Sudeste", "4": "Sul", "5": "Centro-Oeste"}
UFS = {"11", "12", "13", "14", "15", "16", "17", "21", "22", "23", "24", "25", "26", "27", "28", "29",
       "31", "32", "33", "35", "41", "42", "43", "50", "51", "52", "53"}
FIM = pd.Timestamp("2025-12-01")  # último mês completo da base

eventos = ds.dataset([str(p) for p in sorted(PASTA.glob("eventos_*.parquet"))])
sih = ds.field("base") == "sih_sp"
ic = eventos.to_table(columns=["patient_id"], filter=sih & pc.starts_with(ds.field("cidpri"), "I50")
                      ).column("patient_id").unique()
lin = eventos.to_table(
    columns=["patient_id", "atendimento_id", "dt_atend", "dt_saida_inter", "cidpri", "nm_cidpri", "morte", "nu_idade",
             "nm_sexo", "munpac", "qt_diarias_uti"],
    filter=sih & ds.field("patient_id").isin(ic)).to_pandas().drop_duplicates("atendimento_id")
lin["entrada"] = pd.to_datetime(lin["dt_atend"], errors="coerce")
lin["saida"] = pd.to_datetime(lin["dt_saida_inter"], errors="coerce")
lin["ic"] = lin["cidpri"].str.startswith("I50")
lin["obito"] = lin["morte"] == "Com óbito"
for c in ["nu_idade", "qt_diarias_uti"]:
    lin[c] = pd.to_numeric(lin[c], errors="coerce")
lin = lin.dropna(subset=["entrada", "saida"]).sort_values(["patient_id", "entrada", "saida"])
ant = lin.groupby("patient_id")["saida"].cummax().groupby(lin["patient_id"]).shift()
lin["episodio"] = (ant.isna() | (lin["entrada"] > ant + pd.Timedelta(days=1))).cumsum()
ep = lin.groupby("episodio").agg(
    patient_id=("patient_id", "first"), entrada=("entrada", "min"), saida=("saida", "max"), ic=("ic", "max"),
    obito=("obito", "max"), idade=("nu_idade", "first"), sexo=("nm_sexo", "first"),
    munpac=("munpac", "first"), uti=("qt_diarias_uti", "sum"), cid=("cidpri", "first"))

# referência: primeira internação por I50 entre 01/2023 e 12/2024
janela = ep[ep["ic"] & ep["entrada"].between("2023-01-01", "2024-12-31")]
idx = janela.sort_values("entrada").drop_duplicates("patient_id").set_index("patient_id", drop=False).rename_axis(None)
n0 = len(idx)
adulto = idx["idade"].between(18, 130)
vivo = ~idx["obito"]
seguimento = idx["saida"] <= FIM - pd.Timedelta(days=30)
excl = {"menor_de_18_ou_sem_idade": int((~adulto).sum()),
        "obito_hospitalar": int((adulto & ~vivo).sum()),
        "sem_30_dias_de_observacao": int((adulto & vivo & ~seguimento).sum())}
c = idx[adulto & vivo & seguimento].copy()

# desfecho: nova internação 2–30 dias após a alta (entrada até 1 dia depois = mesmo episódio)
par = c[["patient_id", "saida"]].merge(ep[["patient_id", "entrada"]], on="patient_id")
par["dias"] = (par["entrada"] - par["saida"]).dt.days
volta = par[par["dias"] >= 2].groupby("patient_id")["dias"].min()
# motivo da reinternação: CID principal do primeiro retorno (2–30 dias)
par2 = c[["patient_id", "saida"]].merge(ep[["patient_id", "entrada", "cid"]], on="patient_id")
par2["dias"] = (par2["entrada"] - par2["saida"]).dt.days
motivo_volta = par2[par2["dias"].between(2, 30)].sort_values("entrada").drop_duplicates("patient_id")["cid"]
c["reint"] = c["patient_id"].map(volta) <= 30

# histórico de 365 dias
previas = c[["patient_id", "entrada"]].merge(ep[["patient_id", "entrada", "saida"]], on="patient_id",
                                            suffixes=("", "_prev"))
previas = previas[(previas["saida"] < previas["entrada"]) & (previas["entrada_prev"] >= previas["entrada"] - pd.Timedelta(days=365))]
c["previas"] = c["patient_id"].map(previas.groupby("patient_id").size()).fillna(0).astype(int)
motivo_prev = previas.merge(ep[["patient_id", "entrada", "cid"]], left_on=["patient_id", "entrada_prev"],
                            right_on=["patient_id", "entrada"], how="left")["cid"]
hist = eventos.to_table(columns=["patient_id", "dt_atend", "grupo_cardiometabolico"],
                        filter=ds.field("patient_id").isin(ic) & ds.field("grupo_cardiometabolico").isin(
                            ["E10-E14", "I10-I15", "I20-I25"])).to_pandas()
hist = hist.merge(c[["patient_id", "entrada"]], on="patient_id")
hist["data"] = pd.to_datetime(hist["dt_atend"])
mes = hist["entrada"].dt.to_period("M").dt.to_timestamp()
hist = hist[(hist["data"] >= hist["entrada"] - pd.Timedelta(days=365)) & (hist["data"] < mes)]
for nome, grupo in [("dm", "E10-E14"), ("has", "I10-I15"), ("dic", "I20-I25")]:
    c[nome] = c["patient_id"].isin(hist.loc[hist["grupo_cardiometabolico"] == grupo, "patient_id"])
cod = c["munpac"].astype(str).str[:2]
c["regiao"] = cod.where(cod.isin(UFS)).str[:1].map(REGIAO).fillna("Não informada")
c["fem"] = c["sexo"] == "FEMININO"
c["ano"] = c["entrada"].dt.year


def wilson(k, n, z=1.96):
    p = k / n
    centro = (p + z**2 / (2 * n)) / (1 + z**2 / n)
    m = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
    return centro - m, centro + m


def grupo_cid(cid):
    """Agrupamento proposto pela mentoria (inspirado no OPTIMIZE-HF); não é classificação validada."""
    c3, c4 = str(cid)[:3], str(cid)[:4]
    if c3 == "I50": return "Insuficiência cardíaca (I50)"
    if "J09" <= c3 <= "J18" or "J20" <= c3 <= "J22": return "Pneumonia/infecção respiratória (J09–J18, J20–J22)"
    if c3 == "J44": return "DPOC exacerbada (J44)"
    if "I20" <= c3 <= "I25": return "Isquemia coronariana (I20–I25)"
    if "I47" <= c3 <= "I49": return "Arritmia (I47–I49)"
    if "N17" <= c3 <= "N19": return "Doença renal (N17–N19)"
    if "I10" <= c3 <= "I15": return "Hipertensão (I10–I15)"
    if c3 == "N10" or c4 == "N390" or c3 in ("A40", "A41"): return "Infecção urinária/sepse (N10, N39.0, A40–A41)"
    if "E10" <= c3 <= "E14": return "Diabetes (E10–E14)"
    if "I60" <= c3 <= "I69": return "AVC (I60–I69)"
    return "Outros"


NOME_CID = lin.assign(c3=lin["cidpri"].str[:3]).dropna(subset=["nm_cidpri"]).drop_duplicates("c3").set_index("c3")["nm_cidpri"]


def grupo_cid_sens(cid):
    """Sensibilidade sugerida pela mentoria: J81 e I42 em IC, I44 em arritmia (I44–I49), A49 em infecção."""
    c3 = str(cid)[:3]
    if c3 in ("J81", "I42"): return "Insuficiência cardíaca (I50)"
    if c3 == "I44": return "Arritmia (I47–I49)"
    if c3 == "A49": return "Infecção urinária/sepse (N10, N39.0, A40–A41)"
    return grupo_cid(cid)


def motivos(serie, agrupar=grupo_cid):
    cont = serie.map(agrupar).value_counts()
    tot = int(cont.sum())
    # menos de 10 vai para "Outros" (supressão)
    peq = cont[(cont < 10) & (cont.index != "Outros")]
    cont = cont.drop(peq.index)
    cont["Outros"] = cont.get("Outros", 0) + peq.sum()
    outros = serie[serie.map(agrupar) == "Outros"].str[:3].value_counts()
    outros = outros[outros >= 10].head(6)
    return {"total": tot, "grupos": {k: {"n": int(v), "pct": float(v / tot)} for k, v in cont.items()},
            "outros_top": [{"cid": k, "nome": str(NOME_CID.get(k, "")), "n": int(v), "pct": float(v / tot)} for k, v in outros.items()]}


def coluna(d):
    return {"n": len(d), "idade_mediana": float(d["idade"].median()), "fem": float(d["fem"].mean()),
            "dm": float(d["dm"].mean()), "has": float(d["has"].mean()), "dic": float(d["dic"].mean()),
            "previas1": float((d["previas"] >= 1).mean()), "previas_media": float(d["previas"].mean()),
            "ic": {v: [float(x) for x in wilson(int(d[v].sum()), len(d))] for v in ["fem", "dm", "has", "dic"]}
                  | {"previas1": [float(x) for x in wilson(int((d["previas"] >= 1).sum()), len(d))]}}


# regressão logística ajustada (mínimos quadrados reponderados, só numpy)
X = pd.DataFrame({"const": 1.0, "Idade (a cada 10 anos)": (c["idade"] - 65) / 10, "Sexo feminino": c["fem"] * 1.0,
                  "Diabetes": c["dm"] * 1.0, "Hipertensão": c["has"] * 1.0, "Doença isquêmica": c["dic"] * 1.0,
                  "Internação prévia (≥1)": (c["previas"] >= 1) * 1.0, "Internada em 2024": (c["ano"] == 2024) * 1.0})
for r in ["Norte", "Nordeste", "Centro-Oeste", "Sul"]:
    X["Região " + r + " (ref. Sudeste)"] = (c["regiao"] == r) * 1.0
y = c["reint"].astype(float).values
A = X.values
beta = np.zeros(A.shape[1])
for _ in range(25):
    p = 1 / (1 + np.exp(-A @ beta))
    W = p * (1 - p)
    info = A.T @ (A * W[:, None])
    passo = np.linalg.solve(info, A.T @ (y - p))
    beta += passo
    if np.abs(passo).max() < 1e-9:
        break
ep_ = np.sqrt(np.diag(np.linalg.inv(info)))
ajust = {k: {"or": float(np.exp(b)), "ic_inf": float(np.exp(b - 1.96 * s)), "ic_sup": float(np.exp(b + 1.96 * s))}
         for k, b, s in zip(X.columns, beta, ep_) if k != "const"}

k, n = int(c["reint"].sum()), len(c)
saida = {
    "selecao": {"n_com_i50": n0, "excluidos": excl, "excluidos_total": sum(excl.values()), "final": n, "reinternados": k},
    "taxa": k / n, "taxa_ic": wilson(k, n), "or_bruto": float((lambda a, b: (a / (1 - a)) / (b / (1 - b)))(c.loc[c["previas"] >= 1, "reint"].mean(), c.loc[c["previas"] == 0, "reint"].mean())), "idade_mediana": float(c["idade"].median()),
    "sem_retorno": coluna(c[~c["reint"]]), "com_retorno": coluna(c[c["reint"]]),
    "taxa_previa": {"com": float(c.loc[c["previas"] >= 1, "reint"].mean()), "sem": float(c.loc[c["previas"] == 0, "reint"].mean()),
                     "n_com": int((c["previas"] >= 1).sum())},
    "rr_bruto": float(c.loc[c["previas"] >= 1, "reint"].mean() / c.loc[c["previas"] == 0, "reint"].mean()),
    "dif_pp": float(c.loc[c["previas"] >= 1, "reint"].mean() - c.loc[c["previas"] == 0, "reint"].mean()),
    "gradiente": {g: {"n": int(m.sum()), "reint": int(c.loc[m, "reint"].sum()), "taxa": float(c.loc[m, "reint"].mean()),
                      "ic": wilson(int(c.loc[m, "reint"].sum()), int(m.sum())),
                      "rr": float(c.loc[m, "reint"].mean() / c.loc[c["previas"] == 0, "reint"].mean())}
                  for g, m in [("0", c["previas"] == 0), ("1", c["previas"] == 1), ("2+", c["previas"] >= 2)]},
    "motivo_reinternacao": motivos(motivo_volta),
    "motivo_internacao_previa": motivos(motivo_prev),
    "motivo_reinternacao_sens": motivos(motivo_volta, grupo_cid_sens),
    "motivo_internacao_previa_sens": motivos(motivo_prev, grupo_cid_sens),
    "primeiro_evento_base": str(lin["entrada"].min().date()),
    "regiao_nao_informada": int((c["regiao"] == "Não informada").sum()), "ajustado": ajust,
}
SAIDA.write_text(json.dumps(saida, ensure_ascii=False, indent=1))
print(json.dumps(saida, ensure_ascii=False, indent=1))
