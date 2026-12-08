"""自定义主题（调色板 + QSS 渲染）单元测试。不依赖 Qt，直接跑：

    python tests/test_theme.py

关注点：十六进制解析容错、派生配色的可读性下限、渲染不残留占位符。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import styles                                    # noqa: E402
from config.settings import THEME_CHOICES, THEME_CUSTOM      # noqa: E402
from config.theme import (ThemeSpec, contrast_ratio, derive_palette,  # noqa: E402
                          hex_to_rgb, normalize_hex, readable_on, WHITE,
                          BLACK)

_failed = []


def check(name, got, want):
    ok = got == want
    print(f"  {'ok  ' if ok else 'FAIL'} {name}: {got!r}")
    if not ok:
        _failed.append(f"{name}: got {got!r}, want {want!r}")


def test_hex():
    print("十六进制解析")
    check("短写展开", normalize_hex("abc"), "#AABBCC")
    check("带 # 小写", normalize_hex("#e91e63"), "#E91E63")
    check("首尾空格", normalize_hex("  #00C853 "), "#00C853")
    check("非法输入", normalize_hex("zzz123"), None)
    check("位数不对", normalize_hex("#12345"), None)
    check("非字符串", normalize_hex(None), None)


SEEDS = ["#2E8DB5", "#E91E63", "#00C853", "#FFC107", "#8A7F6D", "#FFFFFF", "#000000"]


def test_palette_contrast():
    print("派生配色的可读性下限")
    for seed in SEEDS:
        for dark in (False, True):
            p = derive_palette(seed, dark)
            c_fg = contrast_ratio(hex_to_rgb(p["fg"]), hex_to_rgb(p["bg"]))
            c_btn = contrast_ratio(hex_to_rgb(p["on_accent"]),
                                   hex_to_rgb(p["accent"]))
            tag = f"{seed} dark={dark}"
            check(f"{tag} 正文对比度 >= 7", c_fg >= 7.0, True)
            check(f"{tag} 按钮文字对比度 >= 3", c_btn >= 3.0, True)
            check(f"{tag} 无残留占位符",
                  "$" in p["bg"] or "$" in p["accent"], False)


def test_readable_on():
    print("按钮文字黑白选择")
    check("亮黄底用黑字", readable_on(hex_to_rgb("#FFC107")) in (BLACK,), True)
    check("中蓝底用白字", readable_on(hex_to_rgb("#2E8DB5")) in (WHITE,), True)


def test_achromatic():
    print("白/灰/黑种子应派生灰阶主题（不能凭空长出红色）")
    for seed in ("#FFFFFF", "#808080", "#000000"):
        for dark in (False, True):
            p = derive_palette(seed, dark)
            gray = all(len(set(hex_to_rgb(p[k]))) == 1
                       for k in ("bg", "fg", "accent"))
            check(f"{seed} dark={dark} 是灰阶", gray, True)


def test_render():
    print("QSS 渲染")
    specs = [ThemeSpec(t) for t in THEME_CHOICES]
    specs += [ThemeSpec(THEME_CUSTOM, "#E91E63", False),
              ThemeSpec(THEME_CUSTOM, "#00C853", True),
              # 没给种子色也要能渲染（回落默认）
              ThemeSpec(THEME_CUSTOM, "", False)]
    for spec in specs:
        m, f, d = (styles.main_qss(spec), styles.float_qss(spec),
                   styles.dialog_qss(spec))
        tag = f"{spec.base}{'/' + spec.seed if spec.seed else ''}{'/dark' if spec.dark else ''}"
        check(f"{tag} 三段 QSS 都非空", all(len(x) > 200 for x in (m, f, d)), True)
        check(f"{tag} 无占位符残留", any("$" in x for x in (m, f, d)), False)
        fill, track, alpha = styles.float_bar_colors(spec)
        check(f"{tag} 进度条颜色合法",
              fill.startswith("#") and track.startswith("#") and 0 <= alpha <= 1, True)


def main():
    for fn in (test_hex, test_palette_contrast, test_readable_on,
               test_achromatic, test_render):
        fn()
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
