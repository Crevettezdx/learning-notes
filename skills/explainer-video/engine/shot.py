# 抽帧预览：python3 shot.py 12 30.5 ...  → p_12.png p_30.5.png（在工作目录运行）
import os, sys, asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width': 1920, 'height': 1080})
        await pg.goto('file://' + os.path.abspath('index.html')); await pg.wait_for_timeout(300)
        for t in sys.argv[1:]:
            await pg.evaluate(f'seek({t})'); await pg.screenshot(path=f'p_{t}.png'); print(f'p_{t}.png')
        await b.close()
asyncio.run(main())
