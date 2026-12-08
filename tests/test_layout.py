"""两栏布局 + 视频/音频画面切换的回归测试。

    python tests/test_layout.py

需要 PyQt5 + libvlc（会真的建出一个 PlayerEngine，但不播任何东西）。
断言的是"结构"：两栏宽度、视频页/占位页切换、哪些扩展名算视频、全屏开关。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import isolate                                  # noqa: E402  (设置 VLC 路径 + 测试沙箱)
isolate.import_entry()

from PyQt5.QtWidgets import QApplication        # noqa: E402

from config.settings import (SIDE_PANEL_W, VIDEO_EXTS,   # noqa: E402
                             WIN_DEFAULT_H, WIN_DEFAULT_W)
from core.app_context import AppContext         # noqa: E402
from ui.main_window import MainWindow           # noqa: E402

_failed = []


def check(name, got, want):
    ok = got == want
    print(f"  {'ok  ' if ok else 'FAIL'} {name}: {got!r}")
    if not ok:
        _failed.append(f"{name}: got {got!r}, want {want!r}")


def test_layout(win, app):
    print("两栏布局")
    win.resize(WIN_DEFAULT_W, WIN_DEFAULT_H)
    app.processEvents()
    stage = win.stage.geometry()
    panel = win._panel.geometry()
    check("窗口默认宽度", win.width(), WIN_DEFAULT_W)
    check("窗口默认高度", win.height(), WIN_DEFAULT_H)
    check("右栏固定宽度", panel.width(), SIDE_PANEL_W)
    check("左栏比右栏宽", stage.width() > panel.width(), True)
    # 左栏 + 间距 + 右栏 + 两侧留白 = 窗口宽度（横向没有溢出）
    check("两栏合计不超出窗口", stage.right() + 10 + panel.width() <= win.width(), True)
    check("左栏高度撑满", stage.height() > 300, True)

    # 左下两排按钮不能越过左栏右边界
    left_right = stage.x() + stage.width()
    for name in ("btn_prev", "btn_next", "vol", "btn_settings", "btn_tray"):
        w = getattr(win, name)
        g = w.geometry()
        check(f"{name} 在左栏内", g.x() + g.width() <= left_right, True)


def test_video_detect(win):
    print("视频/音频判定")
    for ext in (".mp4", ".MKV", ".avi", ".webm"):
        check(f"{ext} 判成视频", win._is_video("d:/a/b" + ext), True)
    for ext in (".mp3", ".flac", ".wav", ".m4a"):
        check(f"{ext} 判成音频", win._is_video("d:/a/b" + ext), False)
    check("空路径不崩", win._is_video(""), False)
    check("扩展名表非空", len(VIDEO_EXTS) > 5, True)


def test_stage_switch(win, app):
    print("画面页切换")
    win._set_stage_video(False)
    app.processEvents()
    check("默认是 ▷ 占位页", win.stage.currentWidget() is win._stage_holder, True)
    win._set_stage_video(True)
    app.processEvents()
    check("切到视频页", win.stage.currentWidget() is win.video_widget, True)
    check("视频页铺满画面区", win.video_widget.width(), win.stage.width() - 2)
    win._set_stage_text("a" * 120 + ".mp4")
    check("说明文字已写入", win.stage_text.text() != "", True)
    win._set_stage_video(False)
    check("切回占位页", win.stage.currentWidget() is win._stage_holder, True)


def test_fullscreen(win, app):
    print("全屏只对视频开放")
    win._set_stage_video(False)
    win._toggle_fullscreen()
    check("没有画面时不进全屏", win.isFullScreen(), False)
    win.ctx.playlist.set_items(["d:/a/片.mp4"])
    win._set_stage_video(True)          # 等价于"视频已经起播"
    win._toggle_fullscreen()
    app.processEvents()
    check("视频可以全屏", win.isFullScreen(), True)
    check("全屏收起标题栏", win.title_bar.isVisible(), False)
    check("全屏收起目录", win._panel.isVisible(), False)
    win._on_escape()
    app.processEvents()
    check("Esc 退出全屏", win.isFullScreen(), False)
    check("标题栏回来了", win.title_bar.isVisible(), True)
    check("目录回来了", win._panel.isVisible(), True)


def test_alignment(win, app):
    print("底部两排对齐")
    win.resize(WIN_DEFAULT_W, WIN_DEFAULT_H)
    app.processEvents()
    app.processEvents()          # 第一次布局完 _align_opts_row 会再改一次占位

    prev_g, next_g = win.btn_prev.geometry(), win.btn_next.geometry()
    box = win._opts_box.geometry()
    btn_center = (prev_g.x() + next_g.x() + next_g.width()) / 2.0
    box_center = box.x() + box.width() / 2.0
    check("模式/速度 在按钮排下方居中", abs(box_center - btn_center) <= 2, True)

    stage = win.stage.geometry()
    vol_right = win.vol.geometry().x() + win.vol.width()
    check("音量右边缘贴住左栏右边", abs(vol_right - (stage.x() + stage.width())) <= 2, True)
    check("音量在设置/托盘那一排的正上方",
          win.vol.geometry().y() < win.btn_tray.geometry().y(), True)
    # 换宽度后仍然对齐（对齐逻辑是按几何算的，不是写死缩进）
    win.resize(1400, 820)
    app.processEvents()
    app.processEvents()
    prev_g, next_g = win.btn_prev.geometry(), win.btn_next.geometry()
    box = win._opts_box.geometry()
    check("1400 宽下依然居中",
          abs((box.x() + box.width() / 2.0)
              - (prev_g.x() + next_g.x() + next_g.width()) / 2.0) <= 2, True)
    win.resize(WIN_DEFAULT_W, WIN_DEFAULT_H)
    app.processEvents()


def main():
    app = QApplication(sys.argv)
    ctx = AppContext()
    win = MainWindow(ctx)
    win.show()
    app.processEvents()
    try:
        test_layout(win, app)
        test_alignment(win, app)
        test_video_detect(win)
        test_stage_switch(win, app)
        test_fullscreen(win, app)
    finally:
        win._quitting = True
        win.close()
        ctx.engine.release()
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
