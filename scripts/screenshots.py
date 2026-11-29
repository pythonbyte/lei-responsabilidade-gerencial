"""Gera prints do painel: ranking de MG, detalhe, Brasil com mapa, dropdown e metodologia."""

import asyncio
import sys

from playwright.async_api import async_playwright

PAGES = [
    ("01-ranking-mg.png", "#uf=MG", "MG"),
    ("02-detalhe-montes-claros.png", "#uf=MG&m=3143302", "MG"),
    ("03-brasil-belo-horizonte.png", "#uf=BR&m=3106200", "BR"),
    ("04-metodologia.png", "metodologia.html", None),
]


async def main(base: str, out: str) -> None:
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1366, "height": 1100})
        for name, path, uf in PAGES:
            await page.goto("about:blank")
            await page.goto(base + path, wait_until="networkidle")
            if uf:
                await page.wait_for_selector(f"#map[data-uf='{uf}']", timeout=60000)
            await page.wait_for_timeout(1500)
            await page.screenshot(path=f"{out}/{name}", full_page=uf is None)
            print(f"{out}/{name}")
        # dropdown "Recorte" aberto (como lista, já que o select nativo não aparece em headless)
        await page.goto("about:blank")
        await page.goto(base + "#uf=MG", wait_until="networkidle")
        await page.wait_for_selector("#map[data-uf='MG']")
        await page.eval_on_selector("#uf", "el => { el.size = 14; el.style.height = 'auto'; }")
        await page.screenshot(path=f"{out}/05-dropdown-recorte.png", clip={"x": 0, "y": 0, "width": 1366, "height": 560})
        print(f"{out}/05-dropdown-recorte.png")
        # início com o topo e o ranking (filtros logo acima da tabela)
        await page.set_viewport_size({"width": 1366, "height": 1400})
        await page.goto("about:blank")
        await page.goto(base, wait_until="networkidle")
        await page.wait_for_selector("#map[data-uf='BR']", timeout=60000)
        await page.wait_for_timeout(1500)
        await page.screenshot(path=f"{out}/00-inicio-brasil.png")
        await page.locator("header.top").screenshot(path=f"{out}/07-cabecalho.png")
        print(f"{out}/00-inicio-brasil.png\n{out}/07-cabecalho.png")
        mobile = await browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        await mobile.goto(base, wait_until="networkidle")
        await mobile.wait_for_selector("#map[data-uf='BR']", timeout=60000)
        await mobile.wait_for_timeout(1500)
        await mobile.screenshot(path=f"{out}/08-mobile-inicio.png", full_page=True)
        print(f"{out}/08-mobile-inicio.png")
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], sys.argv[2]))
