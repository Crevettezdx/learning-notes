# 示例：权限模型讲解视频的画面（配合同目录 narr.py）
# 1920x1080 画布，所有元素绝对定位；出现时间全部用 C(场景, 配音里的词) 取，保证音画同步
from lib import *

setup(lead=0.6, tail={'s3': 0.6, 's6': 0.6, 's7': 0.8, 's8': 1.0, 's9': 1.2, 's10': 2.6})
set_code_ids(r'(?<![\w"])((?:space|kb|doc|folder|group|user|ra1)[\w:\-\*#@./]*)')

PTS = [('检索', 'kb.retrieve', 'search', CY), ('查看', 'kb.view', 'eye', VI), ('导出', 'kb.export', 'down', AM)]
S = []  # 各场景的 html

# ---------- s1 开场 ----------
k = 's1'; b = ''
b += term(410, 190, 1100, 210, 'authz — zsh', anims=[IN(START[k] + 0.15, 'up')])
b += el(450, 262, None, None, '<i class="k-ok">$</i>', 'mono', [IN(0.3, 'fin', 0.1)], 'font-size:34px')
b += cline(490, 262, 'check user:zhangsan  kb.view  doc:报销制度.pdf', 0.35, 34)
b += el(450, 322, None, None, '<span class="mono" style="color:#7d86a8">→</span>', '', [IN(C(k, '打开'), 'fin', 0.2)], 'font-size:34px')
b += el(500, 300, None, None, '<div class="pulse" style="animation:' + A('pulse', 0, 0.9, 'none', 'ease-in-out', 'infinite') + '">?</div>',
        'qmark', [IN(C(k, '打开'), 'pop', 0.5, 'pop')])
b += el(0, 470, 1920, None, '<span style="color:#f472b6">张三</span> 能不能打开', 'hero', [IN(C(k, '张三'), 'pop', 0.55, 'pop')])
b += el(0, 610, 1920, None, '这份 <span style="color:#60a5fa">报销制度</span>？', 'hero', [IN(C(k, '这份'), 'pop', 0.55, 'pop')])
b += el(0, 790, 1920, None, f'<span class="pill big">{ic("clock", 34, LI)} 2 分钟 · 看懂权限模型</span>', 'center', [IN(C(k, '两分钟'), 'up')])
S.append(scene(k, b))

# ---------- s2 权限点 ----------
k = 's2'; b = ''
b += el(0, 128, 1920, None, '<span class="eyebrow">permission point</span>', 'center', [IN(START[k] + 0.2, 'fin')])
b += title(k, '<span style="color:#22d3ee">权限点</span> = 一个动作', C(k, '权限点'), 170)
BLK = []
for i, (lab, pid, icn, col) in enumerate(PTS):
    x = 370 + i * 420; y = 380; BLK.append((x + 170, y + 150))
    inner = (f'<div class="glowbg" style="background:{col}"></div>{ic(icn, 96, col, 1.8)}'
             f'<div class="kl">{lab}</div><div class="mono kid" style="color:{col}">{pid}</div>')
    b += el(x, y, 340, 300, inner, 'card key', [IN(C(k, lab), 'pop', 0.5, 'pop')], f'--hc:{col};border-color:{col}55')
S.append(scene(k, b))

# ---------- s3 角色 ----------
k = 's3'; b = ''
b += title(k, '<span style="color:#22d3ee">角色</span> = 一组权限点', C(k, '角色'))
def chip(x, y, i, anims, w=180, h=76, size=30, extra=''):
    lab, pid, icn, col = PTS[i]
    return el(x, y, w, h, f'{ic(icn, size, col)}<span>{lab}</span>', 'chip', anims, f'--hc:{col};border-color:{col};background:{col}22;font-size:{size}px;{extra}')
def role_card(x, y, w, name, en, at, dashed=False):
    return el(x, y, w, 260, f'<div class="rh">{ic("role", 40, "#e8ecf8")}<b>{name}</b><span class="mono">{en}</span></div>',
              'card role' + (' dashed' if dashed else ''), [IN(at, 'up', 0.5, 'pop')])
