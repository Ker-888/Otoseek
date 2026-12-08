# -*- coding: utf-8 -*-
"""所有 QSS 字符串。纯数据（末尾附一张主题 → QSS 的查表 + 取用函数）。

预设主题是逐套手写的；"自定义颜色"不在这里枚举，而是由 config/theme.py
从用户选的种子色派生整套语义色，再用本文件末尾的一份模板渲染。
"""
from string import Template

from config.settings import (
    THEME_LIGHT, THEME_DARK, THEME_SPRING,
    THEME_SUMMER, THEME_AUTUMN, THEME_WINTER,
    THEME_CELADON, THEME_DUSK, THEME_INK, THEME_PAPER,
)
from config.theme import as_spec, palette_for

MAIN_QSS = """
QMainWindow { background-color: #EAF7FC; }
QLabel { color: #1F5C74; font-family: "Microsoft YaHei"; }
QListWidget {
    background: #FFFFFF; color: #1F5C74; border: 1px solid #D6EEF7;
    border-radius: 6px; font-size: 12px;
}
QListWidget::item { padding: 4px 6px; }
QListWidget::item:selected { background: #7FCBE3; color: #FFFFFF; }
QPushButton {
    background: #7FCBE3; color: white; border: none; border-radius: 5px;
    padding: 6px 14px;
}
QPushButton:hover { background: #2E8DB5; }
QComboBox {
    background: white; border: 1px solid #BFE0EC;
    border-radius: 5px; padding: 3px 6px; color: #1F5C74;
}
QLineEdit {
    background: #FFFFFF; border: 1px solid #D6EEF7;
    border-radius: 5px; padding: 5px 8px; color: #1F5C74;
}
QLineEdit:focus { border: 1px solid #7FCBE3; }
QSlider::groove:horizontal { height: 4px; background: #D6EEF7; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #7FCBE3; border-radius: 2px; }
QSlider::handle:horizontal {
    background: #2E8DB5; width: 12px; margin: -5px 0; border-radius: 6px;
}
"""

FLOAT_QSS = """
#container {
    background-color: rgba(46, 141, 181, 0.88);
    border-radius: 16px;
}
QLabel#title {
    color: #FFFFFF; font-family: "Microsoft YaHei";
    font-size: 12px; font-weight: bold;
}
QPushButton#ctrl {
    background-color: rgba(255, 255, 255, 0.18);
    border: none; border-radius: 14px;
    color: #FFFFFF; font-size: 12px;
}
QPushButton#ctrl:hover { background-color: rgba(255, 255, 255, 0.34); }
QPushButton#ctrl:pressed { background-color: rgba(0, 0, 0, 0.25); }
QProgressBar#prog {
    background-color: rgba(255, 255, 255, 0.25);
    border: none; border-radius: 2px;
}
QProgressBar#prog::chunk { background-color: #FFFFFF; border-radius: 2px; }
"""

DIALOG_QSS = """
QDialog { background-color: #F7FBFD; }
QLabel { color: #1F5C74; font-family: "Microsoft YaHei"; font-size: 12px; }
QComboBox, QSpinBox {
    background: #FFFFFF; border: 1px solid #BFE0EC;
    border-radius: 4px; padding: 3px 6px; color: #1F5C74;
}
QPushButton {
    background-color: #7FCBE3; color: #FFFFFF; border: none;
    border-radius: 4px; padding: 5px 16px;
}
QPushButton:hover { background-color: #2E8DB5; }
"""

# ==================== 暗黑主题 (Dark Mode) ====================

MAIN_DARK_QSS = """
QMainWindow { background-color: #1E222A; }
QWidget { color: #D4D4D4; font-family: "Microsoft YaHei"; }
QLabel { color: #D4D4D4; }
QListWidget {
    background: #252A34; color: #D4D4D4; border: 1px solid #353B48;
    border-radius: 6px; font-size: 12px;
}
QListWidget::item { padding: 4px 6px; }
QListWidget::item:selected { background: #3B82F6; color: #FFFFFF; }
QPushButton {
    background: #353B48; color: #D4D4D4; border: 1px solid #4B5563;
    border-radius: 5px; padding: 6px 14px;
}
QPushButton:hover { background: #4B5563; color: #FFFFFF; }
QComboBox {
    background: #252A34; border: 1px solid #4B5563;
    border-radius: 5px; padding: 3px 6px; color: #D4D4D4;
}
QComboBox::drop-down { border: none; }
QLineEdit {
    background: #252A34; border: 1px solid #353B48;
    border-radius: 5px; padding: 5px 8px; color: #D4D4D4;
}
QLineEdit:focus { border: 1px solid #3B82F6; }
QComboBox QAbstractItemView {
    background: #252A34; color: #D4D4D4; selection-background-color: #3B82F6;
}
QSlider::groove:horizontal { height: 4px; background: #353B48; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #3B82F6; border-radius: 2px; }
QSlider::handle:horizontal {
    background: #60A5FA; width: 12px; margin: -5px 0; border-radius: 6px;
}
QCheckBox { color: #D4D4D4; }
QStatusBar { background: #1E222A; color: #9CA3AF; }
"""

FLOAT_DARK_QSS = """
#container {
    background-color: rgba(30, 34, 42, 0.88);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 16px;
}
QLabel#title {
    color: #E5E7EB; font-family: "Microsoft YaHei";
    font-size: 12px; font-weight: bold;
}
QPushButton#ctrl {
    background-color: rgba(255, 255, 255, 0.08);
    border: none; border-radius: 14px;
    color: #E5E7EB; font-size: 12px;
}
QPushButton#ctrl:hover { background-color: rgba(255, 255, 255, 0.2); }
QPushButton#ctrl:pressed { background-color: rgba(0, 0, 0, 0.4); }
"""

