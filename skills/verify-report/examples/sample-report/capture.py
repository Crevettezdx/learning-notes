"""真实服务截图模板：先复制到自己的报告目录，再按产品调整 URL、定位器和状态断言。

使用前运行 doctor.py。示例图是历史素材，本脚本不是其精确复现脚本。
准备三个隔离场景：未初始化、已初始化且注册开启、已初始化且注册关闭。
通过下面三个 URL 指向各场景；不在脚本里重置服务或修改注册开关。
"""
import os
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright

# 包内样例可自动定位；复制到自己的报告目录后，将环境变量设为 <SKILL_DIR>/scripts，
# 或显式 sys.path.insert(0, str(Path("<SKILL_DIR>") / "scripts"))。
SCRIPTS = Path(os.environ.get("VERIFY_REPORT_SCRIPTS") or
               Path(__file__).resolve().parents[2] / "scripts")
sys.path.insert(0, str(SCRIPTS.resolve()))
from annotate import Marker, terminal_page

ROOT = Path(__file__).resolve().parent
SHOTS = ROOT / "shots"
BASE = os.environ.get("VERIFY_BASE_URL", "http://127.0.0.1:8080").rstrip("/")
SETUP_URL = os.environ.get("VERIFY_SETUP_URL", BASE + "/auth/setup")
LOGIN_URL = os.environ.get("VERIFY_LOGIN_URL", BASE + "/auth/login")
CAPABILITIES_URL = os.environ.get("VERIFY_CAPABILITIES_URL", BASE + "/auth/capabilities")


def main():
    # 所有 URL 使用本地测试地址或脱敏代理；仅用专用测试账号，不读取真实密码。
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        cleanup = []  # 扩展模板创建数据时，立即登记仅删除本次测试数据的回调。
        context = None
        try:
            context = browser.new_context(viewport={"width": 1100, "height": 800})
            page = context.new_page()
            m = Marker(page)
            page.goto(SETUP_URL, wait_until="networkidle")
            m.text("初始化平台管理员", "首次部署自动进入初始化页")
            m.locator(page.get_by_role("button", name="创建管理员并登录"), "提交后创建首个管理员")
            m.shot(SHOTS / "01-init-page.png", container=".card", pad=36)

            page.goto(LOGIN_URL, wait_until="networkidle")
            username = page.get_by_label("用户名", exact=True)
            password = page.get_by_label("密码", exact=True)
            username.fill("example-user")
            password.fill("example-invalid")  # 专门用于失败验证，不能换成真实密码。
            page.get_by_role("button", name="显示", exact=True).click()
            assert password.get_attribute("type") == "text", "密码显隐未生效"
            # 截图前遮盖输入值，不改变状态提示；保持 type=text 以证明切换状态。
            password.evaluate("el => { el.value = '（测试输入已遮盖）'; }")
            m.locator(password, "点击眼睛按钮可切换密码显示")
            m.text("注册新账号", "开启注册时显示注册入口")
            # 普通截图保留整个视口；居中卡片可改成 container='.card', pad=36。
            m.shot(SHOTS / "02a-login-normal.png")

            password.fill("example-invalid")
            page.get_by_role("button", name="登录", exact=True).click()
            page.get_by_text("用户名或密码不对", exact=True).wait_for()
            assert username.input_value() == "example-user", "用户名未保留"
            password.fill("")  # 即使服务未清空输入，也不让截图泄露测试输入。
            m.text("用户名或密码不对", "错误反馈清楚且用户名保留")
            m.shot(SHOTS / "02b-login-error.png", container=".card", pad=36)

            response = context.request.get(CAPABILITIES_URL)
            assert response.ok, f"能力接口请求失败：HTTP {response.status}"
            output = response.text()  # 必须是真实返回；按实际接口补充初始化状态断言。
            assert '"registration_enabled"' in output, "缺少注册状态字段"
            assert response.json()["registration_enabled"] is False, "此场景应关闭注册"
            terminal_page(page, f"GET {CAPABILITIES_URL}", f"HTTP {response.status}\n{output}")
            m.text('"registration_enabled"', "查看接口返回的注册状态")
            m.shot(SHOTS / "03-capabilities-cli.png", around=32)
            # Marker.shot 自动维护 shots/marks.json，不要手写标注冒充截图。
        finally:
            try:
                for undo in reversed(cleanup):
                    undo()
            finally:
                try:
                    if context is not None:
                        context.close()  # 清除本次浏览器的表单、Cookie 与临时会话。
                finally:
                    browser.close()


if __name__ == "__main__":
    main()
