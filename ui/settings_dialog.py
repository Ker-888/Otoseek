# -*- coding: utf-8 -*-
"""设置对话框：界面主题（含自定义颜色）+ 一组行为开关。

对话框只负责"取值"，不碰 QSettings、也不改运行时行为 —— 由主窗口在 accept
之后统一落盘并应用，这样取消（Cancel/Esc/点 X）不会留下半套设置。

自定义主题的做法是"选一个种子色 + 明暗"，其余配色由 config/theme.py 派生，
对话框本身用同一套 QSS 即时重绘 —— 所以选颜色的时候，这里就是预览。
"""
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QDialog,
                             QDialogButtonBox, QFormLayout, QFrame, QHBoxLayout,
                             QLabel, QLineEdit, QPushButton, QVBoxLayout)

from config import styles
from config.settings import (APP_DISPLAY_NAME, APP_VERSION, BOOL_OPTIONS, THEME_CHOICES,
                             THEME_CUSTOM, THEME_LABELS, StoreKeys)
from config.theme import (DEFAULT_SEED, ThemeSpec, as_spec, derive_palette,
                          normalize_hex, rgb_to_hex)

# 开关的展示文案与顺序。键必须都在 BOOL_OPTIONS 里，默认值也从那里取。
_OPTIONS = (
    (StoreKeys.RESTORE_SESSION, "启动时恢复上次的播放列表与播放进度"),
    (StoreKeys.CLOSE_TO_TRAY, "关闭窗口时缩到托盘，不退出程序"),
    (StoreKeys.FADE, "切歌时淡出淡入（约 0.2 秒，避免爆音）"),
    (StoreKeys.PREV_RESTART, "“上一首”回到当前曲目开头（已播放 3 秒以上）"),
    (StoreKeys.SCAN_RECURSIVE, "打开文件夹时包含子文件夹"),
)