DIALOG_DARK_QSS = """
QDialog { background-color: #1E222A; }
QLabel { color: #D4D4D4; font-family: "Microsoft YaHei"; font-size: 12px; }
QComboBox {
    background: #252A34; border: 1px solid #4B5563;
    border-radius: 4px; padding: 3px 6px; color: #D4D4D4;
}
QPushButton {
    background-color: #353B48; color: #D4D4D4; border: 1px solid #4B5563;
    border-radius: 4px; padding: 5px 16px;
}
QPushButton:hover { background-color: #4B5563; color: #FFFFFF; }
"""

# ==================== 落枫 (Autumn) ====================

MAIN_AUTUMN_QSS = """
QMainWindow { background-color: #FDF6E3; } /* 暖米黄 */
QLabel { color: #5C4033; font-family: "Microsoft YaHei"; }
QListWidget {
    background: #FFFCF0; color: #5C4033; border: 1px solid #E6D5B8;
    border-radius: 6px; font-size: 12px;
}
QListWidget::item { padding: 4px 6px; }
QListWidget::item:selected { background: #D97736; color: #FFFFFF; } /* 琥珀橙 */
QPushButton {
    background: #E6D5B8; color: #5C4033; border: 1px solid #D1BFA5;
    border-radius: 5px; padding: 6px 14px;
}
QPushButton:hover { background: #D97736; color: #FFFFFF; }
QComboBox {
    background: #FFFCF0; border: 1px solid #E6D5B8;
    border-radius: 5px; padding: 3px 6px; color: #5C4033;
}
QLineEdit {
    background: #FFFCF0; border: 1px solid #E6D5B8;
    border-radius: 5px; padding: 5px 8px; color: #5C4033;
}
QLineEdit:focus { border: 1px solid #D97736; }
QSlider::groove:horizontal { height: 4px; background: #E6D5B8; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #D97736; border-radius: 2px; }
QSlider::handle:horizontal {
    background: #B85C38; width: 12px; margin: -5px 0; border-radius: 6px;
}
QStatusBar { background: #FDF6E3; color: #8C7365; }
QCheckBox { color: #5C4033; }
"""

FLOAT_AUTUMN_QSS = """
#container {
    background-color: rgba(253, 246, 227, 0.92);
    border: 1px solid rgba(217, 119, 54, 0.3);
    border-radius: 16px;
}
QLabel#title {
    color: #5C4033; font-family: "Microsoft YaHei";
    font-size: 12px; font-weight: bold;
}
QPushButton#ctrl {
    background-color: rgba(217, 119, 54, 0.1);
    border: none; border-radius: 14px;
    color: #5C4033; font-size: 12px;
}
QPushButton#ctrl:hover { background-color: rgba(217, 119, 54, 0.3); }
QPushButton#ctrl:pressed { background-color: rgba(184, 92, 56, 0.5); }
"""


# ==================== 凛风 (Winter) ====================

MAIN_WINTER_QSS = """
QMainWindow { background-color: #F0F4F8; } /* 冰雪冷白底 */
QLabel { color: #1E293B; font-family: "Microsoft YaHei"; }
QListWidget {
    background: #FFFFFF; color: #1E293B; border: 1px solid #CBD5E1;
    border-radius: 6px; font-size: 12px;
}
QListWidget::item { padding: 4px 6px; }
QListWidget::item:selected { background: #94A3B8; color: #FFFFFF; } /* 银灰选中 */
QPushButton {
    background: #E2E8F0; color: #334155; border: 1px solid #CBD5E1;
    border-radius: 5px; padding: 6px 14px;
}
QPushButton:hover { background: #94A3B8; color: #FFFFFF; }
QComboBox {
    background: #FFFFFF; border: 1px solid #CBD5E1;
    border-radius: 5px; padding: 3px 6px; color: #1E293B;
}
QLineEdit {
    background: #FFFFFF; border: 1px solid #CBD5E1;
    border-radius: 5px; padding: 5px 8px; color: #1E293B;
}
QLineEdit:focus { border: 1px solid #94A3B8; }
QSlider::groove:horizontal { height: 4px; background: #E2E8F0; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #64748B; border-radius: 2px; }
QSlider::handle:horizontal {
    background: #94A3B8; width: 12px; margin: -5px 0; border-radius: 6px;
}
QStatusBar { background: #F0F4F8; color: #64748B; }
QCheckBox { color: #1E293B; }
"""

FLOAT_WINTER_QSS = """
#container {
    background-color: rgba(241, 245, 249, 0.92); /* 磨砂玻璃质感 */
    border: 1px solid rgba(203, 213, 225, 0.8);
    border-radius: 16px;
}
QLabel#title {
    color: #334155; font-family: "Microsoft YaHei";
    font-size: 12px; font-weight: bold;
}
QPushButton#ctrl {
    background-color: rgba(148, 163, 184, 0.15);
    border: none; border-radius: 14px;
    color: #334155; font-size: 12px;
}
QPushButton#ctrl:hover { background-color: rgba(148, 163, 184, 0.4); }
QPushButton#ctrl:pressed { background-color: rgba(100, 116, 139, 0.5); }
"""

# ==================== 樱粉 (Spring) ====================

