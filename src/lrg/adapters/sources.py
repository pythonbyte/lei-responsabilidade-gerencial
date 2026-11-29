"""Leitura dos arquivos oficiais baixados (formato -> dicionários simples)."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pandas as pd

from lrg.domain.indicators import CAPAG_SCALE


def parse_number(value) -> float | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return None if pd.isna(value) else float(value)
    text = str(value).strip().replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return None


def read_localidades(path: Path) -> dict[str, dict]:
    """IBGE API de localidades -> {codigo7: {name, uf}}."""
    data = json.loads(path.read_text(encoding="utf-8"))
    out = {}
    for m in data:
        uf = (m.get("microrregiao") or {}).get("mesorregiao", {}).get("UF") or (
            m.get("regiao-imediata") or {}
        ).get("regiao-intermediaria", {}).get("UF")
        out[str(m["id"])] = {"name": m["nome"], "uf": uf["sigla"]}
    return out


def read_ibge_v3(path: Path) -> dict[str, float | None]:
    """Resposta da API de agregados v3 do IBGE -> {codigo7: valor}."""
    data = json.loads(path.read_text(encoding="utf-8"))
    out: dict[str, float | None] = {}
    for series in data[0]["resultados"][0]["series"]:
        value = next(iter(series["serie"].values()))
        out[series["localidade"]["id"]] = parse_number(value)
    return out


def read_ideb_zip(path: Path, rede: str = "Municipal", year: str = "2023") -> dict[str, float | None]:
    """Planilha de divulgação do IDEB (INEP) -> {codigo7: IDEB observado}."""
    with zipfile.ZipFile(path) as zf:
        name = next(n for n in zf.namelist() if n.endswith(".xlsx"))
        with zf.open(name) as fh:
            df = pd.read_excel(fh, header=9, dtype=str)
    return ideb_from_frame(df, rede, year)


def ideb_from_frame(df: pd.DataFrame, rede: str, year: str) -> dict[str, float | None]:
    col = f"VL_OBSERVADO_{year}"
    rows = df[(df["REDE"] == rede) & df["CO_MUNICIPIO"].notna()]
    return {
        str(code).split(".")[0]: parse_number(v)
        for code, v in zip(rows["CO_MUNICIPIO"], rows[col])
        if str(code).split(".")[0].isdigit()
    }


def read_capag(path: Path) -> dict[str, float | None]:
    """Planilha CAPAG Municípios (Tesouro) -> {codigo7: nota 0–100}."""
    df = pd.read_excel(path, sheet_name=0, header=2, dtype=str)
    return capag_from_frame(df)


def capag_from_frame(df: pd.DataFrame) -> dict[str, float | None]:
    code_col = df.columns[0]
    out = {}
    for code, grade in zip(df[code_col], df["CAPAG"]):
        code = str(code).split(".")[0]
        if code.isdigit() and len(code) == 7:
            out[code] = CAPAG_SCALE.get(str(grade).strip())
    return out
