"""Regras puras de pontuação. Sem I/O.

Cada indicador vira um percentil nacional (0–100, com empates na média).
A nota de cada família é a média dos percentis disponíveis; o Índice LRG é a
média ponderada das famílias disponíveis. O veredito compara o índice com os
cortes da metodologia.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections.abc import Iterable, Mapping, Sequence

from .models import IndicatorSpec, Methodology, Verdict


def percentile_ranker(values: Iterable[float | None]):
    """Devolve uma função valor -> percentil (0–100) relativo à amostra dada.

    Percentil = (abaixo + 0,5 * empatados) / n * 100. Valores ausentes não
    entram na amostra e recebem ``None``.
    """
    sample = sorted(v for v in values if v is not None)
    n = len(sample)

    def rank(value: float | None) -> float | None:
        if value is None or n == 0:
            return None
        below = bisect_left(sample, value)
        equal = bisect_right(sample, value) - below
        return (below + 0.5 * equal) / n * 100

    return rank


def oriented(value: float | None, spec: IndicatorSpec) -> float | None:
    if value is None:
        return None
    return value if spec.higher_is_better else -value


def family_scores(
    percentiles: Mapping[str, float | None],
    specs: Sequence[IndicatorSpec],
    families: Iterable[str],
) -> dict[str, float | None]:
    scores: dict[str, float | None] = {}
    for family in families:
        vals = [
            percentiles[s.key]
            for s in specs
            if s.family == family and percentiles.get(s.key) is not None
        ]
        scores[family] = sum(vals) / len(vals) if vals else None
    return scores


def lrg_index(
    scores: Mapping[str, float | None], methodology: Methodology
) -> float | None:
    available = {f: s for f, s in scores.items() if s is not None}
    if len(available) < methodology.min_families:
        return None
    weights = methodology.family_weights
    total = sum(weights[f] for f in available)
    # Arredondado a 1 casa: o veredito usa exatamente o valor publicado.
    return round(sum(weights[f] * s for f, s in available.items()) / total, 1)


def verdict(index: float | None, methodology: Methodology) -> Verdict:
    if index is None:
        return Verdict.SEM_DADOS
    if index < methodology.critico_cutoff:
        return Verdict.CRITICO
    if index < methodology.apto_cutoff:
        return Verdict.NAO_APTO
    return Verdict.APTO