MAIN_SPRING_QSS = """
QMainWindow { background-color: #FDF2F8; } /* 极浅樱花粉 */
QLabel { color: #831843; font-family: "Microsoft YaHei"; }
QListWidget {
    background: #FFFFFF; color: #831843; border: 1px solid #FBCFE8;
    border-radius: 6px; font-size: 12px;
}
QListWidget::item { padding: 4px 6px; }
QListWidget::item:selected { background: #F472B6; color: #FFFFFF; } /* 樱花粉 */
QPushButton {
    background: #FCE7F3; color: #BE185D; border: 1px solid #FBCFE8;
    border-radius: 5px; padding: 6px 14px;
}
QPushButton:hover { background: #F472B6; color: #FFFFFF; }
QComboBox {
    background: #FFFFFF; border: 1px solid #FBCFE8;
    border-radius: 5px; padding: 3px 6px; color: #831843;
}
QLineEdit {
    background: #FFFFFF; border: 1px solid #FBCFE8;
    border-radius: 5px; padding: 5px 8px; color: #831843;
}
QLineEdit:focus { border: 1px solid #F472B6; }
QSlider::groove:horizontal { height: 4px; background: #FCE7F3; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #F472B6; border-radius: 2px; }
QSlider::handle:horizontal {
    background: #DB2777; width: 12px; margin: -5px 0; border-radius: 6px;
}
QStatusBar { background: #FDF2F8; color: #9D174D; }
QCheckBox { color: #831843; }
"""

FLOAT_SPRING_QSS = """
#container {
    background-color: rgba(253, 242, 248, 0.92); /* 磨砂粉 */
    border: 1px solid rgba(244, 114, 182, 0.4);
    border-radius: 16px;
}
QLabel#title {
    color: #831843; font-family: "Microsoft YaHei";
    font-size: 12px; font-weight: bold;
}
QPushButton#ctrl {
    background-color: rgba(244, 114, 182, 0.15);
    border: none; border-radius: 14px;
    color: #831843; font-size: 12px;
}
QPushButton#ctrl:hover { background-color: rgba(244, 114, 182, 0.4); }
QPushButton#ctrl:pressed { background-color: rgba(219, 39, 119, 0.5); }
"""


# ==================== 沧浪 (Summer) ====================

MAIN_SUMMER_QSS = """
QMainWindow { background-color: #E0F7FA; } /* 极浅的清透海水蓝 */
QLabel { color: #006064; font-family: "Microsoft YaHei"; }
QListWidget {
    background: #F1FCFD; color: #006064; border: 1px solid #B2EBF2;
    border-radius: 6px; font-size: 12px;
}
QListWidget::item { padding: 4px 6px; }
QListWidget::item:selected { background: #00BCD4; color: #FFFFFF; } /* 阳光下的青波 */
QPushButton {
    background: #80DEEA; color: #004D40; border: 1px solid #4DD0E1;
    border-radius: 5px; padding: 6px 14px;
}
QPushButton:hover { background: #00BCD4; color: #FFFFFF; }
QComboBox {
    background: #F1FCFD; border: 1px solid #B2EBF2;
    border-radius: 5px; padding: 3px 6px; color: #006064;
}
QLineEdit {
    background: #F1FCFD; border: 1px solid #B2EBF2;
    border-radius: 5px; padding: 5px 8px; color: #006064;
}
QLineEdit:focus { border: 1px solid #00BCD4; }
QSlider::groove:horizontal { height: 4px; background: #B2EBF2; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #00BCD4; border-radius: 2px; }
QSlider::handle:horizontal {
    background: #00838F; width: 12px; margin: -5px 0; border-radius: 6px;
}
QStatusBar { background: #E0F7FA; color: #00838F; }
QCheckBox { color: #006064; }
"""

FLOAT_SUMMER_QSS = """
#container {
    background-color: rgba(224, 247, 250, 0.92); /* 清透海玻璃 */
    border: 1px solid rgba(0, 188, 212, 0.4);
    border-radius: 16px;
}
QLabel#title {
    color: #006064; font-family: "Microsoft YaHei";
    font-size: 12px; font-weight: bold;
}
QPushButton#ctrl {
    background-color: rgba(0, 188, 212, 0.15);
    border: none; border-radius: 14px;
    color: #006064; font-size: 12px;
}
QPushButton#ctrl:hover { background-color: rgba(0, 188, 212, 0.4); }
QPushButton#ctrl:pressed { background-color: rgba(0, 131, 143, 0.5); }
"""

# ==================== 设置弹窗专属样式 ====================

DIALOG_SPRING_QSS = """
QDialog { background-color: #FDF2F8; }
QLabel { color: #831843; font-family: "Microsoft YaHei"; font-size: 12px; }
QComboBox {
    background: #FFFFFF; border: 1px solid #FBCFE8;
    border-radius: 4px; padding: 3px 6px; color: #831843;
}
QPushButton {
    background-color: #F472B6; color: #FFFFFF; border: none;
    border-radius: 4px; padding: 5px 16px;
}
QPushButton:hover { background-color: #DB2777; }
"""

DIALOG_SUMMER_QSS = """
QDialog { background-color: #E0F7FA; }
QLabel { color: #006064; font-family: "Microsoft YaHei"; font-size: 12px; }
QComboBox {
    background: #F1FCFD; border: 1px solid #B2EBF2;
    border-radius: 4px; padding: 3px 6px; color: #006064;
}
QPushButton {
    background-color: #00BCD4; color: #FFFFFF; border: none;
    border-radius: 4px; padding: 5px 16px;
}
QPushButton:hover { background-color: #00838F; }
"""

DIALOG_AUTUMN_QSS = """
QDialog { background-color: #FDF6E3; }
QLabel { color: #5C4033; font-family: "Microsoft YaHei"; font-size: 12px; }
QComboBox {
    background: #FFFCF0; border: 1px solid #E6D5B8;
    border-radius: 4px; padding: 3px 6px; color: #5C4033;
}
QPushButton {
    background-color: #D97736; color: #FFFFFF; border: none;
    border-radius: 4px; padding: 5px 16px;
}
QPushButton:hover { background-color: #B85C38; }
"""

