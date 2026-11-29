"""Malhas para o mapa: por UF e Brasil inteiro."""

from lrg.adapters import geo


def _uf(code, ring):
    return {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"codarea": code, "extra": 1},
         "geometry": {"type": "Polygon", "coordinates": [ring]}}]}


def test_given_malhas_de_duas_ufs_when_junta_brasil_then_todos_os_municipios_com_codigo():
    mg = _uf("3106200", [[-43.91234, -19.81234], [-43.9, -19.9], [-43.91234, -19.81234]])
    sp = _uf("3550308", [[-46.6, -23.5], [-46.7, -23.6], [-46.6, -23.5]])
    br = geo.merge([geo.slim(mg, 3), geo.slim(sp, 3)])
    assert [f["properties"] for f in br["features"]] == [{"id": "3106200"}, {"id": "3550308"}]
    assert br["features"][0]["geometry"]["coordinates"][0][0] == [-43.912, -19.812]


def test_given_pontos_que_colapsam_ao_arredondar_when_simplifica_then_remove_repetidos():
    ring = [[-43.91231, -19.8], [-43.91234, -19.8], [-43.95, -19.85], [-43.91231, -19.8]]
    assert geo.round_coords([ring], 3) == [[[-43.912, -19.8], [-43.95, -19.85], [-43.912, -19.8]]]


def test_given_multipoligono_when_slim_sem_arredondar_then_geometria_intacta():
    gj = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"codarea": "1"},
          "geometry": {"type": "MultiPolygon", "coordinates": [[[[1.23456, 2.0], [1.0, 2.0], [1.23456, 2.0]]]]}}]}
    assert geo.slim(gj)[0]["geometry"] == gj["features"][0]["geometry"]
