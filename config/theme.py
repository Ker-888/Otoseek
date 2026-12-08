# -*- coding: utf-8 -*-
"""主题调色板：把"用户指定的一个十六进制颜色"派生成整套语义色。

为什么不用"再加一套手写 QSS"：现有 10 套主题是手写的（每套 3 段），
想支持任意颜色就只能把颜色枚举出来，用户实际选不了。这里改成
「种子色 + 明暗 → 语义色表」，再由 styles.py 里的**一份模板**渲染。

全部用 colorsys 计算，不依赖 Qt —— 方便单测，也方便以后拿去做预览色块。
"""
import colorsys
from dataclasses import dataclass

from config.settings import THEME_CUSTOM

WHITE = (255, 255, 255)
BLACK = (17, 17, 17)          # 不用纯黑：压在彩色上会发脏
DEFAULT_SEED = "#2E8DB5"      # 和默认主题（简素）的强调色一致


@dataclass(frozen=True)
class ThemeSpec:
    """一次主题选择。base 是预设主题名；等于 THEME_CUSTOM 时看 seed/dark。"""

    base: str
    seed: str = ""
    dark: bool = False

    @property
    def is_custom(self) -> bool:
        return self.base == THEME_CUSTOM


def as_spec(theme) -> ThemeSpec:
    """把 str / dict / ThemeSpec 统一成 ThemeSpec（老调用点仍传字符串）。"""
    if isinstance(theme, ThemeSpec):
        return theme
    if isinstance(theme, dict):
        return ThemeSpec(theme.get("theme", theme.get("base", "")),
                         theme.get("seed", ""), bool(theme.get("dark", False)))
    return ThemeSpec(str(theme))


# ================================================================ 颜色工具
def normalize_hex(text) -> str | None:
    """'abc' / '#abc' / '#AABBCC' / 'aabbcc' → '#AABBCC'；非法返回 None。"""
    if not isinstance(text, str):
        return None
    s = text.strip().lstrip("#").strip()
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) != 6 or any(c not in "0123456789abcdefABCDEF" for c in s):
        return None
    return "#" + s.upper()


def hex_to_rgb(text) -> tuple[int, int, int] | None:
    h = normalize_hex(text)
    if h is None:
        return None
    return int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)


def rgb_to_hex(rgb) -> str:
    r, g, b = (max(0, min(255, int(round(c)))) for c in rgb)
    return f"#{r:02X}{g:02X}{b:02X}"


def rgba(rgb, alpha: float) -> str:
    r, g, b = (max(0, min(255, int(round(c)))) for c in rgb)
    return f"rgba({r}, {g}, {b}, {max(0.0, min(1.0, alpha)):g})"


def _hsv(h: float, s: float, v: float) -> tuple[int, int, int]:
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, max(0.0, min(1.0, s)),
                                  max(0.0, min(1.0, v)))
    return int(r * 255), int(g * 255), int(b * 255)


def _hsv_of(rgb):
    r, g, b = (c / 255.0 for c in rgb)
    return colorsys.rgb_to_hsv(r, g, b)


def _mix(a, b, t: float) -> tuple[int, int, int]:
    """a、b 之间线性插值（t=0 取 a）。"""
    t = max(0.0, min(1.0, t))
    return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))


def luminance(rgb) -> float:
    """WCAG 相对亮度。"""
    def channel(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg, bg) -> float:
    """两色的对比度（1~21）。4.5 是正文可读的常用门槛。"""
    a, b = luminance(fg), luminance(bg)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def ensure_contrast(fg, bg, minimum: float = 4.5):
    """把 fg 往黑/白方向推，直到和 bg 的对比度达标。"""
    if contrast_ratio(fg, bg) >= minimum:
        return tuple(fg)
    # 目标色：离 bg 更远的那一端
    target = BLACK if luminance(bg) > 0.4 else WHITE
    for step in range(1, 21):
        cand = _mix(fg, target, step / 20.0)
        if contrast_ratio(cand, bg) >= minimum:
            return tuple(cand)
    return tuple(target)


def readable_on(bg) -> tuple[int, int, int]:
    """放在 bg 上的文字该用黑还是白。

    不用"谁对比度高就用谁"——中等明度的蓝/红上，算出来常常是黑字，
    但按钮上白字更符合预期。所以只要白字达到 3:1（AA 大字门槛）就用白，
    只有强调色很浅（比如鹅黄）时才退成黑字。
    """
    return WHITE if contrast_ratio(WHITE, bg) >= 3.0 else BLACK


