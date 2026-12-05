"""Baixa DATASUS (SP) e salva em Parquet. SIH e SIM são filtrados no capítulo I da CID-10.

SIH: arquivos por mês de processamento 2022-01 a 2026-03 (filtre DT_INTER na análise).
SIM: 2022-2024 finais, 2025 preliminar.
"""
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import datasus_dbc
import pandas as pd
from dbfread import DBF

BASE = "ftp://ftp.datasus.gov.br/dissemin/publicos"
RAIZ = Path(__file__).resolve().parent.parent / "dados"
BRUTO, TRATADO = RAIZ / "bruto", RAIZ / "tratado"


def arquivos():
    for ano in range(2022, 2027):
        for mes in range(1, 13 if ano < 2026 else 4):
            yield "sih", f"SIHSUS/200801_/Dados/RDSP{ano % 100}{mes:02d}.dbc"
    for ano in (22, 23, 24, 25):
        for grupo in ("ST", "HB", "SR"):
            yield f"cnes_{grupo.lower()}", f"CNES/200508_/Dados/{grupo}/{grupo}SP{ano}12.dbc"
    for ano in (2022, 2023, 2024):
        yield "sim", f"SIM/CID10/DORES/DOSP{ano}.dbc"
    yield "sim", "SIM/PRELIM/DORES/DOSP2025.dbc"


def processar(item):
    base, caminho = item
    nome = Path(caminho).stem
    saida = TRATADO / base / f"{nome}.parquet"
    if saida.exists():
        return f"ok (já existe) {nome}"
    dbc = BRUTO / f"{nome}.dbc"
    dbf = BRUTO / f"{nome}.dbf"
    if not dbc.exists():
        parcial = dbc.with_suffix(".part")
        subprocess.run(
            ["curl", "-sS", "--fail", "--retry", "5", "--retry-all-errors",
             "--connect-timeout", "60", "-o", str(parcial), f"{BASE}/{caminho}"],
            check=True,
        )
        parcial.rename(dbc)
    datasus_dbc.decompress(str(dbc), str(dbf))
    registros = DBF(str(dbf), encoding="latin-1")
    coluna = {"sih": "DIAG_PRINC", "sim": "CAUSABAS"}.get(base)
    if coluna:
        registros = (r for r in registros if str(r[coluna]).startswith("I"))
    df = pd.DataFrame(iter(registros))
    saida.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(saida, index=False)
    dbf.unlink()
    return f"ok {nome}: {len(df)} linhas"


if __name__ == "__main__":
    BRUTO.mkdir(parents=True, exist_ok=True)
    falhas = []

    def seguro(item):
        try:
            print(processar(item), flush=True)
        except Exception as e:
            falhas.append(item[1])
            print(f"FALHA {item[1]}: {e}", flush=True)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(seguro, arquivos()))
    print(f"FIM. Falhas: {falhas or 'nenhuma'}")
