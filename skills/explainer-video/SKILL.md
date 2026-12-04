---
name: explainer-video
description: 把一段技术内容（方案、幻灯片的某几页、一个流程或机制）做成 1 到 3 分钟的讲解视频 MP4。风格是深色背景、大字动效、节奏快、穿插少量代码和终端、几个程序合成的音效，配 edge-tts 中文配音和字幕，画面元素按配音逐词出现。用户说"做个讲解视频""把这页做成视频""生成视频讲解""Vibe Coding 风格的视频"时使用。
---

# 讲解视频

做法：每个场景的配音由 edge-tts 生成，同时拿到每个词的时间。画面是一张 HTML，所有 CSS 动画都按"配音念到某个词"的绝对时间排好。渲染时 Playwright 逐帧跳到对应时间截图，ffmpeg 编码，再混入配音和音效。预览和成片用的是同一套跳帧逻辑，抽帧看到的就是成片的样子。

下文 `$E` 指 `~/.claude/skills/explainer-video/engine`，示例在 `~/.claude/skills/explainer-video/examples/permission`（权限模型讲解，126 秒，10 个场景，已经做成过成片，可以直接当模板）。

## 一、动手前和用户确认

逐项问清楚，用户说不清的给推荐项：

1. 讲哪些内容，给谁看，最想让观众记住的两三点是什么。
2. 风格：默认就是本 skill 的风格，用一句话描述给用户确认。
3. 配音：默认 `zh-CN-YunxiNeural`，语速 `+8%`。备选 `zh-CN-XiaoxiaoNeural`（女声）、`zh-CN-YunyangNeural`（播音腔）。用户拿不准就各生成一句样音让他们听。告诉用户 edge-tts 会把文案发到微软的在线服务。
4. 代码出现多少：默认少量，只在能说明机制的地方放一两行。
5. 用途：单独 MP4，还是要嵌进幻灯片。
6. 时长：默认 2 分钟左右，配音约 450 到 550 字。

然后写**分镜表**给用户确认：每行一个场景，写配音文案和画面要点。文案确认后才生成配音，画面改动不影响配音。

## 二、工作目录和命令

工作目录不要放 `/tmp`（会被系统清理），建议 `~/.explainer-video/<视频名>/`。从示例复制模板：

```bash
mkdir -p ~/.explainer-video/<视频名> && cd ~/.explainer-video/<视频名>
cp ~/.claude/skills/explainer-video/examples/permission/{narr.py,scenes.py} .
```

以下命令都在工作目录里运行：

| 步骤 | 命令 | 说明 |
|---|---|---|
| 1 配音 | `python3 $E/tts.py` | 生成 `a_<场景>.mp3` 和逐词时间 `w_<场景>.json`。只重做几段：`python3 $E/tts.py s3 s8` |
| 2 生成画面 | `python3 $E/build.py` | 运行 scenes.py，输出 index.html、timeline.json、subtitles.srt，并打印每个场景的起止秒数 |
| 3 抽帧预览 | `python3 $E/shot.py 12 30.5 …` | 生成 `p_<秒>.png`，用 Read 看图 |
| 4 渲染 | `python3 $E/render.py 4` | 4 路并行逐帧截图，生成无声的 video.mp4。2 分钟视频约 75 秒 |
| 5 成片 | `python3 $E/finish.py 输出.mp4` | 合成音效、混音、响度统一到 -16 LUFS，同时输出同名 .srt。加背景音乐：`finish.py 输出.mp4 0.32 bgm.mp3 0.08`（音效音量、音乐文件、音乐音量） |

依赖：`pip install edge-tts playwright && playwright install chromium`，以及 ffmpeg、ffprobe。不需要 numpy。

## 三、写文案 narr.py

```python
VOICE = 'zh-CN-YunxiNeural'
RATE = '+8%'
SCENES = [
 ('s1', '张三能不能打开这份报销制度？我们用两分钟，看权限系统怎么算出答案。'),
 ('s2', '先看最小的单位：权限点。一个权限点就是一个动作，比如检索、查看、导出。'),
 ...
]
```

- 一个场景讲一件事。开场用一个具体的问题，结尾用"记住三句话"这类总结。
- 概念介绍每个场景 6 到 12 秒；核心机制（示例里的"推导"）放慢讲，可以给 20 秒以上，并拆成编号步骤（"第一步通过""第二步通过"）。
- 用口语短句，多用逗号。字幕先按句号切，超过 22 个字再按逗号切。
- 画面上要跟着出现的词，必须在文案里原样出现，因为画面定时就是靠在文案里找这个词。
- 文案里的英文、文件名写成画面上一样的写法。build 报"配音里的词在文案里找不到"时，多半是全角半角符号不一致。
- 写完按 /no-wenyan 的要求检查一遍。

