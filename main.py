# -*- coding: utf-8 -*-
"""程序入口。只负责创建 QApplication 和组装。"""
import sys
import os

# --- 动态注入 VLC 路径（兼容开发环境和 PyInstaller 打包环境） ---
if getattr(sys, 'frozen', False):
    # 如果是打包后的环境
    base_dir = sys._MEIPASS
else:
    # 开发环境
    base_dir = os.path.dirname(os.path.abspath(__file__))

# 假设你的 vlc_core 放在项目根目录
vlc_path = os.path.join(base_dir, "vlc_libs")

# add_dll_directory() 返回的句柄必须一直持有：句柄一旦被回收（close），
# 该目录就会从 DLL 搜索路径里移除，等于这行没写。用模块级列表钉住它，
# 保证存活到进程结束。
_dll_dir_handles = []

# 告诉 python-vlc 去哪找 libvlc.dll
# 只在目录里确实有 libvlc.dll 时才设置 PYTHON_VLC_LIB_PATH：python-vlc 在 import
# 时若发现该变量指向的文件加载不了，会直接 sys.exit(1)。空的/半拷贝的 vlc_libs
# 目录因此会让程序连启动都做不到，这里提前跳过、退回系统 VLC。
libvlc_dll = os.path.join(vlc_path, "libvlc.dll")
if os.path.isfile(libvlc_dll):
    if hasattr(os, "add_dll_directory"): # Python 3.8+
        _dll_dir_handles.append(os.add_dll_directory(vlc_path))
    os.environ['PYTHON_VLC_LIB_PATH'] = libvlc_dll
    os.environ['PATH'] = vlc_path + os.pathsep + os.environ.get('PATH', '')

    # libvlc 不会跟着 libvlc.dll 的位置去找 plugins，必须显式告诉它，
    # 否则打包后能起播但所有解码器都报"找不到插件"。
    plugin_dir = os.path.join(vlc_path, "plugins")
    if os.path.isdir(plugin_dir):
        os.environ['VLC_PLUGIN_PATH'] = plugin_dir


from PyQt5.QtWidgets import QApplication, QMessageBox

from config.settings import ORG_NAME, APP_NAME, APP_DISPLAY_NAME
from core.app_context import AppContext
from core.single_instance import SingleInstance
from ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    QApplication.setOrganizationName(ORG_NAME)
    QApplication.setApplicationName(APP_NAME)
    # 显示名（窗口标题栏以外的地方，比如任务管理器的进程描述）用品牌名
    QApplication.setApplicationDisplayName(APP_DISPLAY_NAME)
    app.setQuitOnLastWindowClosed(False)

    # 只允许一个实例：第二个进程把已有窗口叫到前面，然后自己退出。
    # 否则两个播放器会同时抢音频设备。
    guard = SingleInstance(f"{ORG_NAME}.{APP_NAME}.single")
    if not guard.try_acquire():
        return 0

    # VLC 缺失/损坏时 _create_vlc_instance 会抛异常。原来这里没人接，
    # 用户双击 exe 只看到窗口一闪（或干脆没反应），完全不知道发生了什么。
    try:
        ctx = AppContext()
    except Exception as e:                      # 含 RuntimeError / OSError / vlc 相关异常
        QMessageBox.critical(
            None, "启动失败",
            "无法初始化播放引擎（libvlc）。\n\n"
            f"详细信息：{e}\n\n"
            "请先安装 VLC（位数需与 Python 一致），然后重新启动本程序。")
        return 1

    win = MainWindow(ctx)
    guard.activated.connect(win.show_main_window)
    win.show()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
