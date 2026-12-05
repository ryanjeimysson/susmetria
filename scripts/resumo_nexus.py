"""Resumo agregado do infarto (I21) na Nexus.

Termos de Uso v1.0: imprime só totais, nunca linhas; grupos com menos de 10 pessoas são omitidos.
"""
from pathlib import Path

import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds

PASTA = Path(__file__).resolve().parent.parent / "dados" / "nexus"
MINIMO = 10

eventos = ds.dataset([str(p) for p in sorted(PASTA.glob("eventos_*.parquet"))])
filtro = (ds.field("base") == "sih_sp") & pc.starts_with(ds.field("cidpri"), "I21")
colunas = ["patient_id", "atendimento_id", "dt_atend", "nu_idade", "nm_sexo", "morte"]
df = eventos.to_table(columns=colunas, filter=filtro).to_pandas()

# uma internação ocupa várias linhas
internacoes = df.drop_duplicates("atendimento_id").sort_values("dt_atend")
pessoas = internacoes.drop_duplicates("patient_id").copy()
total_coorte = ds.dataset(str(PASTA / "pacientes.parquet")).count_rows()


def contagem(n):
    return f"<{MINIMO}" if n < MINIMO else f"{n:,}".replace(",", ".")


print("Pessoas na coorte:", contagem(total_coorte))
print("Pessoas com internação por infarto:", contagem(len(pessoas)))
print("Internações por infarto:", contagem(len(internacoes)))
por_pessoa = internacoes.groupby("patient_id").size()
print("Pessoas com 2 ou mais internações por infarto:", contagem(int((por_pessoa >= 2).sum())))
obitos = internacoes.loc[internacoes["morte"] == "Com óbito", "patient_id"].nunique()
print("Pessoas com óbito em internação por infarto:", contagem(obitos))

idade = pd.to_numeric(pessoas["nu_idade"], errors="coerce")
pessoas["faixa"] = pd.cut(
    idade.where(idade < 999),
    [0, 39, 49, 59, 69, 79, 998],
    labels=["até 39", "40-49", "50-59", "60-69", "70-79", "80+"],
).cat.add_categories("não informada").fillna("não informada")

tabela = pd.crosstab(pessoas["faixa"], pessoas["nm_sexo"])
tabela["Total"] = tabela.sum(axis=1)


def linha(valores):
    # se uma célula é pequena, esconde a linha toda para não ser deduzida pelo total
    if ((valores > 0) & (valores < MINIMO)).any():
        return pd.Series(["omitido"] * len(valores), index=valores.index)
    return valores.map(contagem).where(valores > 0, "0")


print("\nIdade na primeira internação por infarto (2022-2025), por sexo")
print(tabela.apply(linha, axis=1).to_string())
