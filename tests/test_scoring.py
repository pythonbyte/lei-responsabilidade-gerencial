"""Regras de pontuação: cenários Given/When/Then e propriedades (Hypothesis)."""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from lrg.domain.indicators import DEFAULT_METHODOLOGY, EDUCACAO, FISCAL, INDICATORS, SANEAMENTO
from lrg.domain.models import IndicatorSpec, Methodology, Verdict
from lrg.domain.scoring import family_scores, lrg_index, oriented, percentile_ranker, verdict

M = DEFAULT_METHODOLOGY
FAMS = list(M.family_weights)
pct = st.floats(min_value=0, max_value=100, allow_nan=False)
opt_pct = st.one_of(st.none(), pct)
values = st.lists(st.one_of(st.none(), st.floats(-1e6, 1e6, allow_nan=False)), max_size=60)


class TestPercentil:
    def test_given_amostra_when_ranqueia_then_empates_recebem_posicao_media(self):
        rank = percentile_ranker([1, 2, 2, 3])
        assert rank(1) == 12.5
        assert rank(2) == 50.0
        assert rank(3) == 87.5

    def test_given_valor_ausente_when_ranqueia_then_none(self):
        assert percentile_ranker([1, None, 3])(None) is None
        assert percentile_ranker([])(5) is None

    @given(values, st.floats(-1e6, 1e6, allow_nan=False), st.floats(-1e6, 1e6, allow_nan=False))
    def test_prop_percentil_monotono_e_limitado(self, sample, a, b):
        rank = percentile_ranker(sample + [a, b])
        lo, hi = sorted([a, b])
        assert 0 <= rank(lo) <= rank(hi) <= 100


class TestIndice:
    def test_given_todas_familias_when_calcula_then_media_ponderada(self):
        scores = {EDUCACAO: 80, SANEAMENTO: 60, FISCAL: 40}
        assert lrg_index(scores, M) == pytest.approx(0.4 * 80 + 0.4 * 60 + 0.2 * 40)

    def test_given_familia_ausente_when_calcula_then_renormaliza_pesos(self):
        assert lrg_index({EDUCACAO: 80, SANEAMENTO: 60, FISCAL: None}, M) == 70.0

    def test_given_uma_familia_so_when_calcula_then_sem_indice(self):
        assert lrg_index({EDUCACAO: 80, SANEAMENTO: None, FISCAL: None}, M) is None

    @given(st.fixed_dictionaries({f: pct for f in FAMS}), st.sampled_from(FAMS), st.floats(0, 100))
    def test_prop_melhorar_uma_familia_nunca_piora_indice_nem_veredito(self, scores, fam, delta):
        better = {**scores, fam: min(100.0, scores[fam] + delta)}
        before, after = lrg_index(scores, M), lrg_index(better, M)
        assert after >= before
        order = [Verdict.CRITICO, Verdict.NAO_APTO, Verdict.APTO]
        assert order.index(verdict(after, M)) >= order.index(verdict(before, M))

    @given(st.fixed_dictionaries({f: opt_pct for f in FAMS}))
    def test_prop_indice_fica_entre_min_e_max_das_familias(self, scores):
        idx = lrg_index(scores, M)
        present = [v for v in scores.values() if v is not None]
        if idx is None:
            assert len(present) < M.min_families
        else:
            assert round(min(present), 1) - 0.05 <= idx <= round(max(present), 1) + 0.05


class TestVeredito:
    @pytest.mark.parametrize(
        ("idx", "esperado"),
        [(None, Verdict.SEM_DADOS), (19.9, Verdict.CRITICO), (20, Verdict.NAO_APTO),
         (69.9, Verdict.NAO_APTO), (70, Verdict.APTO), (100, Verdict.APTO)],
    )
    def test_given_indice_when_compara_cortes_then_veredito(self, idx, esperado):
        assert verdict(idx, M) is esperado

    @given(pct, st.floats(0, 100), st.floats(0, 100))
    def test_prop_subir_corte_nunca_cria_aptos(self, idx, c1, c2):
        lo, hi = sorted([c1, c2])
        strict = Methodology(M.family_weights, apto_cutoff=hi, critico_cutoff=min(lo, 20))
        loose = Methodology(M.family_weights, apto_cutoff=lo, critico_cutoff=min(lo, 20))
        if verdict(idx, strict) is Verdict.APTO:
            assert verdict(idx, loose) is Verdict.APTO


class TestMetodologia:
    def test_given_metodologia_padrao_when_le_cortes_then_apto_70_e_critico_20(self):
        assert (M.apto_cutoff, M.critico_cutoff) == (70.0, 20.0)

    def test_given_indice_50_when_usa_padrao_then_nao_apto_mas_seria_apto_com_corte_50(self):
        assert verdict(50, M) is Verdict.NAO_APTO
        assert verdict(50, Methodology(M.family_weights, apto_cutoff=50)) is Verdict.APTO

    @pytest.mark.parametrize(
        "kwargs",
        [dict(apto_cutoff=10, critico_cutoff=20), dict(apto_cutoff=101), dict(min_families=0), dict(min_families=4)],
    )
    def test_given_parametros_invalidos_when_cria_then_erro(self, kwargs):
        with pytest.raises(ValueError):
            Methodology(M.family_weights, **kwargs)

    def test_given_peso_nao_positivo_when_cria_then_erro(self):
        with pytest.raises(ValueError):
            Methodology({EDUCACAO: 0, SANEAMENTO: 1})


class TestFamilias:
    def test_given_indicadores_parciais_when_agrega_then_media_dos_presentes(self):
        p = {"ideb_ai": 80, "ideb_af": None, "agua": 40, "esgoto": 60, "capag": None}
        assert family_scores(p, INDICATORS, FAMS) == {EDUCACAO: 80, SANEAMENTO: 50, FISCAL: None}

    def test_given_indicador_menor_e_melhor_when_orienta_then_inverte_sinal(self):
        spec = IndicatorSpec("x", EDUCACAO, "x", "", "", "", "", higher_is_better=False)
        assert oriented(3.0, spec) == -3.0
        assert oriented(None, spec) is None
