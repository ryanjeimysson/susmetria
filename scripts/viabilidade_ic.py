"""Viabilidade: insuficiência cardíaca (I50), reinternação em 30 dias e os dois remédios.

Termos de Uso v1.0: imprime só totais, nunca linhas; contagens menores que 10 são omitidas.
"""
from pathlib import Path

import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds

PASTA = Path(__file__).resolve().parent.parent / "dados" / "nexus"
eventos = ds.dataset([str(p) for p in sorted(PASTA.glob("eventos_*.parquet"))])
sih = ds.field("base") == "sih_sp"


def n(x):
    return "<10" if x < 10 else f"{x:,}".replace(",", ".")


ic = eventos.to_table(
    columns=["patient_id"], filter=sih & pc.starts_with(ds.field("cidpri"), "I50")
).column("patient_id").unique()
print("Pessoas com internação por I50:", n(len(ic)))

# todas as internações (qualquer causa) dessas pessoas, uma linha por internação
df = eventos.to_table(
    columns=["patient_id", "atendimento_id", "dt_atend", "dt_saida_inter", "cidpri", "morte"],
    filter=sih & ds.field("patient_id").isin(ic),
).to_pandas().drop_duplicates("atendimento_id")
df["entrada"] = pd.to_datetime(df["dt_atend"], errors="coerce")
df["saida"] = pd.to_datetime(df["dt_saida_inter"], errors="coerce")
df["ic"] = df["cidpri"].str.startswith("I50")
print("Internações sem data válida:", n(int((df["entrada"].isna() | df["saida"].isna()).sum())))
df = df.dropna(subset=["entrada", "saida"]).sort_values(["patient_id", "entrada", "saida"])

# junta transferências/continuações: nova entrada até 1 dia após a saída anterior
anterior = df.groupby("patient_id")["saida"].cummax().groupby(df["patient_id"]).shift()
df["episodio"] = (anterior.isna() | (df["entrada"] > anterior + pd.Timedelta(days=1))).cumsum()
ep = df.groupby("episodio").agg(
    patient_id=("patient_id", "first"),
    entrada=("entrada", "min"),
    saida=("saida", "max"),
    ic=("ic", "max"),
    obito=("morte", lambda s: (s == "Com óbito").any()),
)

indice = ep[ep["ic"]].sort_values("entrada").drop_duplicates("patient_id")
print("Primeiro episódio com I50:", n(len(indice)))
print("  morreram nesse episódio:", n(int(indice["obito"].sum())))
# precisa sobreviver e ter 30 dias de acompanhamento dentro da base
indice = indice[~indice["obito"] & (indice["saida"] <= "2025-12-01")]
print("  elegíveis (alta com vida até 01/12/2025):", n(len(indice)))

pares = indice[["patient_id", "saida"]].merge(ep[["patient_id", "entrada", "ic"]], on="patient_id")
dias = (pares["entrada"] - pares["saida"]).dt.days
volta = pares[dias.between(2, 30)]
for rotulo, quantos in [
    ("qualquer causa", volta["patient_id"].nunique()),
    ("por I50", volta.loc[volta["ic"], "patient_id"].nunique()),
]:
    print(f"  reinternaram em 30 dias ({rotulo}): {n(quantos)} = {100 * quantos / len(indice):.1f}%")

print("\nMedicamentos (APAC, sia_am) - base inteira")
nomes = eventos.to_table(
    columns=["nm_proc_id"], filter=ds.field("base") == "sia_am"
).column("nm_proc_id").unique().to_pylist()
for remedio in ["dapagliflozina", "sacubitril"]:
    alvo = [x for x in nomes if x and remedio in x.lower()]
    print(f"\n{remedio}: {len(alvo)} procedimento(s) {alvo}")
    if not alvo:
        continue
    m = eventos.to_table(
        columns=["patient_id", "dt_atend"],
        filter=(ds.field("base") == "sia_am") & ds.field("nm_proc_id").isin(alvo),
    ).to_pandas()
    print("  pessoas:", n(m["patient_id"].nunique()))
    for ano, g in m.groupby(pd.to_datetime(m["dt_atend"]).dt.year):
        print(f"    {ano}: {n(g['patient_id'].nunique())}")
    com_ic = m["patient_id"].isin(ic.to_pandas())
    print("  pessoas que também internaram por I50:", n(m.loc[com_ic, "patient_id"].nunique()))
