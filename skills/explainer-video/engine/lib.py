# 讲解视频引擎：配音时间轴、动画元素、字幕和章节条
# 在工作目录写 narr.py（文案）和 scenes.py（画面），scenes.py 开头 from lib import *，由 build.py 运行
import json, re, html, os, subprocess, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
SCENES, TXT, WORDS, DUR, START, AOFF, END = [], {}, {}, {}, {}, {}, {}
SFX, CSS = [], []          # 音效时间点、动态生成的 @keyframes
TOTAL = [0.0]              # 用列表装，scenes.py 里 from lib import * 后也能读到最新值
_CODE_IDS = [r'(?<![\w"<>/=-])([a-z_]+:[^\s,()"<]+)']
_CODE_KWS = [r'\b(define|type|relations|or|and|from|with|def|return|if|else|const|let|function|import|SELECT|FROM|WHERE)\b']

# ---------- 时间轴 ----------
def _dur(p):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p]).strip())

def setup(lead=0.6, tail=None, tail_default=0.45):
    """读 narr.py、a_*.mp3、w_*.json，排出每个场景的起止时间。
    lead：场景开始到配音开始的空档；tail：配音结束后多停留的秒数，可按场景单独给，如 {'s8': 1.0}"""
    tail = tail or {}
    spec = importlib.util.spec_from_file_location('narr', 'narr.py')
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    SCENES[:] = m.SCENES
    t = 0.0
    for k, text in SCENES:
        TXT[k] = text; DUR[k] = _dur(f'a_{k}.mp3')
        ws = json.load(open(f'w_{k}.json')); pos = 0
        for w in ws:
            i = text.find(w['w'], pos)
            assert i >= 0, f'{k}: 配音里的词「{w["w"]}」在文案里找不到，检查 narr.py 和 w_{k}.json'
            w['i'] = i; pos = i + len(w['w'])
        WORDS[k] = ws; START[k] = t; AOFF[k] = t + lead
        END[k] = AOFF[k] + DUR[k] + tail.get(k, tail_default); t = END[k]
    TOTAL[0] = t

def C(k, sub, occ=1, d=0.0):
    """场景 k 的配音念到第 occ 次出现的 sub 时的绝对秒数，d 为偏移。画面元素都用它定时"""
    text = TXT[k]; idx = -1
    for _ in range(occ):
        idx = text.find(sub, idx + 1)
        assert idx >= 0, f'{k}: 文案里找不到第 {occ} 个「{sub}」'
    for w in WORDS[k]:
        if w['i'] + len(w['w']) > idx: return AOFF[k] + w['t'] + d
    raise ValueError(sub)

def sfx(name, at):
    """在 at 秒放音效：pop 弹出、swoosh 飞入、whoosh 转场、tick 打字、thud 盖章、ding 成功"""
    SFX.append((round(at, 3), name)); return at

# ---------- 动画和元素 ----------
def A(name, at, dur=0.5, fill='both', ease='cubic-bezier(.2,.8,.2,1)', it='1'):
    return f'{name} {dur}s {ease} {at:.3f}s {it} {fill}'

def el(x, y, w, h, inner, cls='', anims=(), style=''):
    """绝对定位元素。w/h 给 None 表示自适应"""
    a = f'animation:{",".join(anims)};' if anims else ''
    wh = (f'width:{w}px;' if w else '') + (f'height:{h}px;' if h else '')
    return f'<div class="a {cls}" style="left:{x}px;top:{y}px;{wh}{a}{style}">{inner}</div>'

def IN(at, kind='up', dur=0.5, s=None):
    """入场：up 上浮、fin 淡入、pop 弹出、fly 从 --dx/--dy 飞来、slideR/slideL 横滑、stamp 盖章。s 为音效名"""
    if s: sfx(s, at)
    return A(kind, at, dur)
def OUT(at, dur=0.35): return A('fout', at, dur, 'forwards')
def HON(at): return A('hlOn', at, 0.35, 'forwards')      # 高亮开（发光边框，颜色取 --hc）
def HOFF(at): return A('hlOff', at, 0.35, 'forwards')    # 高亮关
def FLASH(at): return A('flash', at, 0.9, 'none')        # 黄光闪一下，建议比配音提前 0.3s

