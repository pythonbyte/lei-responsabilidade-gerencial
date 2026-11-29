"""Caso de uso: montar o conjunto de dados estático do site."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence

from lrg.domain.models import Assessment, IndicatorSpec, Methodology, Municipality
from lrg.domain.scoring import family_scores, lrg_index, oriented, percentile_ranker, verdict


def assess_all(
    municipalities: Sequence[Municipality],
    specs: Sequence[IndicatorSpec],
    methodology: Methodology,
) -> list[Assessment]:
    rankers = {
        s.key: percentile_ranker(oriented(m.raw.get(s.key), s) for m in municipalities)
        for s in specs
    }
    out = []
    for m in municipalities:
        pct = {s.key: rankers[s.key](oriented(m.raw.get(s.key), s)) for s in specs}
        fam = family_scores(pct, specs, methodology.family_weights)
        idx = lrg_index(fam, methodology)
        out.append(Assessment(m, pct, fam, idx, verdict(idx, methodology)))
    return out


def uf_percentiles(assessments: Sequence[Assessment]) -> dict[str, float | None]:
    """Percentil do Índice LRG dentro da própria UF."""
    by_uf: dict[str, list[Assessment]] = defaultdict(list)
    for a in assessments:
        by_uf[a.municipality.uf].append(a)
    out: dict[str, float | None] = {}
    for group in by_uf.values():
        rank = percentile_ranker(a.index for a in group)
        for a in group:
            out[a.municipality.ibge] = rank(a.index)
    return out


def summarize(assessments: Sequence[Assessment]) -> dict[str, dict[str, int]]:
    by_uf: dict[str, Counter] = defaultdict(Counter)
    for a in assessments:
        by_uf[a.municipality.uf][a.verdict.value] += 1
        by_uf["BR"][a.verdict.value] += 1
    return {uf: dict(c) for uf, c in sorted(by_uf.items())}


def to_records(
    assessments: Sequence[Assessment], uf_pct: Mapping[str, float | None]
) -> list[dict]:
    br_rank = percentile_ranker(a.index for a in assessments)

    def r(x: float | None, nd: int = 1) -> float | None:
        return None if x is None else round(x, nd)

    rows = []
    for a in assessments:
        m = a.municipality
        rows.append(
            {
                "id": m.ibge,
                "n": m.name,
                "uf": m.uf,
                "pop": m.population,
                "raw": {k: r(v, 2) for k, v in m.raw.items()},
                "pct": {k: r(v) for k, v in a.percentiles_br.items()},
                "fam": {k: r(v) for k, v in a.family_scores.items()},
                "idx": r(a.index),
                "pbr": r(br_rank(a.index)),
                "puf": r(uf_pct[m.ibge]),
                "v": a.verdict.value,
            }
        )
    rows.sort(key=lambda x: (x["idx"] is None, -(x["idx"] or 0)))
    return rows
