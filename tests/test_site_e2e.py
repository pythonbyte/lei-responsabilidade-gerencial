"""Site estático no navegador (Playwright), servido num subcaminho como no GitHub Pages."""

import functools
import http.server
import threading
import unicodedata
from pathlib import Path

import pytest

playwright = pytest.importorskip("playwright.sync_api")

DOCS = Path(__file__).resolve().parents[1] / "docs"
SUB = "lei-responsabilidade-gerencial"


class _Handler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        prefix = f"/{SUB}"
        path = path[len(prefix):] if path.startswith(prefix) else "/__fora_do_subcaminho__"
        return super().translate_path(path)

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def page():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Handler, directory=str(DOCS)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}/{SUB}/"
    with playwright.sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception as exc:  # navegador não instalado
            pytest.skip(f"chromium indisponível: {exc}")
        pg = browser.new_page(viewport={"width": 1366, "height": 1000})
        pg.errors = []
        pg.on("pageerror", lambda e: pg.errors.append(str(e)))
        pg.on("console", lambda m: pg.errors.append(m.text) if m.type == "error" else None)
        pg.goto(base, wait_until="networkidle")
        pg.base = base
        yield pg
        browser.close()
    server.shutdown()


def _sem_acento(s):
    return unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()


def _map_click_opens_detail(page):
    box = page.locator("#map").bounding_box()
    page.mouse.click(box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.5)
    page.wait_for_selector("#detail h2")
    return page.locator("#detail h2").inner_text()


def test_given_link_sem_hash_when_abre_then_brasil_com_mapa_de_todos_os_municipios(page):
    page.wait_for_selector("#map[data-uf='BR']", timeout=30000)
    assert page.locator("#uf").input_value() == "BR"
    assert int(page.locator("#map").get_attribute("data-features")) > 5500
    assert page.locator("#cards").inner_text().startswith("5.571")
    assert page.locator("#cut").input_value() == "70" and page.locator("#cutv").inner_text() == "70"
    assert page.errors == []


def test_given_dropdown_when_lista_recortes_then_brasil_primeiro_e_ufs_sem_destaque(page):
    options = page.locator("#uf option").all_inner_texts()
    assert options[0].startswith("Brasil") and len(options) == 28
    assert "Minas Gerais" in options and not any("destaque" in o.lower() for o in options)
    assert options[1:] == sorted(options[1:], key=_sem_acento)


def test_given_mapa_brasil_when_clica_then_detalhe_do_municipio(page):
    assert " – " in _map_click_opens_detail(page)
    assert page.errors == []


def test_given_deep_link_de_uf_when_abre_then_respeita_uf_e_clique_no_mapa(page):
    page.goto("about:blank")
    page.goto(page.base + "#uf=MG", wait_until="networkidle")
    page.wait_for_selector("#map[data-uf='MG']")
    assert page.locator("#uf").input_value() == "MG"
    assert _map_click_opens_detail(page).endswith("– MG")
    assert page.errors == []


def test_given_layout_when_abre_then_so_recorte_e_corte_no_topo_e_filtros_junto_do_ranking(page):
    page.goto("about:blank")
    page.goto(page.base, wait_until="networkidle")
    page.wait_for_selector("#map[data-uf='BR']", timeout=30000)
    assert page.locator(".controls select, .controls input").evaluate_all("els => els.map(e => e.id)") == ["uf", "cut"]
    ranking = page.locator("section.panel", has=page.locator("#tbl"))
    assert ranking.locator("#q").count() == 1 and ranking.locator("#vf").count() == 1
    page.fill("#q", "Montes Claros")
    assert "Montes Claros" in page.locator("#tbl tbody tr").first.inner_text()
    page.fill("#q", "")
    page.select_option("#vf", "critico")
    assert page.locator("#tbl tbody tr").first.locator(".badge").inner_text().startswith("Crítico")
    page.select_option("#vf", "")


def test_given_cabecalho_when_renderiza_then_preto_texto_branco_e_borda_amarela_so_embaixo(page):
    css = page.locator("header.top").evaluate(
        """e => { const s = getComputedStyle(e); return [s.backgroundColor, s.color, s.borderBottomColor,
        s.borderBottomWidth, s.borderTopWidth, getComputedStyle(e.querySelector('a')).color]; }"""
    )
    assert css[:4] == ["rgb(10, 10, 10)", "rgb(255, 255, 255)", "rgb(252, 190, 38)", "4px"]
    assert css[4] == "0px" and css[5] == "rgb(252, 190, 38)"


def test_given_pagina_when_le_meta_then_open_graph_e_twitter_card_completos(page):
    meta = lambda sel: page.locator(f"meta[{sel}]").get_attribute("content")
    img = "https://pythonbyte.github.io/lei-responsabilidade-gerencial/og-image.png"
    assert meta('property="og:image"') == img and meta('name="twitter:image"') == img
    assert (meta('property="og:image:width"'), meta('property="og:image:height"')) == ("1200", "630")
    assert meta('name="twitter:card"') == "summary_large_image"
    assert meta('property="og:title"') and meta('property="og:description"')
    assert page.locator("link[rel=canonical]").get_attribute("href").endswith("/lei-responsabilidade-gerencial/")
    assert (DOCS / "og-image.png").read_bytes()[16:24] == (1200).to_bytes(4, "big") + (630).to_bytes(4, "big")
