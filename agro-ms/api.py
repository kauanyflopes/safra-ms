import json
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

RAIZ = Path(__file__).parent
DADOS = json.loads((RAIZ / "previsoes.json").read_text(encoding="utf-8"))["culturas"]
Cultura = Literal["soja", "milho"]
app = FastAPI(title="Safra MS")


@app.get("/api/municipios")
def municipios(cultura: Cultura = "soja"):
    itens = [{"codigo": k, "nome": v["municipio"]} for k, v in DADOS[cultura]["cidades"].items()]
    return sorted(itens, key=lambda x: x["nome"])


@app.get("/api/ranking")
def ranking(cultura: Cultura = "soja"):
    itens = [{"nome": v["municipio"], "previsao": v["previsao"]} for v in DADOS[cultura]["cidades"].values()]
    return sorted(itens, key=lambda x: -x["previsao"])[:10]


@app.get("/api/previsao/{codigo}")
def previsao(codigo: str, cultura: Cultura = "soja"):
    d = DADOS[cultura]
    if codigo not in d["cidades"]:
        raise HTTPException(404, "Município sem previsão")
    return {**d["cidades"][codigo], "safra": d["safra"], "metricas": d["metricas"]}


app.mount("/", StaticFiles(directory=RAIZ / "static", html=True))
