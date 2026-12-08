# -*- coding: utf-8 -*-
"""系统托盘。所有动作以 callable 注入，避免循环 import。"""
from PyQt5.QtWidgets import QSystemTrayIcon, QMenu, QWidget

from config.settings import APP_DISPLAY_NAME


class TrayIcon(QSystemTrayIcon):
    def __init__(self, icon, on_show, on_toggle_float, on_quit,
                 on_prev=None, on_play_pause=None, on_next=None, parent=None):
        super().__init__(icon, parent)
        self.setToolTip(APP_DISPLAY_NAME)
        self._on_show = on_show
        self._on_toggle_float = on_toggle_float

        # QSystemTrayIcon 不接管菜单所有权：不留引用的话 QMenu 会被
        # Python GC 回收，右键菜单会变空甚至崩溃。
        # 父对象必须是 QWidget，TrayIcon 本身是 QObject，不能直接当父。
        menu_parent = parent if isinstance(parent, QWidget) else None
        self._menu = QMenu(menu_parent)
        self._menu.addAction("显示主窗口", on_show)
        self._menu.addSeparator()

        # 播放控制：窗口收进托盘后不必再打开主窗口就能切歌
        self._act_prev = self._menu.addAction("上一首", on_prev or (lambda: None))
        self._act_play = self._menu.addAction("播放", on_play_pause or (lambda: None))
        self._act_next = self._menu.addAction("下一首", on_next or (lambda: None))
        for act, hook in ((self._act_prev, on_prev), (self._act_play, on_play_pause),
                          (self._act_next, on_next)):
            act.setEnabled(hook is not None)

        self._menu.addSeparator()
        self._menu.addAction("显示/隐藏悬浮窗", on_toggle_float)
        self._menu.addSeparator()
        self._menu.addAction("退出", on_quit)
        self.setContextMenu(self._menu)
        self.activated.connect(self._on_activated)

    def _on_activated(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            self._on_show()

    # ---------- 状态同步 ----------
    def update_now_playing(self, name: str, playing: bool):
        """菜单里"播放/暂停"按当前状态改字，tooltip 顺带带上是哪一首。"""
        self._act_play.setText("暂停" if playing else "播放")
        self.setToolTip(f"{name} · {APP_DISPLAY_NAME}" if name and name != "未播放"
                        else APP_DISPLAY_NAME)
