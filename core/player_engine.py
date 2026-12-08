# -*- coding: utf-8 -*-
"""
VLC 播放引擎封装。
"""
import math
import time

import vlc
from PyQt5.QtCore import QObject, QMetaObject, QTimer, Qt, pyqtSignal, pyqtSlot

from config.settings import DEFAULT_RATE, RATE_MIN, RATE_MAX, FADE_MS


def _create_vlc_instance():
    """创建 libvlc 实例。

    ``--audio-time-stretch`` 让变速播放保持音高（VLC 3 默认开启，这里显式声明，
    避免不同发行版的默认值差异）。``--no-video-title-show`` 关掉画面顶部那行
    "文件名"OSD —— 窗口里已经有歌名了，再盖一层很难看。
    老版本 libvlc 不认识其中某个选项时 ``vlc.Instance`` 会返回 None，此时
    逐级退回更基础的参数，而不是让整个程序起不来。
    """
    for args in (("--quiet", "--audio-time-stretch", "--no-video-title-show"),
                 ("--quiet", "--audio-time-stretch"),
                 ("--quiet",)):
        inst = vlc.Instance(*args)
        if inst is not None:
            return inst
    raise RuntimeError("无法初始化 libvlc：请先安装 VLC，且位数与 Python 一致")


class PlayerEngine(QObject):
    ended = pyqtSignal()
    state_changed = pyqtSignal(str)          # "playing" / "paused" / "stopped"
    position_changed = pyqtSignal(int, int)  # (cur_ms, dur_ms)
    error = pyqtSignal(str)
    # 与 error 的区别：这条只在"当前媒体播放失败"时发出（文件损坏/格式不支持），
    # seek/暂停之类操作失败不会走这里。UI 收到它就是该换下一首了。
    playback_failed = pyqtSignal(str)

    TICK_MS = 100
    FADE_STEP_MS = 10        # 音量渐变的刷新粒度：200ms 内约 20 级，听不出台阶

    def __init__(self, volume: int = 50, rate: float = DEFAULT_RATE,
                 fade: bool = True, parent=None):
        super().__init__(parent)
        self._volume = max(0, min(100, int(volume)))
        self._rate = self._normalize_rate(rate)
        self._duration = 0
        self._released = False

        # ---- 淡入淡出 ----
        # _volume 始终是"目标音量"（用户设的值），渐变只是临时把硬件音量
        # 拉低再拉回来，所以退出保存、悬浮窗显示都用 _volume，不会因为正在
        # 淡出而被存成 0。
        self._fade_enabled = bool(fade)
        self._fade_active = False
        self._fade_from = self._volume
        self._fade_to = self._volume
        self._fade_dur = FADE_MS
        self._fade_t0 = 0.0
        self._fade_then = None
        self._fade_wait = False      # 等真正出声再开始计时（淡入用）
        self._fade_wait_deadline = 0.0   # "等出声"最多等到什么时候（见 _on_fade_tick）

        self._pending_play = False
        self._pause_when_ready = False
        self._last_tick_cur = 0
        # 只有显式跳转（seek / 换曲 / 续播）之后的一拍才允许位置回退，
        # 其余时候显示值只增不减，避免解码抖动导致进度条"回跳"。
        self._jump_pending = False
        # 起播即定位：媒体还在 opening 时 set_time 会被忽略，先把目标记下来，
        # 等真正进入 playing 的那一拍再跳。
        self._pending_seek_ms = 0
        # 视频输出挂哪个窗口句柄（0 = 不输出画面）。Windows 上 libvlc 直接把画面
        # 画进这个 HWND，所以句柄要由 UI 侧把控件交过来。
        self._video_hwnd = 0

        self._vlc = _create_vlc_instance()
        self._player = self._vlc.media_player_new()

        em = self._player.event_manager()
        em.event_attach(vlc.EventType.MediaPlayerEndReached, self._on_vlc_end)
        em.event_attach(vlc.EventType.MediaPlayerEncounteredError, self._on_vlc_error)

        self._timer = QTimer(self)
        self._timer.setInterval(self.TICK_MS)
        self._timer.timeout.connect(self._tick)

        self._fade_timer = QTimer(self)
        self._fade_timer.setInterval(self.FADE_STEP_MS)
        self._fade_timer.timeout.connect(self._on_fade_tick)

        self._safe_set_volume(self._volume)
        self._safe_set_rate(self._rate)

    # ================================================================ 播放控制
    def play(self, path: str, start_ms: int = 0) -> bool:
        """播放指定文件。start_ms > 0 表示起播后跳到该位置（续播用）。

        返回 True 表示 VLC 已接受并开始播放。
        """
        if self._released:
            return False

        start_ms = max(0, int(start_ms))
        self._pending_seek_ms = 0     # 起播失败时不能把上一次的目标留下
        # 上一次的渐变（比如连点"下一首"时还没跑完的淡出）直接丢掉
        self.cancel_fade(restore=False)
        # 起播前先压到 0：宁可从静音淡进来，也不要先"啪"一声再变小声
        muting = self._fade_enabled and self._volume > 0
        if muting:
            self._safe_set_volume(0)

        media = None
        try:
            # 复用一个 media_player 换曲时，先把它拉回 Stopped 再装载：
            # Error/Ended 状态下直接 set_media 在部分 libvlc 版本上会留下
            # 上一条媒体的错误/结束事件，让新曲目刚起播就被误判成失败。
            try:
                if self._player.get_state() not in (vlc.State.Stopped,
                                                    vlc.State.NothingSpecial):
                    self._player.stop()
            except Exception:
                pass
            media = self._vlc.media_new(path)
            if media is None:
                self._unmute_if(muting)
                self.error.emit(f"播放失败: 无法创建媒体 {path}")
                return False
            # set_media 内部会 retain 一份引用，之后本对象的这份可以释放，
            # 否则每切一首歌都会泄漏一个 media 描述符。
            self._player.set_media(media)
            # 换媒体后重新挂一次画面输出：个别 libvlc 版本在 set_media 时会把
            # 之前设过的 hwnd 丢掉，表现出来就是"第二段视频开始只剩声音"。
            self._apply_video_output()
        except Exception as e:
            self._unmute_if(muting)
            self.error.emit(f"播放失败: {e}")
            return False
        finally:
            if media is not None:
                try:
                    media.release()
                except Exception:
                    pass

        try:
            rc = self._player.play()
            # 换媒体时个别 libvlc 版本会把 rate 重置回 1.0，这里补一次
            self._safe_set_rate(self._rate)
        except Exception as e:
            self._unmute_if(muting)
            self.error.emit(f"播放失败: {e}")
            return False

        if rc == -1:
            # libvlc 明确拒绝播放：保持"停止"状态，不启动进度轮询，
            # 也不发 state_changed("playing")，避免 UI 显示正在播放。
            self._duration = 0
            self._last_tick_cur = 0
            self._jump_pending = False
            self._pending_play = False
            self._pause_when_ready = False
            self._timer.stop()
            self._unmute_if(muting)
            self.state_changed.emit("stopped")
            self.position_changed.emit(0, 0)
            self.error.emit(f"播放失败: VLC 无法开始播放 {path}")
            return False

        self._duration = 0
        self._last_tick_cur = 0
        self._jump_pending = True     # 新媒体从头开始，第一拍以引擎值为准
        self._pending_seek_ms = start_ms
        self._pending_play = True
        self._pause_when_ready = False
        self._timer.start()

        # 音量再压一次 0（上面 play 期间可能被别处改过），等真正出声再淡入
        if muting:
            self.fade_in()
        self.position_changed.emit(0, 0)
        self.state_changed.emit("playing")
        return True

    def pause(self):
        """暂停。"""
        if self._released:
            return
        # 渐变中暂停：把音量立刻拨回目标值，否则会停在半截/静音上
        self.cancel_fade()
        st = self._vlc_state()
        if st == "playing":
            self._do_pause()
        elif st == "paused":
            # 已经暂停了：顺手把可能残留的 pending 标记清掉，避免 UI 误判
            self._pending_play = False
        elif st in ("opening", "buffering") or self._pending_play:
            self._pause_when_ready = True

    def resume(self):
        if self._released:
            return
        self._pause_when_ready = False
        if self._vlc_state() != "paused":
            return
        try:
            self._player.pause()
        except Exception as e:
            self.error.emit(f"恢复失败: {e}")
            return
        # 暂停期间时间戳停在原地，续播时先把基准对齐，避免第一帧被判成"卡顿"后补一格
        self._last_tick_cur = self.current_time()
        self._jump_pending = True
        self._timer.start()
        self.state_changed.emit("playing")

    def stop(self):
        if self._released:
            return
        self.cancel_fade()
        try:
            if self._vlc_state() != "stopped":
                self._player.stop()
        except Exception:
            pass
        self._duration = 0
        self._last_tick_cur = 0
        self._pending_play = False
        self._pending_seek_ms = 0
        self._pause_when_ready = False
        self._timer.stop()
        self.state_changed.emit("stopped")
        self.position_changed.emit(0, 0)

    def seek(self, ms: int) -> bool:
        """跳转到指定位置。返回 False 表示当前状态不接受 seek（停止/加载中）。"""
        if self._released:
            return False
        if self._vlc_state() not in ("playing", "paused"):
            return False
        try:
            self._player.set_time(int(ms))
        except Exception as e:
            self.error.emit(f"跳转失败: {e}")
            return False
        # 必须同步插值基准：_tick 用 _last_tick_cur 判断"时间戳是不是没推进"，
        # 跳转后不更新它的话，后退 seek 会被当成卡顿，此后每个 tick 都在旧值上
        # +100ms 假跑，真实位置永远追不上，进度条彻底失同步。
        self._last_tick_cur = max(0, int(ms))
        self._jump_pending = True     # 跳转后第一拍允许回退到真实值
        self._pause_when_ready = False
        return True

    # ================================================================ 淡入淡出
    @property
    def fade_enabled(self) -> bool:
        return self._fade_enabled

    def set_fade(self, enabled: bool):
        """开关淡入淡出（设置里勾掉时，正在进行的渐变立刻收尾回目标音量）。"""
        self._fade_enabled = bool(enabled)
        if not self._fade_enabled:
            self.cancel_fade()

    def is_fading(self) -> bool:
        return self._fade_active

    def can_fade_out(self) -> bool:
        """只有"真在出声、且音量不为 0"才需要淡出。"""
        return (self._fade_enabled and not self._released
                and self._volume > 0 and self._vlc_state() == "playing")

    def fade_out(self, then=None, ms: int | None = None) -> bool:
        """把当前音量渐降到 0，随后调用 then。

        返回 True 表示已经接管：调用方**不要**再去换曲，等回调里再换。
        返回 False 表示条件不满足（没在播/静音/关掉了淡入淡出），调用方照常处理。
        """
        if not self.can_fade_out():
            return False
        self._start_fade(self._volume, 0, ms or FADE_MS, then, wait_playing=False)
        return True

    def fade_in(self, ms: int | None = None):
        """从 0 渐升回目标音量。会等媒体真正出声后再开始计时。"""
        if self._released:
            return
        if not self._fade_enabled or self._volume <= 0:
            self._safe_set_volume(self._volume)
            return
        self._start_fade(0, self._volume, ms or FADE_MS, None, wait_playing=True)

    def cancel_fade(self, restore: bool = True):
        """中止当前渐变。restore=True 时把音量立刻恢复到目标值。

        回调会被丢掉 —— "取消"的含义就是这次换曲不做了，不能让淡出结束时
        再偷偷切一首。
        """
        self._fade_then = None
        self._fade_wait = False
        if not self._fade_active:
            return
        self._fade_active = False
        self._fade_timer.stop()
        if restore:
            self._safe_set_volume(self._volume)

    def _start_fade(self, from_v: int, to_v: int, ms: int, then, wait_playing: bool):
        self._fade_timer.stop()
        self._fade_active = True
        self._fade_from = max(0, int(from_v))
        self._fade_to = max(0, int(to_v))
        self._fade_dur = max(1, int(ms))
        # 等出声的那一路先不计时：否则媒体还在 opening，200ms 就白跑完了
        self._fade_t0 = 0.0 if wait_playing else time.monotonic()
        self._fade_then = then
        self._fade_wait = bool(wait_playing)
        self._fade_wait_deadline = time.monotonic() + 1.5 if wait_playing else 0.0
        self._safe_set_volume(self._fade_from)
        self._fade_timer.start()

    def _on_fade_tick(self):
        if self._released:
            self._fade_timer.stop()
            self._fade_active = False
            return
        if self._fade_wait:
            if self._vlc_state() != "playing":
                # 正常情况几十毫秒就出声了。但音频设备初始化慢、或者文件头
                # 有问题时可能一直停在 opening —— 那种情况下如果继续压着 0，
                # 用户看到"正在播放"却完全没声音，比没有淡入糟得多。
                if (self._fade_wait_deadline
                        and time.monotonic() >= self._fade_wait_deadline):
                    self._finish_fade()
                return
            self._fade_wait = False
            self._fade_t0 = time.monotonic()

        elapsed = (time.monotonic() - self._fade_t0) * 1000.0
        # 留半毫秒容差：浮点累加常常算出 199.999…，差一点点就多跑一拍
        if elapsed >= self._fade_dur - 0.5:
            self._finish_fade()
            return
        ratio = elapsed / self._fade_dur
        # 用线性插值而不是指数：200ms 太短，指数曲线听起来像"没渐变"
        self._safe_set_volume(
            int(round(self._fade_from + (self._fade_to - self._fade_from) * ratio)))

    def _finish_fade(self):
        self._fade_timer.stop()
        self._fade_active = False
        self._fade_wait = False
        self._safe_set_volume(self._fade_to)
        cb, self._fade_then = self._fade_then, None
        if cb is not None:
            cb()

    def _unmute_if(self, muting: bool):
        """起播前压到 0 之后失败了：别让音量停在 0。"""
        if muting:
            self._safe_set_volume(self._volume)

    # ================================================================ 画面输出
    def set_video_output(self, hwnd: int):
        """把画面输出挂到指定窗口句柄（Windows 的 HWND）。0 = 只要声音。

        非 Windows 平台 / libvlc 没编 Win32 输出时，python-vlc 里根本没有
        ``set_hwnd``，这里直接跳过 —— 音频播放不受影响。
        """
        if self._released:
            return
        self._video_hwnd = int(hwnd or 0)
        self._apply_video_output()

    def _apply_video_output(self):
        if self._released or not self._video_hwnd:
            return
        fn = getattr(self._player, "set_hwnd", None)
        if fn is None:
            return
        try:
            fn(self._video_hwnd)
        except Exception:
            pass

    # ================================================================ 属性
    def set_volume(self, v: int):
        self._volume = max(0, min(100, int(v)))
        # 用户主动拖音量：正在渐变就立刻收尾，别跟他抢控制权
        self.cancel_fade(restore=False)
        self._safe_set_volume(self._volume)

    @property
    def volume(self) -> int:
        return self._volume

    def set_rate(self, rate: float):
        """设置播放速度（1.0 为原速）。运行中立即生效，不需要重播。"""
        self._rate = self._normalize_rate(rate)
        self._safe_set_rate(self._rate)

    @property
    def rate(self) -> float:
        return self._rate

    @property
    def is_playing(self) -> bool:
        return self._vlc_state() == "playing"

    @property
    def is_paused(self) -> bool:
        return self._vlc_state() == "paused"

    def is_pending(self) -> bool:
        return self._pending_play

    @property
    def duration(self) -> int:
        return self._duration

    def current_time(self) -> int:
        if self._released:
            return 0
        try:
            return max(0, self._player.get_time())
        except Exception:
            return 0

    # ================================================================ 内部
    def _do_pause(self):
        try:
            self._player.pause()
        except Exception as e:
            self.error.emit(f"暂停失败: {e}")
            return
        # 已经真的暂停了，"等待起播"这个中间态就该结束。否则 _pending_play 会
        # 一直挂着（timer 已停，没人再清它），UI 侧 is_pending() 恒为 True，
        # 再按播放键会被判成"还在加载"而不做任何事，播放键彻底失效。
        self._pending_play = False
        self._pause_when_ready = False
        self._timer.stop()
        self.state_changed.emit("paused")

    def _vlc_state(self) -> str:
        if self._released:
            return "stopped"
        try:
            s = self._player.get_state()
        except Exception:
            return "stopped"
        if s == vlc.State.Playing:
            return "playing"
        if s == vlc.State.Paused:
            return "paused"
        if s in (vlc.State.Opening, vlc.State.Buffering):
            return "opening"
        return "stopped"

    def _apply_pending_seek(self):
        """起播后补一次定位：媒体还在 opening 时 set_time 会被忽略。"""
        ms = self._pending_seek_ms
        self._pending_seek_ms = 0
        if ms <= 0 or self._released:
            return
        try:
            self._player.set_time(int(ms))
        except Exception:
            return
        # 定位之后真实时间可能有一拍还没跟上，先让显示以引擎值为准一次，
        # 由 _tick 的 _jump_pending 分支接受真实位置。
        self._last_tick_cur = int(ms)
        self._jump_pending = True

    def _safe_set_volume(self, v):
        if self._released:
            return
        try:
            self._player.audio_set_volume(int(v))
        except Exception:
            pass

    def _safe_set_rate(self, rate: float):
        if self._released:
            return
        try:
            self._player.set_rate(float(rate))
        except Exception:
            pass

    @staticmethod
    def _normalize_rate(rate) -> float:
        """把任意输入收敛到 [RATE_MIN, RATE_MAX]；非法值回落到默认速度。"""
        try:
            r = float(rate)
        except (TypeError, ValueError):
            return DEFAULT_RATE
        if not math.isfinite(r):
            return DEFAULT_RATE
        return max(RATE_MIN, min(RATE_MAX, r))

    # ---- libvlc 事件线程 ----
    # MediaPlayerEndReached / EncounteredError 由 libvlc 自己的事件线程触发，
    # 不是 Qt 创建、也不属于主线程。在这里 emit 信号，Qt 无法保证按
    # QueuedConnection 投递，槽函数可能直接在 libvlc 线程里改 QWidget，
    # 造成随机崩溃。所以回调里只做一件事：把处理函数排到主线程事件循环。
    def _on_vlc_end(self, _event):
        if self._released:
            return
        QMetaObject.invokeMethod(self, "_handle_end", Qt.QueuedConnection)

    def _on_vlc_error(self, _event):
        if self._released:
            return
        QMetaObject.invokeMethod(self, "_handle_error", Qt.QueuedConnection)

    @pyqtSlot()
    def _handle_end(self):
        """在主线程执行：媒体自然结束。"""
        if self._released:
            return
        self._duration = 0
        self._last_tick_cur = 0
        self._pending_play = False
        self._pending_seek_ms = 0
        self._pause_when_ready = False

        self.position_changed.emit(0, 0)
        self.ended.emit()

    @pyqtSlot()
    def _handle_error(self):
        """在主线程执行：VLC 报错。"""
        if self._released:
            return

        self._duration = 0
        self._last_tick_cur = 0
        self._pending_play = False
        self._pending_seek_ms = 0
        self._pause_when_ready = False
        self.state_changed.emit("stopped")
        self.position_changed.emit(0, 0)
        self.error.emit("VLC 播放遇到错误（文件损坏或格式不支持）")
        # 单独一条信号告诉 UI "这首放不了"，UI 据此跳过当前曲目；
        # error 太笼统（seek/暂停失败也走它），不能用来做换曲决策。
        self.playback_failed.emit("文件损坏或格式不支持")

    def _tick(self):
        if self._released:
            return

        st = self._vlc_state()

        if self._pending_play and st == "playing":
            self._pending_play = False
            # 媒体刚打开时再补一次，防止换曲把倍速吃掉
            self._safe_set_rate(self._rate)
            self._apply_pending_seek()
            self.state_changed.emit("playing")
            if self._pause_when_ready:
                self._pause_when_ready = False
                self._do_pause()
                return

        try:
            length = self._player.get_length()
            if length > 0:
                self._duration = length

            real = max(0, self._player.get_time())
        except Exception:
            return

        if self._jump_pending:
            # seek / 换曲 / 续播后的第一拍：以引擎给出的真实位置为准
            self._jump_pending = False
            cur = real
        elif real > self._last_tick_cur:
            cur = real
        else:
            # 这一拍时间戳没往前走（取整、解码滞后、时钟修正）：
            # 最多补一拍保证进度平滑，但绝不低于上一拍——只能"停住"，不能"倒退"。
            # 旧写法无条件补 100ms 会把显示推到真实之前，等真实时钟追上来，
            # 就出现肉眼看到的那次"回跳到上一秒"。
            cur = max(self._last_tick_cur, real + self.TICK_MS)

        if self._duration > 0 and cur > self._duration:
            cur = min(cur, self._duration)

        self._last_tick_cur = cur
        self.position_changed.emit(cur, self._duration)

    # ================================================================ 释放
    def release(self):
        if self._released:
            return
        self._released = True
        self._fade_then = None
        self._fade_active = False
        self._fade_timer.stop()
        self._timer.stop()
        for fn in (self._player.stop, self._player.release, self._vlc.release):
            try:
                fn()
            except Exception:
                pass
