# -*- coding: utf-8 -*-
"""自绘标题栏。

用系统级的 ``startSystemMove`` 拖动，而不是自己算"鼠标位移 → 窗口坐标"：
后者在缩放比例 125%/150% 的屏幕上会漂，而且拿不到 Windows 的贴边吸附。

三个按钮只发信号，具体动作交给主窗口决定（关闭要走 quit_app，
不能直接 close，否则配置和会话来不及落盘）。
"""
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget

from ui.icons import app_icon


class TitleBar(QWidget):
    minimize_clicked = pyqtSignal()
    maximize_clicked = pyqtSignal()
    close_clicked = pyqtSignal()

    HEIGHT = 36

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.setObjectName("titleBar")
        self.setFixedHeight(self.HEIGHT)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 0, 0, 0)
        lay.setSpacing(8)

        self.icon_label = QLabel()
        self.icon_label.setObjectName("titleIcon")
        self.icon_label.setFixedSize(16, 16)
        self.icon_label.setPixmap(app_icon().pixmap(16, 16))

        self.title_label = QLabel(title)
        self.title_label.setObjectName("titleText")

        lay.addWidget(self.icon_label)
        lay.addWidget(self.title_label)
        lay.addStretch(1)

        self.btn_min = self._mk_button("\u2500", "最小化")
        self.btn_max = self._mk_button("\u25a1", "最大化")
        self.btn_close = self._mk_button("\u2715", "关闭")
        self.btn_close.setObjectName("winClose")
        lay.addWidget(self.btn_min)
        lay.addWidget(self.btn_max)
        lay.addWidget(self.btn_close)

        self.btn_min.clicked.connect(self.minimize_clicked)
        self.btn_max.clicked.connect(self.maximize_clicked)
        self.btn_close.clicked.connect(self.close_clicked)

    def _mk_button(self, text, tip):
        b = QPushButton(text)
        b.setObjectName("winBtn")
        b.setFixedSize(40, self.HEIGHT)
        b.setToolTip(tip)
        b.setCursor(Qt.ArrowCursor)
        b.setFocusPolicy(Qt.NoFocus)
        return b

    def set_maximized(self, maximized: bool):
        self.btn_max.setText("\u2750" if maximized else "\u25a1")
        self.btn_max.setToolTip("还原" if maximized else "最大化")

    # ---------- 拖动 ----------
    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton:
            e.ignore()
            return
        window = self.window()
        # 顶部 6px 留给缩放，别被"拖动窗口"吃掉
        if e.pos().y() <= 6 and window is not None:
            handle = window.windowHandle()
            if handle is not None:
                handle.startSystemResize(Qt.TopEdge)
                e.accept()
                return
        handle = window.windowHandle() if window is not None else None
        if handle is not None:
            handle.startSystemMove()
        e.accept()

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.maximize_clicked.emit()
            e.accept()
