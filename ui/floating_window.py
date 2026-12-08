# -*- coding: utf-8 -*-
"""悬浮窗。坐标读写走 store；clamp 用当前所在屏幕；纯时间数字显示。"""
from PyQt5.QtCore import Qt, QRectF, pyqtSignal
from PyQt5.QtGui import QColor, QPainter
from PyQt5.QtWidgets import (QWidget, QFrame, QLabel, QPushButton,
                             QVBoxLayout, QHBoxLayout, QApplication)

from config.settings import FLOAT_W, FLOAT_H
from config import styles
from utils.helpers import fmt_time


class SeekBar(QWidget):
    """悬浮窗里那条可以点的细进度条。

    自绘而不用 QSlider：QSlider 的 groove/handle 要在十套主题的 QSS 里各写一遍，
    这里只需要 styles.float_bar_colors() 给两个颜色。

    拖动途中刻意不发 seek：手指还按着的时候发出去，_tick 每 100ms 推一次真实
    位置会把滑块顶回去，看起来像"拖不动"。松手时才发一次。
    """

    seeked = pyqtSignal(float)      # 0.0 ~ 1.0

    BAR_H = 4                       # 可见条高
    HIT_H = 12                      # 命中区域（含上下留白，便于点中）

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(self.HIT_H)
        self.setCursor(Qt.PointingHandCursor)
        self._ratio = 0.0
        self._dragging = False
        self._fill = QColor("#FFFFFF")
        self._track = QColor(255, 255, 255, 71)

    # ---------- 外部 ----------
    def set_colors(self, fill: str, track: str, track_alpha: float):
        self._fill = QColor(fill)
        c = QColor(track)
        c.setAlphaF(max(0.0, min(1.0, float(track_alpha))))
        self._track = c
        self.update()

    def set_ratio(self, ratio: float):
        """由播放进度驱动；拖动时忽略，别抢用户按住的位置。"""
        if self._dragging:
            return
        ratio = max(0.0, min(1.0, float(ratio)))
        if abs(ratio - self._ratio) < 1e-4:
            return
        self._ratio = ratio
        self.update()

    # ---------- 内部 ----------
    def _ratio_at(self, x: int) -> float:
        if self.width() <= 0:
            return 0.0
        return max(0.0, min(1.0, x / self.width()))

    def paintEvent(self, _ev):
        w, top = self.width(), (self.height() - self.BAR_H) / 2.0
        r = self.BAR_H / 2.0
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setPen(Qt.NoPen)
        p.setBrush(self._track)
        p.drawRoundedRect(QRectF(0, top, w, self.BAR_H), r, r)
        fw = w * self._ratio
        if fw > 0.5:
            p.setBrush(self._fill)
            p.drawRoundedRect(QRectF(0, top, fw, self.BAR_H), r, r)
        p.end()

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton:
            e.ignore()
            return
        self._dragging = True
        self._ratio = self._ratio_at(e.pos().x())
        self.update()
        e.accept()

    def mouseMoveEvent(self, e):
        if not self._dragging:
            e.ignore()
            return
        self._ratio = self._ratio_at(e.pos().x())
        self.update()
        e.accept()

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton or not self._dragging:
            e.ignore()
            return
        self._dragging = False
        ratio = self._ratio_at(e.pos().x())
        self._ratio = ratio
        self.update()
        self.seeked.emit(ratio)
        e.accept()


