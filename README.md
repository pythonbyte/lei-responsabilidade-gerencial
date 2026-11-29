# Painel da Lei de Responsabilidade Gerencial

Ferramenta cívica e aberta que mostra como **todos os 5.571 municípios do Brasil** se saem em educação (IDEB), saneamento (água e esgoto) e saúde fiscal (CAPAG). A visão inicial é o mapa do Brasil; links como `#uf=MG` abrem direto numa UF. O painel junta esses dados num **Índice LRG**, inspirado na proposta da *Lei de Responsabilidade Gerencial*.

**Site:** https://pythonbyte.github.io/lei-responsabilidade-gerencial/
**Metodologia:** [`docs/metodologia.html`](docs/metodologia.html)

> Projeto independente, sem vínculo partidário. O veredito é um exercício com dados públicos, não uma decisão legal.

## De onde vem a ideia

A proposta está no Capítulo IV (“Escolhe a Música”) do [Plano de Governo – Resumo executivo do Livro Amarelo](https://www.renanpresidente.com.br/plano-de-governo-missao-2026.pdf) (Missão, 2026), p. 17–18:

> “Marco Gerencial Nacional: Instituição de um sistema de metas baseado em três famílias de indicadores: resultados setoriais (IDEB, cobertura vacinal, saneamento, crescimento econômico), integridade de gestão e eficiência fiscal.”

> “Municípios com desempenho crítico entrarão em Tutela Gerencial […]. Gestores que falharem reiteradamente nas metas de longo prazo estarão sujeitos à Inelegibilidade Superveniente […].”

Em 24/11/2026, Renan Santos apresentou ao governador eleito de MG, Cleitinho Azevedo, a ideia de condicionar a verba para shows e festas a esses indicadores ([O Tempo](https://www.otempo.com.br/politica/2026/11/26/cleitinho-quer-verba-de-shows-so-para-prefeituras-com-bons-servicos), [Correio Braziliense](https://www.correiobraziliense.com.br/politica/2026/11/7544260-cleitinho-pretende-adotar-proposta-de-renan-santos-para-limitar-verbas-a-shows-em-minas.html)). A proposta **não fixa** notas mínimas nem pesos. Por isso, a fórmula abaixo é uma **interpretação do projeto**, e é configurável.

## Metodologia (interpretação)

| Família | Peso | Indicadores | Fonte | Ano |
|---|---|---|---|---|
| Educação | 40% | IDEB anos iniciais e anos finais, **rede municipal** | INEP | 2023 |
| Saneamento | 40% | % de domicílios na rede geral de água; % na rede de esgoto | IBGE, Censo 2022 (SIDRA 6803 e 6805) | 2022 |
| Eficiência fiscal | 20% | CAPAG (A+=100 … D=0) | Tesouro Nacional, prévia de 01/09/2026 | ano-base 2025 |

1. Cada indicador vira um **percentil nacional** (0–100; empates recebem a posição média).
2. A **nota da família** é a média dos percentis presentes. O **Índice LRG** é a média ponderada das famílias presentes, com os pesos renormalizados. É preciso ter dados de pelo menos 2 famílias.
3. **Veredito:** `apto` se o índice for ≥ 70; `não apto` se ficar entre 20 e 70; `crítico` (o equivalente à “Tutela Gerencial”) se for < 20. Com dados insuficientes, o município fica como `sem dados`. O corte de “apto” pode ser ajustado no site. O padrão de **70** é uma escolha deste projeto, uma barra alta de propósito. Continua sendo interpretação: o Livro Amarelo (cap. IV, p. 17–18) não define nenhum corte numérico.

Os parâmetros estão em [`src/lrg/domain/indicators.py`](src/lrg/domain/indicators.py) (`DEFAULT_METHODOLOGY`).

**Lacunas:** cobertura vacinal, crescimento econômico, segurança e integridade de gestão ainda ficam de fora. Faltou uma base municipal oficial que desse para baixar de forma reprodutível. Contribuições são bem-vindas.

## Arquitetura

```
src/lrg/
  domain/        regras puras: tipos, catálogo de indicadores, percentil, índice, veredito
  application/   caso de uso: avaliar todos os municípios, percentis na UF, resumo, registros
  adapters/      fetch.py (download com espelho) · sources.py (INEP xlsx, IBGE JSON, Tesouro xlsx)
  __main__.py    CLI: `python -m lrg fetch|build`
docs/            site estático (GitHub Pages): index.html, app.js, metodologia.html, data/, geo/, prints/
tests/           Given/When/Then + propriedades Hypothesis (monotonicidade, limites, cortes)
```

## Reproduzir

Requer [uv](https://docs.astral.sh/uv/).

```bash
make data    # baixa as fontes oficiais (data/raw/) e regenera docs/data e docs/geo
make test    # pytest + hypothesis
make crap    # cobertura + CRAP por função
make serve   # http://localhost:8000
```

Se `download.inep.gov.br` estiver fora do ar, o download do IDEB usa a cópia do mesmo arquivo no Internet Archive.

## Licença

MIT. Os dados são das fontes oficiais citadas.