DIALOG_WINTER_QSS = """
QDialog { background-color: #F0F4F8; }
QLabel { color: #1E293B; font-family: "Microsoft YaHei"; font-size: 12px; }
QComboBox {
    background: #FFFFFF; border: 1px solid #CBD5E1;
    border-radius: 4px; padding: 3px 6px; color: #1E293B;
}
QPushButton {
    background-color: #94A3B8; color: #FFFFFF; border: none;
    border-radius: 4px; padding: 5px 16px;
}
QPushButton:hover { background-color: #64748B; }
"""

# ==================== 青瓷 (Celadon) ====================

MAIN_CELADON_QSS = """
QMainWindow { background-color: #ECF3EE; } /* 釉面灰绿 */
QLabel { color: #2C4A3F; font-family: "Microsoft YaHei"; }
QListWidget {
    background: #FCFDFC; color: #2C4A3F; border: 1px solid #CFE0D6;
    border-radius: 6px; font-size: 12px;
}
QListWidget::item { padding: 4px 6px; }
QListWidget::item:selected { background: #7FB69C; color: #13342A; } /* 青釉：浅底深字 */
QPushButton {
    background: #DCEBE2; color: #2C4A3F; border: 1px solid #C4D9CD;
    border-radius: 5px; padding: 6px 14px;
}
QPushButton:hover { background: #6FA98F; color: #13342A; }
QComboBox {
    background: #FCFDFC; border: 1px solid #CFE0D6;
    border-radius: 5px; padding: 3px 6px; color: #2C4A3F;
}
QLineEdit {
    background: #FCFDFC; border: 1px solid #CFE0D6;
    border-radius: 5px; padding: 5px 8px; color: #2C4A3F;
}
QLineEdit:focus { border: 1px solid #7FB69C; }
QSlider::groove:horizontal { height: 4px; background: #D9E7DE; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #7FB69C; border-radius: 2px; }
QSlider::handle:horizontal {
    background: #4F8A72; width: 12px; margin: -5px 0; border-radius: 6px;
}
QStatusBar { background: #ECF3EE; color: #5C7A6C; }
QCheckBox { color: #2C4A3F; }
"""

FLOAT_CELADON_QSS = """
#container {
    background-color: rgba(236, 243, 238, 0.92);
    border: 1px solid rgba(127, 182, 156, 0.38);
    border-radius: 16px;
}
QLabel#title {
    color: #2C4A3F; font-family: "Microsoft YaHei";
    font-size: 12px; font-weight: bold;
}
QPushButton#ctrl {
    background-color: rgba(127, 182, 156, 0.14);
    border: none; border-radius: 14px;
    color: #2C4A3F; font-size: 12px;
}
QPushButton#ctrl:hover { background-color: rgba(127, 182, 156, 0.32); }
QPushButton#ctrl:pressed { background-color: rgba(79, 138, 114, 0.5); }
"""

DIALOG_CELADON_QSS = """
QDialog { background-color: #ECF3EE; }
QLabel { color: #2C4A3F; font-family: "Microsoft YaHei"; font-size: 12px; }
QComboBox {
    background: #FCFDFC; border: 1px solid #CFE0D6;
    border-radius: 4px; padding: 3px 6px; color: #2C4A3F;
}
QPushButton {
    background-color: #7FB69C; color: #13342A; border: none;
    border-radius: 4px; padding: 5px 16px;
}
QPushButton:hover { background-color: #6FA98F; }
"""


# ==================== 暮山 (Dusk) ====================

MAIN_DUSK_QSS = """
QMainWindow { background-color: #F4F2F7; } /* 暮色雾紫 */
QLabel { color: #3F3A4D; font-family: "Microsoft YaHei"; }
QListWidget {
    background: #FDFCFE; color: #3F3A4D; border: 1px solid #DCD6E4;
    border-radius: 6px; font-size: 12px;
}
QListWidget::item { padding: 4px 6px; }
QListWidget::item:selected { background: #8B7FA8; color: #1C1729; } /* 远山紫：浅底深字 */
QPushButton {
    background: #E8E3F0; color: #3F3A4D; border: 1px solid #D6CFE2;
    border-radius: 5px; padding: 6px 14px;
}
QPushButton:hover { background: #8B7FA8; color: #1C1729; }
QComboBox {
    background: #FDFCFE; border: 1px solid #DCD6E4;
    border-radius: 5px; padding: 3px 6px; color: #3F3A4D;
}
QLineEdit {
    background: #FDFCFE; border: 1px solid #DCD6E4;
    border-radius: 5px; padding: 5px 8px; color: #3F3A4D;
}
QLineEdit:focus { border: 1px solid #8B7FA8; }
QSlider::groove:horizontal { height: 4px; background: #E4DFEC; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #8B7FA8; border-radius: 2px; }
QSlider::handle:horizontal {
    background: #6F6390; width: 12px; margin: -5px 0; border-radius: 6px;
}
QStatusBar { background: #F4F2F7; color: #6B6478; }
QCheckBox { color: #3F3A4D; }
"""

FLOAT_DUSK_QSS = """
#container {
    background-color: rgba(244, 242, 247, 0.92);
    border: 1px solid rgba(139, 127, 168, 0.38);
    border-radius: 16px;
}
QLabel#title {
    color: #3F3A4D; font-family: "Microsoft YaHei";
    font-size: 12px; font-weight: bold;
}
QPushButton#ctrl {
    background-color: rgba(139, 127, 168, 0.14);
    border: none; border-radius: 14px;
    color: #3F3A4D; font-size: 12px;
}
QPushButton#ctrl:hover { background-color: rgba(139, 127, 168, 0.32); }
QPushButton#ctrl:pressed { background-color: rgba(111, 99, 144, 0.5); }
"""

