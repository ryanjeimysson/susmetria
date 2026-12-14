"""Totais do painel (insuficiência cardíaca, I50), geral e por um filtro de cada vez.

Termos de Uso Nexus v1.0: só saem totais; contagens de 1 a 9 são ocultadas, inclusive as que
poderiam ser deduzidas por subtração (dentro da família ou entre os filtros).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds

RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / "dados" / "nexus"
SAIDA = RAIZ / "dados" / "agregados" / "painel.json"
MINIMO = 10

UF = {"11": "RO", "12": "AC", "13": "AM", "14": "RR", "15": "PA", "16": "AP", "17": "TO",
      "21": "MA", "22": "PI", "23": "CE", "24": "RN", "25": "PB", "26": "PE", "27": "AL",
      "28": "SE", "29": "BA", "31": "MG", "32": "ES", "33": "RJ", "35": "SP", "41": "PR",
      "42": "SC", "43": "RS", "50": "MS", "51": "MT", "52": "GO", "53": "DF"}
REGIOES = {"1": "Norte", "2": "Nordeste", "3": "Sudeste", "4": "Sul", "5": "Centro-Oeste"}
REGIAO_UF = {s: REGIOES[c[0]] for c, s in UF.items()}
FAIXAS = ["18-39", "40-49", "50-59", "60-69", "70-79", "80+"]
COMORB = {"HAS": ("I10", "I11", "I12", "I13", "I15"), "DM": ("E10", "E11", "E12", "E13", "E14"),
          "DIC": ("I20", "I21", "I22", "I23", "I24", "I25"), "FA": ("I48",),
          "OBES": ("E66",), "DRC": ("N18",), "DPOC": ("J44",)}
DROGAS = {"dapa": "DAPAGLIFLOZINA", "sacu": "SACUBITRIL"}

eventos = ds.dataset([str(p) for p in sorted(PASTA.glob("eventos_*.parquet"))])
sih = ds.field("base") == "sih_sp"
ic = eventos.to_table(columns=["patient_id"],
                      filter=sih & pc.starts_with(ds.field("cidpri"), "I50")).column("patient_id").unique()

# ---------- internações e episódios ----------
lin = eventos.to_table(
    columns=["patient_id", "atendimento_id", "dt_atend", "dt_saida_inter", "cidpri", "morte",
             "nu_idade", "nm_sexo", "munpac", "qt_diarias", "qt_diarias_uti"],
    filter=sih & ds.field("patient_id").isin(ic)).to_pandas().drop_duplicates("atendimento_id")
lin["entrada"] = pd.to_datetime(lin["dt_atend"], errors="coerce")
lin["saida"] = pd.to_datetime(lin["dt_saida_inter"], errors="coerce")
lin["ic"] = lin["cidpri"].str.startswith("I50")
lin["obito"] = lin["morte"] == "Com óbito"
for c in ["nu_idade", "qt_diarias", "qt_diarias_uti"]:
    lin[c] = pd.to_numeric(lin[c], errors="coerce")
lin = lin.dropna(subset=["entrada", "saida"]).sort_values(["patient_id", "entrada", "saida"])
# nova entrada até 1 dia após a saída anterior = mesmo episódio (transferência/continuação)
ant = lin.groupby("patient_id")["saida"].cummax().groupby(lin["patient_id"]).shift()
lin["episodio"] = (ant.isna() | (lin["entrada"] > ant + pd.Timedelta(days=1))).cumsum()
ep = lin.groupby("episodio").agg(
    patient_id=("patient_id", "first"), entrada=("entrada", "min"), saida=("saida", "max"),
    ic=("ic", "max"), obito=("obito", "max"), idade=("nu_idade", "first"), sexo=("nm_sexo", "first"),
    munpac=("munpac", "first"), diarias=("qt_diarias", "sum"), uti=("qt_diarias_uti", "sum"))
ep["ordem"] = ep.groupby("patient_id").cumcount()

p = ep[ep["ic"]].sort_values("entrada").drop_duplicates("patient_id")
p = p[p["idade"].between(18, 130)].set_index("patient_id", drop=False).rename_axis(None)
p["eleg"] = ~p["obito"] & (p["saida"] <= "2025-12-01")

pares = p[["patient_id", "saida", "entrada"]].merge(
    ep[["patient_id", "entrada"]], on="patient_id", suffixes=("", "_nova"))
pares["dias"] = (pares["entrada_nova"] - pares["saida"]).dt.days
volta = pares[pares["dias"] >= 2].sort_values("dias").drop_duplicates("patient_id").set_index("patient_id")
p["dias_volta"] = volta["dias"]
p["mes_volta"] = volta["entrada_nova"].dt.strftime("%Y-%m")
p["reint"] = p["eleg"] & (p["dias_volta"] <= 30)

p["ano"] = p["entrada"].dt.year.astype(str)
p["mes"] = p["entrada"].dt.strftime("%Y-%m")
p["faixa"] = pd.cut(p["idade"], [17, 39, 49, 59, 69, 79, 130], labels=FAIXAS).astype(str)
p["sx"] = p["sexo"].str.title()
cod = p["munpac"].astype(str).str[:2]
p["uf"] = cod.map(UF).fillna("NI")
p["regiao"] = p["uf"].map(REGIAO_UF).fillna("NI")

# ---------- histórico antes do mês da internação ----------
hist = eventos.to_table(columns=["patient_id", "atendimento_id", "dt_atend", "cidpri"],
                        filter=ds.field("patient_id").isin(ic)).to_pandas()
hist["data"] = pd.to_datetime(hist["dt_atend"], errors="coerce")
corte = p["entrada"].dt.to_period("M").dt.to_timestamp()
hist = hist[hist["data"] < hist["patient_id"].map(corte)]
tres = hist["cidpri"].str[:3]
for nome, codigos in COMORB.items():
    p[nome] = p["patient_id"].isin(hist.loc[tres.isin(codigos), "patient_id"])
n_ant = hist.drop_duplicates(["patient_id", "atendimento_id"]).groupby("patient_id").size()
p["atend_ant"] = n_ant.reindex(p.index).fillna(0).astype(int)
del hist
p["n_comorb"] = p[list(COMORB)].sum(axis=1)
p["internacao_previa"] = p["ordem"] > 0
p["usou_uti"] = p["uti"] > 0
p["combo"] = ["+".join(c for c in ["HAS", "DM", "DIC"] if r[c]) or "isolada"
              for r in p[["HAS", "DM", "DIC"]].to_dict("records")]

# ---------- remédios (APAC, data por mês) ----------
apac = eventos.to_table(columns=["patient_id", "dt_atend", "nm_proc_id"],
                        filter=(ds.field("base") == "sia_am") & ds.field("patient_id").isin(ic)).to_pandas()
apac["data"] = pd.to_datetime(apac["dt_atend"], errors="coerce")
mes_alta = p["saida"].dt.to_period("M").dt.to_timestamp()
apac["alta"] = apac["patient_id"].map(mes_alta)
for chave, termo in DROGAS.items():
    a = apac[apac["nm_proc_id"].str.contains(termo, na=False) & (apac["data"] >= apac["alta"])]
    primeiro = a.groupby("patient_id")["data"].min()
    meses = (primeiro.dt.year - mes_alta.reindex(primeiro.index).dt.year) * 12 + \
            (primeiro.dt.month - mes_alta.reindex(primeiro.index).dt.month)
    p[f"meses_{chave}"] = meses.reindex(p.index)
p["meses_rem"] = p[["meses_dapa", "meses_sacu"]].min(axis=1)


def contar(d):
    """Contagens de um recorte. Chave 'familia|categoria'."""
    c, e = {}, d[d["eleg"]]
    r = e[e["reint"]]

    def serie(familia, valores, categorias):
        v = valores.value_counts()
        for cat in categorias:
            c[f"{familia}|{cat}"] = int(v.get(cat, 0))

    c["tot|pacientes"] = len(d)
    c["tot|internacoes"] = len(d) + len(r)
    c["tot|obitos"] = int(d["obito"].sum())
    c["tot|eleg"] = len(e)
    c["tot|reint"] = len(r)
    c["tot|alta"] = len(e)

    meses = [f"{a}-{m:02d}" for a in range(2022, 2026) for m in range(1, 13)]
    serie("mes_int", d["mes"], meses)
    serie("mes_reint", r["mes_volta"], meses)
    for fam, col, cats in [("faixa", "faixa", FAIXAS), ("sexo", "sx", ["Feminino", "Masculino"]),
                           ("regiao", "regiao", list(REGIOES.values()))]:
        serie(fam, d[col], cats)
        serie(f"{fam}_eleg", e[col], cats)
        serie(f"{fam}_reint", r[col], cats)
    for nome in COMORB:
        c[f"comorb_{nome}|n"] = int(d[nome].sum())

    c["perfil_kpi_comorb|n"] = int((d["n_comorb"] >= 2).sum())
    c["perfil_kpi_previa|n"] = int(d["internacao_previa"].sum())
    c["perfil_kpi_uti|n"] = int(d["usou_uti"].sum())
    c["perfil_kpi_atend|n"] = int((d["atend_ant"] >= 3).sum())

    combos = ["HAS", "HAS+DM", "isolada", "HAS+DIC", "DM", "HAS+DM+DIC", "DIC", "DM+DIC"]
    serie("combo", d["combo"], combos)
    serie("combo_eleg", e["combo"], combos)
    serie("combo_reint", r["combo"], combos)

    nao = e[~e["reint"]]
    for nome, grupo in [("com", r), ("sem", nao)]:
        c[f"cmp_{nome}|total"] = len(grupo)
        c[f"cmp_{nome}_comorb|n"] = int((grupo["n_comorb"] >= 2).sum())
        c[f"cmp_{nome}_previa|n"] = int(grupo["internacao_previa"].sum())
        c[f"cmp_{nome}_uti|n"] = int(grupo["usou_uti"].sum())
        c[f"cmp_{nome}_rem|n"] = int(grupo["meses_rem"].notna().sum())
        c[f"cmp_{nome}_idoso|n"] = int((grupo["idade"] >= 70).sum())

    cats = ["0", "1", "2", "3", "4", "5", "6", "7+"]
    serie("atend", d["atend_ant"].map(lambda x: "7+" if x >= 7 else str(x)), cats)
    perm = pd.cut(d["diarias"], [-1, 3, 6, 9, 14, 21, 10**6],
                  labels=["0-3", "4-6", "7-9", "10-14", "15-21", "22+"]).astype(str)
    serie("perm", perm, ["0-3", "4-6", "7-9", "10-14", "15-21", "22+"])
    serie("perm_uti", perm[d["usou_uti"]], ["0-3", "4-6", "7-9", "10-14", "15-21", "22+"])

    for i, regra in enumerate([(d["idade"] >= 70) & (d["n_comorb"] >= 3), d["ordem"] >= 2,
                               d["usou_uti"] & (d["diarias"] >= 10)], 1):
        g = d[regra]
        c[f"perfil{i}|n"] = len(g)
        c[f"perfil{i}|obitos"] = int(g["obito"].sum())
        c[f"perfil{i}_e|eleg"] = int(g["eleg"].sum())
        c[f"perfil{i}_e|reint"] = int(g["reint"].sum())

    for chave in DROGAS:
        c[f"rem_{chave}|n"] = int(e[f"meses_{chave}"].notna().sum())
        for ano in ["2022", "2023", "2024", "2025"]:
            g = e[e["ano"] == ano]
            c[f"ano_{chave}|{ano}"] = int(g[f"meses_{chave}"].notna().sum())
    serie("ano_alta", e["ano"], ["2022", "2023", "2024", "2025"])
    tempo = pd.cut(e["meses_rem"], [-1, 0, 1, 2, 3, 6, 999],
                   labels=["mesmo mês", "1 mês", "2 meses", "3 meses", "4-6", "mais de 6"])
    serie("tempo", tempo.dropna().astype(str), ["mesmo mês", "1 mês", "2 meses", "3 meses", "4-6", "mais de 6"])

    # marco de 3 meses: só quem passou 90 dias sem voltar e tem 12 meses de acompanhamento
    m = e[(e["saida"] <= "2024-12-01") & ~(e["dias_volta"] <= 90)]
    com_rem = m["meses_rem"] <= 2
    for nome, g in [("com", m[com_rem]), ("sem", m[~com_rem])]:
        c[f"marco_{nome}|total"] = len(g)
        for mes in range(4, 13):
            c[f"marco_{nome}_{mes}|n"] = int((g["dias_volta"] <= mes * 30.4).sum())

    c["fluxo|previa"] = int(d["internacao_previa"].sum())
    c["fluxo|comorb"] = int((d["n_comorb"] >= 1).sum())
    c["fluxo|atend"] = int((d["atend_ant"] >= 1).sum())
    c["fluxo|rem"] = int(e["meses_rem"].notna().sum())
    return c


def medias(d):
    meses = d.loc[d["eleg"], "meses_rem"].dropna()
    r = {"idade": round(float(d["idade"].mean())) if len(d) >= MINIMO else None,
         "diarias": float(d["diarias"].median()) if len(d) >= MINIMO else None,
         "meses_rem": float(meses.median()) if len(meses) >= MINIMO else None}
    for i, regra in enumerate([(d["idade"] >= 70) & (d["n_comorb"] >= 3), d["ordem"] >= 2,
                               d["usou_uti"] & (d["diarias"] >= 10)], 1):
        g = d[regra]
        r[f"idade_perfil{i}"] = round(float(g["idade"].mean())) if len(g) >= MINIMO else None
    return r


# ---------- recortes ----------
dimensoes = {"periodo": ("ano", ["2022", "2023", "2024", "2025"]),
             "uf": ("uf", sorted(UF.values())),
             "faixa": ("faixa", FAIXAS),
             "sexo": ("sx", ["Feminino", "Masculino"])}
bruto = {"todos": {"": contar(p)}}
extras = {"todos|": medias(p)}
for dim, (coluna, valores) in dimensoes.items():
    bruto[dim] = {}
    for v in valores:
        d = p[p[coluna] == v]
        bruto[dim][v] = contar(d)
        extras[f"{dim}|{v}"] = medias(d)

# pares (parte, todo): também esconde quando o complemento é pequeno
PARES = [("tot|reint", "tot|eleg"), ("tot|obitos", "tot|pacientes")]
for k in bruto["todos"][""]:
    fam, cat = k.split("|")
    if fam.endswith("_reint") and f"{fam[:-6]}_eleg|{cat}" in bruto["todos"][""]:
        PARES.append((k, f"{fam[:-6]}_eleg|{cat}"))
# famílias que somam um total conhecido
PARTICOES = ["faixa", "sexo", "regiao", "faixa_eleg", "faixa_reint", "sexo_eleg", "sexo_reint",
             "regiao_eleg", "regiao_reint", "combo", "combo_eleg", "combo_reint", "atend", "perm", "tempo"]


def pequeno(x):
    return 0 < x < MINIMO


def completar(ocultas, valores):
    """Garante 2+ células ocultas somando 10+ num conjunto que fecha um total conhecido."""
    while ocultas and (len(ocultas) < 2 or sum(valores[k] for k in ocultas) < MINIMO):
        resto = [k for k in valores if k not in ocultas and valores[k] > 0]
        if not resto:
            break
        ocultas.add(min(resto, key=valores.get))
    return ocultas


ocultar = {(dim, v): {k for k, x in c.items() if pequeno(x)}
           for dim, seg in bruto.items() for v, c in seg.items()}
for chave, o in ocultar.items():
    c = bruto[chave[0]][chave[1]]
    for parte, todo in PARES:
        if pequeno(c[todo] - c[parte]):
            o.add(parte)

for _ in range(4):  # repete até as duas regras estabilizarem
    for (dim, v), o in ocultar.items():
        c = bruto[dim][v]
        for fam in PARTICOES:
            valores = {k: x for k, x in c.items() if k.split("|")[0] == fam}
            o |= completar({k for k in valores if k in o}, valores)
    for dim, segmentos in bruto.items():
        if dim == "todos":
            continue
        grupos = {}
        for v in segmentos:  # estados fecham o total da região
            grupos.setdefault(REGIAO_UF.get(v) if dim == "uf" else "", []).append(v)
        for membros in grupos.values():
            for k in bruto["todos"][""]:
                valores = {v: segmentos[v][k] for v in membros}
                for v in completar({v for v in membros if k in ocultar[(dim, v)]}, valores):
                    ocultar[(dim, v)].add(k)

saida = {dim: {v: {**{k: (None if k in ocultar[(dim, v)] else x) for k, x in c.items()},
                   **{f"m|{n}": x for n, x in extras[f"{dim}|{v}"].items()}}
               for v, c in seg.items()} for dim, seg in bruto.items()}
SAIDA.parent.mkdir(parents=True, exist_ok=True)
SAIDA.write_text(json.dumps(saida, ensure_ascii=False, separators=(",", ":")))

t = saida["todos"][""]
print(f"{SAIDA.stat().st_size // 1024} KB")
for k in sorted(t):
    if not k.startswith(("mes_", "marco_")):
        print(k, t[k])
print("marco", {k: t[k] for k in t if k.startswith("marco_") and k.split("|")[0].endswith(("com", "sem", "_6", "_12"))})
