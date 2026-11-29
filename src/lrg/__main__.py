"""CLI: python -m lrg [fetch|build]."""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from datetime import date
from pathlib import Path

from lrg.adapters import geo, sources
from lrg.adapters.fetch import UFS, fetch_all
from lrg.application.build import assess_all, summarize, to_records, uf_percentiles
from lrg.domain.indicators import DEFAULT_METHODOLOGY, FAMILY_LABELS, INDICATORS, CAPAG_SCALE
from lrg.domain.models import Municipality

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "docs" / "data"
GEO_RAW = RAW / "geo"
GEO_OUT = ROOT / "docs" / "geo"


def load_municipalities() -> list[Municipality]:
    loc = sources.read_localidades(RAW / "municipios.json")
    pop = sources.read_ibge_v3(RAW / "pop.json")
    raw = {
        "ideb_ai": sources.read_ideb_zip(RAW / "ideb_anos_iniciais.zip"),
        "ideb_af": sources.read_ideb_zip(RAW / "ideb_anos_finais.zip"),
        "agua": sources.read_ibge_v3(RAW / "agua.json"),
        "esgoto": sources.read_ibge_v3(RAW / "esgoto.json"),
        "capag": sources.read_capag(RAW / "capag.xlsx"),
    }
    return [
        Municipality(
            ibge=code,
            name=info["name"],
            uf=info["uf"],
            population=int(pop[code]) if pop.get(code) is not None else None,
            raw={k: v.get(code) for k, v in raw.items()},
        )
        for code, info in sorted(loc.items())
    ]


def minify_geo() -> None:
    GEO_OUT.mkdir(parents=True, exist_ok=True)
    brasil = []
    for uf in UFS:
        gj = json.loads((GEO_RAW / f"{uf}.geojson").read_text(encoding="utf-8"))
        _write_geo(GEO_OUT / f"{uf}.json", {**gj, "features": geo.slim(gj)})
        brasil.append(geo.slim(gj, ndigits=3))
    _write_geo(GEO_OUT / "BR.json", geo.merge(brasil))


def _write_geo(path: Path, gj: dict) -> None:
    path.write_text(json.dumps(gj, separators=(",", ":")), encoding="utf-8")


def build() -> None:
    munis = load_municipalities()
    assessments = assess_all(munis, INDICATORS, DEFAULT_METHODOLOGY)
    records = to_records(assessments, uf_percentiles(assessments))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "municipios.json").write_text(
        json.dumps(records, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )
    meta = {
        "gerado_em": date.today().isoformat(),
        "metodologia": asdict(DEFAULT_METHODOLOGY),
        "familias": FAMILY_LABELS,
        "indicadores": [asdict(s) for s in INDICATORS],
        "capag_escala": CAPAG_SCALE,
        "resumo": summarize(assessments),
        "cobertura": {
            s.key: sum(1 for m in munis if m.raw.get(s.key) is not None) for s in INDICATORS
        },
        "total": len(munis),
    }
    (OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    minify_geo()
    print(json.dumps({"total": len(munis), "MG": meta["resumo"].get("MG"), "BR": meta["resumo"]["BR"]}))


def main(argv: list[str]) -> int:
    cmd = argv[1] if len(argv) > 1 else "build"
    if cmd == "fetch":
        fetch_all(RAW, GEO_RAW)
    elif cmd == "build":
        build()
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