# ================================================================ 派生整套配色
def derive_palette(seed: str | None = None, dark: bool = False) -> dict:
    """由种子色派生 QSS 需要的所有颜色（值都是可直接拼进 QSS 的字符串）。

    派生规则刻意贴合现有主题的观感（浅色系：极浅底 + 深同色字 + 中间调强调色；
    深色系：低饱和深底 + 亮同色字 + 更亮的强调色），这样自定义出来的结果
    和手写的 10 套不会有割裂感。
    """
    seed_rgb = hex_to_rgb(seed) or hex_to_rgb(DEFAULT_SEED)
    h, s, v = _hsv_of(seed_rgb)
    # 无彩色种子（白/灰/黑）h=0，如果按 max(s, 某值) 强行上饱和度，
    # 会从一个"白"里派生出红色强调色。这种情况保持灰阶，只调明度。
    chromatic = s >= 0.06

    def _sat(floor_at, lo=None, hi=None):
        """按种子色的饱和度取一档。

        只给一个参数 = "至少要有这么多饱和度"（强调色用）；
        给三个参数 = "按比例缩放后夹在 [lo, hi]"（背景/文字/边框用）。
        无彩色种子一律返回 0，保证白/灰/黑种子派生出的是灰阶主题。
        """
        if not chromatic:
            return 0.0
        if lo is None:
            return max(s, floor_at)
        return min(max(s * floor_at, lo), hi)

    if dark:
        bg = _hsv(h, min(s * 0.30, 0.16), 0.115)
        surface = _hsv(h, min(s * 0.28, 0.15), 0.155)
        border = _hsv(h, _sat(0.22, 0.0, 0.16), 0.27)
        fg = ensure_contrast(_hsv(h, _sat(0.12, 0.0, 0.06), 0.88), bg, 7.0)
        fg_dim = ensure_contrast(_hsv(h, _sat(0.10, 0.0, 0.06), 0.58), bg, 3.2)
        # 深底上的强调色必须够亮，否则按钮/选中行会糊在背景里
        av = max(v, 0.80)
        accent = _hsv(h, _sat(0.50), av)
        accent_hover = _hsv(h, _sat(0.55), min(1.0, av * 1.16))
        accent_press = _hsv(h, _sat(0.55), max(0.0, av * 0.84))
        float_alpha = 0.90
        # SeekBar 要的是 (颜色, 透明度) 两个参数，所以这里给纯 hex + alpha
        bar_track, bar_track_alpha = fg, 0.18
        ctrl_base, ctrl_hover, ctrl_press = (0.08, 0.18, 0.30)
    else:
        bg = _hsv(h, min(s * 0.18, 0.07), 0.965)
        surface = _hsv(h, min(s * 0.10, 0.045), 1.0)
        border = _hsv(h, _sat(0.45, 0.10, 0.35), 0.88)
        fg = ensure_contrast(_hsv(h, _sat(0.70, 0.30, 0.80), 0.24), bg, 7.0)
        fg_dim = ensure_contrast(_hsv(h, _sat(0.55, 0.22, 0.60), 0.42), bg, 3.2)
        # 浅底上的强调色要压暗一档，不然按钮上的白字看不清
        base_v = min(max(v, 0.42), 0.82)
        accent = _hsv(h, _sat(0.55), base_v)
        accent_hover = _hsv(h, _sat(0.60), base_v * 0.78)
        accent_press = _hsv(h, _sat(0.60), base_v * 0.62)
        float_alpha = 0.94
        bar_track, bar_track_alpha = accent, 0.22
        ctrl_base, ctrl_hover, ctrl_press = (0.10, 0.24, 0.45)

    on_accent = readable_on(accent)
    track = _mix(border, bg, 0.15)

    return {
        "bg": rgb_to_hex(bg),
        "surface": rgb_to_hex(surface),
        "border": rgb_to_hex(border),
        "fg": rgb_to_hex(fg),
        "fg_dim": rgb_to_hex(fg_dim),
        "accent": rgb_to_hex(accent),
        "accent_hover": rgb_to_hex(accent_hover),
        "accent_press": rgb_to_hex(accent_press),
        "on_accent": rgb_to_hex(on_accent),
        "accent_soft": rgba(accent, 0.12),
        "accent_soft_hover": rgba(accent, 0.22),
        "track": rgb_to_hex(track),
        "border_soft": rgba(fg, 0.18),
        # 悬浮窗：半透明容器 + 同色系控件
        "float_bg": rgba(bg, float_alpha),
        "float_border": rgba(accent, 0.30) if not dark else rgba(fg, 0.16),
        "float_ctrl": rgba(accent, ctrl_base) if not dark else rgba(fg, ctrl_base),
        "float_ctrl_hover": rgba(accent, ctrl_hover) if not dark else rgba(fg, ctrl_hover),
        "float_ctrl_press": rgba(accent, ctrl_press) if not dark else rgba(fg, ctrl_press),
        "bar_fill": rgb_to_hex(accent),
        "bar_track": rgb_to_hex(bar_track),
        "bar_track_alpha": bar_track_alpha,
    }


def palette_for(spec) -> dict:
    spec = as_spec(spec)
    return derive_palette(spec.seed or DEFAULT_SEED, spec.dark)
