"""Monta dados_soja_ms.csv: produtividade (IBGE/PAM) + clima (NASA POWER).

Uso:
    pip install requests pandas
    python coletar_dados.py
"""
import json
import time
from pathlib import Path

import pandas as pd
import requests

UF = 50                # Mato Grosso do Sul
PRODUTO = 40124        # soja em grão (classificação 782 da tabela 5457)
ANO_INICIAL = 2000     # ano da colheita
ANO_FINAL = 2025       # anos ainda não publicados são ignorados
CACHE = Path("cache")

# clima: do mês "ini" ao fim do mês "fim"; "desloc" = anos entre o clima e a colheita
CULTURAS = {
    "soja": {"produto": 40124, "ini": "0901", "fim": "1231", "desloc": 1},
    "milho": {"produto": 40122, "ini": "0101", "fim": "0531", "desloc": 0},
}
CULTURA = "soja"


def baixar(nome, url, params=None):
    """Baixa um JSON e guarda em cache, para poder retomar se cair."""
    arquivo = CACHE / f"{nome}.json"
    if arquivo.exists():
        return json.loads(arquivo.read_text(encoding="utf-8"))
    for tentativa in range(4):
        try:
            r = requests.get(url, params=params, timeout=120)
            r.raise_for_status()
            dados = r.json()
            arquivo.write_text(json.dumps(dados), encoding="utf-8")
            return dados
        except (requests.RequestException, ValueError):
            if tentativa == 3:
                raise
            time.sleep(5 * (tentativa + 1))


def produtividade():
    """Rendimento médio (kg/ha, variável 112) por município e ano."""
    url = (f"https://apisidra.ibge.gov.br/values/t/5457/n6/in%20n3%20{UF}"
           f"/v/112/p/all/c782/{CULTURAS[CULTURA]['produto']}")
    linhas = baixar(f"pam_{CULTURA}", url)[1:]  # a primeira linha é o cabeçalho
    df = pd.DataFrame({
        "cod_municipio": [int(x["D1C"]) for x in linhas],
        "ano": [int(x["D3C"]) for x in linhas],
        # "-" e "..." (sem dado) viram NaN
        "kg_ha": pd.to_numeric([x["V"] for x in linhas], errors="coerce"),
    })
    df = df[df.ano.between(ANO_INICIAL, ANO_FINAL)].dropna()
    return df[df.kg_ha > 0]


def municipios():
    """Nome e centroide de cada município."""
    lista = baixar(
        "municipios",
        f"https://servicodados.ibge.gov.br/api/v1/localidades/estados/{UF}/municipios")
    saida = []
    for m in lista:
        meta = baixar(
            f"meta_{m['id']}",
            f"https://servicodados.ibge.gov.br/api/v3/malhas/municipios/{m['id']}/metadados")
        c = meta[0]["centroide"]
        saida.append((m["id"], m["nome"], c["latitude"], c["longitude"]))
    return pd.DataFrame(saida, columns=["cod_municipio", "municipio", "lat", "lon"])


def clima(cod, lat, lon):
    """Resume a janela de clima da cultura em cada safra."""
    c = CULTURAS[CULTURA]
    prefixo = "clima" if CULTURA == "soja" else "clima_milho"
    dados = baixar(
        f"{prefixo}_{cod}_{ANO_INICIAL}_{ANO_FINAL}",
        "https://power.larc.nasa.gov/api/temporal/daily/point",
        params={
            "parameters": "PRECTOTCORR,T2M,T2M_MAX",
            "community": "AG",
            "latitude": lat,
            "longitude": lon,
            "start": f"{ANO_INICIAL - c['desloc']}{c['ini']}",
            "end": f"{ANO_FINAL - c['desloc']}{c['fim']}",
            "format": "JSON",
        })
    d = pd.DataFrame(dados["properties"]["parameter"])
    d.index = pd.to_datetime(d.index, format="%Y%m%d")
    d = d.mask(d <= -999)          # código de dado ausente
    d = d[d.index.month.isin(range(int(c["ini"][:2]), int(c["fim"][:2]) + 1))]

    linhas = []
    for ano_plantio, g in d.groupby(d.index.year):
        linha = {
            "cod_municipio": cod,
            "ano": ano_plantio + c["desloc"],
            "chuva_total": g.PRECTOTCORR.sum(min_count=1),
            "temp_media": g.T2M.mean(),
            "dias_quentes": int((g.T2M_MAX > 34).sum()),
            "dias_secos": int((g.PRECTOTCORR < 1).sum()),
        }
        for mes, gm in g.groupby(g.index.month):
            linha[f"chuva_mes_{mes:02d}"] = gm.PRECTOTCORR.sum(min_count=1)
        linhas.append(linha)
    return pd.DataFrame(linhas)


def coletar(cultura):
    global CULTURA
    CULTURA = cultura
    print(f"--- {cultura} ---")
    CACHE.mkdir(exist_ok=True)
    prod = produtividade()
    muni = municipios()
    muni = muni[muni.cod_municipio.isin(prod.cod_municipio)]

    partes = []
    for i, m in enumerate(muni.itertuples(), 1):
        print(f"[{i}/{len(muni)}] {m.municipio}")
        partes.append(clima(m.cod_municipio, m.lat, m.lon))

    df = (prod
          .merge(muni, on="cod_municipio")
          .merge(pd.concat(partes), on=["cod_municipio", "ano"])
          .sort_values(["cod_municipio", "ano"]))
    df["sacas_ha"] = df.kg_ha / 60

    # baseline: média das 5 safras anteriores registradas (sem usar o ano atual)
    df["baseline_5a"] = (df.groupby("cod_municipio").sacas_ha
                         .transform(lambda s: s.shift().rolling(5, min_periods=3).mean()))

    df.to_csv(f"dados_{cultura}_ms.csv", index=False)
    print(f"\n{len(df)} linhas, {df.municipio.nunique()} municípios, "
          f"safras {df.ano.min()} a {df.ano.max()}")


if __name__ == "__main__":
    for nome in CULTURAS:
        coletar(nome)