ICON = {
 'search': '<circle cx="11" cy="11" r="7"/><path d="M21 21l-5-5"/>',
 'eye': '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
 'down': '<path d="M12 3v12M7 10l5 5 5-5M4 21h16"/>',
 'up': '<path d="M12 21V9M7 14l5-5 5 5M4 3h16"/>',
 'user': '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 4-6 8-6s8 2 8 6"/>',
 'group': '<circle cx="9" cy="8" r="3.2"/><circle cx="17" cy="9" r="2.6"/><path d="M2.5 20c0-3.5 3-5.5 6.5-5.5s6.5 2 6.5 5.5M15 14.6c3 0 6.5 1.6 6.5 5"/>',
 'robot': '<rect x="4" y="8" width="16" height="12" rx="3"/><path d="M12 8V4.5M9 13v.5M15 13v.5M9 17h6"/><circle cx="12" cy="3.5" r="1"/>',
 'space': '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
 'kb': '<ellipse cx="12" cy="5.5" rx="8" ry="3"/><path d="M4 5.5v13c0 1.7 3.6 3 8 3s8-1.3 8-3v-13M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>',
 'folder': '<path d="M3 6.5A1.5 1.5 0 0 1 4.5 5H9l2 2.5h8.5A1.5 1.5 0 0 1 21 9v9.5a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 18.5z"/>',
 'doc': '<path d="M6 2.5h8l5 5v14H6z"/><path d="M14 2.5v5h5M9 13h7M9 17h7"/>',
 'clock': '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
 'check': '<path d="M4 12.5l5 5L20 6.5"/>',
 'x': '<path d="M6 6l12 12M18 6L6 18"/>',
 'role': '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/>',
 'lock': '<rect x="4" y="10" width="16" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/>',
 'key': '<circle cx="7.5" cy="15.5" r="4"/><path d="M10.5 12.5L20 3M16 7l3 3"/>',
 'server': '<rect x="3" y="3" width="18" height="7" rx="2"/><rect x="3" y="14" width="18" height="7" rx="2"/><path d="M7 6.5h.01M7 17.5h.01"/>',
 'cloud': '<path d="M7 18a5 5 0 0 1-.5-10 6 6 0 0 1 11.5 2 4 4 0 0 1 0 8z"/>',
 'bolt': '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
 'gear': '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1"/>',
 'link': '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
 'chat': '<path d="M4 5h16v11H9l-5 4z"/>',
 'chart': '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
}
def ic(name, size, color='currentColor', sw=2):
    """线条图标，name 见 ICON，可自行往 ICON 里加 24x24 的 SVG 路径"""
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" '
            f'stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">{ICON[name]}</svg>')

# 霓虹配色：青、紫、琥珀、粉、蓝、黄绿、绿、红
CY, VI, AM, PK, BL, LI, GR, RD = '#22d3ee', '#a78bfa', '#fbbf24', '#f472b6', '#60a5fa', '#a3e635', '#4ade80', '#f87171'

def set_code_ids(regex):
    """改代码里标识符的高亮规则（正则需有一个分组）"""
    _CODE_IDS[0] = regex
def set_code_keywords(regex): _CODE_KWS[0] = regex

def code(line):
    """一行代码转成带语法高亮的 HTML：字符串黄、关键字紫、标识符青、# 注释灰、→ allow/true 绿"""
    s = html.escape(line, quote=False)
    m = re.search(r'(^|\s)(# .*)$', s)
    body, cm = (s[:m.start(2)], s[m.start(2):]) if m else (s, '')
    body = re.sub(r'("[^"]*")', r'<i class="k-s">\1</i>', body)
    body = re.sub(_CODE_KWS[0], r'<i class="k-k">\1</i>', body)
    body = re.sub(r'(→ allow|true)', r'<i class="k-ok">\1</i>', body)
    body = re.sub(_CODE_IDS[0], r'<i class="k-id">\1</i>', body)
    return body + (f'<i class="k-c">{cm}</i>' if cm else '')

def term(x, y, w, h, title, cls='', anims=()):
    """终端窗口外框（三个圆点 + 标题），里面的行用 cline 单独放"""
    head = f'<div class="th"><b></b><b></b><b></b><span>{title}</span></div>'
    return el(x, y, w, h, head, 'term ' + cls, anims)

def cline(x, y, text, at, size=22, typed=True, extra=(), cls=''):
    """一行代码，at 秒开始打字（带敲键音）。cls='add' 显示为新增行（绿色）"""
    sfx('tick', at)
    an = [A('fin', at, 0.15), A('type', at, max(0.35, len(text) * 0.022), 'both', f'steps({max(8, len(text))})')] if typed else [IN(at, 'fin', 0.3)]
    return el(x, y, None, None, code(text), 'cl mono ' + cls, an + list(extra), f'font-size:{size}px')

def title(k, text, at=None, y=128):
    """场景大标题，居中，默认场景开始 0.25s 后上浮"""
    at = START[k] + 0.25 if at is None else at
    return el(0, y, 1920, None, text, 'title', [IN(at, 'up', 0.55)])

def path(d, cls, at, dur=0.6, L=600, extra=()):
    """SVG 连线，at 秒开始描线。L 要不小于路径总长。cls：tl 灰线、arrow 黄绿发光箭头"""
    an = ','.join([A('draw', at, dur)] + list(extra))
    return f'<path d="{d}" class="{cls}" style="stroke-dasharray:{L};stroke-dashoffset:{L};animation:{an}"/>'

