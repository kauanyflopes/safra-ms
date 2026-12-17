# Safra MS

Previsão de produtividade de **soja** e **milho** para os municípios de Mato Grosso do Sul, com dados públicos do IBGE e da NASA. O produtor escolhe a cidade e vê a previsão em sacas por hectare, a faixa provável, a comparação com a média recente e o histórico das últimas safras.

## O que o sistema faz

- Coleta a produtividade municipal (IBGE) e o clima diário (NASA POWER).
- Treina um modelo de Machine Learning e o testa com validação temporal.
- Serve as previsões por uma API em FastAPI.
- Mostra tudo em um site com seletor de cultura, ranking dos 10 municípios com maior previsão e uma página que explica o método.

## Como a previsão é feita

1. **Produtividade:** Produção Agrícola Municipal do IBGE, tabela 5457, desde 2000.
2. **Clima:** chuva e temperatura no ponto central de cada município. Soja: setembro a dezembro. Milho: janeiro a maio.
3. **Modelo:** Random Forest que estima o desvio da safra em relação à média das 5 anteriores.
4. **Teste:** cada safra de teste é prevista usando só as safras anteriores. A faixa provável vem dos quantis 10% e 90% dos erros nos testes.

## Resultados

Erro médio absoluto em 8 safras de teste, em sacas por hectare:

| Cultura | Modelo | Média das 5 safras anteriores |
|---|---|---|
| Soja | 18,4 | 19,4 |
| Milho | (preencher) | (preencher) |

O modelo supera a média, mas por pouco. O erro ainda é alto para decisões sozinho, e a tela avisa isso quando o modelo não ganha da média.

## Como rodar

```
cd agro-ms
pip install -r requirements.txt
python coletar_dados.py
python treinar.py
python -m uvicorn api:app --reload
```

Abra `http://127.0.0.1:8000`. A documentação da API fica em `/docs`.

## Estrutura

```
agro-ms/
  coletar_dados.py   baixa e junta IBGE e NASA
  treinar.py         valida, treina e grava previsoes.json
  api.py             API FastAPI e arquivos do site
  static/            index.html e como.html
  render.yaml        configuração de publicação
```

## Limitações

- O clima é de um único ponto por município.
- Não considera solo, variedade, pragas nem data de plantio.
- A faixa provável tem a mesma largura para todas as cidades.
- O dado de milho do IBGE soma a primeira e a segunda safra.
- A janela de clima e os limites de dia quente (acima de 34 °C) e dia seco (menos de 1 mm) são escolhas do projeto, sem referência agronômica ainda.

## Próximos passos

- Incluir o clima de janeiro e fevereiro na soja, com a previsão feita em março.
- Separar a primeira e a segunda safra do milho.
- Usar mais de um ponto de clima por município.

## Fontes

- IBGE. Produção Agrícola Municipal, tabela 5457 (SIDRA). https://sidra.ibge.gov.br/tabela/5457
- IBGE. API de serviços de dados. https://servicodados.ibge.gov.br/api/docs
- NASA Langley Research Center, projeto Prediction Of Worldwide Energy Resources (POWER), financiado pelo NASA Earth Science Division. https://power.larc.nasa.gov/docs/referencing/
- Breiman, L. (2001). Random Forests. Machine Learning, 45, 5-32.

## Tecnologias

Python, pandas, scikit-learn, FastAPI, HTML e CSS.
