# -*- coding: utf-8 -*-
"""时长探测线程：为"按时长排序"临时读一遍每首曲目的时长。

为什么不直接用 ``media.parse()``：它对 m4a/mp4 这类容器有效，但对
**MP3**（无 Xing 头的 CBR/VBR）经常直接返回 0 —— 实测 56 首里有 38 首
拿不到。可靠的做法是让一个播放器真的播一拍，时长由解复用器给出，
通常 20~40ms 就有结果。

于是这里用两级策略：先 parse（便宜），拿不到再退回"静音播放 + 轮询"。
探测用独立的 libvlc 实例，并且关掉音频输出（``--no-audio``），
不会和正在播放的播放器抢音频设备。
"""
import time

import vlc
from PyQt5.QtCore import QThread, pyqtSignal

# 单首等待时长上限（毫秒）。超过仍拿不到就记 0，排序时排到最后。
POLL_TIMEOUT_MS = 2500
POLL_STEP_S = 0.02


class DurationProbe(QThread):
    progress = pyqtSignal(int, int)     # (已完成, 总数)
    done = pyqtSignal(dict)             # {path: 毫秒}，取不到时为 0
    error = pyqtSignal(str)

    def __init__(self, paths, parent=None):
        super().__init__(parent)
        self._paths = list(paths)
        self._inst = None
        self._player = None

    # ------------------------------------------------------------------
    def run(self):
        results: dict[str, int] = {}
        try:
            self._inst = vlc.Instance("--quiet", "--no-video", "--no-audio")
            if self._inst is None:
                self.error.emit("无法初始化 libvlc，读不到时长")
                return
            self._player = self._inst.media_player_new()
        except Exception as e:                      # noqa: BLE001
            self.error.emit(f"时长探测初始化失败: {e}")
            return

        total = len(self._paths)
        try:
            for i, path in enumerate(self._paths):
                if self.isInterruptionRequested():
                    # 中断也要把已经测到的部分发回去：调用方要据此关掉进度框，
                    # 否则用户点"取消"后弹窗会一直挂在屏幕上。
                    break
                results[path] = self._probe(path)
                self.progress.emit(i + 1, total)
        finally:
            self._release()
        self.done.emit(results)

    # ------------------------------------------------------------------
    def _probe(self, path: str) -> int:
        """返回毫秒；0 表示读不到。"""
        try:
            media = self._inst.media_new(path)
            media.parse()
            dur = media.get_duration()
            media.release()
            if dur and dur > 0:
                return int(dur)
            return self._probe_by_playing(path)
        except Exception:                           # noqa: BLE001
            return 0

    def _probe_by_playing(self, path: str) -> int:
        """退路：静音播一拍，duration 由解复用器给出。"""
        media = self._inst.media_new(path)
        try:
            self._player.set_media(media)
            if self._player.play() == -1:
                return 0
            deadline = time.monotonic() + POLL_TIMEOUT_MS / 1000.0
            while time.monotonic() < deadline:
                if self.isInterruptionRequested():
                    break
                dur = self._player.get_length()
                if dur and dur > 0:
                    return int(dur)
                time.sleep(POLL_STEP_S)
            return 0
        finally:
            try:
                self._player.stop()
            except Exception:                       # noqa: BLE001
                pass
            media.release()

    def _release(self):
        for fn in (lambda: self._player and self._player.release(),
                   lambda: self._inst and self._inst.release()):
            try:
                fn()
            except Exception:                       # noqa: BLE001
                pass
        self._player = None
        self._inst = None
