"""Gera prints do painel: ranking de MG, detalhe de um município, Brasil e metodologia."""

import asyncio
import sys

from playwright.async_api import async_playwright

PAGES = [
    ("01-ranking-mg.png", "#uf=MG", False),
    ("02-detalhe-montes-claros.png", "#uf=MG&m=3143302", False),
    ("03-brasil-belo-horizonte.png", "#uf=BR&m=3106200", False),
    ("04-metodologia.png", "metodologia.html", True),
]


async def main(base: str, out: str) -> None:
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1366, "height": 1100})
        for name, path, full in PAGES:
            await page.goto("about:blank")
            await page.goto(base + path, wait_until="networkidle")
            await page.wait_for_timeout(2500)
            await page.screenshot(path=f"{out}/{name}", full_page=full)
            print(f"{out}/{name}")
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], sys.argv[2]))