def move(name, pts, ts, size=28, cls='dot', hold=0.6):
    """一个元素按时间点 ts 依次移动到 pts（中心坐标），到终点后停 hold 秒再淡出。默认是发光的黄点"""
    t0 = ts[0]; tot = ts[-1] - t0
    kf = ' '.join(f'{(tt - t0) / tot * 100:.1f}%{{transform:translate({x - size / 2}px,{y - size / 2}px)}}' for (x, y), tt in zip(pts, ts))
    CSS.append(f'@keyframes {name}{{{kf}}}')
    return el(0, 0, size, size, '', cls, [A(name, t0, tot, 'both', 'linear'), IN(t0, 'fin', 0.15), OUT(ts[-1] + hold, 0.3)])

def scene(k, body, svg='', k_end=None):
    """把一段画面包成场景：START[k] 转场进入（带 whoosh），END[k_end or k] 前淡出。
    多个配音场景共用一个舞台时，k_end 填最后一个场景"""
    a, b = START[k], END[k_end or k]
    first = k == SCENES[0][0]
    an = [A('fin', 0, 0.01)] if first else [A('sceneIn', a - 0.05, 0.5)]
    if not first: sfx('whoosh', a)
    an.append(OUT(b - 0.3, 0.35))
    sv = f'<svg class="ov" viewBox="0 0 1920 1080">{svg}</svg>' if svg else ''
    return f'<div class="scene" style="animation:{",".join(an)}">{sv}{body}</div>'

# ---------- 字幕和输出 ----------
def _ts(x):
    h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60
    return f'{h:02d}:{m:02d}:{int(s):02d},{int(round((s % 1) * 1000)) % 1000:03d}'

def _captions(keywords, ok_words, cap_max):
    def emph(s):
        if ok_words: s = re.sub('|'.join(map(re.escape, ok_words)), lambda m: f'<em class="ok">{m.group(0)}</em>', s)
        if keywords: s = re.sub('|'.join(map(re.escape, sorted(keywords, key=len, reverse=True))), lambda m: f'<em>{m.group(0)}</em>', s)
        return s
    caps, srt = [], []
    for k, text in SCENES:
        chunks = []
        for p in re.findall(r'[^。？！]*[。？！]?', text):          # 先按句号断句
            if not p: continue
            if len(p) <= cap_max: chunks.append(p); continue
            cur = ''
            for q in re.findall(r'[^，；]*[，；]?', p):         # 太长再按逗号拆
                if cur and len(cur) + len(q) > cap_max: chunks.append(cur); cur = ''
                cur += q
            if cur: chunks.append(cur)
        merged = []                                                 # 三个字以内的碎句并到前一条
        for c in chunks:
            if merged and len(merged[-1].rstrip('，。；：？！')) <= 3: merged[-1] += c
            else: merged.append(c)
        if len(merged) > 1 and len(merged[-1].rstrip('，。；：？！')) <= 3: merged[-2] += merged.pop()
        pos = 0; spans = []
        for c in merged:
            i = text.find(c, pos); pos = i + len(c); spans.append((i, c))
        at = lambda i: next(AOFF[k] + w['t'] for w in WORDS[k] if w['i'] + len(w['w']) > i)
        for j, (i, c) in enumerate(spans):
            t0 = at(i); t1 = at(spans[j + 1][0]) if j + 1 < len(spans) else AOFF[k] + DUR[k] + 0.25
            disp = c.rstrip('，。；：！')
            caps.append({'s': round(t0 - 0.05, 3), 'e': round(t1 - 0.05, 3), 'h': emph(html.escape(disp, quote=False))})
            srt.append((t0, t1, disp))
    return caps, srt

def build(scenes_html, chapters=(), label='', keywords=(), ok_words=(), cap_max=22, extra_css='', srt_name='subtitles.srt'):
    """输出 index.html、timeline.json、字幕 srt。
    chapters：顶部章节条 [(名称, 起始场景, 结束场景), ...]，不需要就留空
    keywords：字幕里标青色的词；ok_words：标绿色的词；cap_max：每条字幕最多字数"""
    caps, srt = _captions(keywords, ok_words, cap_max)
    open(srt_name, 'w').write('\n'.join(f'{i + 1}\n{_ts(a)} --> {_ts(b)}\n{t}\n' for i, (a, b, t) in enumerate(srt)))
    chap = [{'n': n, 's': START[a], 'e': END[b]} for n, a, b in chapters]
    data = {'caps': caps, 'chap': chap, 'total': TOTAL[0]}
    page = open(os.path.join(HERE, 'tpl.html')).read()
    page = (page.replace('/*CSS*/', '\n'.join(CSS) + extra_css).replace('/*LABEL*/', html.escape(label))
                .replace('/*SCENES*/', ''.join(scenes_html)).replace('/*DATA*/', json.dumps(data, ensure_ascii=False)))
    open('index.html', 'w').write(page)
    json.dump({'total': TOTAL[0], 'aoff': AOFF, 'sfx': sorted(SFX)}, open('timeline.json', 'w'), ensure_ascii=False, indent=0)
    print(f'总时长 {TOTAL[0]:.1f}s，字幕 {len(caps)} 条，音效 {len(SFX)} 个')
    for k, _ in SCENES: print(f'  {k}: {START[k]:6.2f} → {END[k]:6.2f}')