t_r = C(k, '读者'); b += role_card(150, 280, 640, '读者', 'reader', t_r)
for i in range(3):
    cx, cy = 180 + i * 200, 410
    dx, dy = BLK[i][0] - (cx + 90), BLK[i][1] - (cy + 38)
    at = C(k, PTS[i][0], 1, 0.0) if i else C(k, '检索', 1)
    b += chip(cx, cy, i, [IN(at, 'fly', 0.6, 'swoosh')], extra=f'--dx:{dx}px;--dy:{dy}px;--s0:1.8')
t_q = C(k, '问答用户'); b += role_card(830, 280, 380, '问答用户', 'qa', t_q)
b += chip(930, 410, 0, [IN(C(k, '只有检索', 1, 0.2), 'fly', 0.5, 'swoosh')], extra='--dx:0px;--dy:-80px;--s0:1.3')
t_n = C(k, '新增角色'); t_z = C(k, '换一种组合')
b += el(1250, 280, 520, 260, '', 'card role dashed', [IN(t_n, 'up', 0.5, 'pop')])
b += el(1280, 300, None, None, f'{ic("role", 40, "#7d86a8")}<b style="color:#7d86a8">新角色？</b>', 'rh', [IN(t_n, 'fin', 0.3), OUT(t_z + 0.3)])
b += el(1280, 300, None, None, f'{ic("role", 40, "#e8ecf8")}<b>审计员</b><span class="mono">auditor</span>', 'rh', [IN(t_z + 0.3, 'fin', 0.3)])
b += chip(1420, 410, 1, [IN(t_z, 'fly', 0.5, 'swoosh')], extra='--dx:-500px;--dy:0px;--s0:1')
b += term(300, 600, 1320, 250, '角色定义 · JSON 数据（平台管理员维护，经管理接口配置）', anims=[IN(t_r, 'up')])
b += cline(340, 660, '# 角色 = 权限点的集合', t_r + 0.2, 25)
b += cline(340, 704, '{"role": "reader", "points": ["kb.retrieve", "kb.view", "kb.export"]}', t_r + 0.6, 25)
b += cline(340, 748, '{"role": "qa",     "points": ["kb.retrieve"]}', t_q + 0.2, 25)
b += cline(340, 792, '{"role": "auditor", "points": ["kb.view"]}   # 新增角色：只改数据', t_z + 0.3, 25)
b += el(1330, 770, None, None, '不用改代码 · 不用发版', 'stampchip', [IN(C(k, '不用改代码'), 'stamp', 0.45, 'thud')])
S.append(scene(k, b))

# ---------- s4 资源 ----------
k = 's4'; b = ''; sv = ''
b += title(k, '<span style="color:#22d3ee">资源</span>分层：上级授权向下继承', START[k] + 0.25)
TREE = [('space', '知识空间 · space', '财务空间'), ('kb', '知识库 · kb', '财务库'), ('folder', '文件夹 · folder', '报销制度/'), ('doc', '文档 · doc', '报销制度.pdf')]
WORD4 = ['知识空间', '知识库', '文件夹', '文档']
def node(x, y, w, h, i, anims, big=True, extra=''):
    icn, typ, name = TREE[i]
    s = 64 if big else 52
    inner = (f'<div class="ib" style="width:{s}px;height:{s}px">{ic(icn, s * 0.6, BL)}</div>'
             f'<div><div class="mono nt">{typ}</div><div class="nn" style="font-size:{40 if big else 30}px">{name}</div></div>')
    return el(x, y, w, h, inner, 'card node', anims, f'--hc:{BL};{extra}')
for i in range(4):
    x, y = 360 + 90 * i, 250 + 145 * i; at = C(k, WORD4[i])
    b += node(x, y, 660, 100, i, [IN(at, 'slideR', 0.5, 'pop')])
    if i:
        px, py = 360 + 90 * (i - 1) + 44, 250 + 145 * (i - 1) + 100
        sv += path(f'M{px} {py} V{y + 50} H{x}', 'tl', at - 0.1, 0.4, 260)
t_g = C(k, '授给上级')
b += el(1050, 278, None, 44, '授权：财务部 · 读者', 'tag lime', [IN(t_g, 'pop', 0.45, 'pop')])
t_d = C(k, '下级')
for i in (1, 2, 3):
    b += el(360 + 90 * i + 690, 250 + 145 * i + 28, None, 44, f'{ic("check", 22, LI)} 继承', 'tag ghost', [IN(t_d + 0.25 * i, 'pop', 0.4, 'pop')])
