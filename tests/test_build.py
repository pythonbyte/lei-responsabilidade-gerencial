"""Caso de uso de montagem do conjunto de dados."""

from hypothesis import given, settings
from hypothesis import strategies as st

from lrg.application.build import assess_all, summarize, to_records, uf_percentiles
from lrg.domain.indicators import DEFAULT_METHODOLOGY, INDICATORS
from lrg.domain.models import Municipality

KEYS = [s.key for s in INDICATORS]


def muni(code, uf, **raw):
    return Municipality(code, f"M{code}", uf, 1000, {k: raw.get(k) for k in KEYS})


def test_given_municipios_when_avalia_then_melhor_em_tudo_fica_no_topo_e_apto():
    ms = [
        muni("1", "MG", ideb_ai=7, ideb_af=6, agua=99, esgoto=95, capag=100),
        muni("2", "MG", ideb_ai=4, ideb_af=3, agua=40, esgoto=5, capag=0),
        muni("3", "SP", ideb_ai=5, agua=70, esgoto=50),
        muni("4", "SP", agua=70),
    ]
    a = assess_all(ms, INDICATORS, DEFAULT_METHODOLOGY)
    recs = to_records(a, uf_percentiles(a))
    assert [r["id"] for r in recs] == ["1", "3", "2", "4"]
    assert recs[0]["v"] == "apto" and recs[0]["puf"] == 75.0
    assert recs[1]["v"] == "nao_apto" and 50 <= recs[1]["idx"] < 70  # acima da mediana, abaixo da barra 70
    assert recs[2]["v"] == "critico"
    assert recs[3]["v"] == "sem_dados" and recs[3]["idx"] is None
    resumo = summarize(a)
    assert resumo["BR"] == {"apto": 1, "nao_apto": 1, "critico": 1, "sem_dados": 1}
    assert resumo["MG"] == {"apto": 1, "critico": 1}


raw_value = st.one_of(st.none(), st.floats(0, 100, allow_nan=False))


@settings(max_examples=60)
@given(st.lists(st.fixed_dictionaries({k: raw_value for k in KEYS}), min_size=2, max_size=25),
       st.sampled_from(KEYS), st.floats(0.1, 50))
def test_prop_melhorar_indicador_de_um_municipio_nunca_baixa_seu_indice(rows, key, delta):
    base = [muni(str(i), "MG", **r) for i, r in enumerate(rows)]
    if base[0].raw[key] is None:
        return
    improved = [muni("0", "MG", **{**rows[0], key: rows[0][key] + delta})] + base[1:]
    before = assess_all(base, INDICATORS, DEFAULT_METHODOLOGY)[0].index
    after = assess_all(improved, INDICATORS, DEFAULT_METHODOLOGY)[0].index
    if before is not None:
        assert after >= before