DIALOG_DUSK_QSS = """
QDialog { background-color: #F4F2F7; }
QLabel { color: #3F3A4D; font-family: "Microsoft YaHei"; font-size: 12px; }
QComboBox {
    background: #FDFCFE; border: 1px solid #DCD6E4;
    border-radius: 4px; padding: 3px 6px; color: #3F3A4D;
}
QPushButton {
    background-color: #8B7FA8; color: #1C1729; border: none;
    border-radius: 4px; padding: 5px 16px;
}
QPushButton:hover { background-color: #6F6390; color: #FFFFFF; }
"""


# ==================== 墨玉 (Ink Jade) ====================

MAIN_INK_QSS = """
QMainWindow { background-color: #14181A; } /* 近黑带墨绿 */
QWidget { color: #D5DEDB; font-family: "Microsoft YaHei"; }
QLabel { color: #D5DEDB; }
QListWidget {
    background: #1C2224; color: #D5DEDB; border: 1px solid #2A3335;
    border-radius: 6px; font-size: 12px;
}
QListWidget::item { padding: 4px 6px; }
QListWidget::item:selected { background: #3FA98A; color: #0B1210; } /* 墨玉青：亮底深字 */
QPushButton {
    background: #222A2C; color: #D5DEDB; border: 1px solid #33403F;
    border-radius: 5px; padding: 6px 14px;
}
QPushButton:hover { background: #33403F; color: #FFFFFF; }
QComboBox {
    background: #1C2224; border: 1px solid #33403F;
    border-radius: 5px; padding: 3px 6px; color: #D5DEDB;
}
QComboBox::drop-down { border: none; }
QComboBox QAbstractItemView {
    background: #1C2224; color: #D5DEDB; selection-background-color: #3FA98A;
}
QLineEdit {
    background: #1C2224; border: 1px solid #2A3335;
    border-radius: 5px; padding: 5px 8px; color: #D5DEDB;
}
QLineEdit:focus { border: 1px solid #3FA98A; }
QSlider::groove:horizontal { height: 4px; background: #2A3335; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #3FA98A; border-radius: 2px; }
QSlider::handle:horizontal {
    background: #4FC3A1; width: 12px; margin: -5px 0; border-radius: 6px;
}
QStatusBar { background: #14181A; color: #8A9C97; }
QCheckBox { color: #D5DEDB; }
"""

FLOAT_INK_QSS = """
#container {
    background-color: rgba(20, 24, 26, 0.9);
    border: 1px solid rgba(63, 169, 138, 0.35);
    border-radius: 16px;
}
QLabel#title {
    color: #E3EBE8; font-family: "Microsoft YaHei";
    font-size: 12px; font-weight: bold;
}
QPushButton#ctrl {
    background-color: rgba(255, 255, 255, 0.08);
    border: none; border-radius: 14px;
    color: #E3EBE8; font-size: 12px;
}
QPushButton#ctrl:hover { background-color: rgba(63, 169, 138, 0.3); }
QPushButton#ctrl:pressed { background-color: rgba(0, 0, 0, 0.4); }
"""

DIALOG_INK_QSS = """
QDialog { background-color: #14181A; }
QLabel { color: #D5DEDB; font-family: "Microsoft YaHei"; font-size: 12px; }
QComboBox {
    background: #1C2224; border: 1px solid #33403F;
    border-radius: 4px; padding: 3px 6px; color: #D5DEDB;
}
QPushButton {
    background-color: #222A2C; color: #D5DEDB; border: 1px solid #33403F;
    border-radius: 4px; padding: 5px 16px;
}
QPushButton:hover { background-color: #33403F; color: #FFFFFF; }
"""


# ==================== 纸月 (Paper) ====================

MAIN_PAPER_QSS = """
QMainWindow { background-color: #FAF7F0; } /* 米白纸感 */
QLabel { color: #3A352E; font-family: "Microsoft YaHei"; }
QListWidget {
    background: #FFFDF8; color: #3A352E; border: 1px solid #E3DCCD;
    border-radius: 6px; font-size: 12px;
}
QListWidget::item { padding: 4px 6px; }
QListWidget::item:selected { background: #B3A794; color: #2B2620; } /* 宣纸灰：浅底深字 */
QPushButton {
    background: #EFE9DB; color: #3A352E; border: 1px solid #DED5C2;
    border-radius: 5px; padding: 6px 14px;
}
QPushButton:hover { background: #A29681; color: #2B2620; }
QComboBox {
    background: #FFFDF8; border: 1px solid #E3DCCD;
    border-radius: 5px; padding: 3px 6px; color: #3A352E;
}
QLineEdit {
    background: #FFFDF8; border: 1px solid #E3DCCD;
    border-radius: 5px; padding: 5px 8px; color: #3A352E;
}
QLineEdit:focus { border: 1px solid #8A7F6D; }
QSlider::groove:horizontal { height: 4px; background: #E6DFD0; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #8A7F6D; border-radius: 2px; }
QSlider::handle:horizontal {
    background: #6F6555; width: 12px; margin: -5px 0; border-radius: 6px;
}
QStatusBar { background: #FAF7F0; color: #7B7267; }
QCheckBox { color: #3A352E; }
"""

FLOAT_PAPER_QSS = """
#container {
    background-color: rgba(250, 247, 240, 0.94);
    border: 1px solid rgba(138, 127, 109, 0.3);
    border-radius: 16px;
}
QLabel#title {
    color: #3A352E; font-family: "Microsoft YaHei";
    font-size: 12px; font-weight: bold;
}
QPushButton#ctrl {
    background-color: rgba(138, 127, 109, 0.1);
    border: none; border-radius: 14px;
    color: #3A352E; font-size: 12px;
}
QPushButton#ctrl:hover { background-color: rgba(138, 127, 109, 0.28); }
QPushButton#ctrl:pressed { background-color: rgba(111, 101, 85, 0.45); }
"""