sv += path('M1540 300 V770 M1516 744 L1540 772 L1564 744', 'arrow', t_d, 1.0, 560)
b += el(1590, 470, None, None, '继<br>承', 'vert', [IN(t_d + 0.3, 'fin')])
S.append(scene(k, b, sv))

# ---------- s5 主体 ----------
k = 's5'; b = ''
b += title(k, '<span style="color:#22d3ee">主体</span>：可以被授权的一方', START[k] + 0.25)
for i, (icn, typ, ex, pid, w) in enumerate([('user', '用户', '张三', 'user:zhangsan', '用户'), ('group', '组', '财务部', 'group:finance', '组'),
                                          ('robot', 'Agent', '财务助手', 'agent:ext:oa/finance', 'Agent')]):
    inner = f'{ic(icn, 130, PK, 1.6)}<div class="st">{typ}</div><div class="se">例：{ex}</div><div class="mono sid">{pid}</div>'
    b += el(270 + i * 480, 290, 420, 440, inner, 'card subj', [IN(C(k, w), 'pop', 0.5, 'pop')])
S.append(scene(k, b))

# ---------- s6 授权 ----------
k = 's6'; b = ''
b += title(k, '<span style="color:#a3e635">授权</span> = 主体 + 角色 + 资源', START[k] + 0.25)
t_x = C(k, '比如')
mini = ''.join(f'<span class="mchip" style="border-color:{c};color:{c}">{l}</span>' for l, _, _, c in PTS)
cards6 = [('主体', f'{ic("group", 64, PK)}<b>财务部</b>', '主体', PK),
          ('角色', f'<div><b>读者</b><div class="mrow">{mini}</div></div>', '角色', '#e8ecf8'),
          ('资源', f'{ic("space", 64, BL)}<b>财务空间</b>', '资源', BL)]
for i, (lab, inner, w, col) in enumerate(cards6):
    b += el(200 + i * 560, 320, 400, 240, f'<div class="mono ctag" style="color:{col}">{lab}</div><div class="cbody">{inner}</div>',
            'card g6', [IN(C(k, w), 'pop', 0.5, 'pop'), OUT(t_x - 0.1, 0.3)])
    if i < 2: b += el(600 + i * 560, 380, 160, None, '+', 'plus', [IN(C(k, w) + 0.2, 'fin'), OUT(t_x - 0.1, 0.3)])
b += el(360, 300, 1200, 260, '<div class="mono gl">一条授权 · role_assignment:ra1</div>', 'card grant', [IN(t_x + 0.15, 'pop', 0.5, 'thud'), FLASH(t_x + 0.4)], f'--hc:{LI}')
for i, (lab, val, col, w) in enumerate([('主体', '财务部', PK, '财务部'), ('角色', '读者', '#e8ecf8', '是读者'), ('资源', '财务空间', BL, '财务空间')]):
    at = C(k, w)
    b += el(400 + i * 380, 370, 360, 160, f'<div class="mono ctag" style="color:{col}">{lab}</div><b style="color:{col}">{val}</b>',
            'seg', [IN(at, 'pop', 0.4, 'pop')], f'--hc:{col}')
t_a = C(k, '只表示允许'); t_n = C(k, '没有拒绝')
b += el(540, 640, 380, 130, f'{ic("check", 56, GR, 3)}<b>允许</b><span class="mono">allow</span>', 'card verdict ok', [IN(t_a, 'pop', 0.45, 'pop')])
b += el(1000, 640, 380, 130, f'{ic("x", 56, RD, 3)}<b>拒绝</b><span class="mono">deny</span><i class="strike" style="animation:{A("strike", t_n + 0.25, 0.4)}"></i>',
        'card verdict no', [IN(t_n, 'pop', 0.45, 'pop')])
b += el(1000, 786, 380, None, '没有这种规则', 'center note', [IN(t_n + 0.4, 'fin')])
S.append(scene(k, b))

# ---------- s7–s9 共用舞台：资源树 + 主体 + 权限服务 ----------
TX = lambda i: 80 + 50 * i
TY = lambda i: 200 + 125 * i
b = ''; sv = ''
k7, k8, k9 = 's7', 's8', 's9'
S7, S8, S9 = START[k7], START[k8], START[k9]
b += el(80, 100, None, None, '① 分配', 'stage', [IN(S7 + 0.2, 'slideR'), OUT(S8)])
b += el(80, 100, None, None, '② 推导', 'stage', [IN(S8 + 0.1, 'slideR')])
NODES = []
for i in range(4):
    nid = f'n{i}'; NODES.append(nid)
