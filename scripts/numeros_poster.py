"""Números do pôster (coorte do modelo da organização): primeira internação por I50 em 2023–2024.

Termos Nexus v1.0: só saem totais e estimativas agregadas (nada por paciente).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds

from grupos_cid import CURTO, NOMES, agrupar, grupo_clinico, tabela_publicada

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
# internação prévia por grupo: só SIH (CID principal do episódio prévio = motivo de internação)
grupo_prev = previas.merge(ep[["patient_id", "entrada", "cid"]], left_on=["patient_id", "entrada_prev"],
                           right_on=["patient_id", "entrada"], how="left", suffixes=("", "_ep"))
grupo_prev["grupo"] = agrupar(grupo_prev["cid"])
for nome in NOMES:
    c["sih_" + CURTO[nome]] = c["patient_id"].isin(grupo_prev.loc[grupo_prev["grupo"] == nome, "patient_id"])
# acompanhamento especializado por grupo: só SIA, sim/não (a APAC mensal infla contagens)
sia = eventos.to_table(columns=["patient_id", "dt_atend", "cidpri"],
                       filter=(ds.field("base") != "sih_sp") & ds.field("patient_id").isin(ic)).to_pandas()
sia = sia[sia["cidpri"] != "000"].merge(c[["patient_id", "entrada"]], on="patient_id")
sia["data"] = pd.to_datetime(sia["dt_atend"], errors="coerce")
mes = sia["entrada"].dt.to_period("M").dt.to_timestamp()
sia = sia[(sia["data"] >= sia["entrada"] - pd.Timedelta(days=365)) & (sia["data"] < mes)]
sia["grupo"] = agrupar(sia["cidpri"])
for nome in NOMES:
    c["sia_" + CURTO[nome]] = c["patient_id"].isin(sia.loc[sia["grupo"] == nome, "patient_id"])
c["sia_qualquer"] = c["patient_id"].isin(sia["patient_id"])
c["dm"], c["has"], c["dic"] = c["sia_DM"], c["sia_HAS"], c["sia_DIC"]
cod = c["munpac"].astype(str).str[:2]
c["regiao"] = cod.where(cod.isin(UFS)).str[:1].map(REGIAO).fillna("Não informada")
c["fem"] = c["sexo"] == "FEMININO"
c["ano"] = c["entrada"].dt.year


def wilson(k, n, z=1.96):
    p = k / n
    centro = (p + z**2 / (2 * n)) / (1 + z**2 / n)
    m = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
    return centro - m, centro + m


NOME_CID = lin.assign(c3=lin["cidpri"].str[:3]).dropna(subset=["nm_cidpri"]).drop_duplicates("c3").set_index("c3")["nm_cidpri"]


def motivos(serie, agrupar=grupo_clinico):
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


def logistica(X, y):
    """Regressão logística por mínimos quadrados reponderados (só numpy)."""
    A, beta = X.values, np.zeros(X.shape[1])
    for _ in range(50):
        p = 1 / (1 + np.exp(-A @ beta))
        info = A.T @ (A * (p * (1 - p))[:, None])
        passo = np.linalg.solve(info, A.T @ (y - p))
        beta += passo
        if np.abs(passo).max() < 1e-9:
            break
    ep_ = np.sqrt(np.diag(np.linalg.inv(info)))
    return {k: {"or": float(np.exp(b)), "ic_inf": float(np.exp(b - 1.96 * s)), "ic_sup": float(np.exp(b + 1.96 * s))}
            for k, b, s in zip(X.columns, beta, ep_) if k != "const"}


def base_X():
    X = pd.DataFrame({"const": 1.0, "Idade (a cada 10 anos)": (c["idade"] - 65) / 10, "Sexo feminino": c["fem"] * 1.0,
                      "Internada em 2024": (c["ano"] == 2024) * 1.0})
    for r in ["Norte", "Nordeste", "Centro-Oeste", "Sul"]:
        X["Região " + r + " (ref. Sudeste)"] = (c["regiao"] == r) * 1.0
    return X


y = c["reint"].astype(float).values
# modelo principal: internação prévia (SIH) + acompanhamento SIA por DM, HAS e DIC (sim/não)
X = base_X()
X["Internação prévia (≥1)"] = (c["previas"] >= 1) * 1.0
X["Acompanhamento DM (SIA)"], X["Acompanhamento HAS (SIA)"], X["Acompanhamento DIC (SIA)"] = c["dm"] * 1.0, c["has"] * 1.0, c["dic"] * 1.0
ajust = logistica(X, y)

# modelo por grupo: internação prévia por grupo (SIH) + acompanhamento por grupo (SIA); grupos com 50+ expostos
X2 = base_X()
for nome in NOMES:
    for fonte, rot in [("sih", "Internação prévia por {} (SIH)"), ("sia", "Acompanhamento por {} (SIA)")]:
        col = c[fonte + "_" + CURTO[nome]]
        if col.sum() >= 50 and c.loc[col, "reint"].sum() >= 10:
            X2[rot.format(CURTO[nome])] = col * 1.0
ajust_grupos = logistica(X2, y)


def por_grupo():
    linhas = []
    for nome in NOMES:
        for fonte in ["sih", "sia"]:
            col = c[fonte + "_" + CURTO[nome]]
            ne, ke = int(col.sum()), int(c.loc[col, "reint"].sum())
            nn, kn = int((~col).sum()), int(c.loc[~col, "reint"].sum())
            rot = ("Internação prévia por {} (SIH)" if fonte == "sih" else "Acompanhamento por {} (SIA)").format(CURTO[nome])
            if ne < 10 or ke < 10 or ne - ke < 10:
                linhas.append({"grupo": nome, "curto": CURTO[nome], "fonte": fonte.upper(), "rotulo": rot, "n": None})
                continue
            rr = (ke / ne) / (kn / nn)
            se = np.sqrt(1 / ke - 1 / ne + 1 / kn - 1 / nn)
            linhas.append({"grupo": nome, "curto": CURTO[nome], "fonte": fonte.upper(), "rotulo": rot, "n": ne,
                           "prevalencia": ne / len(c), "taxa": ke / ne, "taxa_ic": [float(x) for x in wilson(ke, ne)],
                           "taxa_sem": kn / nn, "rr": rr, "rr_ic": [float(np.exp(np.log(rr) - 1.96 * se)), float(np.exp(np.log(rr) + 1.96 * se))],
                           "or_ajustado": ajust_grupos.get(rot)})
    return linhas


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
    "tabela_cids": tabela_publicada(),
    "por_grupo": por_grupo(), "ajustado_grupos": ajust_grupos,
    "sia_qualquer": float(c["sia_qualquer"].mean()),
    "primeiro_evento_base": str(lin["entrada"].min().date()),
    "regiao_nao_informada": int((c["regiao"] == "Não informada").sum()), "ajustado": ajust,
}
SAIDA.write_text(json.dumps(saida, ensure_ascii=False, indent=1))
print(json.dumps(saida, ensure_ascii=False, indent=1))
