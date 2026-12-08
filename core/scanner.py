# -*- coding: utf-8 -*-
"""目录扫描线程。统一用 QThread，不再混 threading.Thread。

支持一次传入多个路径（文件夹 / 单个媒体文件混着传），
去重后按「文件夹内部排序、文件夹之间按传入顺序」返回。
文件夹默认递归；recursive=False 时只看第一层。
"""
import os
from PyQt5.QtCore import QThread, pyqtSignal

from config.settings import MEDIA_EXTS


class Scanner(QThread):
    done = pyqtSignal(list)
    error = pyqtSignal(str)

    def __init__(self, paths, recursive: bool = True, parent=None):
        super().__init__(parent)
        if isinstance(paths, (str, os.PathLike)):
            paths = [paths]
        self._paths = [os.fspath(p) for p in paths]
        # recursive=False 时只看文件夹第一层：用户把整个音乐盘丢进来、
        # 只想要当前目录这一批的时候用得上。
        self._recursive = bool(recursive)

    def run(self):
        found: list[str] = []
        seen: set[str] = set()
        try:
            for p in self._paths:
                if self.isInterruptionRequested():
                    return
                if os.path.isdir(p):
                    if self._recursive:
                        self._walk(p, found, seen)
                    else:
                        self._list_top(p, found, seen)
                elif os.path.isfile(p):
                    _collect(p, found, seen)
        except Exception as e:
            self.error.emit(str(e))
            return
        self.done.emit(found)

    def _walk(self, root: str, found: list[str], seen: set[str]):
        for dp, dns, fns in os.walk(root):
            if self.isInterruptionRequested():
                return
            dns.sort()
            fns.sort()
            for f in fns:
                if self.isInterruptionRequested():
                    return
                _collect(os.path.join(dp, f), found, seen)

    def _list_top(self, root: str, found: list[str], seen: set[str]):
        for name in sorted(os.listdir(root)):
            if self.isInterruptionRequested():
                return
            path = os.path.join(root, name)
            if os.path.isfile(path):
                _collect(path, found, seen)


def _collect(path: str, out: list[str], seen: set[str]):
    """是音频/视频就收进结果，按规范化路径去重。"""
    if not path.lower().endswith(MEDIA_EXTS):
        return
    key = os.path.normcase(os.path.abspath(path))
    if key in seen:
        return
    seen.add(key)
    out.append(path)