for i in range(4):
    b += node(TX(i), TY(i), 420, 84, i, [IN(S7 + 0.25 + 0.12 * i, 'slideR', 0.4)] +
              ({3: [HON(C(k8, '报销制度')), HOFF(C(k8, '引擎', 1, 0.2))]}.get(i, [])) +
              [FLASH(C(k8, w) - 0.3) for w in ([None, '知识库', '文件夹', None][i:i + 1]) if w] +
              ([FLASH(C(k9, '当场算出') + 0.25 * (3 - i) - 0.3)] if i < 3 else []), big=False)
    if i:
        sv += path(f'M{TX(i - 1) + 36} {TY(i - 1) + 84} V{TY(i) + 42} H{TX(i)}', 'tl', S7 + 0.4 + 0.12 * i, 0.3, 200,
                   [A('lnHi', C(k7, '文档放在哪里'), 1.2, 'none')])
# 授权落到财务空间：授权条先出现在中间，再飞到节点旁，读者拆成三个权限点
t_w = C(k7, '授权写入'); t_3 = C(k7, '读者的三个'); t_l = C(k7, '落到')
b += el(660, 104, 600, 60, '授权：财务部 · 读者 · 财务空间', 'tag lime big', [IN(t_w, 'pop', 0.45, 'pop'), OUT(t_3 + 0.1, 0.3)])
b += el(515, 196, 292, 38, '财务部 · 读者', 'tag lime', [IN(t_3 + 0.1, 'fly', 0.55, 'swoosh'), HON(C(k8, '财务部是读者')), HOFF(S9), HON(C(k9, '当场算出', 1, 0.9))],
        f'--dx:300px;--dy:-90px;--s0:1.4;--hc:{LI};justify-content:center')
for i in range(3):
    lab, pid, icn, col = PTS[i]
    an = [IN(t_l + 0.18 * i, 'fly', 0.5, 'pop')]
    if i == 1: an += [HON(C(k8, '读者里有查看')), HOFF(S9), HON(C(k9, '当场算出', 1, 1.25))]
    b += el(515 + 100 * i, 240, 92, 38, f'{ic(icn, 20, col)}<span>{lab}</span>', 'chip sm', an,
            f'--hc:{col};border-color:{col};background:{col}22;--dx:{-60 + 0 * i}px;--dy:30px;--s0:.6')
# 主体一侧
grp_an = [IN(S7 + 0.5, 'slideL', 0.4), HON(C(k8, '张三是财务部成员')), HOFF(S9), HON(C(k9, '当场算出', 1, 1.05))]
b += el(870, 200, 330, 84, f'<div class="ib" style="width:52px;height:52px">{ic("group", 32, PK)}</div><div><div class="mono nt">组 · group</div><div class="nn">财务部</div></div>',
        'card node', grp_an, f'--hc:{PK}')
t_who = C(k7, '谁在财务部')
b += el(870, 150, None, 38, '⇣ 身份同步', 'tag sync', [IN(t_who, 'pop', 0.4), FLASH(C(k7, '身份同步')), OUT(S8)], f'--hc:{CY}')
sv += path('M900 284 V368 H930', 'tl', t_who + 0.1, 0.35, 120, [A('lnPk', C(k8, '张三是财务部成员'), 0.3, 'forwards'), A('lnOff', S9, 0.3, 'forwards')])
b += el(930, 330, 290, 76, f'{ic("user", 34, PK)}<b>张三</b><span class="tag mini" style="--hc:{AM};animation:{HON(C(k8, "许可是机密"))},{HOFF(S9)}">许可 机密</span>',
        'card person', [IN(t_who + 0.2, 'slideL', 0.45, 'pop'), HON(C(k8, '张三是财务部成员')), HOFF(S9)], f'--hc:{PK}')