class FloatingPlayer(QWidget):
    WIDTH, HEIGHT = FLOAT_W, FLOAT_H

    playPauseClicked = pyqtSignal()
    prevClicked = pyqtSignal()
    nextClicked = pyqtSignal()
    seekRequested = pyqtSignal(float)      # 0.0 ~ 1.0

    def __init__(self, store, parent=None):
        super().__init__(parent)
        self._store = store
        self._drag_offset = None

        self.setWindowFlags(Qt.FramelessWindowHint |
                            Qt.WindowStaysOnTopHint |
                            Qt.Tool | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setFixedSize(self.WIDTH, self.HEIGHT)

        self._build_ui()
        self._restore_position()
        self.apply_theme(self._store.load_theme_spec())

    # ---------- UI ----------
    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self.container = QFrame()
        self.container.setObjectName("container")
        outer.addWidget(self.container)

        lay = QVBoxLayout(self.container)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(6)
        # 内容整体垂直居中：进度条加进来之后剩余空间会变少，靠 stretch 分配
        # 比让固定高度的控件去抢空间可控。
        lay.addStretch(1)

        # 顶部行：歌曲名 + 时间
        top_row = QHBoxLayout()
        self.title_label = QLabel("未播放")
        self.title_label.setObjectName("title")
        self.title_label.setFixedHeight(18)

        self.time_label = QLabel("00:00 / 00:00")
        self.time_label.setObjectName("title")
        self.time_label.setFixedHeight(18)

        top_row.addWidget(self.title_label, 1)
        top_row.addWidget(self.time_label)
        lay.addLayout(top_row)

        # 细进度条：点一下或拖动松手即跳转
        self.seekbar = SeekBar()
        self.seekbar.seeked.connect(self.seekRequested.emit)
        lay.addWidget(self.seekbar)

        # 控制按钮行：左右 stretch 夹住，整体居中
        row = QHBoxLayout()
        row.setSpacing(10)

        self.btn_prev = self._mk_btn("⏮", self.prevClicked.emit)
        self.btn_play = self._mk_btn("▶", self.playPauseClicked.emit)
        self.btn_next = self._mk_btn("⏭", self.nextClicked.emit)

        row.addStretch(1)
        row.addWidget(self.btn_prev)
        row.addWidget(self.btn_play)
        row.addWidget(self.btn_next)
        row.addStretch(1)

        lay.addLayout(row)
        lay.addStretch(1)

    def _mk_btn(self, text, slot):
        b = QPushButton(text)
        b.setObjectName("ctrl")
        b.setFixedSize(28, 28)
        b.setCursor(Qt.PointingHandCursor)
        b.clicked.connect(slot)
        return b

    # ---------- 拖拽 ----------
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._drag_offset = e.globalPos() - self.frameGeometry().topLeft()
            e.accept()
        else:
            e.ignore()

    def mouseMoveEvent(self, e):
        if (e.buttons() & Qt.LeftButton) and self._drag_offset is not None:
            self.move(e.globalPos() - self._drag_offset)
            e.accept()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self._drag_offset is not None:
            self._drag_offset = None
            self._clamp()
            self._store.save_float_pos(self.x(), self.y())
            e.accept()

    # ---------- 位置 ----------
    def _screen_geo(self):
        screen = QApplication.screenAt(self.frameGeometry().center())
        if screen is None:
            screen = QApplication.primaryScreen()
        return screen.availableGeometry()

    def _default_pos(self):
        geo = QApplication.primaryScreen().availableGeometry()
        return geo.right() - self.WIDTH - 20, geo.top() + 20

    def _clamp(self):
        geo = self._screen_geo()
        x = max(geo.left(), min(self.x(), geo.right() - self.width() + 1))
        y = max(geo.top(), min(self.y(), geo.bottom() - self.height() + 1))
        self.move(x, y)

    def _restore_position(self):
        pos = self._store.load_float_pos()
        if pos is None:
            x, y = self._default_pos()
        else:
            x, y = pos
        self.move(x, y)
        self._clamp()

    # ---------- 对外接口 ----------
    def update_song_name(self, name):
        fm = self.title_label.fontMetrics()
        self.title_label.setText(fm.elidedText(name or "未播放", Qt.ElideRight, 140))

    def update_play_state(self, playing):
        self.btn_play.setText("⏸" if playing else "▶")

    def update_progress(self, position_ms, duration_ms):
        if duration_ms and duration_ms > 0:
            pos = max(0, min(position_ms, duration_ms))
            text = f"{fmt_time(pos)} / {fmt_time(duration_ms)}"
            self.seekbar.set_ratio(pos / duration_ms)
        else:
            text = "00:00 / 00:00"
            self.seekbar.set_ratio(0.0)
        self.time_label.setText(text)

    def apply_theme(self, theme):
        """theme 可以是预设名，也可以是 ThemeSpec（自定义颜色）。"""
        self.setStyleSheet(styles.float_qss(theme))
        self.seekbar.set_colors(*styles.float_bar_colors(theme))
        # 在窗口第一次 show 之前连续换两次样式时，子控件 #container 的背景会
        # 沿用第一次的解析结果（实测会显示成上一个主题的颜色）。显式重抛光
        # 一次，保证"创建时套用当前主题"这条路径也是对的。
        self.style().unpolish(self)
        self.style().polish(self)
        self.container.update()