DIALOG_PAPER_QSS = """
QDialog { background-color: #FAF7F0; }
QLabel { color: #3A352E; font-family: "Microsoft YaHei"; font-size: 12px; }
QComboBox {
    background: #FFFDF8; border: 1px solid #E3DCCD;
    border-radius: 4px; padding: 3px 6px; color: #3A352E;
}
QPushButton {
    background-color: #6F6555; color: #FFFFFF; border: none;
    border-radius: 4px; padding: 5px 16px;
}
QPushButton:hover { background-color: #5A5142; }
"""


# ==================== 主题 → QSS 映射 ====================
# 六套主题的三种场景（主窗口 / 悬浮窗 / 对话框）在上面都写全了，
# 所以这里直接查表，不再用 getattr 逐层兜底。

MAIN_THEME_QSS = {
    THEME_LIGHT:  MAIN_QSS,
    THEME_DARK:   MAIN_DARK_QSS,
    THEME_SPRING: MAIN_SPRING_QSS,
    THEME_SUMMER: MAIN_SUMMER_QSS,
    THEME_AUTUMN: MAIN_AUTUMN_QSS,
    THEME_WINTER: MAIN_WINTER_QSS,
    THEME_CELADON: MAIN_CELADON_QSS,
    THEME_DUSK: MAIN_DUSK_QSS,
    THEME_INK: MAIN_INK_QSS,
    THEME_PAPER: MAIN_PAPER_QSS,
}

FLOAT_THEME_QSS = {
    THEME_LIGHT:  FLOAT_QSS,
    THEME_DARK:   FLOAT_DARK_QSS,
    THEME_SPRING: FLOAT_SPRING_QSS,
    THEME_SUMMER: FLOAT_SUMMER_QSS,
    THEME_AUTUMN: FLOAT_AUTUMN_QSS,
    THEME_WINTER: FLOAT_WINTER_QSS,
    THEME_CELADON: FLOAT_CELADON_QSS,
    THEME_DUSK: FLOAT_DUSK_QSS,
    THEME_INK: FLOAT_INK_QSS,
    THEME_PAPER: FLOAT_PAPER_QSS,
}

DIALOG_THEME_QSS = {
    THEME_LIGHT:  DIALOG_QSS,
    THEME_DARK:   DIALOG_DARK_QSS,
    THEME_SPRING: DIALOG_SPRING_QSS,
    THEME_SUMMER: DIALOG_SUMMER_QSS,
    THEME_AUTUMN: DIALOG_AUTUMN_QSS,
    THEME_WINTER: DIALOG_WINTER_QSS,
    THEME_CELADON: DIALOG_CELADON_QSS,
    THEME_DUSK: DIALOG_DUSK_QSS,
    THEME_INK: DIALOG_INK_QSS,
    THEME_PAPER: DIALOG_PAPER_QSS,
}


# ==================== 自绘标题栏 ====================
# 标题栏本身透明，直接压在主窗口底色上，所以每个主题只需要一个前景色。
TITLEBAR_FG = {
    THEME_LIGHT: "#1F5C74",
    THEME_DARK: "#D4D4D4",
    THEME_SPRING: "#831843",
    THEME_SUMMER: "#006064",
    THEME_AUTUMN: "#5C4033",
    THEME_WINTER: "#1E293B",
    THEME_CELADON: "#2C4A3F",
    THEME_DUSK: "#3F3A4D",
    THEME_INK: "#D5DEDB",
    THEME_PAPER: "#3A352E",
}


# ==================== 悬浮窗进度条 ====================
# 悬浮窗的进度条是自绘的（SeekBar），QSS 管不到，颜色只能从这里给。
# 深底主题（简素/深幽/墨玉）用亮色条 + 白色透明轨道；浅底主题用同色系
# 深一档的条 + 同色低透明度轨道，避免在浅底上糊成一片。
# 值：(已播放色, 轨道色, 轨道透明度)
FLOAT_BAR_COLORS = {
    THEME_LIGHT:   ("#FFFFFF", "#FFFFFF", 0.28),
    THEME_DARK:    ("#60A5FA", "#FFFFFF", 0.20),
    THEME_INK:     ("#4FD1AE", "#FFFFFF", 0.18),
    THEME_AUTUMN:  ("#C2641F", "#C2641F", 0.22),
    THEME_WINTER:  ("#475569", "#475569", 0.22),
    THEME_SPRING:  ("#DB2777", "#DB2777", 0.22),
    THEME_SUMMER:  ("#0891B2", "#0891B2", 0.22),
    THEME_CELADON: ("#4E8A70", "#4E8A70", 0.22),
    THEME_DUSK:    ("#6C5C93", "#6C5C93", 0.22),
    THEME_PAPER:   ("#6F6555", "#6F6555", 0.22),
}


def float_bar_colors(theme):
    """返回 (已播放色 '#RRGGBB', 轨道色 '#RRGGBB', 轨道透明度 0~1)。"""
    spec = as_spec(theme)
    if spec.is_custom:
        p = palette_for(spec)
        return p["bar_fill"], p["bar_track"], p["bar_track_alpha"]
    return FLOAT_BAR_COLORS.get(spec.base, FLOAT_BAR_COLORS[THEME_LIGHT])


