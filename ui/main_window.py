# -*- coding: utf-8 -*-
"""主窗口：布局 + 信号连接。不直接调用 vlc，不直接读写 QSettings。"""
import os
import subprocess
import sys

from PyQt5.QtCore import Qt, QEvent, QRect, QTimer, QUrl
from PyQt5.QtGui import QKeySequence, QDesktopServices
from PyQt5.QtWidgets import (
    QWidget, QLabel, QPushButton, QListWidget, QComboBox, QFileDialog,
    QCheckBox, QVBoxLayout, QHBoxLayout, QDialog, QStackedWidget,
    QApplication, QSystemTrayIcon, QLineEdit, QShortcut, QSizePolicy,
    QSpacerItem, QMenu, QAbstractItemView, QProgressDialog,
)

from config.settings import (MODE_ORDER, MODE_LABELS, MEDIA_EXTS,
                             MEDIA_FILE_FILTER, RATE_CHOICES,
                             WIN_DEFAULT_W, WIN_DEFAULT_H, WIN_MIN_W, WIN_MIN_H,
                             SIDE_PANEL_W, VIDEO_EXTS, APP_DISPLAY_NAME, StoreKeys)
from config.theme import as_spec
from config import styles
from utils.helpers import fmt_time
from core.scanner import Scanner
from core.duration_probe import DurationProbe
from core.sorter import SORT_OPTIONS, SortKey, describe, sort_items
from core import duration_cache, session
from ui.icons import app_icon
from ui.frameless import FramelessWindow
from ui.seek_slider import JumpSlider
from ui.title_bar import TitleBar
from ui.floating_window import FloatingPlayer
from ui.settings_dialog import SettingsDialog
from ui.tray import TrayIcon


def _path_key(path: str) -> str:
    """坏文件集合用的键：大小写、相对/绝对写法不敏感。"""
    return os.path.normcase(os.path.abspath(path))


