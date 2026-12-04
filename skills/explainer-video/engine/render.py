# 逐帧 seek 截图并编码成无声视频 video.mp4（在工作目录运行）
# 用法：python3 render.py [并行数，默认 4]。帧按区间分给多个页面同时截，最后无损拼接
import os, sys, json, asyncio, subprocess
from playwright.async_api import async_playwright
FPS = 30
W = int(sys.argv[1]) if len(sys.argv) > 1 else 4
N = int(json.load(open('timeline.json'))['total'] * FPS) + 1
URL = 'file://' + os.path.abspath('index.html')

async def worker(b, w, a, z):
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'mjpeg', '-i', '-',
                           '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', f'seg_{w}.mp4'], stdin=subprocess.PIPE)
    pg = await b.new_page(viewport={'width': 1920, 'height': 1080})
    await pg.goto(URL); await pg.wait_for_timeout(500)
    for i in range(a, z):
        await pg.evaluate(f'seek({i / FPS})')
        ff.stdin.write(await pg.screenshot(type='jpeg', quality=93))
        if (i - a) % 300 == 0: print(f'[{w}] {i - a}/{z - a}', flush=True)
    ff.stdin.close(); await asyncio.to_thread(ff.wait)

async def main():
    step = -(-N // W)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        await asyncio.gather(*(worker(b, w, w * step, min(N, (w + 1) * step)) for w in range(W) if w * step < N))
        await b.close()
    segs = [f'seg_{w}.mp4' for w in range(W) if w * step < N]
    open('segs.txt', 'w').write(''.join(f"file '{s}'\n" for s in segs))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', 'segs.txt', '-c', 'copy', 'video.mp4'], check=True)
    for s in segs: os.remove(s)
    print('完成', N, '帧 → video.mp4')
asyncio.run(main())
