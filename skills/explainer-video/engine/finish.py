# 合成音效、混音、和 video.mp4 合成成片（在工作目录运行）
# 用法：python3 finish.py 输出.mp4 [音效音量，默认 0.32] [背景音乐文件 音量，可选]
# 例：python3 finish.py ~/Desktop/讲解.mp4 0.32 bgm.mp3 0.08
import json, math, random, wave, array, subprocess, sys, shutil, os
OUT = sys.argv[1]
FXV = float(sys.argv[2]) if len(sys.argv) > 2 else 0.32
BGM = sys.argv[3] if len(sys.argv) > 3 else None
BGV = float(sys.argv[4]) if len(sys.argv) > 4 else 0.08
SR = 44100
tl = json.load(open('timeline.json'))

# ---- 1. 用纯 Python 合成音效轨 sfx.wav ----
random.seed(7)
def gen(name):
    out = []
    if name == 'pop':      # 音高下滑的短促“啵”
        for n in range(int(.14 * SR)):
            t = n / SR; out.append(.55 * math.sin(2 * math.pi * (500 + 900 * math.exp(-t * 35)) * t) * math.exp(-t * 28))
    elif name == 'tick':   # 键盘敲击
        for n in range(int(.03 * SR)):
            t = n / SR; out.append(.25 * (random.uniform(-1, 1) * .6 + math.sin(2 * math.pi * 2400 * t)) * math.exp(-t * 180))
    elif name == 'thud':   # 盖章
        for n in range(int(.4 * SR)):
            t = n / SR; out.append(.9 * math.sin(2 * math.pi * (70 + 140 * math.exp(-t * 25)) * t) * math.exp(-t * 10) + .25 * random.uniform(-1, 1) * math.exp(-t * 60))
    elif name == 'ding':   # 成功提示音（两个音）
        for n in range(int(1.3 * SR)):
            t = n / SR; e = min(1, t * 200)
            out.append(e * (.42 * math.sin(2 * math.pi * 1046.5 * t) * math.exp(-t * 3.5) + .32 * math.sin(2 * math.pi * 1568 * t) * math.exp(-t * 4.5) * (t > .09)))
    elif name in ('whoosh', 'swoosh'):  # 带通噪声，whoosh 转场用、swoosh 飞入用
        d = .45 if name == 'whoosh' else .28; lp = lp2 = 0.0
        for n in range(int(d * SR)):
            t = n / SR; x = t / d; env = math.sin(math.pi * x) ** 2
            a = .05 + .35 * x; lp += a * (random.uniform(-1, 1) - lp); lp2 += .5 * (lp - lp2)
            out.append((.5 if name == 'whoosh' else .4) * env * (lp - lp2) * 3)
    else: raise ValueError('未知音效 ' + name)
    return out
buf = array.array('f', [0.0]) * int((tl['total'] + 2) * SR)
cache, last = {}, {}
for at, name in tl['sfx']:
    if name == 'tick' and at - last.get('tick', -9) < .08: continue   # 连续打字只响一次
    last[name] = at
    s = cache.setdefault(name, gen(name)); i0 = int(at * SR)
    for j, v in enumerate(s):
        if i0 + j < len(buf): buf[i0 + j] += v
w = wave.open('sfx.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
w.writeframes(array.array('h', (max(-32767, min(32767, int(v * 32767))) for v in buf)).tobytes()); w.close()

# ---- 2. 配音按 aoff 延时后叠在一起，再叠音效（和背景音乐） ----
ks = list(tl['aoff'])
args = ['ffmpeg', '-y', '-loglevel', 'error']
for k in ks: args += ['-i', f'a_{k}.mp3']
args += ['-i', 'sfx.wav']
f = ''.join(f'[{i}:a]aresample={SR},aformat=channel_layouts=mono,adelay={int(tl["aoff"][k] * 1000)}:all=1[n{i}];' for i, k in enumerate(ks))
f += ''.join(f'[n{i}]' for i in range(len(ks))) + f'amix=inputs={len(ks)}:normalize=0[nar];'
f += f'[{len(ks)}:a]volume={FXV}[fx];'
mixin, n = '[nar][fx]', 2
if BGM:
    args += ['-stream_loop', '-1', '-i', BGM]
    f += f'[{len(ks) + 1}:a]aresample={SR},aformat=channel_layouts=mono,volume={BGV},afade=t=out:st={tl["total"] - 2.5:.2f}:d=2.5[bg];'
    mixin += '[bg]'; n = 3
f += f'{mixin}amix=inputs={n}:normalize=0,alimiter=limit=0.95,apad[out]'
args += ['-filter_complex', f, '-map', '[out]', '-t', f'{tl["total"]:.3f}', '-ac', '2', '-c:a', 'pcm_s16le', 'mix.wav']
subprocess.run(args, check=True)

# ---- 3. 合成成片，响度统一到 -16 LUFS ----
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', 'video.mp4', '-i', 'mix.wav', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-ar', '48000',
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', OUT], check=True)
if os.path.exists('subtitles.srt'): shutil.copy('subtitles.srt', os.path.splitext(OUT)[0] + '.srt')
print('成片：', OUT)
