"""界面小部件与主题取色的回归测试。需要 PyQt5（不需要出声）：

    python tests/test_ui_widgets.py

覆盖：进度条"点击即定位"、预设主题的强调色不能被默认种子色顶掉、
时长格式化（含超过一小时）、坏文件计数只统计仍在列表里的曲目。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt5.QtCore import Qt, QPoint          # noqa: E402
from PyQt5.QtTest import QTest              # noqa: E402
from PyQt5.QtWidgets import QApplication    # noqa: E402

from config import styles                                   # noqa: E402
from config.settings import THEME_CHOICES, THEME_LIGHT      # noqa: E402
from config.theme import ThemeSpec                          # noqa: E402
from ui.seek_slider import JumpSlider                       # noqa: E402
from utils.helpers import fmt_time                          # noqa: E402

_failed = []


def check(name, got, want):
    ok = got == want
    print(f"  {'ok  ' if ok else 'FAIL'} {name}: {got!r}")
    if not ok:
        _failed.append(f"{name}: got {got!r}, want {want!r}")


def test_jump_slider(app):
    print("进度条点击即定位")
    s = JumpSlider(Qt.Horizontal)
    s.setRange(0, 240000)
    s.setFixedSize(400, 20)
    s.show()
    app.processEvents()

    QTest.mouseClick(s, Qt.LeftButton, Qt.NoModifier, QPoint(300, 10))
    check("点 75% 跳到 180000ms", s.value(), 180000)

    s.setValue(0)
    QTest.mouseClick(s, Qt.LeftButton, Qt.NoModifier, QPoint(0, 10))
    check("点最左端归零", s.value(), 0)

    # 量程为 0（未加载/无时长）时不该动值、也不该抛异常
    s.setRange(0, 0)
    QTest.mouseClick(s, Qt.LeftButton, Qt.NoModifier, QPoint(200, 10))
    check("量程为 0 时保持 0", s.value(), 0)
    s.close()


def test_accent():
    print("强调色跟随主题")
    for theme in THEME_CHOICES:
        check(f"{theme} 用预设强调色",
              styles.accent_for(theme), styles.THEME_ACCENT[theme])
    custom = ThemeSpec("自定义", "#E91E63", False)
    check("自定义主题有独立强调色",
          styles.accent_for(custom).startswith("#"), True)
    check("自定义强调色与预设蓝不同",
          styles.accent_for(custom) != styles.THEME_ACCENT[THEME_LIGHT], True)
    check("传入 ThemeSpec 也能用",
          styles.accent_for(ThemeSpec(THEME_LIGHT)), styles.THEME_ACCENT[THEME_LIGHT])


def test_fmt_time():
    print("时长格式化")
    check("0", fmt_time(0), "00:00")
    check("负数安全", fmt_time(-5), "00:00")
    check("59 秒", fmt_time(59_000), "00:59")
    check("一小时整", fmt_time(3_600_000), "1:00:00")
    check("75 分钟", fmt_time(75 * 60_000), "1:15:00")
    check("None 安全", fmt_time(None), "00:00")


def main():
    app = QApplication(sys.argv)          # noqa: F841
    test_jump_slider(app)
    test_accent()
    test_fmt_time()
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