# ==================== 主题强调色 ====================
# 从各主题主窗口 QSlider::sub-page 的取色集中过来，settings 对话框里的
# 勾选框、悬浮窗进度条等处共用一份，避免再往十份 QSS 里各抄一遍。
THEME_ACCENT = {
    THEME_LIGHT:   "#2E8DB5",
    THEME_DARK:    "#3B82F6",
    THEME_SPRING:  "#DB2777",
    THEME_SUMMER:  "#0891B2",
    THEME_AUTUMN:  "#C2641F",
    THEME_WINTER:  "#475569",
    THEME_CELADON: "#4E8A70",
    THEME_DUSK:    "#6C5C93",
    THEME_INK:     "#3FA98A",
    THEME_PAPER:   "#6F6555",
}


def accent_for(theme) -> str:
    """该主题的强调色（#RRGGBB）。

    给"绕开 QSS"的地方用（比如拖拽时给列表加的 inline 虚线边框）：
    预设主题各自手写了强调色，自定义主题则由种子色派生。
    """
    spec = as_spec(theme)
    if spec.is_custom:
        return palette_for(spec)["accent"]
    return THEME_ACCENT.get(spec.base, THEME_ACCENT[THEME_LIGHT])


def stage_qss(theme) -> str:
    """左侧画面区（视频页 + 音频占位页）。

    画面底层恒为黑色 —— 视频要黑边，音频页放一个大的 ▷ 也正好，所以这里的
    文字一律用白系，不跟主题底色走。
    """
    spec = as_spec(theme)
    if spec.is_custom:
        p = palette_for(spec)
        accent, border = p["accent"], p["border_soft"]
    else:
        accent = THEME_ACCENT.get(spec.base, THEME_ACCENT[THEME_LIGHT])
        border = _rgba(TITLEBAR_FG.get(spec.base, "#1F5C74"), 0.20)
    return f"""
QStackedWidget#stage {{
    background: #000000; border: 1px solid {border};
}}
QWidget#videoSurface {{ background: #000000; }}
QWidget#stageHolder {{ background: #000000; }}
QLabel#stageIcon {{
    color: {accent}; font-family: "Microsoft YaHei"; font-size: 72px;
}}
QLabel#stageText {{
    color: rgba(255, 255, 255, 0.62);
    font-family: "Microsoft YaHei"; font-size: 12px;
}}
"""


def _dialog_extra_qss(theme: str) -> str:
    """对话框里"后加"的几类控件：勾选框、分隔线、版本号脚注。

    主体 QSS 是每主题手写的一份，这几类控件后加进来，没必要再复制十遍：
    颜色全部由该主题的前景色和强调色派生。
    """
    fg = TITLEBAR_FG.get(theme, "#1F5C74")
    accent = THEME_ACCENT.get(theme, "#2E8DB5")
    return f"""
QCheckBox {{
    color: {fg}; font-family: "Microsoft YaHei"; font-size: 12px; spacing: 7px;
}}
QCheckBox::indicator {{
    width: 14px; height: 14px; border-radius: 3px;
    border: 1px solid {_rgba(fg, 0.35)}; background: {_rgba(fg, 0.06)};
}}
QCheckBox::indicator:hover {{ border-color: {accent}; }}
QCheckBox::indicator:checked {{ background: {accent}; border: 1px solid {accent}; }}
QLabel#foot {{ color: {_rgba(fg, 0.55)}; font-size: 11px; }}
QFrame#hline {{ background: {_rgba(fg, 0.16)}; border: none; max-height: 1px; }}
"""


def _rgba(hex_color: str, alpha: float) -> str:
    """#RRGGBB → rgba(...)，用于从前景色派生透明叠加。"""
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r}, {g}, {b}, {alpha})"


def chrome_qss(theme: str) -> str:
    """无边框窗口的"边框 + 标题栏"样式，追加在每个主题的 MAIN_QSS 之后。

    顺带把两处"语义文字"（正在播放的歌名、时间）的样式也放这儿：
    预设主题的 QSS 是逐套手写的，加规则要改十份；这两条只依赖前景色和
    强调色，挂在这里一次就覆盖全部预设主题。
    """
    fg = TITLEBAR_FG.get(theme, "#1F5C74")
    accent = THEME_ACCENT.get(theme, "#2E8DB5")
    return f"""
QMainWindow#mainWindow {{ border: 1px solid {_rgba(fg, 0.18)}; }}
QWidget#titleBar {{ background: transparent; }}
QLabel#titleText {{ color: {fg}; font-family: "Microsoft YaHei"; font-size: 12px; }}
QLabel#nowPlaying {{ font-size: 13px; font-weight: bold; }}
QLabel#timeLabel {{ color: {accent}; font-family: Consolas; font-size: 12px; }}
QPushButton#winBtn {{
    background: transparent; border: none; color: {fg};
    font-family: "Segoe UI"; font-size: 13px;
}}
QPushButton#winBtn:hover {{ background: {_rgba(fg, 0.12)}; }}
QPushButton#winBtn:pressed {{ background: {_rgba(fg, 0.24)}; }}
QPushButton#winClose {{
    background: transparent; border: none; color: {fg};
    font-family: "Segoe UI"; font-size: 13px;
}}
QPushButton#winClose:hover {{ background: #E81123; color: #FFFFFF; }}
QPushButton#winClose:pressed {{ background: #C50F1F; color: #FFFFFF; }}
"""


# ==================== 自定义主题（模板渲染） ====================
# 预设主题是手写的、逐主题铺开；自定义主题没法枚举，所以这里用一份
# 带占位符的模板，颜色全部来自 config/theme.py 的 derive_palette()。
# 用 string.Template（$var）而不是 format()：QSS 里满是 {}，转义起来太脏。

