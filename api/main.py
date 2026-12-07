"""API SUSmetria. Serve apenas os totais de dados/agregados (nunca registros de pacientes)."""
import json
from pathlib import Path

import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

RAIZ = Path(__file__).resolve().parent.parent
DADOS, WEB = RAIZ / "dados" / "agregados", RAIZ / "web" / "dist"

app = FastAPI(title="SUSmetria", docs_url="/api/docs", openapi_url="/api/openapi.json")


def tabela(nome):
    # to_json converte NaN (célula oculta) em null
    return json.loads(pd.read_csv(DADOS / f"{nome}.csv").to_json(orient="records"))


@app.get("/api/dados")
def dados():
    if not (DADOS / "resumo.json").exists():
        raise HTTPException(503, "Rode scripts/agregar_nexus.py antes.")
    return {
        "resumo": json.loads((DADOS / "resumo.json").read_text()),
        "perfis": tabela("perfis"),
        "contagens": tabela("contagens"),
        "remedios": tabela("remedios_regiao"),
        "mapa": json.loads((DADOS / "mapa_uf.json").read_text()),
        "segmentos": json.loads((DADOS / "segmentos.json").read_text()),
        "modelos": json.loads((DADOS / "modelos.json").read_text()) if (DADOS / "modelos.json").exists() else None,
        "poster": json.loads((DADOS / "poster.json").read_text()) if (DADOS / "poster.json").exists() else None,
    }


if WEB.exists():
    app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
