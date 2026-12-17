"""Valida o modelo no tempo, treina e grava previsoes.json."""
import json
from datetime import date, timedelta

import pandas as pd
from sklearn.ensemble import RandomForestRegressor

import coletar_dados as col

def rodar(cultura):
    df = pd.read_csv(f"dados_{cultura}_ms.csv")

    c = col.CULTURAS[cultura]
    col.CULTURA = cultura
    # safra mais recente cuja janela de clima já fechou (7 dias de folga)
    hoje = date.today()
    alvo = hoje.year + 1
    while date(alvo - c["desloc"], int(c["fim"][:2]), int(c["fim"][2:])) > hoje - timedelta(days=7):
        alvo -= 1
    if alvo <= df.ano.max():
        raise SystemExit("Essa safra já tem dado real. Aguarde o fim de dezembro.")

    FEATURES = [c for c in df.columns if c.startswith(("chuva", "temp", "dias"))]
    FEATURES += ["lat", "lon", "baseline_5a"]
    base = df.dropna(subset=FEATURES + ["sacas_ha"])


    def modelo():
        return RandomForestRegressor(n_estimators=400, min_samples_leaf=5,
                                     max_features=0.5, random_state=42, n_jobs=-1)


    def treinar(d):
        # aprende o desvio em relação à média recente da cidade
        return modelo().fit(d[FEATURES], d.sacas_ha - d.baseline_5a)


    # validação temporal: cada safra é prevista só com o passado
    testes = []
    for ano in sorted(base.ano.unique())[-8:]:
        treino, teste = base[base.ano < ano], base[base.ano == ano]
        pred = teste.baseline_5a + treinar(treino).predict(teste[FEATURES])
        testes.append(teste.assign(pred=pred))
    val = pd.concat(testes)
    erro = val.sacas_ha - val.pred
    q10, q90 = erro.quantile([0.1, 0.9])
    metricas = {
        "mae_modelo": round(float(erro.abs().mean()), 1),
        "mae_baseline": round(float((val.sacas_ha - val.baseline_5a).abs().mean()), 1),
        "safras_testadas": int(val.ano.nunique()),
    }
    print(metricas)

    # previsão da safra alvo
    final = treinar(base)
    final.n_jobs = 1
    col.CACHE.mkdir(exist_ok=True)
    anos = col.ANO_INICIAL, col.ANO_FINAL
    col.ANO_INICIAL = col.ANO_FINAL = alvo
    cidades = {}
    for cod, g in df.groupby("cod_municipio"):
        g = g.sort_values("ano")
        if len(g) < 3:
            continue
        u = g.iloc[-1]
        linha = col.clima(int(cod), u.lat, u.lon).assign(
            lat=u.lat, lon=u.lon, baseline_5a=g.sacas_ha.tail(5).mean())
        if linha[FEATURES].isna().any().any():
            continue
        p = float(linha.baseline_5a.iloc[0] + final.predict(linha[FEATURES])[0])
        cidades[str(cod)] = {
            "municipio": u.municipio,
            "previsao": round(p, 1),
            "minimo": round(max(0, p + q10), 1),
            "maximo": round(p + q90, 1),
            "media_5a": round(float(linha.baseline_5a.iloc[0]), 1),
            "historico": [[int(a), round(float(s), 1)] for a, s in zip(g.ano, g.sacas_ha)],
        }

    col.ANO_INICIAL, col.ANO_FINAL = anos
    return {"safra": f"{alvo - 1}/{str(alvo)[2:]}" if c["desloc"] else str(alvo), "metricas": metricas, "cidades": cidades}


saida = {"culturas": {nome: rodar(nome) for nome in col.CULTURAS}}
with open("previsoes.json", "w", encoding="utf-8") as f:
    json.dump(saida, f, ensure_ascii=False)
print("previsoes.json gravado")
