# -*- coding: utf-8 -*-
"""应用图标加载（兼容开发与 PyInstaller 打包环境）。"""
import os
import sys
from PyQt5.QtGui import QIcon


def get_base_dir():
    """获取资源根目录，兼容打包后的临时目录"""
    if getattr(sys, 'frozen', False):
        # PyInstaller 打包后的运行目录
        return sys._MEIPASS
    # 正常 Python 运行时的项目根目录
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ICON_PATH = os.path.join(get_base_dir(), "assets", "logo.png")

def app_icon() -> QIcon:
    return QIcon(ICON_PATH)