t_ww = C(k9, '调进财务部')
sv += path('M900 368 V478 H930', 'tl', t_ww + 0.2, 0.35, 140, [A('lnPk', C(k9, '当场算出', 1, 1.05), 0.3, 'forwards')])
b += el(930, 440, 290, 76, f'{ic("user", 34, PK)}<b>王五</b><span class="tag mini">许可 内部</span>',
        'card person', [IN(t_ww, 'fly', 0.55, 'swoosh'), HON(C(k9, '当场算出', 1, 1.05))], f'--hc:{PK};--dx:320px;--dy:0px;--s0:1')
sv += path('M807 215 H870', 'tl', C(k8, '财务部是读者'), 0.3, 70, [A('lnPk', C(k8, '张三是财务部成员'), 0.3, 'forwards'), A('lnOff', S9, 0.3, 'forwards'),
                                                                   A('lnPk', C(k9, '当场算出', 1, 1.05), 0.3, 'forwards')])
# 资源一侧的事实
t_where = C(k7, '文档放在哪里'); t_lv = C(k7, '文档的密级')
b += el(620, 470, None, 38, '⇡ 资源同步', 'tag sync', [IN(t_where, 'pop', 0.4), FLASH(C(k7, '资源同步')), OUT(S8)], f'--hc:{CY}')
b += el(665, 620, None, 38, '密级 内部', 'tag amber', [IN(t_lv, 'pop', 0.4, 'pop'), HON(C(k8, '文档密级是内部')), HOFF(S9), FLASH(C(k9, '当场算出', 1, 1.45))], f'--hc:{AM}')
b += el(665, 576, None, 38, '无直接授权', 'tag grey', [IN(C(k8, '没有授权'), 'pop', 0.4, 'pop')])
# 右侧：权限服务
b += el(1290, 170, 560, 700, '', 'card panel', [IN(S7 + 0.4, 'slideL', 0.45)])
b += el(1290, 170, 560, 60, f'<b>权限服务</b><span class="mono">OpenFGA</span>', 'ph', [IN(S7 + 0.4, 'fin')])
L7 = [('# 授权写入：财务部 · 读者 · 财务空间', t_w + 0.2), ('# 读者有几个权限点，就写几条', t_3 + 0.1),
      ('space:finance#p_retrieve@ra1', t_l), ('space:finance#p_view@ra1', t_l + 0.18), ('space:finance#p_export@ra1', t_l + 0.36),
      ('# 身份同步', t_who), ('group:finance#member@user:zhangsan', t_who + 0.25),
      ('# 资源同步', t_where), ('doc:expense-policy#inherit@folder:expense', t_where + 0.25),
      ('doc:expense-policy#label_gate@user:*', t_lv), ('    with {doc_level: 1}   # 内部', t_lv + 0.3)]
for i, (line, at) in enumerate(L7):
    b += cline(1316, 250 + i * 50, line, at, 20, extra=[OUT(S8, 0.3)])
# 推导：三道检查
ROWS = [('①', '角色', '他在这份文档上是什么角色'), ('②', '动作', '角色里有没有这个动作'), ('③', '密级', '文档密级有没有超过许可')]
for i, (n, lab, q) in enumerate(ROWS):
    b += el(1310, 250 + i * 96, 520, 84, f'<span class="rn">{n}</span><div><b>{lab}</b><div class="rq">{q}</div></div>', 'row', [IN(S8 + 0.3 + 0.1 * i, 'up', 0.4)])
def res(i, text, at, out=None):
    an = [IN(at, 'pop', 0.4, 'pop')] + ([OUT(out, 0.3)] if out else [])
    return el(1690, 250 + i * 96 + 22, 130, 40, f'{text} {ic("check", 22, GR, 3)}', 'res', an)
b += res(0, '读者', C(k8, '第一步通过'), S9); b += res(1, '查看', C(k8, '第二步通过'), S9); b += res(2, '内部≤机密', C(k8, '第三步通过'), S9)
tq = C(k9, '当场算出')
b += res(0, '读者', tq + 1.1); b += res(1, '查看', tq + 1.3); b += res(2, '内部≤内部', tq + 1.5)
b += term(1310, 560, 520, 300, '模型定义与判定', anims=[IN(S8 + 0.4, 'fin')])
b += cline(1330, 606, '# 本级有授权，或者上级能查看', S8 + 0.6, 19)
b += cline(1330, 646, 'define view: p_view or view from inherit', S8 + 0.8, 19,
           extra=[A('lineOn', C(k8, '引擎'), 0.3, 'forwards'), A('lineOff', C(k8, '找到'), 0.3, 'forwards'), A('lineHi', tq, 1.0, 'none')])
