# Previsão de soja em MS

    pip install -r requirements.txt
    python coletar_dados.py
    python treinar.py
    uvicorn api:app --reload

Abra http://127.0.0.1:8000 (documentação da API em /docs).

## Método
- Produtividade: IBGE/PAM. Clima: NASA POWER (setembro a dezembro).
- O Random Forest prevê o desvio em relação à média das 5 safras anteriores.
- Validação temporal; faixa baseada nos quantis 10% e 90% dos erros.

## Limitações
- Clima de um único ponto por município.
- Não considera solo, cultivar nem data de plantio.
- A faixa é a mesma largura para todas as cidades.
- Só soja.

## Referências
- IBGE. Produção Agrícola Municipal, tabela 5457 (SIDRA). https://sidra.ibge.gov.br/tabela/5457
- IBGE. API de serviços de dados. https://servicodados.ibge.gov.br/api/docs
- NASA. The data was obtained from National Aeronautics and Space Administration (NASA) Langley Research Center's Prediction Of Worldwide Energy Resources (POWER) project funded through the NASA Earth Science Division. Serviço Daily API; anote a versão e a data de acesso. https://power.larc.nasa.gov/docs/referencing/
- Breiman, L. (2001). Random Forests. Machine Learning, 45, 5-32.

A janela setembro-dezembro, o limite de 34 °C e o de 1 mm para dia seco são escolhas deste projeto, ainda sem referência agronômica.

## Milho
Mesmo método, com clima de janeiro a maio. `coletar_dados.py` e `treinar.py` rodam as duas culturas.

## Publicar no Render
1. Rode a coleta e o treino no seu computador.
2. Envie a pasta para o GitHub, incluindo `previsoes.json`.
3. No Render, crie um Blueprint a partir do repositório (usa o `render.yaml`).