class SettingsDialog(QDialog):
    def __init__(self, parent=None, current: dict | None = None):
        super().__init__(parent)
        current = current or {}
        self._spec = as_spec(current.get("spec") or current.get("theme")
                             or THEME_CHOICES[0])

        self.setWindowTitle(f"{APP_DISPLAY_NAME} · 设置")
        self.setModal(True)
        self.setFixedWidth(410)
        # 去掉标题栏右上角的"?": Windows 上这个按钮对纯设置面板没有意义
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)

        self.setStyleSheet(styles.dialog_qss(self._spec))
        self._build_ui(current)

    # ================================================================ UI
    def _build_ui(self, current):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 16, 18, 12)
        lay.setSpacing(10)

        form = QFormLayout()
        form.setSpacing(8)

        # ---------- 主题 ----------
        self.combo_theme = QComboBox()
        for theme in THEME_CHOICES:
            self.combo_theme.addItem(THEME_LABELS[theme], theme)
        self.combo_theme.addItem(THEME_LABELS[THEME_CUSTOM], THEME_CUSTOM)
        self.combo_theme.setCurrentIndex(
            max(0, self.combo_theme.findData(self._spec.base)))
        form.addRow("界面主题:", self.combo_theme)

        # ---------- 自定义颜色 ----------
        color_row = QHBoxLayout()
        color_row.setSpacing(8)
        self.btn_color = QPushButton()
        self.btn_color.setFixedSize(34, 22)
        self.btn_color.setToolTip("点击选择主题色")
        self.btn_color.setCursor(Qt.PointingHandCursor)
        self.edit_hex = QLineEdit()
        self.edit_hex.setMaxLength(9)
        self.edit_hex.setFixedWidth(96)
        self.edit_hex.setPlaceholderText("#RRGGBB")
        self.edit_hex.setToolTip("支持 #RRGGBB / #RGB，回车生效")
        color_row.addWidget(self.btn_color)
        color_row.addWidget(self.edit_hex)
        color_row.addStretch(1)
        form.addRow("主题色:", color_row)

        self.chk_dark = QCheckBox("深色底")
        form.addRow("", self.chk_dark)
        lay.addLayout(form)

        self._hint = QLabel("")
        self._hint.setObjectName("foot")
        lay.addWidget(self._hint)

        # 颜色控件初值（构造期不触发预览，避免反复重绘）
        self._seed = self._spec.seed or DEFAULT_SEED
        self._set_color_widgets(self._seed, self._spec.dark)
        self._sync_color_enabled()

        lay.addSpacing(2)
        lay.addWidget(self._hline())
        lay.addSpacing(2)

        # ---------- 开关 ----------
        self._boxes: dict[str, QCheckBox] = {}
        for key, text in _OPTIONS:
            cb = QCheckBox(text)
            cb.setChecked(bool(current.get(key, BOOL_OPTIONS.get(key, False))))
            self._boxes[key] = cb
            lay.addWidget(cb)

        lay.addStretch(1)
        lay.addWidget(self._hline())

        foot = QLabel(f"{APP_DISPLAY_NAME} {APP_VERSION} · 设置保存在本机，切换主题立即生效")
        foot.setObjectName("foot")
        foot.setWordWrap(True)
        lay.addWidget(foot)

        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.button(QDialogButtonBox.Ok).setText("保存")
        btns.button(QDialogButtonBox.Cancel).setText("取消")
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)

        # ---------- 交互 ----------
        self.combo_theme.currentIndexChanged.connect(self._on_theme_changed)
        self.btn_color.clicked.connect(self._pick_color)
        self.edit_hex.editingFinished.connect(self._on_hex_edited)
        self.chk_dark.toggled.connect(self._preview)
        self._update_hint(self._current_spec())

    @staticmethod
    def _hline() -> QFrame:
        line = QFrame()
        line.setObjectName("hline")
        line.setFrameShape(QFrame.HLine)
        line.setFixedHeight(1)
        return line

    # ================================================================ 自定义颜色
    def _set_color_widgets(self, seed: str, dark: bool):
        """回填色块/输入框/深色勾选。seed 必须是合法 hex。"""
        self._seed = seed
        if self.edit_hex.text().upper() != seed.upper():
            self.edit_hex.setText(seed.upper())
        self.btn_color.setStyleSheet(
            f"background: {seed}; border: 1px solid rgba(128,128,128,0.55);"
            f" border-radius: 4px;")
        self.chk_dark.blockSignals(True)
        self.chk_dark.setChecked(bool(dark))
        self.chk_dark.blockSignals(False)

    def _sync_color_enabled(self):
        custom = self.combo_theme.currentData() == THEME_CUSTOM
        for w in (self.btn_color, self.edit_hex, self.chk_dark):
            w.setEnabled(custom)

    def _current_spec(self) -> ThemeSpec:
        base = self.combo_theme.currentData() or THEME_CHOICES[0]
        if base != THEME_CUSTOM:
            return ThemeSpec(base)
        seed = normalize_hex(self.edit_hex.text()) or self._seed or DEFAULT_SEED
        return ThemeSpec(base, seed, self.chk_dark.isChecked())

    def _on_theme_changed(self, _idx=0):
        self._sync_color_enabled()
        self._preview()

    def _pick_color(self):
        cur = QColor(normalize_hex(self.edit_hex.text()) or DEFAULT_SEED)
        picked = QColorDialog.getColor(cur, self, "选择主题色")
        if not picked.isValid():
            return
        self._set_color_widgets(
            rgb_to_hex((picked.red(), picked.green(), picked.blue())),
            self.chk_dark.isChecked())
        self._preview()

    def _on_hex_edited(self):
        normalized = normalize_hex(self.edit_hex.text())
        if normalized is None:
            # 打错了就退回上一次的合法值，不弹窗打断（输入途中很常见）
            self._set_color_widgets(self._seed or DEFAULT_SEED,
                                    self.chk_dark.isChecked())
            self._preview()
            return
        self._set_color_widgets(normalized, self.chk_dark.isChecked())
        self._preview()

    def _preview(self, *_):
        """把对话框自己按当前选择重绘一遍 —— 它就是预览。"""
        spec = self._current_spec()
        self.setStyleSheet(styles.dialog_qss(spec))
        # 只在"自定义"时回填颜色控件：选预设时把种子色留在框里，
        # 用户再切回自定义还能拿回刚才选的颜色。
        if spec.is_custom:
            self._set_color_widgets(spec.seed or DEFAULT_SEED, spec.dark)
        else:
            self._sync_color_enabled()
        self._update_hint(spec)

    def _update_hint(self, spec: ThemeSpec):
        if not spec.is_custom:
            self._hint.setText("")
            return
        p = derive_palette(spec.seed, spec.dark)
        self._hint.setText(
            f"派生配色：底色 {p['bg']} · 文字 {p['fg']} · 强调 {p['accent']}")

    # ================================================================ 取值
    def get_values(self) -> dict:
        """{'spec': ThemeSpec, 各个开关键: bool} —— 开关键名与 StoreKeys 一致。"""
        vals = {"spec": self._current_spec()}
        for key, cb in self._boxes.items():
            vals[key] = cb.isChecked()
        return vals