b += cline(1330, 706, 'check(user:zhangsan, kb.view, doc)', C(k8, '结果'), 19, extra=[OUT(S9, 0.3)])
b += cline(1330, 746, '  → allow', C(k8, '允许'), 22, extra=[OUT(S9, 0.3)])
b += cline(1330, 706, '+ group:finance#member@user:wangwu', C(k9, '成员关系'), 19, cls='add')
b += cline(1330, 746, '# 授权改动：0 条', C(k9, '授权一条都没改'), 19)
b += cline(1330, 786, 'check(user:wangwu, kb.view, doc)', tq + 0.3, 19)
b += cline(1330, 822, '  → allow', C(k9, '马上就能看'), 22)
# 请求、结果
b += el(660, 104, 600, 60, f'{ic("user", 30, PK)}<b>张三</b> 请求 <b style="color:{VI}">查看</b> 报销制度.pdf', 'req', [IN(C(k8, '张三请求'), 'pop', 0.45, 'pop'), OUT(S9)])
b += el(660, 104, 600, 60, f'{ic("user", 30, PK)}<b>王五</b> 请求 <b style="color:{VI}">查看</b> 报销制度.pdf', 'req', [IN(C(k9, '同样的请求'), 'pop', 0.45, 'pop')])
b += el(870, 560, 330, 140, f'{ic("check", 64, GR, 3)}允许', 'stampbig', [IN(sfx('ding', C(k8, '允许')), 'stamp', 0.45, 'thud'), OUT(S9)])
b += el(870, 560, 330, 140, f'{ic("check", 64, GR, 3)}允许', 'stampbig', [IN(sfx('ding', C(k9, '马上就能看')), 'stamp', 0.45, 'thud')])
b += el(80, 730, 720, 66, '结果不预先保存，每次访问实时推导', 'tag lime big', [IN(C(k9, '马上就能看', 1, 0.5), 'up')])
# 爬升的光点
def climb(name, t0, ts):
    return move(name, [(TX(i) + 42, TY(i) + 42) for i in (3, 2, 1, 0)], ts)
da = climb('climbA', C(k8, '引擎'), [C(k8, '引擎'), C(k8, '文件夹'), C(k8, '知识库'), C(k8, '财务空间')])
db = climb('climbB', tq, [tq, tq + 0.25, tq + 0.5, tq + 0.75])
sfx('swoosh', C(k8, '引擎')); sfx('swoosh', tq)
b += da + db
# s8 光点到达财务空间时闪一下
b += el(TX(0), TY(0), 420, 84, '', 'flashbox', [FLASH(C(k8, '财务空间') - 0.3), FLASH(C(k9, '当场算出') + 0.45)], f'--hc:{LI}')
S.append(scene('s7', b, sv, 's9'))

# ---------- s10 总结 ----------
k = 's10'; b = ''
b += title(k, '记住三句话', START[k] + 0.2)
for i, (n, a, eq, w) in enumerate([('1', '角色', '一组权限点', '角色是'), ('2', '授权', '主体 + 角色 + 资源', '授权是'), ('3', '访问', '沿层级实时推导', '每次访问')]):
    b += el(400, 300 + i * 170, 1120, 130, f'<span class="sn">{n}</span><b>{a}</b><span class="eq">=</span><span class="sv">{eq}</span>', 'card sum',
            [IN(C(k, w), 'slideR', 0.5, 'pop')])
b += el(0, 850, 1920, None, '知识工程平台 · 权限模型', 'center foot', [IN(END[k] - 2.0, 'fin', 0.6)])
S.append(scene(k, b))


build(S,
      chapters=[('权限点', 's2', 's2'), ('角色', 's3', 's3'), ('资源', 's4', 's4'), ('主体', 's5', 's5'),
                ('授权', 's6', 's6'), ('分配', 's7', 's7'), ('推导', 's8', 's9')],
      label='03 · 权限模型',
      keywords=['实时推导', '身份同步', '资源同步', '权限点', '角色', '资源', '主体', '授权', '分配', '推导', '继承'],
      ok_words=['允许', '通过'])
