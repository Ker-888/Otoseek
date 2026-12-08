r"""测试用的隔离环境。

Windows 上 QSettings(org, app) 强制走注册表（setDefaultFormat/IniFormat 不生效），
QStandardPaths.AppDataLocation 也不认 APPDATA 环境变量，所以只能：
1) 把 Store 用的 ORG_NAME/APP_NAME 换成沙箱名（写到 HKCU\Software\OtoseekTest\...）；
2) 把 session.session_path 直接指到临时目录。
这样测试永远碰不到用户真实的 Otoseek\MediaPlayer 配置。
"""
import os
import sys
import tempfile

TMP = tempfile.mkdtemp(prefix="otoseek-test-")
PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

os.environ["QT_QPA_PLATFORM"] = "offscreen"
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)

import config.store as _store          # noqa: E402
import core.session as _session        # noqa: E402
import core.duration_cache as _dur_cache  # noqa: E402

_store.ORG_NAME = "OtoseekTest"
_store.APP_NAME = "Sandbox"

_SESSION_FILE = os.path.join(TMP, "session.json")
_session.session_path = lambda: _SESSION_FILE
# duration_cache 在导入时就绑定了 session_path，patch 上面那个不够，
# 得把它自己的 cache_path 也指到临时目录
_dur_cache.cache_path = lambda: os.path.join(TMP, "durations.json")


def cleanup_registry():
    """删掉沙箱注册表键（HKCU\\Software\\OtoseekTest）。"""
    import winreg
    def _del(path):
        try:
            k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_ALL_ACCESS)
        except FileNotFoundError:
            return
        while True:
            try:
                sub = winreg.EnumKey(k, 0)
            except OSError:
                break
            _del(path + "\\" + sub)
        winreg.CloseKey(k)
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, path)
        except OSError:
            pass
    _del(r"Software\OtoseekTest")


def import_entry():
    """加载程序入口模块，只为了执行它的 VLC 路径注入（不会跑 main()）。

    入口文件可能是 main.py，也可能被改名成 main.pyw —— .pyw 不在 importlib
    的默认后缀里，`import main` 找不到，所以直接用 loader 按路径读。
    """
    import importlib.util

    path = os.path.join(PROJECT, "main.pyw")
    if not os.path.isfile(path):
        path = os.path.join(PROJECT, "main.py")
    spec = importlib.util.spec_from_file_location("gm_entry", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
