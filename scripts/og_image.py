"""Gera docs/og-image.png (1200×630): mapa do Brasil por veredito + título, para prévia de link."""

from __future__ import annotations

import json
import math
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
COLORS = {"apto": "#1f9d55", "nao_apto": "#e0a100", "critico": "#d64545", "sem_dados": "#9aa3ad"}
W, H, MAP = 1200, 630, 560  # MAP = altura do mapa em px
LON0, LON1, LAT0, LAT1 = -74.1, -34.7, -33.8, 5.3
KX = math.cos(math.radians(-14))


def project(lon: float, lat: float, scale: float) -> tuple[float, float]:
    return (lon - LON0) * KX * scale, (LAT1 - lat) * scale


def rings(geom: dict):
    polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    for poly in polys:
        yield from poly


def svg_paths(geo: dict, verdicts: dict[str, str], scale: float) -> str:
    out = []
    for f in geo["features"]:
        d = "".join(
            "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in (project(lon, lat, scale) for lon, lat in ring)) + "Z"
            for ring in rings(f["geometry"])
        )
        out.append(f'<path d="{d}" fill="{COLORS[verdicts.get(f["properties"]["id"], "sem_dados")]}"/>')
    return "".join(out)


def html() -> str:
    geo = json.loads((DOCS / "geo" / "BR.json").read_text())
    munis = json.loads((DOCS / "data" / "municipios.json").read_text())
    meta = json.loads((DOCS / "data" / "meta.json").read_text())
    br = meta["resumo"]["BR"]
    cut = int(meta["metodologia"]["apto_cutoff"])
    scale = MAP / (LAT1 - LAT0)
    mw = (LON1 - LON0) * KX * scale
    paths = svg_paths(geo, {m["id"]: m["v"] for m in munis}, scale)
    n = lambda k: f"{br.get(k, 0):,}".replace(",", ".")
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
body{{margin:0;width:{W}px;height:{H}px;background:#0a0a0a;color:#fff;font-family:system-ui,"Segoe UI",Roboto,sans-serif;overflow:hidden}}
.bar{{position:absolute;left:0;right:0;bottom:0;height:12px;background:#fcbe26}}
.txt{{position:absolute;left:60px;top:58px;width:560px}}
h1{{font-size:58px;line-height:1.04;margin:0 0 22px;font-weight:800;letter-spacing:-.5px}}
p{{font-size:25px;line-height:1.35;margin:0 0 26px;color:#e6e6e6}}
.k{{display:flex;gap:26px;font-size:21px;color:#ccc}}.k b{{display:block;font-size:40px;color:#fff}}
.dot{{display:inline-block;width:14px;height:14px;border-radius:50%;margin-right:6px}}
.url{{position:absolute;left:60px;bottom:40px;font-size:21px;color:#fcbe26}}
svg{{position:absolute;right:40px;top:{(H - 12 - MAP) // 2}px}}
</style></head><body>
<div class="txt"><h1>Painel da Lei de Responsabilidade Gerencial</h1>
<p>IDEB, saneamento e CAPAG dos 5.571 municípios do Brasil, com dados oficiais abertos.</p>
<div class="k"><div><b>{n("apto")}</b><span class="dot" style="background:{COLORS['apto']}"></span>aptos</div>
<div><b>{n("nao_apto")}</b><span class="dot" style="background:{COLORS['nao_apto']}"></span>não aptos</div>
<div><b>{n("critico")}</b><span class="dot" style="background:{COLORS['critico']}"></span>críticos</div></div>
<p style="font-size:18px;color:#aaa;margin-top:18px">Corte para “apto”: índice ≥ {cut}. Interpretação independente.</p></div>
<div class="url">pythonbyte.github.io/lei-responsabilidade-gerencial</div>
<svg width="{mw:.0f}" height="{MAP}" viewBox="0 0 {mw:.0f} {MAP}">{paths}</svg>
<div class="bar"></div></body></html>"""


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": W, "height": H})
        page.set_content(html())
        page.screenshot(path=str(DOCS / "og-image.png"))
        browser.close()
    print(DOCS / "og-image.png")


if __name__ == "__main__":
    main()