## 四、写画面 scenes.py

结构：`setup()` 排时间轴，每个场景拼一段 HTML，`S.append(scene(...))`，最后 `build(...)`。画布 1920×1080，元素全部绝对定位。

```python
from lib import *
setup(lead=0.6, tail={'s8': 1.0, 's10': 2.6})   # 配音前空 0.6 秒；配音后默认停 0.45 秒，可按场景加长
S = []

k = 's2'; b = ''
b += title(k, '<span style="color:#22d3ee">权限点</span> = 一个动作', C(k, '权限点'))
b += el(370, 380, 340, 300, f'{ic("search", 96, CY)}<div class="kl">检索</div>', 'card key',
        [IN(C(k, '检索'), 'pop', 0.5, 'pop')], f'--hc:{CY}')
S.append(scene(k, b))

build(S, chapters=[('权限点', 's2', 's2'), ...], label='03 · 权限模型',
      keywords=['权限点', '角色'], ok_words=['允许', '通过'])
```

常用函数（详细说明见 `$E/lib.py` 里的注释）：

| 函数 | 作用 |
|---|---|
| `C(k, '词', occ=1, d=0)` | 场景 k 的配音念到第 occ 个"词"的绝对秒数，d 是偏移。所有出现时间都用它 |
| `START[k]` `END[k]` | 场景起止秒数，用于标题、固定元素 |
| `el(x, y, w, h, inner, cls, anims, style)` | 放一个元素。w、h 给 None 表示按内容自适应 |
| `IN(at, kind, dur, s)` | 入场动画：`up` `fin` `pop` `fly` `slideR` `slideL` `stamp`。s 是音效名 |
| `OUT(at)` `HON(at)` `HOFF(at)` `FLASH(at)` | 淡出；高亮开、关（颜色取元素的 `--hc`）；黄光闪一下 |
| `title(k, html, at)` | 场景标题，居中大字 |
| `term(...)` + `cline(x, y, 代码, at)` | 终端外框，和逐字打出的代码行（自动带敲键音、语法高亮） |
| `path(d, cls, at, dur, L)` | SVG 连线描出来，放进 scene 的 svg 参数。L 要不小于线的长度 |
| `move(name, 点列表, 时间列表)` | 发光点沿几个点依次移动，用来表示"沿着层级往上找"这类过程 |
| `ic(name, size, color)` | 线条图标，图标名见 lib.py 的 ICON，可以自己加 |
| `scene(k, body, svg, k_end)` | 包成场景，自带转场音效和淡出。几个配音场景共用一个画面时，k_end 填最后一个 |
| `sfx(name, at)` | 单独放音效：`pop` `swoosh` `whoosh` `tick` `thud` `ding` |
| `build(S, chapters, label, keywords, ok_words, extra_css)` | 输出页面和字幕。chapters 是顶部章节条，keywords 在字幕里标青色，ok_words 标绿色 |

颜色常量：`CY` 青、`VI` 紫、`AM` 琥珀、`PK` 粉、`BL` 蓝、`LI` 黄绿、`GR` 绿、`RD` 红。现成的组件样式（卡片、标签、终端、盖章、检查行等）列在 `references/style.md`，需要新样式用 `build(extra_css=...)` 加。

定时规则：

- 念到哪个词，对应元素就在那时出现。不要让一个场景的元素在开头全部出来。
- 高亮用 HON 开、HOFF 关，成对写。FLASH 比配音提前 0.3 秒，看起来才是同步的。
- 一个场景放 3 到 6 个音效就够，不要每个元素都响。
- 讲连续过程的几个场景（示例的 s7 分配、s8 推导、s9 再举一例）共用一个画面：元素都写在第一个场景里，`scene('s7', b, sv, 's9')`，靠 OUT 和后面的 IN 替换局部内容，观众能看出前后是同一套东西。

## 五、检查和交付

1. build 之后按打印的起止秒数抽帧。每个场景至少看两帧：元素全部出现后一刻、场景结束前一刻。核心机制场景的每个关键动作都看。检查这几件事：元素有没有重叠或超出画面，有没有和底部字幕重叠（y 大于 920 的区域），字幕和画面说的是不是同一件事，高亮是不是在该亮的时候亮。
2. 渲染并合成后，用 `ffmpeg -ss <秒> -i 成片.mp4 -frames:v 1 x.jpg` 从成片里再抽三到五帧看。
3. 向用户报告：文件路径、时长、分辨率、大小，场景顺序，检查了哪些帧。整体的流畅度没法通过抽帧确认，要说明需要用户自己播放看。
4. 告诉用户工作目录的位置：改文案从第 1 步重跑，只改画面从第 2 步重跑。

风格细节、组件清单、做示例时踩过的问题见 `references/style.md`。
