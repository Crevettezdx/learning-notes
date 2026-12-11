"""检查截图依赖；--quick 只检查安装，不启动浏览器。"""

import argparse
import importlib
import importlib.metadata
from pathlib import Path
import shutil
import subprocess
import sys


def chromium_installed(executable):
    if executable.is_file():
        return True
    # Playwright 的 --only-shell 安装也可正常运行本 skill 的 headless 截图。
    # 从 Playwright 给出的路径推导同版本目录，不绑定操作系统或用户缓存路径。
    for parent in executable.parents:
        if parent.name.startswith("chromium-"):
            shell = parent.with_name(parent.name.replace("chromium-", "chromium_headless_shell-", 1))
            names = {"headless_shell", "headless_shell.exe", "chrome-headless-shell", "chrome-headless-shell.exe"}
            return any(p.is_file() and p.name in names for p in shell.glob("**/*"))
    return False


def check_fonts():
    if not sys.platform.startswith("linux"):
        return
    if not shutil.which("fc-list"):
        print("WARNING 未找到 fc-list，无法检查中文字体；推荐安装 fonts-noto-cjk")
        return
    try:
        result = subprocess.run(
            ["fc-list", ":lang=zh", "family"], capture_output=True,
            text=True, timeout=10, check=True,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"WARNING 中文字体检查失败：{exc}；推荐安装 fonts-noto-cjk")
        return
    families = result.stdout.strip()
    common = ("noto", "source han", "wenquanyi", "microsoft yahei", "pingfang",
              "simsun", "simhei", "droid sans fallback", "文泉驿", "思源")
    if any(name in families.lower() for name in common):
        print("OK 中文字体可用")
    elif families:
        print("WARNING 检测到中文字体，但未找到常见字体；请检查截图中文是否清晰")
    else:
        print("WARNING 未检测到中文字体；Debian/Ubuntu 可运行 sudo apt-get install fonts-noto-cjk")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="仅检查安装，不启动 Chromium")
    args = parser.parse_args()
    ok = sys.version_info >= (3, 10)
    print(f"{'OK' if ok else 'FAIL'} Python {sys.version.split()[0]}（要求 >= 3.10）")
    if not ok:
        print("请安装 Python >= 3.10，再用新解释器安装 Playwright 并运行本脚本")
    try:
        api = importlib.import_module("playwright.sync_api")
    except Exception as exc:
        ok = False
        api = None
        print(f"FAIL Playwright 无法导入：{exc}")
        print("安装：python3 -m pip install playwright")
    else:
        try:
            version = importlib.metadata.version("playwright")
        except importlib.metadata.PackageNotFoundError:
            version = "版本未知"
        print(f"OK Playwright {version}")
    if api is not None:
        try:
            with api.sync_playwright() as pw:
                if args.quick:
                    executable = Path(pw.chromium.executable_path)
                    if not chromium_installed(executable):
                        raise FileNotFoundError(f"Chromium 未安装：{executable}")
                    print("OK Chromium 已安装（quick 模式未验证启动及系统库）")
                else:
                    browser = pw.chromium.launch(headless=True, timeout=15000)
                    try:
                        page = browser.new_page()
                        page.goto("about:blank", timeout=10000)
                        if page.evaluate("1 + 1") != 2:
                            raise RuntimeError("空白页脚本执行失败")
                        page.close()
                    finally:
                        browser.close()
                    print("OK Chromium 启动、空白页及关闭")
        except Exception as exc:
            ok = False
            print(f"FAIL Chromium 检查失败：{exc}")
            print("安装浏览器：python3 -m playwright install chromium")
            if sys.platform.startswith("linux"):
                print("Linux 缺系统库：python3 -m playwright install-deps chromium")
    check_fonts()
    print("环境检查通过" if ok else "环境检查失败：请补齐依赖，禁止跳过截图生成纯文字报告")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
