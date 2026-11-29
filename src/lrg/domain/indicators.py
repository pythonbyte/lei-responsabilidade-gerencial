"""Catálogo dos indicadores usados e da metodologia padrão."""

from .models import IndicatorSpec, Methodology

EDUCACAO = "educacao"
SANEAMENTO = "saneamento"
FISCAL = "fiscal"

FAMILY_LABELS = {
    EDUCACAO: "Educação (IDEB)",
    SANEAMENTO: "Saneamento",
    FISCAL: "Eficiência fiscal (CAPAG)",
}

IDEB_URL = "https://www.gov.br/inep/pt-br/areas-de-atuacao/pesquisas-estatisticas-e-indicadores/ideb/resultados"
CENSO_AGUA_URL = "https://sidra.ibge.gov.br/tabela/6803"
CENSO_ESGOTO_URL = "https://sidra.ibge.gov.br/tabela/6805"
CAPAG_URL = "https://www.tesourotransparente.gov.br/ckan/dataset/capag-municipios"

INDICATORS: tuple[IndicatorSpec, ...] = (
    IndicatorSpec(
        "ideb_ai", EDUCACAO, "IDEB anos iniciais (rede municipal)", "nota 0–10",
        "INEP – Resultados do IDEB por município", IDEB_URL, "2023",
    ),
    IndicatorSpec(
        "ideb_af", EDUCACAO, "IDEB anos finais (rede municipal)", "nota 0–10",
        "INEP – Resultados do IDEB por município", IDEB_URL, "2023",
    ),
    IndicatorSpec(
        "agua", SANEAMENTO, "Domicílios abastecidos pela rede geral de água", "%",
        "IBGE – Censo 2022, Tabela SIDRA 6803", CENSO_AGUA_URL, "2022",
    ),
    IndicatorSpec(
        "esgoto", SANEAMENTO, "Domicílios ligados à rede geral de esgoto ou pluvial", "%",
        "IBGE – Censo 2022, Tabela SIDRA 6805", CENSO_ESGOTO_URL, "2022",
    ),
    IndicatorSpec(
        "capag", FISCAL, "Capacidade de Pagamento (CAPAG)", "nota A+ a D (0–100)",
        "Tesouro Nacional – CAPAG Municípios (prévia, posição 01/09/2026)",
        CAPAG_URL, "ano-base 2025",
    ),
)

DEFAULT_METHODOLOGY = Methodology(
    family_weights={EDUCACAO: 0.4, SANEAMENTO: 0.4, FISCAL: 0.2},
    apto_cutoff=70.0,  # barra alta: escolha do projeto (a proposta não fixa corte)
    critico_cutoff=20.0,
    min_families=2,
)

CAPAG_SCALE = {"A+": 100.0, "A": 80.0, "B+": 60.0, "B": 40.0, "C": 20.0, "D": 0.0}
