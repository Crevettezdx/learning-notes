# 环境依赖

`<SKILL_DIR>` 指当前 `SKILL.md` 所在目录，使用时替换为实际路径；含空格的路径需加引号。
支持 Linux、macOS、Windows，建议用独立虚拟环境安装依赖。

| 依赖 | 要求和用途 |
| --- | --- |
| Python >= 3.10 | 必需；`check.py`、`build.py` 只用标准库，`doctor.py` 用标准库动态探测截图依赖 |
| Playwright Python 包 | 必需；驱动浏览器截图 |
| Playwright Chromium | 必需；渲染真实页面、终端输出及红框 |
| 中文字体 | 推荐；Noto Sans CJK SC / Noto Sans Mono CJK SC、PingFang SC、Microsoft YaHei 等 |
| git | 可选；用 `git config user.name` 获取默认验证人，没有时填写用户指定的姓名 |

## 安装

在运行截图脚本的同一个 Python 环境中执行：

```sh
python3 -m pip install playwright
python3 -m playwright install chromium
```

也可用 `pip install playwright`，但须确认 pip 属于同一个 Python 环境。
Windows 通常使用 `py -3` 或 `python` 替换命令中的 `python3`；macOS/Linux 使用 `python3`。

Linux 缺少浏览器系统库时执行（可能需要管理员权限）：

```sh
python3 -m playwright install-deps chromium
```

Debian/Ubuntu 推荐安装中文字体，其他发行版安装对应的 Noto CJK 字体包：

```sh
sudo apt-get install fonts-noto-cjk
```

macOS 通常已有 PingFang SC，Windows 通常已有 Microsoft YaHei。
网络受限时，可将 `PLAYWRIGHT_DOWNLOAD_HOST` 设为可访问、可信的浏览器下载镜像地址（包括国内镜像），再运行浏览器安装命令；镜像需提供匹配当前 Playwright 版本的文件。Python 包下载镜像通过 pip 配置指定。

## 自检

```sh
python3 <SKILL_DIR>/scripts/doctor.py
python3 <SKILL_DIR>/scripts/doctor.py --quick
```

默认模式实际启动并关闭 headless Chromium，验证空白页可用；`--quick` 只检查 Python、Playwright 和 Chromium 安装，不启动浏览器，也不能证明系统库齐全。
Linux 有 `fc-list` 时还会检查中文字体；字体缺失仅给 WARNING，不影响退出码。必需项全部通过返回 0，否则返回 1。

**缺少 Python Playwright 或 Chromium 时，必须先按本文安装，或向用户说明缺失依赖并停止。禁止跳过截图直接出纯文字报告。**
浏览器启动失败、被测服务未启动或无法访问时，同样先解决问题；预检不代替被测服务的可访问性检查。
