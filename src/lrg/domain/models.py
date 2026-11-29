"""Tipos do domínio: indicadores, famílias, metodologia e veredito."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Verdict(str, Enum):
    APTO = "apto"
    NAO_APTO = "nao_apto"
    CRITICO = "critico"
    SEM_DADOS = "sem_dados"


@dataclass(frozen=True)
class IndicatorSpec:
    key: str
    family: str
    label: str
    unit: str
    source: str
    source_url: str
    year: str
    higher_is_better: bool = True


@dataclass(frozen=True)
class Methodology:
    """Parâmetros da interpretação. Tudo aqui é configurável e público."""

    family_weights: dict[str, float]
    apto_cutoff: float = 50.0
    critico_cutoff: float = 20.0
    min_families: int = 2

    def __post_init__(self) -> None:
        if not 0 <= self.critico_cutoff <= self.apto_cutoff <= 100:
            raise ValueError("Exige 0 <= critico_cutoff <= apto_cutoff <= 100")
        if any(w <= 0 for w in self.family_weights.values()):
            raise ValueError("Pesos das famílias devem ser positivos")
        if not 1 <= self.min_families <= len(self.family_weights):
            raise ValueError("min_families fora do intervalo")


@dataclass(frozen=True)
class Municipality:
    ibge: str
    name: str
    uf: str
    population: int | None
    raw: dict[str, float | None] = field(default_factory=dict)


@dataclass(frozen=True)
class Assessment:
    municipality: Municipality
    percentiles_br: dict[str, float | None]
    family_scores: dict[str, float | None]
    index: float | None
    verdict: Verdict
