"""Adaptadores de leitura: formatos oficiais -> dicionários."""

import json
import zipfile

import pandas as pd

from lrg.adapters import sources


def test_given_numero_em_formatos_variados_when_converte_then_float_ou_none():
    assert sources.parse_number("5,6") == 5.6
    assert sources.parse_number(7) == 7.0
    assert sources.parse_number("-") is None
    assert sources.parse_number(None) is None
    assert sources.parse_number(float("nan")) is None


def test_given_api_localidades_when_le_then_nome_e_uf(tmp_path):
    data = [
        {"id": 3106200, "nome": "Belo Horizonte", "microrregiao": {"mesorregiao": {"UF": {"sigla": "MG"}}}},
        {"id": 5300108, "nome": "Brasília", "microrregiao": None,
         "regiao-imediata": {"regiao-intermediaria": {"UF": {"sigla": "DF"}}}},
    ]
    f = tmp_path / "m.json"
    f.write_text(json.dumps(data))
    assert sources.read_localidades(f) == {
        "3106200": {"name": "Belo Horizonte", "uf": "MG"},
        "5300108": {"name": "Brasília", "uf": "DF"},
    }


def test_given_agregado_ibge_v3_when_le_then_valor_por_municipio(tmp_path):
    data = [{"resultados": [{"series": [
        {"localidade": {"id": "3106200"}, "serie": {"2022": "99.33"}},
        {"localidade": {"id": "3100104"}, "serie": {"2022": "..."}},
    ]}]}]
    f = tmp_path / "a.json"
    f.write_text(json.dumps(data))
    assert sources.read_ibge_v3(f) == {"3106200": 99.33, "3100104": None}


def _ideb_frame():
    return pd.DataFrame({
        "SG_UF": ["MG", "MG", "MG", None],
        "CO_MUNICIPIO": ["3106200", "3106200", "3143302", None],
        "NO_MUNICIPIO": ["BH", "BH", "MOC", "Fonte: INEP"],
        "REDE": ["Municipal", "Estadual", "Municipal", None],
        "VL_OBSERVADO_2023": ["5.8", "4.1", "-", None],
    })


def test_given_planilha_ideb_when_filtra_rede_municipal_then_so_municipal():
    assert sources.ideb_from_frame(_ideb_frame(), "Municipal", "2023") == {"3106200": 5.8, "3143302": None}


def test_given_zip_do_inep_when_le_then_mesmo_resultado(tmp_path):
    xlsx = tmp_path / "ideb.xlsx"
    with pd.ExcelWriter(xlsx) as w:
        pd.DataFrame([["cabeçalho"]] * 9).to_excel(w, index=False, header=False)
        _ideb_frame().to_excel(w, index=False, startrow=9)
    z = tmp_path / "ideb.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.write(xlsx, "pasta/ideb.xlsx")
    assert sources.read_ideb_zip(z) == {"3106200": 5.8, "3143302": None}


def test_given_planilha_capag_when_le_then_escala_numerica(tmp_path):
    df = pd.DataFrame({"Código Município Completo": ["3106200", "3143302", "3170206", "x"],
                       "CAPAG": ["B+", "n.d.", "A+", "A"]})
    f = tmp_path / "capag.xlsx"
    with pd.ExcelWriter(f) as w:
        pd.DataFrame([["prévia"]] * 2).to_excel(w, index=False, header=False)
        df.to_excel(w, index=False, startrow=2)
    assert sources.read_capag(f) == {"3106200": 60.0, "3143302": None, "3170206": 100.0}
