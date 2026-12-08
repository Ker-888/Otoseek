"""淡入淡出单元测试。不需要真的出声：音量输出和播放状态都被替换成假的，
时间用可控的假时钟推进。

    python tests/test_fade.py

需要 PyQt5 + libvlc（引擎构造时会建一个 libvlc 实例，但不播任何东西）。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import isolate                       # noqa: E402  (设置 VLC 路径 + 测试沙箱)
isolate.import_entry()

from PyQt5.QtWidgets import QApplication        # noqa: E402

import core.player_engine as pe                 # noqa: E402

_failed = []


def check(name, got, want):
    ok = got == want
    print(f"  {'ok  ' if ok else 'FAIL'} {name}: {got!r}")
    if not ok:
        _failed.append(f"{name}: got {got!r}, want {want!r}")


class Clock:
    """可手动推进的假时钟。"""
    def __init__(self, t=100.0):
        self.t = t

    def __call__(self):
        return self.t

    def advance(self, seconds):
        self.t += seconds


def make_engine(clock, volume=80, fade=True, state="playing"):
    eng = pe.PlayerEngine(volume=volume, rate=1.0, fade=fade)
    applied = []
    eng._safe_set_volume = lambda v: applied.append(int(v))
    eng._vlc_state = lambda: state
    return eng, applied


def main():
    app = QApplication(sys.argv)          # noqa: F841  (QTimer 需要事件循环对象)
    clock = Clock()
    real_monotonic = pe.time.monotonic
    pe.time.monotonic = clock             # 只在本进程内替换
    engines = []
    try:
        # ---------- 淡入 ----------
        print("淡入：0 → 目标音量，等出声后才开始计时")
        eng, applied = make_engine(clock)
        engines.append(eng)
        eng.fade_in()
        check("起始立刻压到 0", applied[-1], 0)
        check("正在渐变", eng.is_fading(), True)

        eng._on_fade_tick()               # 这一拍只负责"确认已出声 + 起表"
        check("确认出声时仍在 0", applied[-1], 0)
        clock.advance(0.1)
        eng._on_fade_tick()
        mid = applied[-1]
        check("走到一半大约一半音量", 30 <= mid <= 50, True)
        clock.advance(0.1)
        eng._on_fade_tick()
        check("200ms 后到目标值", applied[-1], 80)
        check("渐变已结束", eng.is_fading(), False)
        check("音量单调不降", applied == sorted(applied), True)

        # ---------- 淡出 ----------
        print("淡出：目标音量 → 0，结束后回调（此时才换曲）")
        eng, applied = make_engine(clock)
        engines.append(eng)
        fired = []
        ok = eng.fade_out(then=lambda: fired.append("switch"))
        check("接管了这次换曲", ok, True)
        check("起始音量正确", applied[-1], 80)
        clock.advance(0.1)
        eng._on_fade_tick()
        check("中途已压低", 30 <= applied[-1] <= 50, True)
        check("回调还没触发", fired, [])
        clock.advance(0.1)
        eng._on_fade_tick()
        check("归零", applied[-1], 0)
        check("回调在归零后触发", fired, ["switch"])

        # ---------- 不满足条件时不接管 ----------
        print("不该淡出的情况")
        eng, applied = make_engine(clock, volume=0)
        engines.append(eng)
        check("音量 0 不淡出", eng.fade_out(then=lambda: None), False)
        eng2, applied2 = make_engine(clock, state="paused")
        engines.append(eng2)
        check("没在播放不淡出", eng2.fade_out(then=lambda: None), False)
        eng3, applied3 = make_engine(clock, fade=False)
        engines.append(eng3)
        check("关掉开关不淡出", eng3.fade_out(then=lambda: None), False)
        eng3.fade_in()
        check("关掉开关时直接给到目标音量", applied3[-1], 80)

        # ---------- 拖音量 / 暂停要能中断渐变 ----------
        print("用户操作打断渐变")
        eng, applied = make_engine(clock)
        engines.append(eng)
        eng.fade_in()
        eng._on_fade_tick()
        clock.advance(0.05)
        eng._on_fade_tick()
        eng.set_volume(35)
        check("拖音量后立刻生效", applied[-1], 35)
        check("渐变被取消", eng.is_fading(), False)
        check("目标音量已更新", eng.volume, 35)

        eng2, applied2 = make_engine(clock)
        engines.append(eng2)
        eng2.fade_in()
        eng2._on_fade_tick()
        clock.advance(0.05)
        eng2._on_fade_tick()
        eng2.cancel_fade()
        check("取消后音量回到目标值", applied2[-1], 80)

        # ---------- 一直等不到出声：不能把音量永远压在 0 ----------
        print("媒体迟迟不进入 playing 时的兜底")
        eng, applied = make_engine(clock, state="opening")
        engines.append(eng)
        eng.fade_in()
        for _ in range(3):
            clock.advance(0.2)
            eng._on_fade_tick()
        check("等待期间保持静音", applied[-1], 0)
        check("仍在等待", eng.is_fading(), True)
        clock.advance(1.2)                  # 超过 1.5s 的等待上限
        eng._on_fade_tick()
        check("超时后直接给到目标音量", applied[-1], 80)
        check("不再卡在渐变里", eng.is_fading(), False)

        # ---------- 淡出被取消：回调不能再偷偷切歌 ----------
        print("淡出中途取消")
        eng, applied = make_engine(clock)
        engines.append(eng)
        fired = []
        eng.fade_out(then=lambda: fired.append("switch"))
        clock.advance(0.05)
        eng._on_fade_tick()
        before = len(applied)
        eng.cancel_fade(restore=False)      # 不恢复音量（调用方马上要播新歌）
        clock.advance(0.3)
        check("取消后不再回调", fired, [])
        check("restore=False 不写音量", len(applied), before)
        check("渐变已终止", eng.is_fading(), False)
    finally:
        pe.time.monotonic = real_monotonic
        for eng in engines:
            try:
                eng.release()
            except Exception:
                pass
        isolate.cleanup_registry()

    print()
    if _failed:
        print(f"{len(_failed)} 个断言失败：")
        for f in _failed:
            print("  -", f)
        return 1
    print("全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
