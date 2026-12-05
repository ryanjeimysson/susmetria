"""Converte a malha de estados do IBGE em caminhos SVG leves para o dashboard."""
import json
import math
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ENTRADA = RAIZ / "dados" / "ibge" / "malha_brasil_uf.geojson"
SAIDA = RAIZ / "dados" / "agregados" / "mapa_uf.json"
UF = {"11": "RO", "12": "AC", "13": "AM", "14": "RR", "15": "PA", "16": "AP", "17": "TO",
      "21": "MA", "22": "PI", "23": "CE", "24": "RN", "25": "PB", "26": "PE", "27": "AL",
      "28": "SE", "29": "BA", "31": "MG", "32": "ES", "33": "RJ", "35": "SP", "41": "PR",
      "42": "SC", "43": "RS", "50": "MS", "51": "MT", "52": "GO", "53": "DF"}
LARGURA = 600
ESCALA_X = math.cos(math.radians(-15))  # corrige o achatamento perto do centro do país

malha = json.loads(ENTRADA.read_text())
aneis = {}
for f in malha["features"]:
    g = f["geometry"]
    poligonos = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    aneis[UF[f["properties"]["codarea"]]] = [p[0] for p in poligonos]

pontos = [pt for lista in aneis.values() for anel in lista for pt in anel]
x0 = min(p[0] for p in pontos) * ESCALA_X
x1 = max(p[0] for p in pontos) * ESCALA_X
y0, y1 = min(p[1] for p in pontos), max(p[1] for p in pontos)
fator = LARGURA / (x1 - x0)
altura = round((y1 - y0) * fator)


def projetar(lon, lat):
    return (lon * ESCALA_X - x0) * fator, (y1 - lat) * fator


estados = {}
for sigla, lista in aneis.items():
    partes, xs, ys = [], [], []
    for anel in lista:
        pts = [projetar(*p) for p in anel]
        xs += [p[0] for p in pts]
        ys += [p[1] for p in pts]
        partes.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + "Z")
    estados[sigla] = {"d": "".join(partes),
                      "x": round((min(xs) + max(xs)) / 2, 1), "y": round((min(ys) + max(ys)) / 2, 1)}

SAIDA.write_text(json.dumps({"largura": LARGURA, "altura": altura, "estados": estados}))
print(f"{len(estados)} estados, {SAIDA.stat().st_size // 1024} KB")
