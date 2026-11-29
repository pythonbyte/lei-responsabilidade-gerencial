"""Download reprodutível das fontes oficiais para data/raw (com cache)."""

from __future__ import annotations

import urllib.request
from pathlib import Path

IBGE = "https://servicodados.ibge.gov.br/api"
INEP = "https://download.inep.gov.br/ideb/resultados"
WAYBACK = "https://web.archive.org/web/2026id_/"

SOURCES: dict[str, list[str]] = {
    "municipios.json": [f"{IBGE}/v1/localidades/municipios"],
    "pop.json": [f"{IBGE}/v3/agregados/6579/periodos/2025/variaveis/9324?localidades=N6[all]"],
    "agua.json": [
        f"{IBGE}/v3/agregados/6803/periodos/2022/variaveis/1000381"
        "?localidades=N6[all]&classificacao=1821[72144]"
    ],
    "esgoto.json": [
        f"{IBGE}/v3/agregados/6805/periodos/2022/variaveis/1000381"
        "?localidades=N6[all]&classificacao=11558[46290]"
    ],
    "ideb_anos_iniciais.zip": [
        f"{INEP}/divulgacao_anos_iniciais_municipios_2023.zip",
        f"{WAYBACK}{INEP}/divulgacao_anos_iniciais_municipios_2023.zip",
    ],
    "ideb_anos_finais.zip": [
        f"{INEP}/divulgacao_anos_finais_municipios_2023.zip",
        f"{WAYBACK}{INEP}/divulgacao_anos_finais_municipios_2023.zip",
    ],
    "capag.xlsx": [
        "https://www.tesourotransparente.gov.br/ckan/dataset/9ff93162-409e-48b5-91d9-cf645a47fdfc/"
        "resource/9dbb54de-508e-4c25-b10f-f887e214d660/download/capag-municipios-posicao-2026-set-1.xlsx"
    ],
}

UFS = (
    "AC AL AM AP BA CE DF ES GO MA MG MS MT PA PB PE PI PR RJ RN RO RR RS SC SE SP TO"
).split()


def geo_url(uf: str) -> str:
    return (
        f"{IBGE}/v3/malhas/estados/{uf}?formato=application/vnd.geo%2Bjson"
        "&intrarregiao=municipio&qualidade=minima"
    )


def download(urls: list[str], dest: Path, timeout: int = 900) -> None:
    if dest.exists() and dest.stat().st_size > 0:
        return
    last: Exception | None = None
    for url in urls:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "lrg-dados/1.0"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                dest.write_bytes(resp.read())
            return
        except Exception as exc:  # tenta o próximo espelho
            last = exc
    raise RuntimeError(f"Falha ao baixar {dest.name}: {last}")


def fetch_all(raw_dir: Path, geo_dir: Path) -> None:
    raw_dir.mkdir(parents=True, exist_ok=True)
    geo_dir.mkdir(parents=True, exist_ok=True)
    for name, urls in SOURCES.items():
        print(f"baixando {name}")
        download(urls, raw_dir / name)
    for uf in UFS:
        download([geo_url(uf)], geo_dir / f"{uf}.geojson")
