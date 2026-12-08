# -*- coding: utf-8 -*-
"""全局常量、枚举、默认值。纯数据，不依赖任何 Qt 控件。"""
from enum import Enum, auto


# ---------- 音频 ----------
AUDIO_EXTS = (
    # 常见有损
    ".mp3", ".wav", ".ogg", ".flac", ".m4a", ".aac", ".wma", ".opus",
    # 苹果/无损/高清
    ".alac", ".ape", ".aiff", ".aif", ".dsf", ".dff",
    # 老格式/杂项
    ".mp2", ".mpga", ".mid", ".midi", ".amr", ".au", ".ra", ".rm",
)

# 文件对话框用的过滤器。从 AUDIO_EXTS 生成，以后加格式只改上面一处。
AUDIO_FILE_FILTER = (
    "音频文件 (" + " ".join("*" + e for e in AUDIO_EXTS) + ");;所有文件 (*.*)"
)


# ---------- 视频 ----------
# 常见容器就这一批；能不能解出画面最终还是 libvlc 说了算，
# 这里只用来决定"左侧显示画面还是 ▷ 占位"。
VIDEO_EXTS = (
    ".mp4", ".m4v", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm",
    ".mpg", ".mpeg", ".ts", ".m2ts", ".mts", ".vob", ".ogv", ".3gp",
    ".asf", ".rmvb", ".divx", ".f4v",
)

# 播放列表真正收的文件：音频 + 视频。扫描、拖拽、文件对话框都按这份走。
# dict.fromkeys 去重的目的是保住顺序：以后列表里 .rm 既算音频又算视频时，
# 过滤器里不会出现两个 "*.rm"。
MEDIA_EXTS = tuple(dict.fromkeys(AUDIO_EXTS + VIDEO_EXTS))

MEDIA_FILE_FILTER = (
    "媒体文件 (" + " ".join("*" + e for e in MEDIA_EXTS) + ");;"
    "音频文件 (" + " ".join("*" + e for e in AUDIO_EXTS) + ");;"
    "视频文件 (" + " ".join("*" + e for e in VIDEO_EXTS) + ");;"
    "所有文件 (*.*)"
)


# ---------- 播放模式 ----------
class PlayMode(Enum):
    LIST_LOOP = auto()    # 列表循环
    SINGLE_LOOP = auto()  # 单曲循环
    SHUFFLE = auto()      # 随机播放
    SEQUENTIAL = auto()   # 顺序播放


# 仅用于 UI 显示，逻辑判断一律用 PlayMode
MODE_LABELS = {
    PlayMode.LIST_LOOP: "列表循环",
    PlayMode.SINGLE_LOOP: "单曲循环",
    PlayMode.SHUFFLE: "随机播放",
    PlayMode.SEQUENTIAL: "顺序播放",
}
MODE_ORDER = [PlayMode.LIST_LOOP, PlayMode.SINGLE_LOOP,
              PlayMode.SHUFFLE, PlayMode.SEQUENTIAL]


# ---------- 悬浮窗尺寸 ----------
FLOAT_W = 320
FLOAT_H = 112


# ---------- 主窗口尺寸 ----------
# 左边看画面、右边是列表，所以默认给宽一点；最小尺寸保证两栏都还放得下
WIN_DEFAULT_W = 1100
WIN_DEFAULT_H = 700
# 下限按"左栏那两排按钮还放得下 + 右栏不窄于 340"算出来的，
# 再小就会把按钮挤到窗口外面去
WIN_MIN_W = 960
WIN_MIN_H = 540
# 右侧目录栏固定宽度（列表按这个宽度排版，名字太长的会被截断但不挤走画面）
SIDE_PANEL_W = 340


# ---------- 默认值 ----------
DEFAULT_VOLUME = 50
DEFAULT_MODE = PlayMode.LIST_LOOP


# ---------- 切歌淡入淡出 ----------
# 淡出 + 淡入各占这么多毫秒。200ms 是"听得出但不会觉得拖沓"的量级
FADE_MS = 200


# ---------- 播放速度 ----------
# UI 只暴露这些档位；引擎侧仍会做范围钳制，防止脏配置
RATE_CHOICES = (0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0)
DEFAULT_RATE = 1.0
RATE_MIN = 0.25
RATE_MAX = 4.0


