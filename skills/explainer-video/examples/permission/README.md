# 示例：权限模型讲解

126 秒，10 个场景。讲权限点、角色、资源、主体、授权，以及"分配权限点"和"推导权限点"两步。

- `narr.py`：配音文案
- `scenes.py`：画面

运行（目录里没有配音文件，要先生成）：

```bash
mkdir -p ~/.explainer-video/permission && cd ~/.explainer-video/permission
cp ~/.claude/skills/explainer-video/examples/permission/{narr.py,scenes.py} .
E=~/.claude/skills/explainer-video/engine
python3 $E/tts.py && python3 $E/build.py && python3 $E/render.py 4 && python3 $E/finish.py 权限模型讲解.mp4
```

edge-tts 每次生成的语音时长可能差几十毫秒，画面时间都从配音时间算出来，所以不需要改 scenes.py。

值得参考的写法：
- s2、s3：概念卡片逐个弹出，元素在念到对应词时出现
- s6：终端里逐行打出代码，配合盖章
- s7 到 s9：三个配音场景共用一个画面，`move()` 让光点沿层级往上走，检查行逐条打勾
- s10：三句话总结