_MAIN_TEMPLATE = Template("""
QMainWindow { background-color: $bg; }
QWidget { color: $fg; font-family: "Microsoft YaHei"; }
QLabel { color: $fg; }
QLabel#nowPlaying { font-size: 13px; font-weight: bold; }
QLabel#timeLabel { color: $accent; font-family: Consolas; font-size: 12px; }
QListWidget {
    background: $surface; color: $fg; border: 1px solid $border;
    border-radius: 6px; font-size: 12px;
}
QListWidget::item { padding: 4px 6px; }
QListWidget::item:hover { background: $accent_soft; }
QListWidget::item:selected { background: $accent; color: $on_accent; }
QPushButton {
    background: $accent; color: $on_accent; border: none;
    border-radius: 5px; padding: 6px 14px;
}
QPushButton:hover { background: $accent_hover; }
QPushButton:pressed { background: $accent_press; }
QPushButton:disabled { background: $track; color: $fg_dim; }
QComboBox {
    background: $surface; border: 1px solid $border;
    border-radius: 5px; padding: 3px 6px; color: $fg;
}
QComboBox::drop-down { border: none; width: 18px; }
QComboBox QAbstractItemView {
    background: $surface; color: $fg; border: 1px solid $border;
    selection-background-color: $accent; selection-color: $on_accent;
}
QLineEdit {
    background: $surface; border: 1px solid $border;
    border-radius: 5px; padding: 5px 8px; color: $fg;
}
QLineEdit:focus { border: 1px solid $accent; }
QSlider::groove:horizontal { height: 4px; background: $track; border-radius: 2px; }
QSlider::sub-page:horizontal { background: $accent; border-radius: 2px; }
QSlider::handle:horizontal {
    background: $accent_hover; width: 12px; margin: -5px 0; border-radius: 6px;
}
QCheckBox { color: $fg; }
QStatusBar { background: $bg; color: $fg_dim; }
""")

_CHROME_TEMPLATE = Template("""
QMainWindow#mainWindow { border: 1px solid $border_soft; }
QWidget#titleBar { background: transparent; }
QLabel#titleText { color: $fg; font-family: "Microsoft YaHei"; font-size: 12px; }
QPushButton#winBtn {
    background: transparent; border: none; color: $fg;
    font-family: "Segoe UI"; font-size: 13px;
}
QPushButton#winBtn:hover { background: $accent_soft_hover; }
QPushButton#winBtn:pressed { background: $accent_soft_press; }
QPushButton#winClose {
    background: transparent; border: none; color: $fg;
    font-family: "Segoe UI"; font-size: 13px;
}
QPushButton#winClose:hover { background: #E81123; color: #FFFFFF; }
QPushButton#winClose:pressed { background: #C50F1F; color: #FFFFFF; }
""")

_FLOAT_TEMPLATE = Template("""
#container {
    background-color: $float_bg;
    border: 1px solid $float_border;
    border-radius: 16px;
}
QLabel#title {
    color: $fg; font-family: "Microsoft YaHei";
    font-size: 12px; font-weight: bold;
}
QPushButton#ctrl {
    background-color: $float_ctrl;
    border: none; border-radius: 14px;
    color: $fg; font-size: 12px;
}
QPushButton#ctrl:hover { background-color: $float_ctrl_hover; }
QPushButton#ctrl:pressed { background-color: $float_ctrl_press; }
""")

_DIALOG_TEMPLATE = Template("""
QDialog { background-color: $bg; }
QLabel { color: $fg; font-family: "Microsoft YaHei"; font-size: 12px; }
QComboBox {
    background: $surface; border: 1px solid $border;
    border-radius: 4px; padding: 3px 6px; color: $fg;
}
QComboBox::drop-down { border: none; width: 18px; }
QComboBox QAbstractItemView {
    background: $surface; color: $fg; border: 1px solid $border;
    selection-background-color: $accent; selection-color: $on_accent;
}
QLineEdit {
    background: $surface; border: 1px solid $border;
    border-radius: 4px; padding: 4px 6px; color: $fg;
}
QLineEdit:focus { border: 1px solid $accent; }
QPushButton {
    background: $accent; color: $on_accent; border: none;
    border-radius: 4px; padding: 5px 16px;
}
QPushButton:hover { background: $accent_hover; }
QPushButton:pressed { background: $accent_press; }
QCheckBox { color: $fg; font-family: "Microsoft YaHei"; font-size: 12px; spacing: 7px; }
QCheckBox::indicator {
    width: 14px; height: 14px; border-radius: 3px;
    border: 1px solid $border; background: $surface;
}
QCheckBox::indicator:hover { border-color: $accent; }
QCheckBox::indicator:checked { background: $accent; border: 1px solid $accent; }
QLabel#foot { color: $fg_dim; font-size: 11px; }
QFrame#hline { background: $border_soft; border: none; max-height: 1px; }
""")


def _render(template: Template, spec) -> str:
    p = palette_for(spec)
    # 模板里没有 accent_soft_press，按需补一个（标题栏按钮按下态）
    p.setdefault("accent_soft_press", p["accent_soft_hover"])
    return template.substitute(p)


def main_qss(theme) -> str:
    spec = as_spec(theme)
    if spec.is_custom:
        return _render(_MAIN_TEMPLATE, spec) + _render(_CHROME_TEMPLATE, spec)
    return MAIN_THEME_QSS.get(spec.base, MAIN_QSS) + chrome_qss(spec.base)


def float_qss(theme) -> str:
    spec = as_spec(theme)
    if spec.is_custom:
        return _render(_FLOAT_TEMPLATE, spec)
    return FLOAT_THEME_QSS.get(spec.base, FLOAT_QSS)


def dialog_qss(theme) -> str:
    spec = as_spec(theme)
    if spec.is_custom:
        return _render(_DIALOG_TEMPLATE, spec)
    return DIALOG_THEME_QSS.get(spec.base, DIALOG_QSS) + _dialog_extra_qss(spec.base)
