# 按 narr.py 生成配音 a_<场景>.mp3 和逐词时间 w_<场景>.json（在工作目录运行）
# narr.py 里可选写 VOICE、RATE；只重做某几个场景：python3 tts.py s3 s8
import asyncio, json, sys, importlib.util
import edge_tts
spec = importlib.util.spec_from_file_location('narr', 'narr.py')
narr = importlib.util.module_from_spec(spec); spec.loader.exec_module(narr)
VOICE = getattr(narr, 'VOICE', 'zh-CN-YunxiNeural')
RATE = getattr(narr, 'RATE', '+8%')

async def one(k, text):
    c = edge_tts.Communicate(text, VOICE, rate=RATE, boundary='WordBoundary')
    words = []
    with open(f'a_{k}.mp3', 'wb') as f:
        async for ch in c.stream():
            if ch['type'] == 'audio': f.write(ch['data'])
            elif ch['type'] == 'WordBoundary':   # offset/duration 单位是 100 纳秒
                words.append({'t': ch['offset'] / 1e7, 'd': ch['duration'] / 1e7, 'w': ch['text']})
    json.dump(words, open(f'w_{k}.json', 'w'), ensure_ascii=False)
    print(k, len(words), '个词')

async def main():
    only = set(sys.argv[1:])
    for k, t in narr.SCENES:
        if not only or k in only: await one(k, t)
asyncio.run(main())