# ---------- QSettings 键名（集中管理，避免散落字符串） ----------
class StoreKeys:
    FLOAT_X = "float/pos_x"
    FLOAT_Y = "float/pos_y"
    VOLUME = "player/volume"
    MODE = "player/mode"
    RATE = "player/rate"
    LAST_TRACK = "player/last_track"
    THEME = "app/theme"
    WIN_X = "window/x"
    WIN_Y = "window/y"
    WIN_W = "window/w"
    WIN_H = "window/h"
    WIN_MAX = "window/maximized"
    # 布尔开关（设置对话框里那几项）
    FLOAT_VISIBLE = "float/visible"
    RESTORE_SESSION = "app/restore_session"
    CLOSE_TO_TRAY = "app/close_to_tray"
    PREV_RESTART = "player/prev_restart"
    FADE = "player/fade"
    SCAN_RECURSIVE = "scan/recursive"
    # 自定义主题：种子色 + 是否深色底（主题名本身存在 app/theme）
    CUSTOM_SEED = "app/custom_seed"
    CUSTOM_DARK = "app/custom_dark"


# 布尔开关的默认值。Store.load_option() 用这张表兜底，
# 设置对话框也按它决定初始勾选状态 —— 只在这里写一次。
BOOL_OPTIONS = {
    StoreKeys.RESTORE_SESSION: True,    # 启动时恢复上次的列表与进度
    # 默认保持老行为："点 X 就退出"。想收进托盘的自己勾上。
    StoreKeys.CLOSE_TO_TRAY: False,
    StoreKeys.PREV_RESTART: True,       # "上一首"先回本曲开头
    StoreKeys.FADE: True,               # 切歌时淡出淡入
    StoreKeys.SCAN_RECURSIVE: True,     # 扫描文件夹时包含子文件夹
    StoreKeys.FLOAT_VISIBLE: False,     # 悬浮窗是否在显示（由开关本身持久化）
    StoreKeys.CUSTOM_DARK: False,       # 自定义主题是否为深色底
}

# ---------- QSettings 组织/应用名 ----------
# Windows 上 QSettings 落在 HKCU\Software\<ORG_NAME>\<APP_NAME>，
# 数据目录是 %APPDATA%\<ORG_NAME>\<APP_NAME>。
ORG_NAME = "Otoseek"
APP_NAME = "MediaPlayer"

# 界面 / 托盘 / 关于里显示的项目名
APP_DISPLAY_NAME = "Otoseek"

# 显示在设置对话框底部 / 关于信息里
APP_VERSION = "1.0.0"

# ---------- 主题 ----------
THEME_LIGHT = "简素"
THEME_DARK = "深幽"
THEME_SPRING = "樱粉"
THEME_SUMMER = "沧浪"
THEME_AUTUMN = "落枫"
THEME_WINTER = "凛风"
THEME_CELADON = "青瓷"
THEME_DUSK = "暮山"
THEME_INK = "墨玉"
THEME_PAPER = "纸月"
# 用户自选颜色：base 存这个名字，真正的颜色在 app/custom_seed
THEME_CUSTOM = "自定义"

# 全部合法主题值：Store 校验和 SettingsDialog 选项都以这里为准
# （THEME_CUSTOM 单独列在下面，它不在预设下拉里，由对话框单独追加）
THEME_CHOICES = (
    THEME_LIGHT, THEME_DARK,
    THEME_SPRING, THEME_SUMMER, THEME_AUTUMN, THEME_WINTER,
    THEME_CELADON, THEME_DUSK, THEME_INK, THEME_PAPER,
)

# 设置对话框里显示的名字，顺序同 THEME_CHOICES
THEME_LABELS = {
    THEME_LIGHT: "简素 (Light)",
    THEME_DARK: "深幽 (Dark)",
    THEME_SPRING: "樱粉 (Spring)",
    THEME_SUMMER: "沧浪 (Summer)",
    THEME_AUTUMN: "落枫 (Autumn)",
    THEME_WINTER: "凛风 (Winter)",
    THEME_CELADON: "青瓷 (Celadon)",
    THEME_DUSK: "暮山 (Dusk)",
    THEME_INK: "墨玉 (Ink Jade)",
    THEME_PAPER: "纸月 (Paper)",
    THEME_CUSTOM: "自定义颜色…",
}
