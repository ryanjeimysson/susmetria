"""Modelos preditivos de reinternação em 30 dias (treino: 2023; teste: 2024).

Coorte idêntica à do pôster. Termos Nexus v1.0: roda só neste computador e só saem métricas agregadas.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds

from grupos_cid import agrupar

RAIZ = Path(__file__).resolve().parent.parent
PASTA, SAIDA = RAIZ / "dados" / "nexus", RAIZ / "dados" / "agregados" / "modelos.json"
REGIAO = {"1": "Norte", "2": "Nordeste", "3": "Sudeste", "4": "Sul", "5": "Centro-Oeste"}
UFS = {"11", "12", "13", "14", "15", "16", "17", "21", "22", "23", "24", "25", "26", "27", "28", "29",
       "31", "32", "33", "35", "41", "42", "43", "50", "51", "52", "53"}
FIM = pd.Timestamp("2025-12-01")  # último mês completo da base

eventos = ds.dataset([str(p) for p in sorted(PASTA.glob("eventos_*.parquet"))])
sih = ds.field("base") == "sih_sp"
ic = eventos.to_table(columns=["patient_id"], filter=sih & pc.starts_with(ds.field("cidpri"), "I50")
                      ).column("patient_id").unique()
lin = eventos.to_table(
    columns=["patient_id", "atendimento_id", "dt_atend", "dt_saida_inter", "cidpri", "morte", "nu_idade",
             "nm_sexo", "munpac", "qt_diarias_uti", "qt_diarias", "nm_racacor"],
    filter=sih & ds.field("patient_id").isin(ic)).to_pandas().drop_duplicates("atendimento_id")
lin["entrada"] = pd.to_datetime(lin["dt_atend"], errors="coerce")
lin["saida"] = pd.to_datetime(lin["dt_saida_inter"], errors="coerce")
lin["ic"] = lin["cidpri"].str.startswith("I50")
lin["obito"] = lin["morte"] == "Com óbito"
for c in ["nu_idade", "qt_diarias_uti", "qt_diarias"]:
    lin[c] = pd.to_numeric(lin[c], errors="coerce")
lin = lin.dropna(subset=["entrada", "saida"]).sort_values(["patient_id", "entrada", "saida"])
ant = lin.groupby("patient_id")["saida"].cummax().groupby(lin["patient_id"]).shift()
lin["episodio"] = (ant.isna() | (lin["entrada"] > ant + pd.Timedelta(days=1))).cumsum()
ep = lin.groupby("episodio").agg(
    patient_id=("patient_id", "first"), entrada=("entrada", "min"), saida=("saida", "max"), ic=("ic", "max"),
    obito=("obito", "max"), idade=("nu_idade", "first"), sexo=("nm_sexo", "first"),
    munpac=("munpac", "first"), uti=("qt_diarias_uti", "sum"), diarias=("qt_diarias", "sum"), raca=("nm_racacor", "first"))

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
c["reint"] = c["patient_id"].map(volta) <= 30

# histórico de 365 dias
previas = c[["patient_id", "entrada"]].merge(ep[["patient_id", "entrada", "saida"]], on="patient_id",
                                            suffixes=("", "_prev"))
previas = previas[(previas["saida"] < previas["entrada"]) & (previas["entrada_prev"] >= previas["entrada"] - pd.Timedelta(days=365))]
c["previas"] = c["patient_id"].map(previas.groupby("patient_id").size()).fillna(0).astype(int)
# comorbidades: só SIA (acompanhamento especializado, sim/não), agrupadas pela tabela clínica
hist = eventos.to_table(columns=["patient_id", "dt_atend", "cidpri"],
                        filter=(ds.field("base") != "sih_sp") & ds.field("patient_id").isin(ic)).to_pandas()
hist = hist[hist["cidpri"] != "000"].merge(c[["patient_id", "entrada"]], on="patient_id")
hist["data"] = pd.to_datetime(hist["dt_atend"], errors="coerce")
mes = hist["entrada"].dt.to_period("M").dt.to_timestamp()
hist = hist[(hist["data"] >= hist["entrada"] - pd.Timedelta(days=365)) & (hist["data"] < mes)]
hist["grupo"] = agrupar(hist["cidpri"])
for nome, grupo in [("dm", "Diabetes e complicações"), ("has", "Hipertensão"), ("dic", "Coronariana")]:
    c[nome] = c["patient_id"].isin(hist.loc[hist["grupo"] == grupo, "patient_id"])
cod = c["munpac"].astype(str).str[:2]
c["regiao"] = cod.where(cod.isin(UFS)).str[:1].map(REGIAO).fillna("Não informada")
c["fem"] = c["sexo"] == "FEMININO"
c["ano"] = c["entrada"].dt.year



# uso de serviços ambulatoriais (SIA) nos 365 dias antes do mês da internação
amb = eventos.to_table(columns=["patient_id", "atendimento_id", "dt_atend"],
                       filter=(ds.field("base") != "sih_sp") & ds.field("patient_id").isin(c["patient_id"].unique())).to_pandas()
amb = amb.drop_duplicates("atendimento_id").merge(c[["patient_id", "entrada"]], on="patient_id")
amb["data"] = pd.to_datetime(amb["dt_atend"])
mes_ref = amb["entrada"].dt.to_period("M").dt.to_timestamp()
amb = amb[(amb["data"] >= amb["entrada"] - pd.Timedelta(days=365)) & (amb["data"] < mes_ref)]
c["ambulatorio"] = c["patient_id"].map(amb.groupby("patient_id").size()).fillna(0)
c["uti_dias"] = c["uti"].fillna(0)
c["perm"] = c["diarias"].fillna(0)
c["raca"] = c["raca"].fillna("N/A")

X = pd.DataFrame({
    "Idade": c["idade"], "Sexo feminino": c["fem"] * 1, "Acompanhamento DM (SIA)": c["dm"] * 1, "Acompanhamento HAS (SIA)": c["has"] * 1,
    "Acompanhamento DIC (SIA)": c["dic"] * 1, "Internações prévias (365 d)": c["previas"], "Atendimentos ambulatoriais (365 d)": c["ambulatorio"],
    "Dias de UTI": c["uti_dias"], "Dias de internação": c["perm"], "Passou pela UTI": (c["uti_dias"] > 0) * 1})
for g in ["Norte", "Nordeste", "Centro-Oeste", "Sul"]:
    X["Região " + g] = (c["regiao"] == g) * 1
for g in ["PARDA", "PRETA", "AMARELA", "INDIGENA"]:
    X["Raça/cor " + g.capitalize()] = (c["raca"] == g) * 1
y = c["reint"].astype(int).values
treino, teste = (c["ano"] == 2023).values, (c["ano"] == 2024).values
assert not set(c.loc[treino, "patient_id"]) & set(c.loc[teste, "patient_id"])

from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score, roc_curve
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

Xtr, ytr, Xte, yte = X[treino], y[treino], X[teste], y[teste]
modelos = {
    "Regressão logística": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
    "Random Forest": RandomForestClassifier(n_estimators=400, min_samples_leaf=40, max_features="sqrt", n_jobs=-1, random_state=7),
    "XGBoost": XGBClassifier(n_estimators=300, max_depth=3, learning_rate=0.04, subsample=0.8, colsample_bytree=0.8,
                             min_child_weight=20, eval_metric="logloss", random_state=7, n_jobs=-1),
}
rng = np.random.default_rng(7)
prev = float(yte.mean())
saida = {"n_treino": int(treino.sum()), "n_teste": int(teste.sum()), "reint_treino": int(ytr.sum()), "reint_teste": int(yte.sum()),
         "prevalencia_teste": prev, "brier_referencia": float(prev * (1 - prev)), "variaveis": list(X.columns), "modelos": {}}


def auc_ic(prob, n=300):
    v = []
    for _ in range(n):
        i = rng.integers(0, len(yte), len(yte))
        v.append(roc_auc_score(yte[i], prob[i]))
    return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]


for nome, m in modelos.items():
    m.fit(Xtr, ytr)
    p = m.predict_proba(Xte)[:, 1]
    corte80 = np.quantile(p, 0.8)  # alerta para os 20% de maior risco
    alerta = p >= corte80
    tp, fp = int((alerta & (yte == 1)).sum()), int((alerta & (yte == 0)).sum())
    fn, tn = int((~alerta & (yte == 1)).sum()), int((~alerta & (yte == 0)).sum())
    prec, sens, esp = tp / (tp + fp), tp / (tp + fn), tn / (tn + fp)
    fpr, tpr, _ = roc_curve(yte, p)
    grade = np.linspace(0, 1, 41)
    decis = pd.qcut(pd.Series(p).rank(method="first"), 10, labels=False)
    calib = [{"n": int((decis == d).sum()), "previsto": float(p[decis == d].mean()), "observado": float(yte[(decis == d).values].mean())}
             for d in range(10)]
    saida["modelos"][nome] = {
        "auc": float(roc_auc_score(yte, p)), "auc_ic": auc_ic(p), "auprc": float(average_precision_score(yte, p)),
        "brier": float(brier_score_loss(yte, p)), "precisao": prec, "sensibilidade": sens, "especificidade": esp,
        "f1": 2 * prec * sens / (prec + sens), "corte_top20": float(corte80),
        "roc": [[float(a), float(np.interp(a, fpr, tpr))] for a in grade], "calibracao": calib}
    if nome == "XGBoost":
        contrib = m.get_booster().predict(__import__("xgboost").DMatrix(Xte), pred_contribs=True)[:, :-1]
        imp = np.abs(contrib).mean(axis=0)
        saida["importancia_shap"] = sorted(({"variavel": k, "valor": float(v)} for k, v in zip(X.columns, imp)), key=lambda d: -d["valor"])
    print(nome, {k: round(v, 3) for k, v in saida["modelos"][nome].items() if isinstance(v, float)}, saida["modelos"][nome]["auc_ic"])

regra = X.loc[teste, "Internações prévias (365 d)"].values
saida["auc_so_internacao_previa"] = float(roc_auc_score(yte, regra))
SAIDA.write_text(json.dumps(saida, ensure_ascii=False))
print("SHAP:", [(d["variavel"], round(d["valor"], 3)) for d in saida["importancia_shap"][:6]])
print("só internação prévia:", round(saida["auc_so_internacao_previa"], 3), "| n treino/teste", saida["n_treino"], saida["n_teste"], "| prevalência teste", round(prev, 3))
