# -*- coding: utf-8 -*-
"""无边框主窗口。

只做一件事：把"从边缘拖动来缩放"重新接回去。拖动的实现交给系统
（``QWindow.startSystemResize``），这样 DPI 缩放、最大化还原、多显示器
都不用自己算，也不会出现手写几何计算的锯齿感。

事件过滤挂在内容区上：窗口四周 12px 的留白属于内容区，而列表等子控件
不占那一条边，所以不需要给每个子控件都装过滤器。
"""
from PyQt5.QtCore import QEvent, Qt
from PyQt5.QtWidgets import QMainWindow


class FramelessWindow(QMainWindow):
    RESIZE_MARGIN = 6

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.Window | Qt.FramelessWindowHint)
        self.setMouseTracking(True)
        self._resize_target = None

    # ---------- 对外 ----------
    def attach_resize_filter(self, content_widget):
        content_widget.setMouseTracking(True)
        content_widget.installEventFilter(self)
        self._resize_target = content_widget

    # ---------- 边缘判定 ----------
    def edges_at(self, pos):
        """返回命中的边（Qt.Edges）。pos 是窗口坐标。"""
        m = self.RESIZE_MARGIN
        edges = Qt.Edges()
        if pos.x() <= m:
            edges |= Qt.LeftEdge
        elif pos.x() >= self.width() - m:
            edges |= Qt.RightEdge
        if pos.y() <= m:
            edges |= Qt.TopEdge
        elif pos.y() >= self.height() - m:
            edges |= Qt.BottomEdge
        return edges

    @staticmethod
    def _cursor_for(edges):
        """按命中的边挑光标；对角线优先于单边。"""
        left = bool(edges & Qt.LeftEdge)
        right = bool(edges & Qt.RightEdge)
        top = bool(edges & Qt.TopEdge)
        bottom = bool(edges & Qt.BottomEdge)
        if (top and left) or (bottom and right):
            return Qt.SizeFDiagCursor
        if (top and right) or (bottom and left):
            return Qt.SizeBDiagCursor
        if left or right:
            return Qt.SizeHorCursor
        if top or bottom:
            return Qt.SizeVerCursor
        return Qt.ArrowCursor

    def _sync_cursor(self, edges):
        if edges:
            self.setCursor(self._cursor_for(edges))
        else:
            self.unsetCursor()

    # ---------- 事件 ----------
    def eventFilter(self, obj, ev):
        if obj is self._resize_target and not self.isMaximized() \
                and not self.isFullScreen():
            kind = ev.type()
            if kind == QEvent.MouseMove:
                self._sync_cursor(self.edges_at(obj.mapTo(self, ev.pos())))
            elif kind == QEvent.MouseButtonPress and ev.button() == Qt.LeftButton:
                edges = self.edges_at(obj.mapTo(self, ev.pos()))
                if edges:
                    handle = self.windowHandle()
                    if handle is not None:
                        handle.startSystemResize(edges)
                        return True
            elif kind == QEvent.Leave:
                self.unsetCursor()
        return super().eventFilter(obj, ev)
