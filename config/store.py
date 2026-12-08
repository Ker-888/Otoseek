# -*- coding: utf-8 -*-
"""持久化配置读写。封装 QSettings，UI/core 不直接碰 QSettings。"""
from PyQt5.QtCore import QSettings

from config.settings import (
    ORG_NAME, APP_NAME, StoreKeys, BOOL_OPTIONS,
    DEFAULT_VOLUME, DEFAULT_MODE, PlayMode,
    DEFAULT_RATE, RATE_CHOICES,
    THEME_LIGHT, THEME_DARK, THEME_CHOICES, THEME_CUSTOM,
)
from config.theme import ThemeSpec, as_spec, normalize_hex, DEFAULT_SEED


class Store:
    def __init__(self):
        self._s = QSettings(ORG_NAME, APP_NAME)

    # ---------- 悬浮窗坐标 ----------
    def load_float_pos(self):
        """返回 (x, y) 或 None（表示未设置过）。"""
        x = self._s.value(StoreKeys.FLOAT_X, None, type=int)
        y = self._s.value(StoreKeys.FLOAT_Y, None, type=int)
        if x is None or y is None:
            return None
        return x, y

    def save_float_pos(self, x: int, y: int):
        self._s.setValue(StoreKeys.FLOAT_X, int(x))
        self._s.setValue(StoreKeys.FLOAT_Y, int(y))

    # ---------- 主窗口几何 ----------
    def load_window_geometry(self):
        """返回 (x, y, w, h, maximized)；任一值缺失就返回 None。"""
        vals = [self._s.value(k, None, type=int) for k in
                (StoreKeys.WIN_X, StoreKeys.WIN_Y, StoreKeys.WIN_W, StoreKeys.WIN_H)]
        if any(v is None for v in vals) or vals[2] <= 0 or vals[3] <= 0:
            return None
        maximized = self._s.value(StoreKeys.WIN_MAX, False, type=bool)
        return vals[0], vals[1], vals[2], vals[3], bool(maximized)

    def save_window_geometry(self, x: int, y: int, w: int, h: int, maximized: bool):
        for key, val in ((StoreKeys.WIN_X, x), (StoreKeys.WIN_Y, y),
                         (StoreKeys.WIN_W, w), (StoreKeys.WIN_H, h)):
            self._s.setValue(key, int(val))
        self._s.setValue(StoreKeys.WIN_MAX, bool(maximized))

    # ---------- 音量 ----------
    def load_volume(self) -> int:
        return self._s.value(StoreKeys.VOLUME, DEFAULT_VOLUME, type=int)

    def save_volume(self, v: int):
        self._s.setValue(StoreKeys.VOLUME, int(v))

    # ---------- 模式 ----------
    def load_mode(self) -> PlayMode:
        name = self._s.value(StoreKeys.MODE, DEFAULT_MODE.name, type=str)
        try:
            return PlayMode[name]
        except KeyError:
            return DEFAULT_MODE

    def save_mode(self, mode: PlayMode):
        self._s.setValue(StoreKeys.MODE, mode.name)

    # ---------- 播放速度 ----------
    def load_rate(self) -> float:
        """读播放速度。只接受 UI 提供的档位，脏数据回落到默认 1.0×。"""
        try:
            rate = self._s.value(StoreKeys.RATE, DEFAULT_RATE, type=float)
        except (TypeError, ValueError):
            # 配置被手工改成了非数字（QSettings 的 type 转换会直接抛异常）
            return DEFAULT_RATE
        if rate is None:
            return DEFAULT_RATE
        for choice in RATE_CHOICES:
            if abs(choice - rate) < 1e-6:
                return choice
        return DEFAULT_RATE

    def save_rate(self, rate: float):
        self._s.setValue(StoreKeys.RATE, float(rate))

    # ---------- 上次曲目 ----------
    def load_last_track(self) -> str:
        return self._s.value(StoreKeys.LAST_TRACK, "", type=str)

    def save_last_track(self, path: str):
        self._s.setValue(StoreKeys.LAST_TRACK, path or "")

    def sync(self):
        """强制落盘（退出前调用）。"""
        self._s.sync()

    # ---------- 主题 ----------
    def load_theme(self) -> str:
        """读主题。旧版本存过 "light"/"dark"（当时常量的值），
        这里做一次迁移；其余非法值一律回落到默认主题。"""
        legacy = {"light": THEME_LIGHT, "dark": THEME_DARK}
        theme = self._s.value(StoreKeys.THEME, THEME_LIGHT, type=str)
        theme = legacy.get(theme, theme)
        if theme == THEME_CUSTOM:
            return THEME_CUSTOM
        return theme if theme in THEME_CHOICES else THEME_LIGHT

    # ---------- 主题（含自定义颜色） ----------
    def load_theme_spec(self) -> ThemeSpec:
        """当前主题。自定义时把种子色和明暗一起带出来。

        预设主题也把"上次用过的自定义色"一并带出：它不是当前生效的配色，
        但设置对话框要靠它，否则"自定义 → 选个预设 → 再切回自定义"会退回
        默认色，用户刚选的颜色就白选了。
        """
        base = self.load_theme()
        seed = normalize_hex(self._s.value(StoreKeys.CUSTOM_SEED, DEFAULT_SEED, type=str))
        dark = self.load_option(StoreKeys.CUSTOM_DARK)
        return ThemeSpec(base, seed or DEFAULT_SEED, dark)

    def save_theme_spec(self, spec):
        spec = as_spec(spec)
        self._s.setValue(StoreKeys.THEME, spec.base)
        if spec.is_custom:
            self._s.setValue(StoreKeys.CUSTOM_SEED,
                             normalize_hex(spec.seed) or DEFAULT_SEED)
            self.save_option(StoreKeys.CUSTOM_DARK, spec.dark)

    # ---------- 布尔开关（设置对话框里那几项） ----------
    def load_option(self, key: str) -> bool:
        """读一个开关。键没登记、值被手工改坏都退回默认值，不抛异常。"""
        default = bool(BOOL_OPTIONS.get(key, False))
        try:
            val = self._s.value(key, default, type=bool)
        except (TypeError, ValueError):
            return default
        return default if val is None else bool(val)

    def save_option(self, key: str, value: bool):
        # 统一存成 bool：QSettings 在注册表/ini 里都会落成 "true"/"false"，
        # load_option 的 type=bool 能原样读回来。
        self._s.setValue(key, bool(value))

    def options(self) -> dict:
        """一次取出所有开关，给设置对话框做初始状态。"""
        return {key: self.load_option(key) for key in BOOL_OPTIONS}