class MainWindow(FramelessWindow):
    SEEK_STEP_MS = 5000      # ←/→ 一次跳 5 秒
    PREV_RESTART_MS = 3000   # 播放超过这个时长，"上一首"先回本曲开头

    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        self.floating = None
        self.tray = None
        self._scanner = None
        self._seeking = False
        self._display_duration = 0
        self._scan_append = False   # 本次扫描是"替换列表"还是"追加导入"
        self._drag_hot = False
        self._accent_hex = "#2E8DB5"   # 跟随主题更新，供 inline 样式用
        self._theme_spec = self.ctx.store.load_theme_spec()   # 当前主题（预设或自定义）
        self._quitting = False
        self._failed = set()        # 本次会话里确认放不了的曲目（规范化路径）
        self._playing_path = None   # 当前这次播放对应的曲目，用于把异步错误归位
        self._marker_row = -1       # 列表里打了"▶"的那一行，换曲时只动这两行
        self._last_dir = ""         # 文件对话框的起始目录（会话内记忆）
        # 按时长排序用：path → 毫秒（本次会话内缓存，0 表示读不到）
        self._durations: dict[str, int] = {}
        # 磁盘缓存：{路径: {"mtime":..., "dur":...}}，避免每次启动重读时长
        self._dur_cache = duration_cache.load()
        self._pending_sort_reverse = False
        self._probe = None
        self._progress = None
        self._probe_canceled = False
        self._resume_ms = 0         # 恢复列表后待续播的位置，按下播放时才消费
        self._resume_index = -1     # 这个位置属于哪首，索引一变就不能再沿用

        # 设置对话框里的开关：启动时读一次，改设置时立即更新字段
        store = self.ctx.store
        self._close_to_tray = store.load_option(StoreKeys.CLOSE_TO_TRAY)
        self._prev_restart = store.load_option(StoreKeys.PREV_RESTART)
        self._scan_recursive = store.load_option(StoreKeys.SCAN_RECURSIVE)

        self.setObjectName("mainWindow")
        self.setWindowTitle(f"{APP_DISPLAY_NAME} · 媒体播放器")
        self.setWindowIcon(app_icon())
        self.setAcceptDrops(True)
        # 两栏布局的下限：再小右边列表就只剩一条缝了
        self.setMinimumSize(WIN_MIN_W, WIN_MIN_H)
        self._prefs_ready = False   # 初始化阶段不要因为回填控件而写配置

        # 列表/曲目变化后延迟落盘，避免扫一次目录就写一次文件
        self._session_timer = QTimer(self)
        self._session_timer.setSingleShot(True)
        self._session_timer.setInterval(800)
        self._session_timer.timeout.connect(self._save_session)

        # 搜索防抖：连续敲键时不必每一下都过一遍整张表
        self._filter_timer = QTimer(self)
        self._filter_timer.setSingleShot(True)
        self._filter_timer.setInterval(120)
        self._filter_timer.timeout.connect(self._apply_filter)

        # 音量/模式/倍速的落盘防抖：原来只在退出时写，进程被杀就丢
        self._pref_timer = QTimer(self)
        self._pref_timer.setSingleShot(True)
        self._pref_timer.setInterval(500)
        self._pref_timer.timeout.connect(self._flush_prefs)

        self._build_ui()
        self._wire_engine()
        self._wire_ui()
        self._setup_tray()
        self._restore_state()
        self._restore_window_geometry()
        self._restore_playlist()
        # 上次退出时悬浮窗开着就还开出来。此刻 _prefs_ready 还是 False，
        # toggle_floating 不会因为这次"回填"反过来再写一遍配置。
        if self.ctx.store.load_option(StoreKeys.FLOAT_VISIBLE):
            self.float_check.setChecked(True)
        self._prefs_ready = True

        if not self.ctx.playlist.items:
            self.statusBar().showMessage(
                "把文件夹或媒体文件拖进窗口，或按 Ctrl+O 选择目录"
                "（Ctrl+Shift+O 追加文件）；列表里双击开始播放", 10000)
        elif self.ctx.playlist.index >= 0:
            self.statusBar().showMessage("双击（或按 Enter）开始播放", 8000)

        self._apply_theme(self.ctx.store.load_theme_spec())   # 启动时套用已保存的主题

    def showEvent(self, ev):
        """窗口（从托盘/最小化）重新显示时补挂一次画面输出。

        原生子窗口被系统隐藏过之后，libvlc 那边的 vout 有可能不再自动重挂，
        表现为"收起再打开就只剩声音"。句柄没变，重设一次是幂等的。
        """
        super().showEvent(ev)
        self._align_opts_row()
        if getattr(self, "stage", None) is None:      # 构造过程中被 show 的空跑
            return
        if (self.stage.currentWidget() is self.video_widget
                and self.video_widget.winId()):
            self.ctx.engine.set_video_output(int(self.video_widget.winId()))

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        # 窗口宽度变了，"模式/速度"要重新对一次中心
        self._align_opts_row()

    # ================================================================ 设置
    def _open_settings(self):
        store = self.ctx.store
        current = {"spec": store.load_theme_spec()}
        current.update(store.options())          # 各开关的当前勾选状态

        # 对话框本身也按当前主题配色渲染
        dlg = SettingsDialog(self, current=current)
        if dlg.exec_() != QDialog.Accepted:
            return                              # 取消：一个字节都不写

        vals = dlg.get_values()
        spec = vals.pop("spec")
        store.save_theme_spec(spec)
        # 只写对话框真正管着的开关。别拿 BOOL_OPTIONS 全表去遍历：
        # FLOAT_VISIBLE 这类不在对话框里的键没出现在 vals 里，
        # 按默认值补写会把它冲掉（上次开着悬浮窗，改个主题就没了）。
        for key, val in vals.items():
            store.save_option(key, bool(val))
        store.sync()

        # 立即生效的部分：主题 + 三个只影响下次操作的字段
        self._apply_theme(spec)
        self._close_to_tray = bool(vals[StoreKeys.CLOSE_TO_TRAY])
        self._prev_restart = bool(vals[StoreKeys.PREV_RESTART])
        self._scan_recursive = bool(vals[StoreKeys.SCAN_RECURSIVE])
        self.ctx.engine.set_fade(bool(vals[StoreKeys.FADE]))
        self.statusBar().showMessage("设置已保存", 3000)

    def _apply_theme(self, theme):
        """theme 可以是预设主题名，也可以是 ThemeSpec（自定义颜色）。"""
        spec = as_spec(theme)
        self._theme_spec = spec
        self.setStyleSheet(styles.main_qss(spec))
        # 拖拽高亮是临时 inline 样式，拿不到 QSS 变量，这里留一份当前强调色。
        # 预设主题的强调色是各自手写的，不能拿默认种子色去派生（那样十套主题
        # 的高亮全是同一个蓝）。
        self._accent_hex = styles.accent_for(spec)
        # 画面区底色恒黑，但强调色/边框要跟主题走（▷ 和分隔线用得上）
        self.stage.setStyleSheet(styles.stage_qss(spec))
        if self.floating:
            self.floating.apply_theme(spec)

    # ================================================================ 画面区
    @staticmethod
    def _is_video(path: str) -> bool:
        """按扩展名判断该走视频页还是 ▷ 占位页。

        不靠"VLC 有没有开视频输出"来判定：mp3 里内嵌的封面图也会让 libvlc
        建一个 vout，那样纯音频就会被误判成视频。文件类型是确定的信号。
        """
        return bool(path) and path.lower().endswith(VIDEO_EXTS)

    def _set_stage_video(self, video: bool):
        """切换左侧画面：True = 视频页，False = ▷ 占位页。"""
        page = self.video_widget if video else self._stage_holder
        if self.stage.currentWidget() is page:
            return
        self.stage.setCurrentWidget(page)
        if video:
            # 原生窗口被隐藏过再显示时，部分显卡驱动不会自己重挂画面，
            # 表现是"切成视频又只剩声音"。这里补一次句柄。
            self.ctx.engine.set_video_output(int(self.video_widget.winId()))

    def _set_stage_text(self, name: str):
        """占位页下方的说明文字（过长时中间截断，不撑宽窗口）。"""
        text = name or "未播放"
        fm = self.stage_text.fontMetrics()
        self.stage_text.setText(
            fm.elidedText(text, Qt.ElideMiddle, max(120, self.stage.width() - 48)))
        self.stage_text.setToolTip(text)

    # ================================================================ 布局微调
    def _align_opts_row(self):
        """让"模式/速度"这一块的水平中心，对准传输按钮那一排的中心。

        左边是"上一首…下一首"，右边是"悬浮窗/设置/托盘"，这一块夹在中间。
        中文标签和按钮的宽度随字体、DPI、系统语言变，写死一个缩进值（比如 24px）
        在别的机器上就会偏，所以按控件实际几何算，再喂给前面那个占位。
        """
        box = getattr(self, "_opts_box", None)
        lead = getattr(self, "_opts_lead", None)
        stage = getattr(self, "stage", None)
        if box is None or lead is None or stage is None:
            return
        prev_g = self.btn_prev.geometry()
        next_g = self.btn_next.geometry()
        if prev_g.width() <= 0 or next_g.width() <= 0:
            return                      # 还没完成第一次布局
        btn_center = (prev_g.x() + next_g.x() + next_g.width()) / 2.0
        row_left = stage.geometry().x()  # 两排控件和 stage 同一个父控件、同一条左边界
        want = int(round(btn_center - box.sizeHint().width() / 2.0 - row_left))
        want = max(0, want)
        if lead.sizeHint().width() == want:
            return                      # 没变就别再触发一次重新布局
        lead.changeSize(want, 0, QSizePolicy.Fixed, QSizePolicy.Minimum)
        self._opts_row.invalidate()
    # ================================================================ UI
    def _build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        root_lay = QVBoxLayout(root)
        root_lay.setContentsMargins(0, 0, 0, 0)
        root_lay.setSpacing(0)

        self.title_bar = TitleBar(self.windowTitle(), root)
        # ✕ 走 close()，和 Alt+F4 共用 closeEvent 里的那套逻辑：
        # "缩到托盘还是退出"由设置项决定，两条路径不该有两种行为。
        self.title_bar.close_clicked.connect(self.close)
        self.title_bar.minimize_clicked.connect(self.showMinimized)
        self.title_bar.maximize_clicked.connect(self._toggle_maximized)
        root_lay.addWidget(self.title_bar)

        central = QWidget()
        # 左画面、右目录：两栏横排。以前是一整列竖着堆，列表占满中间，
        # 现在列表收进右栏，左边整块留给视频/占位画面。
        outer = QHBoxLayout(central)
        outer.setContentsMargins(12, 8, 12, 10)
        outer.setSpacing(10)
        root_lay.addWidget(central, 1)

        # ---------------------------------------------------------- 左：画面
        left = QVBoxLayout()
        left.setSpacing(6)
        outer.addLayout(left, 1)

        self.stage = QStackedWidget()
        self.stage.setObjectName("stage")
        self.stage.setMinimumHeight(240)
        self.stage.setToolTip("播放视频时按 F11 全屏，Esc 退出全屏")

        # 视频页：必须是原生窗口，libvlc 才有真正的 HWND 可以往里画。
        # 这一页不参与 QSS 的圆角/透明，画面是直接盖上去的。
        self.video_widget = QWidget()
        self.video_widget.setObjectName("videoSurface")
        self.video_widget.setAttribute(Qt.WA_NativeWindow, True)
        self.stage.addWidget(self.video_widget)

        # 音频页：一个大的 ▷。黑底 + 主题强调色，和视频页同一个视觉基底。
        self._stage_holder = QWidget()
        self._stage_holder.setObjectName("stageHolder")
        holder_lay = QVBoxLayout(self._stage_holder)
        holder_lay.setContentsMargins(16, 16, 16, 16)
        holder_lay.setSpacing(8)
        holder_lay.addStretch(1)
        self.stage_icon = QLabel("▷")
        self.stage_icon.setObjectName("stageIcon")
        self.stage_icon.setAlignment(Qt.AlignCenter)
        # 字号在代码里定一份，QSS 里那份管颜色：布局的 sizeHint 用代码这份，
        # 免得"字体设置晚于布局"时 ▷ 挤成一条缝。
        icon_font = self.stage_icon.font()
        icon_font.setPixelSize(72)
        self.stage_icon.setFont(icon_font)
        self.stage_icon.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.stage_text = QLabel("未播放")
        self.stage_text.setObjectName("stageText")
        self.stage_text.setAlignment(Qt.AlignCenter)
        # 长文件名不许撑宽布局：宽度交给布局，超出部分由 elidedText 截断
        self.stage_text.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.stage_text.setMinimumWidth(0)
        holder_lay.addWidget(self.stage_icon)
        holder_lay.addWidget(self.stage_text)
        holder_lay.addStretch(1)
        self.stage.addWidget(self._stage_holder)
        self.stage.setCurrentWidget(self._stage_holder)

        left.addWidget(self.stage, 1)

        info = QHBoxLayout()
        info.setSpacing(8)
        self.status_label = QLabel("未加载歌曲")
        self.status_label.setObjectName("nowPlaying")
        # 歌名太长时不要把窗口撑宽：宽度由布局决定，超出的部分裁掉
        self.status_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.status_label.setMinimumWidth(0)
        self.time_label = QLabel("00:00 / 00:00")
        # 颜色/字体交给 QSS（QLabel#timeLabel）：以前这里写死了 #2E8DB5，
        # 换任何主题都是那个蓝，自定义主题也会被它带歪。
        self.time_label.setObjectName("timeLabel")
        info.addWidget(self.status_label, 1)
        info.addWidget(self.time_label)
        left.addLayout(info)

        # 拖动/点击进度条要能直接定位：QSlider 默认点凹槽只走 pageStep（10ms），
        # 相对"整首曲子的毫秒数"等于点了没反应，所以换成点击即跳的版本。
        self.slider = JumpSlider(Qt.Horizontal)
        self.slider.setRange(0, 0)
        left.addWidget(self.slider)

        # 传输控制：按钮靠左，音量贴右 —— 正好落在下面"悬浮窗/设置/托盘"那排的正上方
        ctrl = QHBoxLayout()
        ctrl.setSpacing(6)
        self.btn_prev = QPushButton("上一首")
        self.btn_play = QPushButton("播放/暂停")
        self.btn_stop = QPushButton("停止")
        self.btn_next = QPushButton("下一首")
        for b in (self.btn_prev, self.btn_play, self.btn_stop, self.btn_next):
            # 不抢焦点：否则点过按钮后按空格会既触发快捷键又点一次按钮
            b.setFocusPolicy(Qt.NoFocus)
            ctrl.addWidget(b)
        ctrl.addStretch(1)
        ctrl.addWidget(QLabel("音量"))
        self.vol = JumpSlider(Qt.Horizontal)
        self.vol.setRange(0, 100)
        self.vol.setFixedWidth(110)
        self.vol.setToolTip("点击或拖动直接设定音量")
        ctrl.addWidget(self.vol)
        left.addLayout(ctrl)

        # 模式/速度：水平中心对齐到上面那排按钮的中心。
        # 按钮宽度随字体/DPI 变，写死缩进在别的机器上就会歪，所以前面留一个
        # 可调宽度的占位，由 _align_opts_row() 按控件实际几何算。
        opts = QHBoxLayout()
        opts.setSpacing(6)
        self._opts_lead = QSpacerItem(0, 0, QSizePolicy.Fixed, QSizePolicy.Minimum)
        opts.addItem(self._opts_lead)

        self._opts_box = QWidget()
        box_lay = QHBoxLayout(self._opts_box)
        box_lay.setContentsMargins(0, 0, 0, 0)
        box_lay.setSpacing(6)
        box_lay.addWidget(QLabel("模式"))
        self.mode_combo = QComboBox()
        self.mode_combo.addItems([MODE_LABELS[m] for m in MODE_ORDER])
        box_lay.addWidget(self.mode_combo)
        box_lay.addWidget(QLabel("速度"))
        self.rate_combo = QComboBox()
        self.rate_combo.setToolTip("播放速度（变速不变调）")
        for r in RATE_CHOICES:
            self.rate_combo.addItem(f"{r:g}×", r)
        box_lay.addWidget(self.rate_combo)
        opts.addWidget(self._opts_box)
        opts.addStretch(1)

        self.float_check = QCheckBox("悬浮窗")
        # 同样不抢焦点：否则勾选框拿到焦点后按空格会既勾选又播放/暂停
        self.float_check.setFocusPolicy(Qt.NoFocus)
        opts.addWidget(self.float_check)

        self.btn_settings = QPushButton("⚙️设置")
        self.btn_settings.setFocusPolicy(Qt.NoFocus)
        opts.addWidget(self.btn_settings)

        self.btn_tray = QPushButton("➡️托盘")
        self.btn_tray.setToolTip("把窗口收进系统托盘（后台继续播放）")
        self.btn_tray.setFocusPolicy(Qt.NoFocus)
        opts.addWidget(self.btn_tray)
        self._opts_row = opts
        left.addLayout(opts)

        # ---------------------------------------------------------- 右：目录
        panel = QWidget()
        panel.setObjectName("sidePanel")
        panel.setFixedWidth(SIDE_PANEL_W)
        outer.addWidget(panel)
        self._panel = panel        # 全屏时要收起来，留个引用

        panel_lay = QVBoxLayout(panel)
        panel_lay.setContentsMargins(0, 0, 0, 0)
        panel_lay.setSpacing(6)

        # 搜索行：输入即过滤（只隐藏条目，不改动播放列表本身）
        search_row = QHBoxLayout()
        search_row.setSpacing(6)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("搜索媒体…（Ctrl+F）")
        self.search_edit.setClearButtonEnabled(True)
        search_row.addWidget(self.search_edit, 1)

        # 排序放这儿而不是主按钮排：那排已经快占满了，再加一个会被挤到换行
        self.btn_sort = QPushButton("排序")
        self.btn_sort.setFocusPolicy(Qt.NoFocus)
        self.btn_sort.setToolTip("重新排列当前列表（正在播放的曲目不会变）")
        self._sort_menu = QMenu(self.btn_sort)
        self._add_sort_actions(self._sort_menu)
        self.btn_sort.setMenu(self._sort_menu)
        search_row.addWidget(self.btn_sort)
        panel_lay.addLayout(search_row)

        meta_row = QHBoxLayout()
        meta_row.setSpacing(6)
        self.count_label = QLabel("共 0 首")
        # 常驻提示：单击只选中，双击才播放。用户从"单击就播"的旧习惯过来，
        # 没有这句话会以为点了没反应。
        self.list_hint = QLabel("双击歌曲播放")
        self.list_hint.setToolTip("单击只选中；双击（或按 Enter）开始播放")
        hint_font = self.list_hint.font()
        hint_font.setPointSizeF(max(7.5, hint_font.pointSizeF() - 1.5))
        self.list_hint.setFont(hint_font)
        self.list_hint.setVisible(False)   # 列表空着时没意义，导入后由 _apply_filter 打开
        meta_row.addWidget(self.list_hint)
        meta_row.addStretch(1)
        meta_row.addWidget(self.count_label)
        panel_lay.addLayout(meta_row)

        self.list_widget = QListWidget()
        self.list_widget.setToolTip("单击选中歌曲，双击（或按 Enter）开始播放")
        panel_lay.addWidget(self.list_widget, 1)

        # 列表的来源操作放在列表下面（它们改的是列表，不是播放状态）
        io_row = QHBoxLayout()
        io_row.setSpacing(6)
        self.btn_open = QPushButton("打开文件夹")
        self.btn_open.setFocusPolicy(Qt.NoFocus)
        # "添加"= 追加到现有列表，不动正在播的歌；"打开文件夹"= 整张换掉，两者别混
        self.btn_add = QPushButton("添加")
        self.btn_add.setFocusPolicy(Qt.NoFocus)
        self.btn_add.setToolTip("把文件/文件夹追加到当前列表（Ctrl+Shift+O）")
        self._add_menu = QMenu(self.btn_add)
        self._add_menu.addAction("添加文件…   Ctrl+Shift+O", self._add_files)
        self._add_menu.addAction("添加文件夹…", self._add_folder)
        self.btn_add.setMenu(self._add_menu)
        io_row.addWidget(self.btn_open, 1)
        io_row.addWidget(self.btn_add, 1)
        panel_lay.addLayout(io_row)

        # QStackedWidget 里的原生子窗口：首次显示前就把句柄交给引擎，
        # 否则第一段视频会因为"没有输出目标"只出声不显示画面。
        self.ctx.engine.set_video_output(int(self.video_widget.winId()))

        self.statusBar().showMessage("就绪")

        # 过滤器必须在所有子控件建好之后再装：它挂在 central 上，
        # 装早了 central 的布局事件就会进来，那时 list_widget 还不存在。
        self.attach_resize_filter(central)

    # ================================================================ 信号
    def _wire_engine(self):
        e = self.ctx.engine
        e.ended.connect(self._on_ended)
        e.state_changed.connect(self._on_state_changed)
        e.position_changed.connect(self._on_position)
        e.error.connect(self._on_engine_error)
        e.playback_failed.connect(self._on_playback_failed)

    def _wire_ui(self):
        self.btn_open.clicked.connect(self._open_folder)
        self.btn_prev.clicked.connect(self.prev_song)
        self.btn_play.clicked.connect(self.toggle_pause)
        self.btn_stop.clicked.connect(self.stop)
        self.btn_next.clicked.connect(self.next_song)

        self.float_check.toggled.connect(self.toggle_floating)
        self.btn_tray.clicked.connect(self._move_to_tray)
        
        # 单击只选中、双击才播放。原来单击就换歌，用户想右键"从列表移除"
        # 时第一下就把歌切走了（右键事件之前先来一次左键）。
        self.list_widget.currentRowChanged.connect(self._on_row_changed)
        self.list_widget.itemDoubleClicked.connect(self._on_item_double_clicked)
        self.slider.sliderPressed.connect(self._on_seek_start)
        self.slider.sliderReleased.connect(self._on_seek_end)
        self.vol.valueChanged.connect(self._on_volume)
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        self.rate_combo.currentIndexChanged.connect(self._on_rate_changed)
        self.btn_settings.clicked.connect(self._open_settings)

        self.search_edit.textChanged.connect(self._schedule_filter)

        self.list_widget.setContextMenuPolicy(Qt.CustomContextMenu)
        self.list_widget.customContextMenuRequested.connect(self._show_list_menu)

        # 让列表区域也能接住拖拽（否则事件只到窗口边缘）
        self.list_widget.viewport().setAcceptDrops(True)
        self.list_widget.viewport().installEventFilter(self)

        QShortcut(QKeySequence("Ctrl+F"), self, activated=self._focus_search)
        QShortcut(QKeySequence("Esc"), self, activated=self._on_escape)
        QShortcut(QKeySequence("F11"), self, activated=self._toggle_fullscreen)
        QShortcut(QKeySequence("Ctrl+O"), self, activated=self._open_folder)
        QShortcut(QKeySequence("Ctrl+Shift+O"), self, activated=self._add_files)
        QShortcut(QKeySequence("Ctrl+G"), self, activated=self._scroll_to_current)
        QShortcut(QKeySequence(Qt.Key_Space), self, activated=self.toggle_pause)
        QShortcut(QKeySequence(Qt.Key_Left), self,
                  activated=lambda: self._seek_by(-self.SEEK_STEP_MS))
        QShortcut(QKeySequence(Qt.Key_Right), self,
                  activated=lambda: self._seek_by(self.SEEK_STEP_MS))
        QShortcut(QKeySequence("Delete"), self, activated=self._remove_current_row)

        # 键盘操作：方向键只移动选中，Enter 才播放（与双击同义）。
        # 绑定在列表控件上，避免搜索框里按回车也去起播。
        for key in (Qt.Key_Return, Qt.Key_Enter):
            sc = QShortcut(QKeySequence(key), self.list_widget,
                           activated=self._play_selected_row)
            sc.setContext(Qt.WidgetShortcut)

    # ================================================================ 窗口几何 / 配置落盘
    def _restore_window_geometry(self):
        """恢复上次的窗口大小和位置；屏幕变了就回落到主屏居中。"""
        geo = self.ctx.store.load_window_geometry()
        if geo is None:
            # 首次启动：给两栏布局一个合适的默认尺寸，屏幕太小时按可用区域缩
            avail = QApplication.primaryScreen().availableGeometry()
            w = min(WIN_DEFAULT_W, max(WIN_MIN_W, avail.width() - 80))
            h = min(WIN_DEFAULT_H, max(WIN_MIN_H, avail.height() - 80))
            self.resize(w, h)
            return

        x, y, w, h, maximized = geo
        w, h = max(WIN_MIN_W, w), max(WIN_MIN_H, h)

        rect = QRect(x, y, w, h)
        if not any(s.availableGeometry().intersects(rect)
                   for s in QApplication.screens()):
            avail = QApplication.primaryScreen().availableGeometry()
            x = avail.left() + (avail.width() - w) // 2
            y = avail.top() + (avail.height() - h) // 2

        self.setGeometry(x, y, w, h)
        if maximized:
            self.setWindowState(self.windowState() | Qt.WindowMaximized)

    def _save_window_geometry(self):
        maximized = self.isMaximized() or self.isFullScreen()
        geo = self.normalGeometry() if maximized else self.geometry()
        if geo.width() <= 0 or geo.height() <= 0:
            geo = self.geometry()
        self.ctx.store.save_window_geometry(
            geo.x(), geo.y(), geo.width(), geo.height(), maximized)

    def _schedule_prefs_save(self):
        if self._prefs_ready:
            self._pref_timer.start()

    def _flush_prefs(self):
        """把音量/模式/倍速写进配置。改动后 0.5 秒落盘，退出时再兜一次。"""
        if not self._prefs_ready:
            return
        st = self.ctx.store
        st.save_volume(self.ctx.engine.volume)
        st.save_mode(self.ctx.playlist.mode)
        st.save_rate(self.ctx.engine.rate)

    def _restore_state(self):
        self.vol.setValue(self.ctx.engine.volume)
        idx = MODE_ORDER.index(self.ctx.playlist.mode) if self.ctx.playlist.mode in MODE_ORDER else 0
        self.mode_combo.setCurrentIndex(idx)

        # 倍速下拉框回填（浮点比较用容差，避免 QVariant 往返误差）
        current_rate = self.ctx.engine.rate
        for i in range(self.rate_combo.count()):
            if abs(self.rate_combo.itemData(i) - current_rate) < 1e-6:
                self.rate_combo.setCurrentIndex(i)
                break

        last = self.ctx.store.load_last_track()
        if last and os.path.exists(last):
            self.statusBar().showMessage(f"上次播放：{os.path.basename(last)}")

    # ================================================================ 会话（上次的列表）
    def _restore_playlist(self):
        """开机恢复上次的播放列表：只还原，不自动播放。"""
        if not self.ctx.store.load_option(StoreKeys.RESTORE_SESSION):
            # 用户在设置里关掉了"启动时恢复"。会话文件原样保留，
            # 以后重新打开开关还能接着用（退出时也不会去改它）。
            return
        data = session.load()
        if not data or not data["items"]:
            return

        alive = [p for p in data["items"] if os.path.isfile(p)]
        missing = len(data["items"]) - len(alive)
        if not alive:
            self.statusBar().showMessage("上次的播放列表已全部失效，已丢弃", 8000)
            session.remove()
            return

        pl = self.ctx.playlist
        pl.set_items(alive)

        # 下标必须按"过滤之后的列表"重算，否则会指到别的歌上；
        # 优先用上次的曲目路径找，找不到才退回原始下标。
        idx = -1
        matched = False
        cur = data["current"]
        if cur:
            key = _path_key(cur)
            for i, p in enumerate(alive):
                if _path_key(p) == key:
                    idx = i
                    matched = True
                    break
        if not matched and 0 <= data["index"] < len(alive):
            # 退回原下标只为了高亮一个位置；那首已经不在了，
            # 它的播放位置绝不能套到别的歌上
            idx = data["index"]

        if idx >= 0:
            pl.set_index(idx)
            if matched:
                self._resume_ms = data["position_ms"]
                self._resume_index = idx
            self.status_label.setText(os.path.basename(pl.current))

        self._refresh_list()

        msg = f"已恢复 {len(alive)} 首"
        if missing:
            msg += f"，跳过 {missing} 首已不在磁盘上的文件"
        if matched:
            tip = f"；上次播放：{os.path.basename(pl.current)}"
            if self._resume_ms:
                tip += f"（{fmt_time(self._resume_ms)}）"
            msg += tip + "，按播放继续"
        elif idx >= 0:
            msg += "；上次的那首已不在列表中，已定位到上一首"
        else:
            msg += "；上次的曲目已不在列表中"
        self.statusBar().showMessage(msg, 10000)

    def _session_snapshot(self):
        pl = self.ctx.playlist
        e = self.ctx.engine
        if e.is_playing or e.is_paused:
            pos = max(0, e.current_time())
        elif self._resume_ms and pl.index == self._resume_index:
            # 恢复出来还没开播就又退出：别把上次的位置冲成 0
            pos = self._resume_ms
        else:
            pos = 0
        return list(pl.items), pl.index, pos

    def _schedule_session_save(self):
        self._session_timer.start()

    def _save_session(self):
        # 用户在设置里关掉了"启动时恢复"：那就完全不碰会话文件。
        # 否则退出时列表为空会把旧文件删掉，重新打开开关也找不回来。
        if not self.ctx.store.load_option(StoreKeys.RESTORE_SESSION):
            return
        items, index, pos = self._session_snapshot()
        if not items:
            # 列表被清空了：旧会话文件必须删掉，否则下次启动又把旧列表还魂
            session.remove()
            return
        if not session.save(items, index, pos):
            self.statusBar().showMessage("播放列表保存失败（磁盘或权限问题）", 4000)

    # ================================================================ 托盘
    def _setup_tray(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = TrayIcon(
            app_icon(),
            on_show=self.show_main_window,
            on_toggle_float=self._tray_toggle_float,
            on_quit=self.quit_app,
            on_prev=self.prev_song,
            on_play_pause=self.toggle_pause,
            on_next=self.next_song,
            parent=self,
        )
        self.tray.show()
        self._sync_float_meta()     # 让托盘菜单的"播放/暂停"一开始就对上状态

    def _tray_toggle_float(self):
        self.toggle_floating(not (self.floating and self.floating.isVisible()))

    # ================================================================ 播放控制
    def _play_index(self, idx: int, start_ms: int = 0, fade: bool = True):
        """播放指定索引。碰到放不了的曲目自动向后跳，最多绕列表一圈。

        start_ms 只对"这一首"有效：续播场景用，跳过的曲目不会再带这个位置。

        fade=True 时先让引擎淡出（约 200ms）再真正换曲：淡出和换曲必须串行，
        否则新歌起来的时候旧歌的淡出还没结束，听起来就是"两声叠在一起"。
        """
        if fade:
            # 连点"下一首"时，上一次还没跑完的淡出直接丢掉
            self.ctx.engine.cancel_fade()
            if self.ctx.engine.fade_out(
                    then=lambda: self._play_index(idx, start_ms, fade=False)):
                return

        pl = self.ctx.playlist
        limit = max(1, len(pl))
        skipped = 0
        for _ in range(limit):
            if not pl.set_index(idx):
                break
            path = pl.current
            if not path:
                break
            # 先把画面区切到该显示的那一页再起播：libvlc 创建视频输出时这一页
            # 必须是可见的原生窗口，否则第一段视频只有声音没有画面。
            self._set_stage_video(self._is_video(path))
            if self.ctx.engine.play(path, start_ms):
                self._resume_ms = 0
                self._resume_index = -1
                self._after_play_started(path, idx)
                if skipped:
                    self.statusBar().showMessage(
                        f"已跳过 {skipped} 首无法播放的曲目", 4000)
                return
            # VLC 明确拒绝（rc == -1）：记进坏文件集合，换下一首还能播的
            start_ms = 0
            self._failed.add(_path_key(path))
            skipped += 1
            if self._failed_count(pl) >= limit:
                break
            idx = self._next_playable_index()
            if idx is None:
                break
        self._abort_playback("列表里没有可播放的曲目")

    def _failed_count(self, pl=None) -> int:
        """坏文件集合里"还在当前列表中"的数量。

        不能直接拿 len(self._failed)：那个集合是整个会话累积的，删歌/换列表之后
        会残留旧路径。用总数去和列表长度比，会出现"列表里明明还有好歌，却判定
        为全都放不了"。
        """
        pl = pl or self.ctx.playlist
        return sum(1 for p in pl.items if _path_key(p) in self._failed)

    def _after_play_started(self, path: str, idx: int):
        self._playing_path = path
        # 真正起播了才计入随机历史/未播池（挑曲途中的临时 set_index 不算）
        self.ctx.playlist.mark_started(idx)
        self.ctx.store.save_last_track(path)
        self.status_label.setText(os.path.basename(path))
        self._set_stage_text(os.path.basename(path))
        # 覆盖掉单击时那句"双击开始播放"（不然双击起播后状态栏还停在提示上）
        self.statusBar().showMessage(f"正在播放：{os.path.basename(path)}", 3000)
        self.list_widget.blockSignals(True)
        self.list_widget.setCurrentRow(idx)
        self.list_widget.blockSignals(False)
        self._sync_now_playing_marker()
        self._sync_float_meta()
        self._schedule_session_save()

    def _next_playable_index(self):
        """往后找第一个没被标记为坏文件的曲目；找不到返回 None。

        沿途跳过的曲目会把 playlist 索引就地推进，调用方随后会重新 set_index。
        """
        pl = self.ctx.playlist
        for _ in range(max(1, len(pl))):
            nxt = pl.manual_next_index()
            if nxt is None:
                return None
            if _path_key(pl.items[nxt]) not in self._failed:
                return nxt
            pl.set_index(nxt)
        return None

    def _abort_playback(self, msg: str):
        """没有可播放的曲目：彻底停下来并把界面归零。"""
        self._playing_path = None
        self._resume_ms = 0
        self._resume_index = -1
        self.ctx.engine.stop()
        self._reset_progress_ui()
        self.status_label.setText("无可播放曲目")
        self._set_stage_video(False)
        self._set_stage_text("未播放")
        self.statusBar().showMessage(msg, 5000)
        if self.floating and self.floating.isVisible():
            self.floating.update_progress(0, 0)
            self.floating.update_play_state(False)
            self.floating.update_song_name("未播放")
        self._schedule_session_save()

    def _reset_progress_ui(self):
        """把进度条与时间标签归零（停止/清空/无可播放/删除当前曲目都用这一套）。"""
        self.slider.blockSignals(True)
        self.slider.setValue(0)
        self.slider.blockSignals(False)
        self.time_label.setText("00:00 / 00:00")
        self._display_duration = 0

    def _on_row_changed(self, row):
        """单击/方向键只是选中，不再起播。

        这里给一句状态栏提示：否则用户点了一行发现没反应，会以为程序卡了
        （以前单击就播，现在是"点了要双击"）。
        """
        if row < 0:
            return
        pl = self.ctx.playlist
        if row == pl.index and self._engine_busy():
            return          # 点的是正在播的那首，不用解释
        # 注意别动 status_label：那行显示的是"正在播放"，选中别的歌不等于它开始放
        name = os.path.basename(pl.items[row]) if 0 <= row < len(pl.items) else ""
        self.statusBar().showMessage(
            f"已选中 {name} —— 双击（或按 Enter）开始播放", 2500)

    def _engine_busy(self) -> bool:
        e = self.ctx.engine
        return bool(e.is_playing or e.is_paused or e.is_pending())

    def _on_item_double_clicked(self, item):
        row = self.list_widget.row(item)
        if row < 0:
            return
        if row == self.ctx.playlist.index and self._engine_busy():
            # 已经在放这首：双击不打断它（想重听从头开始用"上一首/滑块"）
            return
        self._play_index(row)

    def _play_selected_row(self):
        """Enter 播放当前选中项（列表里没有选中就什么也不做）。"""
        row = self.list_widget.currentRow()
        if not (0 <= row < self.list_widget.count()):
            return
        item = self.list_widget.item(row)
        if item is None or item.isHidden():
            return
        self._on_item_double_clicked(item)

    def toggle_pause(self):
        if not self.ctx.playlist:
            return
        e = self.ctx.engine
        # 顺序很重要：先问"是不是暂停着"。起播瞬间（VLC 已 playing 但第一拍
        # 还没到）暂停会留下 pending 标记，先判 pending 就会把"暂停→继续"
        # 误判成"再暂停一次"，看起来像播放键失灵。
        if e.is_paused:
            e.resume()
        elif e.is_playing or e.is_pending():
            e.pause()
        else:
            cur = self.ctx.playlist.index
            if cur < 0:
                cur = 0
            # 恢复列表后的第一次播放：从上次停下的位置继续。
            # 位置只对"上次那首"有效：选中/删除/排序之后索引可能已经换了歌，
            # 硬套上去会让另一首歌从中间开始放。
            start = self._resume_ms if cur == self._resume_index else 0
            self._play_index(cur, start_ms=start)
        self._sync_float_meta()

    def stop(self):
        self._playing_path = None
        self._resume_ms = 0
        self._resume_index = -1
        self.ctx.engine.stop()
        self._reset_progress_ui()
        self.status_label.setText("已停止")
        self._set_stage_video(False)
        self._set_stage_text("已停止")
        if self.floating and self.floating.isVisible():
            self.floating.update_progress(0, 0)

        self._sync_float_meta()
        self._schedule_session_save()

    def prev_song(self):
        if not self.ctx.playlist:
            return
        e = self.ctx.engine
        # 主流播放器行为：已经播了一段，先回本曲开头；再按一次才切上一首。
        # 开关在设置里（默认开），不喜欢可以关掉。
        if self._prev_restart and (e.is_playing or e.is_paused) \
                and e.current_time() > self.PREV_RESTART_MS:
            if self._seek_to_ms(0):
                return
        idx = self.ctx.playlist.manual_prev_index()
        if idx is not None:
            self._play_index(idx)
        else:
            self.statusBar().showMessage("已到列表开头", 2000)

    def next_song(self):
        if not self.ctx.playlist:
            return
        idx = self.ctx.playlist.manual_next_index()
        if idx is not None:
            self._play_index(idx)
        else:
            self.statusBar().showMessage("已到列表末尾", 2000)

    def _on_ended(self):
        """播放引擎自然结束时的回调"""
        idx = self.ctx.playlist.next_index()

        if idx is None:
            # 顺序播放走到头 / 列表为空：界面归零，等用户再操作
            self._playing_path = None
            self.status_label.setText("播放完毕")
            self._reset_progress_ui()
            self._set_stage_video(False)
            self._set_stage_text("播放完毕")
            if self.floating and self.floating.isVisible():
                self.floating.update_progress(0, 0)
                self.floating.update_play_state(False)
            self.ctx.engine.stop()
            self._sync_float_meta()
            self._schedule_session_save()
            return

        # 这首已经自然放完（本来就静音了），不用再淡出，直接起下一首让它淡入
        self._play_index(idx, fade=False)

    # ================================================================ 引擎回调
    def _on_state_changed(self, state: str):
        # 悬浮窗按钮字形 + 托盘菜单"播放/暂停"文案都跟着引擎状态走
        self._sync_float_meta()

    def _on_position(self, cur: int, dur: int):
        if not self.ctx.engine.is_playing and not self.ctx.engine.is_pending():
            return

        if self._seeking:
            cur = self.slider.value()
        elif dur > 0:
            # 时长没变就不要重设 maximum：每次都会让滑块重排一次
            if self.slider.maximum() != int(dur):
                self.slider.blockSignals(True)
                self.slider.setMaximum(int(dur))
                self.slider.blockSignals(False)
            target = int(min(cur, dur))
            if self.slider.value() != target:
                self.slider.blockSignals(True)
                self.slider.setValue(target)
                self.slider.blockSignals(False)

        self._display_duration = dur
        text = f"{fmt_time(cur)} / {fmt_time(dur)}"
        if text != self.time_label.text():      # 同一秒内文本不变，省一次重绘
            self.time_label.setText(text)

        if self.floating and self.floating.isVisible():
            self.floating.update_progress(cur, dur)

    def _on_engine_error(self, msg: str):
        self.statusBar().showMessage(msg, 5000)
        self._sync_float_meta()

    def _on_playback_failed(self, reason: str):
        """播放中 VLC 报错（文件损坏/格式不支持）：记为坏曲目并跳到下一首。"""
        if self._quitting:
            return
        path = self._playing_path
        # 事件从 libvlc 线程排队过来，带不到"是哪一首"；先把当前曲目置空，
        # 让紧随其后的迟到错误落不到下一首上（否则好歌会被记成坏文件）。
        self._playing_path = None
        if not path:
            return

        self._failed.add(_path_key(path))
        # 延后一拍再换歌，给同一批错误事件留出到齐的时间
        QTimer.singleShot(
            250, lambda: self._resume_after_failure(path, reason))

    def _resume_after_failure(self, failed_path: str, reason: str):
        if self._quitting:
            return
        pl = self.ctx.playlist
        if pl.current != failed_path:      # 期间用户自己换了歌，不插手
            return
        if self._failed_count(pl) >= max(1, len(pl)):
            self._abort_playback("列表里没有可播放的曲目")
            return
        nxt = self._next_playable_index()
        if nxt is None:
            self._abort_playback("列表里没有可播放的曲目")
            return
        self.statusBar().showMessage(
            f"{os.path.basename(failed_path)} 播放出错（{reason}），已跳过", 4000)
        self._play_index(nxt)

    # ================================================================ 列表
    SEARCH_KEY_ROLE = Qt.UserRole + 1

    def _refresh_list(self):
        """按播放列表重建列表控件，并恢复当前行 + 过滤状态。"""
        pl = self.ctx.playlist
        self.list_widget.blockSignals(True)
        self.list_widget.setUpdatesEnabled(False)   # 整批插完再一次性重绘
        self.list_widget.clear()
        self._marker_row = -1                       # 控件重建成空表，旧标记已失效

        names = [os.path.basename(p) for p in pl.items]
        if names:
            self.list_widget.addItems(names)     # C++ 侧一次性插入
            for i, (name, path) in enumerate(zip(names, pl.items)):
                item = self.list_widget.item(i)
                item.setToolTip(path)
                # 搜索键预先拼好并转小写：过滤时逐条 lower() 在上万首时会白花时间
                item.setData(self.SEARCH_KEY_ROLE, (name + "\n" + path).lower())

        if 0 <= pl.index < self.list_widget.count():
            self.list_widget.setCurrentRow(pl.index)
        self.list_widget.setUpdatesEnabled(True)
        self.list_widget.blockSignals(False)
        self._sync_now_playing_marker()
        self._apply_filter()

    # ---------- "正在播放"标记 ----------
    NOW_PLAYING_PREFIX = "▶ "

    def _sync_now_playing_marker(self):
        """把正在播放的那首在列表里单独标出来（▶ + 加粗）。

        单击现在只是"选中"，选中高亮就不再等于"正在播放"了。不单独标一下，
        用户点别的行时就完全看不出哪首在放。

        只改"上一次标记的行"和"这一次标记的行"：以前是整表遍历 + 逐行
        setText，五千首的列表切一次歌要 50ms，会看得出卡顿。
        """
        pl = self.ctx.playlist
        cur = pl.index if 0 <= pl.index < self.list_widget.count() else -1
        for i in (self._marker_row, cur):
            if not (0 <= i < self.list_widget.count()):
                continue
            item = self.list_widget.item(i)
            if item is None:
                continue
            name = os.path.basename(pl.items[i]) if i < len(pl.items) else item.text()
            on_air = (i == cur)
            item.setText((self.NOW_PLAYING_PREFIX + name) if on_air else name)
            font = item.font()
            if font.bold() != on_air:
                font.setBold(on_air)
                item.setFont(font)
        self._marker_row = cur

    def _schedule_filter(self, *_):
        """输入时防抖：整表过滤在这个程序里不贵，但连续按键没必要做十几遍。"""
        self._filter_timer.start()

    def _apply_filter(self, *_):
        """只隐藏不匹配的条目，行号仍与播放列表一一对应。"""
        self._filter_timer.stop()
        kw = self.search_edit.text().strip().lower()
        total = self.list_widget.count()

        self.list_widget.setUpdatesEnabled(False)
        matched = 0
        for i in range(total):
            item = self.list_widget.item(i)
            if kw:
                key = item.data(self.SEARCH_KEY_ROLE)
                hit = kw in key if key else (kw in item.text().lower())
            else:
                hit = True
            want_hidden = not hit
            if item.isHidden() != want_hidden:   # 状态没变就别碰，省一次重排
                item.setHidden(want_hidden)
            if hit:
                matched += 1
        self.list_widget.setUpdatesEnabled(True)

        self.count_label.setText(
            f"共 {total} 首" if not kw else f"{matched} / {total} 首")
        # 列表空着时别留着"双击播放"，那时能做的只有导入
        self.list_hint.setVisible(total > 0)

    def _focus_search(self):
        self.search_edit.setFocus()
        self.search_edit.selectAll()

    def _clear_search(self):
        self.search_edit.clear()

    # ================================================================ 右键菜单 / 列表编辑
    def _show_list_menu(self, pos):
        item = self.list_widget.itemAt(pos)
        row = self.list_widget.row(item) if item is not None else -1

        menu = QMenu(self)
        if row >= 0:
            menu.addAction("播放", lambda: self._play_index(row))
            menu.addAction("从列表移除", lambda: self._remove_row(row))
            menu.addSeparator()
            menu.addAction("在资源管理器中显示", lambda: self._reveal_in_explorer(row))
            menu.addAction("复制路径", lambda: self._copy_path(row))
            menu.addSeparator()
        menu.addAction("定位到正在播放  Ctrl+G", self._scroll_to_current)
        menu.addSeparator()
        sort_menu = menu.addMenu("排序")
        self._add_sort_actions(sort_menu)
        menu.addSeparator()
        menu.addAction("添加文件…  Ctrl+Shift+O", self._add_files)
        menu.addAction("添加文件夹…", self._add_folder)
        menu.addSeparator()
        menu.addAction("清空列表", self._clear_list)
        menu.exec_(self.list_widget.viewport().mapToGlobal(pos))

    # ================================================================ 排序
    def _add_sort_actions(self, menu: QMenu):
        """按钮菜单和右键二级菜单共用同一套动作定义。

        选项表在 core/sorter.SORT_OPTIONS：三种键 × 正反两个方向。
        """
        for label, key, reverse in SORT_OPTIONS:
            menu.addAction(label,
                           lambda k=key, r=reverse: self._sort_by(k, r))

    def _sort_by(self, key, reverse: bool = False):
        """统一的排序入口：名称/日期直接排，时长要先拿到时长。"""
        pl = self.ctx.playlist
        if not pl.items:
            self.statusBar().showMessage("列表为空，没什么可排的", 3000)
            return
        label = describe(key, reverse)

        if key is SortKey.DURATION:
            known, missing = self._known_durations(pl.items)
            self._durations.update(known)
            if missing:
                self._start_duration_probe(missing, reverse)
                return
            unknown = sum(1 for p in pl.items if self._durations.get(p, 0) <= 0)
            extra = f"（{unknown} 首读不到时长，已排在最后）" if unknown else ""
            self._apply_order(
                sort_items(pl.items, key, reverse, self._durations), label, extra)
            return

        self._apply_order(sort_items(pl.items, key, reverse), label)

    # ---------- 时长：缓存 + 后台探测 ----------
    def _known_durations(self, items):
        """从磁盘缓存/本次会话结果里挑出可用的时长，返回 (已知, 需要探测的)。

        缓存条目带 mtime：文件改过（重新压制过）就不能沿用旧时长，当作没测过。
        """
        known, missing = {}, []
        for p in items:
            ms = self._durations.get(p)          # 本次会话已测到的
            if ms is not None:
                known[p] = ms
                continue
            ent = self._dur_cache.get(p)
            if not ent:
                missing.append(p)
                continue
            try:
                mtime = int(os.path.getmtime(p))
            except OSError:
                missing.append(p)               # 文件不在了，没法用时长的含义
                continue
            if int(ent.get("mtime", -1)) != mtime:
                missing.append(p)               # 文件变过，旧的时长作废
                continue
            known[p] = int(ent.get("dur", 0))
        return known, missing

    def _start_duration_probe(self, missing, reverse: bool):
        if self._probe is not None and self._probe.isRunning():
            self.statusBar().showMessage("正在读取时长，请稍候", 3000)
            return

        # 时长要挨个读出来，放到后台线程；大列表要等一会儿，给个可取消的进度条
        self._probe_canceled = False
        self._pending_sort_reverse = reverse
        self._probe = DurationProbe(missing)
        self._probe.progress.connect(self._on_probe_progress)
        self._probe.done.connect(self._on_probe_done)
        self._probe.error.connect(self._on_probe_error)

        self._progress = QProgressDialog(
            "正在读取歌曲时长，用于按时长排序…", "取消", 0, len(missing), self)
        self._progress.setWindowTitle("按时长排序")
        self._progress.setWindowModality(Qt.WindowModal)
        self._progress.setMinimumDuration(400)     # 小列表不闪窗
        self._progress.setAutoClose(False)
        self._progress.setAutoReset(False)
        self._progress.canceled.connect(self._cancel_probe)
        self._probe.start()

    def _on_probe_progress(self, done: int, total: int):
        if self._progress is not None:
            self._progress.setMaximum(total)
            self._progress.setValue(done)
            self._progress.setLabelText(f"正在读取歌曲时长… {done}/{total}")

    def _on_probe_done(self, results: dict):
        canceled = getattr(self, "_probe_canceled", False)
        self._probe = None
        self._close_progress()
        for path, ms in results.items():
            self._durations[path] = ms
        self._save_duration_cache(results)
        if canceled:
            self.statusBar().showMessage("已取消按时长排序", 4000)
            return
        self._sort_by(SortKey.DURATION,
                      getattr(self, "_pending_sort_reverse", False))

    def _save_duration_cache(self, results: dict):
        """把新测到的时长连同 mtime 落盘，下次启动不用再读一遍。"""
        for path, ms in results.items():
            try:
                mtime = int(os.path.getmtime(path))
            except OSError:
                continue
            self._dur_cache[path] = {"mtime": mtime, "dur": int(ms)}
        duration_cache.save(self._dur_cache)

    def _on_probe_error(self, msg: str):
        self._probe = None
        self._close_progress()
        self.statusBar().showMessage(msg, 6000)

    def _cancel_probe(self):
        self._probe_canceled = True
        if self._probe is not None:
            self._probe.requestInterruption()

    def _close_progress(self):
        dlg = getattr(self, "_progress", None)
        self._progress = None
        if dlg is not None:
            dlg.close()
            dlg.deleteLater()

    def _apply_order(self, ordered, label: str, extra: str = ""):
        """把新顺序落到播放列表上：当前曲目跟着换位置，播放不中断。"""
        pl = self.ctx.playlist
        old_items = list(pl.items)
        if not old_items or not ordered:
            self.statusBar().showMessage("列表为空，没什么可排的", 3000)
            return
        # 会话恢复出来的"待续播位置"是按旧下标记的，排序后要换算到新下标
        resume_path = (old_items[self._resume_index]
                       if 0 <= self._resume_index < len(old_items) else None)

        if not pl.reorder(list(ordered)):
            self.statusBar().showMessage("排序失败：列表内容已变化，请重试", 4000)
            return

        if resume_path is not None:
            if resume_path in ordered:
                self._resume_index = list(ordered).index(resume_path)
            else:
                self._resume_index = -1
                self._resume_ms = 0

        self._refresh_list()
        # 当前曲目可能被排到了视口外，顺着滚过去让用户看见它去哪了
        cur_item = self.list_widget.currentItem()
        if cur_item is not None:
            self.list_widget.scrollToItem(cur_item)
        self._schedule_session_save()
        self.statusBar().showMessage(f"已{label}排序" + extra, 5000)

    def _stop_probe(self):
        """退出前收掉探测线程（QThread 运行中被销毁会 abort 整个进程）。"""
        pr = self._probe
        self._probe = None
        self._close_progress()
        if pr is None:
            return
        pr.requestInterruption()
        for sig in (pr.progress, pr.done, pr.error):
            try:
                sig.disconnect()
            except (TypeError, RuntimeError):
                pass
        pr.wait()

    def _remove_row(self, row: int):
        """删掉列表里的一行（行号与播放列表下标一一对应）。"""
        pl = self.ctx.playlist
        if not (0 <= row < len(pl.items)):
            return
        path = pl.items[row]
        removing_current = (row == pl.index)
        if not pl.remove_at(row):
            return

        # 坏文件记录跟着走：删掉的曲目没理由继续占着"放不了"的名额，
        # 以后重新导入同一首还能再试一次
        self._failed.discard(_path_key(path))
        # 续播位置是按旧下标记的，删掉它前面或它本身之后要跟着挪
        if row < self._resume_index:
            self._resume_index -= 1
        elif row == self._resume_index:
            self._resume_ms = 0
            self._resume_index = -1

        if removing_current:
            # 引擎里还load着一首已经不在列表中的歌，先停掉再谈索引
            self.ctx.engine.stop()
            self._reset_progress_ui()
            self._set_stage_video(False)
            self._set_stage_text("未播放")
            self._playing_path = None
            self._resume_ms = 0
            self._resume_index = -1

        self._refresh_list()
        if pl.items:
            self.status_label.setText(
                os.path.basename(pl.current) if pl.current else "未加载歌曲")
            self.statusBar().showMessage(f"已移除 {os.path.basename(path)}", 3000)
        else:
            self._reset_empty_ui("列表已清空")
        self._sync_float_meta()
        self._schedule_session_save()

    def _remove_current_row(self):
        """Delete 删掉列表里选中（不是正在播）的那一行。"""
        row = self.list_widget.currentRow()
        if not (0 <= row < len(self.ctx.playlist.items)):
            row = self.ctx.playlist.index       # 没有选中时退回正在播放那首
        if 0 <= row < len(self.ctx.playlist.items):
            self._remove_row(row)
        else:
            self.statusBar().showMessage("没有选中的曲目", 2000)

    def _clear_list(self):
        pl = self.ctx.playlist
        if not pl.items:
            return
        self.ctx.engine.stop()
        pl.set_items([])
        self._failed.clear()
        self._playing_path = None
        self._resume_ms = 0
        self._resume_index = -1
        self._refresh_list()
        self._reset_empty_ui("列表已清空")
        self._sync_float_meta()
        self._schedule_session_save()

    def _reset_empty_ui(self, msg: str):
        self.status_label.setText("未加载歌曲")
        self._reset_progress_ui()
        self._set_stage_video(False)
        self._set_stage_text("未播放")
        if msg:
            self.statusBar().showMessage(msg, 3000)

    def _reveal_in_explorer(self, row: int):
        pl = self.ctx.playlist
        if not (0 <= row < len(pl.items)):
            return
        path = pl.items[row]
        if sys.platform.startswith("win"):
            try:
                subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
                return
            except OSError:
                pass
        # 非 Windows 或调用失败：退化成打开所在目录
        QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.dirname(path)))

    def _copy_path(self, row: int):
        pl = self.ctx.playlist
        if not (0 <= row < len(pl.items)):
            return
        QApplication.clipboard().setText(pl.items[row])
        self.statusBar().showMessage("路径已复制", 2000)

    def _scroll_to_current(self):
        """把正在播放的那一行滚回视野中间（列表被滚走了才有意义）。"""
        pl = self.ctx.playlist
        if not (0 <= pl.index < self.list_widget.count()):
            self.statusBar().showMessage("还没有正在播放的曲目", 2000)
            return
        item = self.list_widget.item(pl.index)
        if item.isHidden():
            self.statusBar().showMessage("当前曲目被搜索条件隐藏了", 3000)
            return
        self.list_widget.scrollToItem(item, QAbstractItemView.PositionAtCenter)
        self.list_widget.setCurrentItem(item)
        self.list_widget.setFocus()

    # ================================================================ 扫描 / 导入
    def _open_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "选择音乐文件夹", self._last_dir)
        if not folder:
            return
        self._last_dir = folder
        self.status_label.setText("正在加载…")
        self._start_scan([folder], append=False)

    def _add_files(self):
        """挑几个音频/视频文件追加到列表末尾（不动正在播的那首）。"""
        files, _ = QFileDialog.getOpenFileNames(
            self, "添加媒体文件", self._last_dir, MEDIA_FILE_FILTER)
        if not files:
            return
        self._last_dir = os.path.dirname(files[0])
        self._start_scan(files, append=True)

    def _add_folder(self):
        """挑一个文件夹，把里面的音频追加到列表末尾。"""
        folder = QFileDialog.getExistingDirectory(self, "添加音乐文件夹", self._last_dir)
        if not folder:
            return
        self._last_dir = folder
        self._start_scan([folder], append=True)

    def _start_scan(self, paths, append: bool):
        if not paths:
            return
        if self._scanner and self._scanner.isRunning():
            self.statusBar().showMessage("正在扫描中，请稍候", 3000)
            return
        self._scan_append = append
        self.statusBar().showMessage(f"正在扫描 {len(paths)} 个位置…")
        # 不给 parent：扫描线程用完就丢，避免每扫一次都往窗口的 children
        # 里挂一个 QThread；这里由 self._scanner 单独持有引用。
        self._scanner = Scanner(paths, recursive=self._scan_recursive)
        self._scanner.done.connect(self._on_scan_done)
        self._scanner.error.connect(
            lambda m: self.statusBar().showMessage(f"扫描失败: {m}", 5000))
        self._scanner.start()

    def _on_scan_done(self, songs):
        # 退出流程中扫描恰好结束：此时窗口正在销毁，不能再碰控件
        if self._quitting:
            return
        pl = self.ctx.playlist
        if self._scan_append:
            was_empty = len(pl) == 0
            added = pl.append_items(songs)
            # 空列表第一次导入：顺手选中第一首，否则"按播放"没有明确目标
            if was_empty and pl.index < 0 and len(pl):
                pl.set_index(0)
                self.status_label.setText(os.path.basename(pl.current or ""))
            self._refresh_list()
            if not songs:
                self.statusBar().showMessage("没有找到可导入的音频文件", 5000)
            else:
                msg = f"已导入 {added} 首"
                skipped = len(songs) - added
                if skipped:
                    msg += f"，跳过 {skipped} 首重复"
                self.statusBar().showMessage(msg, 5000)
        else:
            if pl.current:
                self.ctx.engine.stop()
                self._reset_progress_ui()
            # 整张列表都换了，旧的坏文件记录和当前曲目都不再有意义
            self._failed.clear()
            self._playing_path = None
            self._resume_ms = 0
            self._resume_index = -1
            pl.set_items(songs)
            self._refresh_list()
            self.status_label.setText(f"已加载 {len(songs)} 首")
            if not songs:
                self.statusBar().showMessage("该目录下未找到音频文件", 5000)
        self._sync_float_meta()
        self._schedule_session_save()

    # ================================================================ 拖拽导入
    @staticmethod
    def _drop_paths(md):
        """从拖拽数据里挑出可导入的本地路径（文件夹或音频文件）。"""
        if md is None or not md.hasUrls():
            return []
        paths = []
        for url in md.urls():
            if not url.isLocalFile():
                continue
            p = url.toLocalFile()
            if not p:
                continue
            # QUrl 给的是正斜杠路径，统一成系统分隔符，和扫描结果保持一致
            p = os.path.normpath(p)
            if os.path.isdir(p) or (os.path.isfile(p) and p.lower().endswith(MEDIA_EXTS)):
                paths.append(p)
        return paths

    def _set_drag_hot(self, hot: bool):
        """拖拽经过时给列表加虚线高亮，松手/离开就还原。"""
        if hot == self._drag_hot:
            return
        self._drag_hot = hot
        # 强调色随主题走（inline 样式用不了 QSS 变量）
        self.list_widget.setStyleSheet(
            f"QListWidget {{ border: 2px dashed {self._accent_hex};"
            f" border-radius: 6px; }}" if hot else "")

    def eventFilter(self, obj, ev):
        # 列表区域自己不会转发拖拽事件，手动转给窗口处理
        list_widget = getattr(self, "list_widget", None)
        if list_widget is not None and obj is list_widget.viewport():
            t = ev.type()
            if t == QEvent.DragEnter:
                self.dragEnterEvent(ev)
                return True
            if t == QEvent.DragMove:
                self.dragMoveEvent(ev)
                return True
            if t == QEvent.DragLeave:
                self.dragLeaveEvent(ev)
                return True
            if t == QEvent.Drop:
                self.dropEvent(ev)
                return True
        return super().eventFilter(obj, ev)

    def dragEnterEvent(self, e):
        if self._drop_paths(e.mimeData()):
            e.setDropAction(Qt.CopyAction)
            e.accept()
            self._set_drag_hot(True)
            self.statusBar().showMessage("松开鼠标即可导入到列表", 0)
        else:
            e.ignore()

    def dragMoveEvent(self, e):
        if self._drop_paths(e.mimeData()):
            e.setDropAction(Qt.CopyAction)
            e.accept()
        else:
            e.ignore()

    def dragLeaveEvent(self, e):
        self._set_drag_hot(False)
        self.statusBar().clearMessage()
        e.accept()

    def dropEvent(self, e):
        paths = self._drop_paths(e.mimeData())
        self._set_drag_hot(False)
        if not paths:
            e.ignore()
            return
        e.setDropAction(Qt.CopyAction)
        e.accept()
        self._start_scan(paths, append=True)

    # ================================================================ 交互
    def _on_seek_start(self):
        self._seeking = True

    def _seek_by(self, delta_ms: int):
        """快捷键跳转：相对当前位置前进/后退。"""
        e = self.ctx.engine
        if not (e.is_playing or e.is_paused):
            return
        target = max(0, e.current_time() + int(delta_ms))
        if self._display_duration > 0:
            target = min(target, self._display_duration)
        if not e.seek(target):
            return
        # 暂停时 _tick 不跑，得自己把显示推到位
        self.slider.blockSignals(True)
        self.slider.setValue(min(target, self.slider.maximum()))
        self.slider.blockSignals(False)
        self.time_label.setText(
            f"{fmt_time(target)} / {fmt_time(self._display_duration)}")
        if self.floating and self.floating.isVisible():
            self.floating.update_progress(target, self._display_duration)

    def _on_seek_end(self):
        self._seeking = False
        e = self.ctx.engine
        target = self.slider.value()
        if e.seek(target):
            # 暂停时 _tick 不跑，不会有人替我们刷新显示，这里自己补一次，
            # 否则拖动后时间标签会停在旧值上直到下次播放。
            self.time_label.setText(
                f"{fmt_time(target)} / {fmt_time(self._display_duration)}")
            if self.floating and self.floating.isVisible():
                self.floating.update_progress(target, self._display_duration)
            return
        # 停止 / 播放完毕 / 媒体还在打开时 VLC 不接受 seek。
        # 不回滚滑块的话，UI 会停在一个引擎根本不知道的位置，
        # 直到下一次播放都不同步。
        cur = e.current_time()
        dur = e.duration
        self.slider.blockSignals(True)
        self.slider.setValue(min(cur, self.slider.maximum()))
        self.slider.blockSignals(False)
        self.time_label.setText(f"{fmt_time(cur)} / {fmt_time(dur)}")
        if self.floating and self.floating.isVisible():
            self.floating.update_progress(cur, dur)

    def _on_volume(self, v):
        self.ctx.engine.set_volume(v)
        self._schedule_prefs_save()

    def _on_mode_changed(self, idx):
        if 0 <= idx < len(MODE_ORDER):
            self.ctx.playlist.set_mode(MODE_ORDER[idx])
            self._schedule_prefs_save()

    def _on_rate_changed(self, idx):
        rate = self.rate_combo.itemData(idx)
        if rate is None:
            return
        self.ctx.engine.set_rate(rate)
        self._schedule_prefs_save()
        self.statusBar().showMessage(
            f"播放速度 {self.rate_combo.itemText(idx)}", 2000)

    # ================================================================ 悬浮窗
    def _create_floating(self):
        self.floating = FloatingPlayer(self.ctx.store)
        self.floating.prevClicked.connect(self.prev_song)
        self.floating.playPauseClicked.connect(self.toggle_pause)
        self.floating.nextClicked.connect(self.next_song)
        self.floating.seekRequested.connect(self._on_float_seek)
        self.floating.apply_theme(self._theme_spec)

    def toggle_floating(self, checked=True):
        if self.floating is None:
            self._create_floating()
        if checked:
            self.floating.show()
            self._sync_float_meta()
            cur = self.ctx.engine.current_time()
            self.floating.update_progress(cur, self._display_duration)
        else:
            self.floating.hide()

        self.float_check.blockSignals(True)
        self.float_check.setChecked(bool(checked))
        self.float_check.blockSignals(False)

        # 记住开关状态，下次启动照原样恢复（初始化阶段的回填不写配置）
        if self._prefs_ready:
            self.ctx.store.save_option(StoreKeys.FLOAT_VISIBLE, bool(checked))

    def _sync_float_meta(self):
        cur_path = self.ctx.playlist.current
        name = os.path.basename(cur_path) if cur_path else "未播放"
        playing = self.ctx.engine.is_playing or self.ctx.engine.is_pending()

        f = self.floating
        if f is not None:
            f.update_song_name(name)
            f.update_play_state(playing)
        if self.tray is not None:
            self.tray.update_now_playing(name, playing)

    def _seek_to_ms(self, target: int) -> bool:
        """统一的绝对跳转：引擎 seek + 主窗口滑块/时间 + 悬浮窗进度条同步。

        返回 False 表示引擎不接受（已停止/媒体还在 opening），此时把进度条
        退回真实位置，别让它停在用户拖到的地方。
        """
        e = self.ctx.engine
        dur = self._display_duration or e.duration
        target = max(0, int(target))
        if dur > 0:
            target = min(target, int(dur))
        if not e.seek(target):
            if self.floating is not None:
                self.floating.update_progress(e.current_time(), dur)
            return False
        if dur > 0 and self.slider.maximum() != int(dur):
            self.slider.blockSignals(True)
            self.slider.setMaximum(int(dur))
            self.slider.blockSignals(False)
        self.slider.blockSignals(True)
        self.slider.setValue(min(target, self.slider.maximum()))
        self.slider.blockSignals(False)
        self.time_label.setText(f"{fmt_time(target)} / {fmt_time(dur)}")
        if self.floating is not None:
            self.floating.update_progress(target, dur)
        return True

    def _on_float_seek(self, ratio: float):
        """悬浮窗进度条松手：按比例跳转（点击一下也是"按下+松开"，同样走这里）。"""
        dur = self._display_duration or self.ctx.engine.duration
        if dur <= 0:
            # 没有时长（未加载/引擎还没拿到长度）：进度条退回原位
            if self.floating is not None:
                self.floating.update_progress(0, 0)
            return
        self._seek_to_ms(int(max(0.0, min(1.0, float(ratio))) * dur))


    # ================================================================ 窗口
    def show_main_window(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _toggle_maximized(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    # ================================================================ 全屏（视频）
    def _toggle_fullscreen(self):
        """全屏只对视频有意义：音频全屏没有画面可看，给个提示就好。

        全屏时把标题栏和右侧目录一起收起来，画面独占整个窗口；退出时原样还回。
        """
        if self.isFullScreen():
            self.showNormal()
            self.title_bar.show()
            self._panel.show()
            self.ctx.engine.set_video_output(int(self.video_widget.winId()))
            return
        if self.stage.currentWidget() is not self.video_widget:
            self.statusBar().showMessage("全屏只用于视频；当前没有画面", 3000)
            return
        # 先切全屏再收栏：反过来会在 WindowStateChange 里被"外部退出全屏"的
        # 恢复逻辑立刻把栏又显示出来
        self.showFullScreen()
        self.title_bar.hide()
        self._panel.hide()
        # 画面区变大了，句柄没变但输出尺寸要重新对齐一次
        self.ctx.engine.set_video_output(int(self.video_widget.winId()))

    def _on_escape(self):
        if self.isFullScreen():
            self._toggle_fullscreen()
            return
        self._clear_search()

    def changeEvent(self, event):
        # 最大化状态变了要同步标题栏按钮的字形（□ / ❐）
        if event.type() == QEvent.WindowStateChange:
            bar = getattr(self, "title_bar", None)
            if bar is not None:
                bar.set_maximized(self.isMaximized())
            # 全屏可能是被系统/别的程序退掉的（Win+D、Alt+Tab 还原等），
            # 那种情况下没人调 _toggle_fullscreen，标题栏和目录会一直藏着。
            # 这里兜一次：只要不在全屏了就把它们还回来。
            panel = getattr(self, "_panel", None)
            if panel is not None and not self.isFullScreen() and not panel.isVisible():
                panel.show()
                if bar is not None:
                    bar.show()
        super().changeEvent(event)

    def _move_to_tray(self):
        """手动移入托盘（窗口隐藏，播放不中断）。"""
        if self.tray and self.tray.isVisible():
            self.hide()
            self.statusBar().showMessage("已最小化到托盘", 3000)
        else:
            self.statusBar().showMessage("系统托盘不可用", 3000)

    def closeEvent(self, e):
        """关窗（✕ 或 Alt+F4）。缩到托盘还是退出由设置项决定。"""
        # 托盘不可用时一律退出，否则窗口一关就再也叫不出来了
        if self._close_to_tray and self.tray is not None and self.tray.isVisible():
            e.ignore()
            self._move_to_tray()
            return
        self.quit_app()
        e.accept()

    def _stop_scanner(self):
        """请求扫描线程退出并等它真正结束。

        QThread 在运行中被销毁会直接 abort 整个进程（设置已保存也救不回来），
        所以这里不能用 wait(3000) 这种"等不到就算了"的写法：超时之后对象
        仍然会在销毁时踩到同一个坑。扫描线程本身已经按目录/文件检查
        isInterruptionRequested()，本地目录下通常几十毫秒就返回。
        """
        sc = self._scanner
        self._scanner = None
        if sc is None or not sc.isRunning():
            return

        sc.requestInterruption()
        # 断开回调，扫描结果不该再回到正在销毁的窗口
        for sig in (sc.done, sc.error):
            try:
                sig.disconnect()
            except (TypeError, RuntimeError):
                pass
        sc.wait()

    def quit_app(self):
        # closeEvent 和托盘"退出"都可能触发，保证只执行一次
        if self._quitting:
            return
        self._quitting = True

        # 先停音频 + 落盘：即使后面等扫描线程，用户听到的也是"已停止"，
        # 音量/模式/速度也已经写入配置。
        self._session_timer.stop()
        self._save_session()      # 必须在 engine.release() 之前，否则读不到播放位置
        self._pref_timer.stop()
        self._flush_prefs()
        self._save_window_geometry()
        self.ctx.shutdown()

        self._stop_scanner()
        self._stop_probe()

        if self.floating:
            self.floating.close()
            self.floating = None
        if self.tray:
            self.tray.hide()
            self.tray = None
        QApplication.quit()
