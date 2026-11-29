"""Malhas IBGE -> GeoJSON enxuto para o site (por UF e Brasil inteiro)."""

from __future__ import annotations

from collections.abc import Iterable


def round_coords(coords, ndigits: int):
    """Arredonda coordenadas aninhadas e remove pontos repetidos em sequência."""
    if coords and isinstance(coords[0], (int, float)):
        return [round(c, ndigits) for c in coords]
    out = [round_coords(c, ndigits) for c in coords]
    if out and isinstance(out[0][0], (int, float)):
        out = [p for i, p in enumerate(out) if i == 0 or p != out[i - 1]]
    return out


def slim(geojson: dict, ndigits: int | None = None) -> list[dict]:
    """Só o código IBGE nas propriedades; coordenadas opcionalmente arredondadas."""
    features = []
    for f in geojson["features"]:
        f = {**f, "properties": {"id": f["properties"]["codarea"]}}
        if ndigits is not None:
            geom = f["geometry"]
            f["geometry"] = {"type": geom["type"], "coordinates": round_coords(geom["coordinates"], ndigits)}
        features.append(f)
    return features


def merge(feature_lists: Iterable[list[dict]]) -> dict:
    return {"type": "FeatureCollection", "features": [f for fl in feature_lists for f in fl]}
