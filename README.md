# 🎬 Otoseek — 本地音频 / 视频播放器

|          |                         |
| -------- | ----------------------- |
| **简体中文** | [English](README_en.md) |

一个用 **Python + PyQt5 + libvlc** 写的桌面媒体播放器：左边看画面，右边是目录，音频和视频都能放。  
体积小、启动快、无网络依赖，配置和播放进度都留在本机。

- **语言**：Python 3.10+
- **界面**：PyQt5（>=5.15,<6）
- **播放内核**：libvlc，通过 python-vlc（>=3.0.18）调用
- **第三方依赖**：只有上面两个，其余全部使用标准库
- **目标平台**：Windows（用了 `set_hwnd` 挂画面、`startSystemMove` 拖窗口，其他平台会退化为纯音频）

> 播放能力全部由 libvlc 提供，所以 **VLC 支持的格式它都支持**（mp3 / flac / ape / dsf / mkv / mp4 / ts / rmvb …），  
> 不需要另外装解码器。

---

## ✨ 功能一览

- 🎬 **视频 + 音频同一个列表**：视频在左侧画面区播放，音频则显示一个大号 **▷** 占位
- 🖥 **全屏**：播放视频时按 `F11` 全屏（自动收起标题栏和目录），`Esc` 退出
- 📂 **两种导入方式**：`打开文件夹`（整张替换）/ `添加`（追加，不动当前播放）；也支持把文件、文件夹直接拖进窗口
- 🔀 **四种播放模式**：列表循环、单曲循环、随机播放、顺序播放
- ⏩ **变速不变调**：0.5×～2.0× 七档
- 🔉 **切歌淡入淡出**：约 0.2 秒，避免"啪"的一声爆音
- 🔍 **即时搜索**：输入即过滤，不改变列表本身
- ↕️ **三种排序**：按名称（自然序，"第2集"在"第10集"前）、按修改日期、按时长（首次会静音探测并缓存）
- 🪟 **悬浮小窗**：置顶迷你播放条，可拖动、可点进度条
- 📌 **系统托盘**：收进托盘后仍可切歌
- 🎨 **10 套预设主题 + 任意自定义颜色**：给一个种子色，自动派生整套配色
- 💾 **会话恢复**：下次启动回到上次的列表、曲目和播放位置
- 🚫 **单实例**：再点一次只会把已有窗口叫到前面，不会两个播放器抢音频设备

---

## 🧱 目录结构

```
Otoseek/
├── main.py                  # 入口：定位 libvlc → 建 QApplication → 单实例 → 开主窗口
├── version_info.py          # PyInstaller 的版本资源（exe 文件属性里的公司/版本）
├── requirements.txt
│
├── assets/                  # 图标
│   ├── logo.png
│   ├── main_display.png
│   └── logo.ico
│
├── config/                  # 常量与持久化，不依赖任何窗口
│   ├── settings.py          # 全局常量：扩展名、播放模式、默认值、窗口尺寸、主题名、QSettings 键
│   ├── store.py             # QSettings 封装：音量/模式/倍速/主题/开关/窗口几何
│   ├── theme.py             # 种子色 → 语义色板（HSV 派生 + WCAG 对比度校正）
│   └── styles.py            # 全部 QSS：10 套预设主题 + 自定义主题模板
│
├── core/                    # 业务核心，不 import 任何 ui
│   ├── app_context.py       # 中枢：聚合 store / engine / playlist，退出时统一落盘
│   ├── player_engine.py     # libvlc 封装：播放、暂停、seek、音量、倍速、淡入淡出、视频输出挂载
│   ├── playlist.py          # 纯 Python：列表、索引、四种模式的"下一首/上一首"、随机池与历史
│   ├── scanner.py           # QThread：递归扫描目录里的音频+视频，按规范化路径去重
│   ├── duration_probe.py    # QThread：探测时长（先 parse，拿不到就静音播一拍），独立 libvlc 实例
│   ├── duration_cache.py    # 时长磁盘缓存（按路径 + mtime）
│   ├── session.py           # 会话 JSON：列表、当前曲目、播放位置（原子写）
│   ├── sorter.py            # 名称自然序 / 修改日期 / 时长排序
│   └── single_instance.py   # QLocalServer 单实例守卫
│
├── ui/                      # 界面与信号连接，不直接调 vlc、不直接读写 QSettings
│   ├── main_window.py       # 主窗口：两栏布局、列表、传输控制、扫描/探测调度、会话保存
│   ├── frameless.py         # 无边框窗口的"拖边缘缩放"（交给系统 startSystemResize）
│   ├── title_bar.py         # 自绘标题栏（最小化/最大化/关闭 + 拖拽移动）
│   ├── seek_slider.py       # 点击/拖动即定位的滑块（QSlider 默认一次只走 10ms）
│   ├── floating_window.py   # 悬浮小窗 + 自绘细进度条
│   ├── settings_dialog.py   # 设置：主题、自定义颜色（自身即预览）、行为开关
│   ├── tray.py              # 系统托盘与右键菜单
│   └── icons.py             # 图标路径（兼容 PyInstaller 的 _MEIPASS）
│
├── utils/
│   └── helpers.py           # fmt_time（超过 1 小时自动变 h:mm:ss）、natural_key（自然排序键）
│
└── tests/                   # 纯脚本断言，无需 pytest
    ├── isolate.py           # 测试沙箱：注册表换名 + session/缓存指向临时目录
    ├── test_playlist.py     # 模式决策、随机一轮不重复、删行后索引修正、追加去重
    ├── test_sorter.py       # 自然序、日期、时长（未知排最后）
    ├── test_theme.py        # 十六进制容错、派生配色的可读性下限、QSS 无占位符残留
    ├── test_fade.py         # 淡入淡出（假时钟 + 假音量输出）
    ├── test_ui_widgets.py   # 点击即定位滑块、主题强调色、时长格式化
    └── test_layout.py       # 两栏几何不溢出、底部两排对齐、视频/音频判定、全屏开合
```

---

## 📦 安装

### 1) Python 依赖

```bash
# 建议用虚拟环境
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux

pip install -r requirements.txt
```

`requirements.txt` 只有两行：

```
PyQt5>=5.15,<6
python-vlc>=3.0.18
```

### 2) libvlc —— 装个 VLC 就行

解码能力来自 libvlc，而 **VLC 的二进制不随本项目分发**（那是 VideoLAN 的作品，随包分发需要额外履行 LGPL / GPL 义务），
所以请自己装：

1. 从 <https://www.videolan.org/vlc/> 下载安装 VLC（Windows 安装版即可）
2. **位数必须和 Python 一致**：64 位 Python 配 64 位 VLC
3. 装完直接运行本程序——`python-vlc` 会自动从系统路径找到 `libvlc.dll`

> 高级用法：VLC 装在非标准位置时，可以设置环境变量 `PYTHON_VLC_LIB_PATH` 指向 `libvlc.dll`，
> 程序会优先使用它。仓库与发布包里都不含任何 VLC 文件。

---

## ▶️ 运行

```bash
python main.py          # 会带一个控制台窗口
pythonw main.py         # 不带控制台（日常使用推荐）
```

启动失败时（libvlc 缺失 / 位数不对 / 文件损坏）会弹窗说明原因，而不是静默退出。

---

## 🎧 使用说明

### 主界面

```
┌─────────────────────────────────────────┬───────────────────┐
│                                         │ 搜索      排序    │
│ 视频画面 / 大号 ▷                       │ 共 N 个           │
│                                         │                   │
│                                         │ 目录列表          │
├─────────────────────────────────────────┤                   │
│ 曲名                          00:00 / … │                   │
│ ───────── 进度条 ─────────              │ 打开文件夹 添加   │
│ 上一首 播放/暂停 停止 下一首   音量 === │                   │
│ 模式▾  速度▾           悬浮窗 设置 托盘 │                   │
└─────────────────────────────────────────┴───────────────────┘
```

- **单击** 只是选中，**双击**（或 `Enter`）才开始播放——这样右键删歌时不会先把歌切走
- 正在播放的那一行会标 `▶` 并加粗；选中高亮只代表"选中"
- 进度条、音量条都支持 **点击直接跳到该位置**，不只是拖把手
- 默认窗口 1100×700，最小 960×540；右侧目录固定 340px，左侧画面随窗口伸缩

### 快捷键

| 快捷键            | 作用              |
| -------------- | --------------- |
| `Space`        | 播放 / 暂停         |
| `←` / `→`      | 后退 / 前进 5 秒     |
| `Enter`        | 播放列表里选中的那一项     |
| `Delete`       | 从列表移除选中项        |
| `Ctrl+F`       | 搜索框（`Esc` 清空）   |
| `Ctrl+O`       | 打开文件夹（替换列表）     |
| `Ctrl+Shift+O` | 添加文件（追加）        |
| `Ctrl+G`       | 定位到正在播放的曲目      |
| `F11`          | 视频全屏；`Esc` 退出全屏 |

### 其它

- 🖱 **拖拽导入**：把文件/文件夹拖到窗口或列表上即可（松手前会有虚线高亮）
- 🖱 **右键列表**：播放、从列表移除、在资源管理器中显示、复制路径、排序、添加、清空
- ⏱ **按时长排序**：首次会弹进度框逐首探测（独立 libvlc 实例 + 关掉音频输出，不影响正在播的歌），  
  结果按"路径 + 修改时间"缓存到磁盘，下次直接可用；读不到时长的一律排在最后
- 🎨 **自定义主题**：设置里选"自定义颜色…"，挑一个种子色（或直接输 `#RRGGBB`）+ 是否深色底，  
  对话框本身会即时变成预览
- 🪟 **悬浮窗**：勾选后出现置顶小条，可拖动、点进度条跳转；位置会记住
- 📌 **托盘**：默认点 ✕ 是退出；在设置里勾上"关闭窗口时缩到托盘"才收进托盘（托盘不可用时一律退出，避免窗口再也叫不出来）

---

## 🔧 实现要点

### 1. 播放引擎（`core/player_engine.py`）

- 全程复用**一个** `media_player`；每次换曲前先 `stop()` 再 `set_media()`，否则某些 libvlc 版本会把上一条的  
  错误/结束事件带到新曲上，刚起播就被误判成失败
- `media_new()` 的结果在 `set_media()` 之后**必须 `release()`**：`set_media` 内部会 retain 一份，  
  不释放的话每切一首就泄漏一个描述符
- `play()` 返回 `-1` 表示 libvlc 明确拒绝：此时不启动进度轮询、也不发 `playing`，直接报错交给上层跳下一首
- 换媒体后 **重设一次倍速**：部分版本会把 rate 重置回 1.0

### 2. 进度条不"回跳"

`_tick` 每 100ms 取一次真实时间。解码抖动时 `get_time()` 会原地不动甚至倒退，于是：

- **只有显式跳转（seek / 换曲 / 续播）后的第一拍**允许以引擎值为准（`_jump_pending`）
- 其余时候显示值只增不减，宁可"停住"也不"倒退"
- 起播即定位（续播）时，媒体还在 opening 阶段 `set_time` 会被忽略，所以先把目标记住，等进入 playing 再补跳

### 3. 淡入淡出（`fade_out` / `fade_in`）

- `_volume` 永远是**目标音量**，渐变只临时改硬件音量——所以退出保存、悬浮窗显示都不会因为正在淡出被存成 0
- 淡入会**等真正出声**再开始计时；等不到（文件头有问题、设备初始化慢）就 1.5 秒后兜底直接给到目标音量，  
  不然会出现"显示正在播放但完全没声音"
- 淡出结束的回调里才真正换曲，避免新旧两首叠在一起；"取消"会连回调一起丢掉，不会偷偷切歌

### 4. 主题系统（`config/theme.py` + `styles.py`）

- 10 套预设主题是**逐套手写的 QSS**（各自调过色），"自定义"则由 `derive_palette(种子色, 明暗)` 派生：  
  HSV 分档取底色/表面/边框/文字/强调色，再用 WCAG 相对亮度**把对比度推到门槛以上**  
  （正文 ≥7:1、按钮文字 ≥3:1），所以随便选个鹅黄或纯白都不会"看不清"
- 无彩色种子（白/灰/黑）保持灰阶，不会凭空长出一个红色强调色
- 只有一份模板负责自定义主题，避免再复制十份 QSS

### 5. 视频画面

- 画面控件是 `WA_NativeWindow` 的原生窗口，把它的 `HWND` 交给 libvlc（`set_hwnd`）；libvlc 直接往里画，  
  Qt 不参与绘制
- 视频/音频用 `QStackedWidget` 切页（隐藏页 = 原生窗口被隐藏），音频页放大号 ▷
- **换媒体、切页、窗口重新显示**都会重挂一次句柄：这是"第二段视频只剩声音""收起再打开黑屏"的标准修法
- 判定"是不是视频"**看扩展名，不看 vout 数量**——mp3 内嵌封面也会让 libvlc 建视频输出，靠 vout 会误判

### 6. 列表性能

- 搜索键（`文件名 + 路径`，已转小写）在插入时就算好存在 item 里，过滤时不再逐条 `lower()`
- "正在播放"标记只改**上一次标记的行 + 这一次标记的行**，不做整表遍历  
  （5000 首时原来是 50ms/次，现在是 0.03ms）
- 重建列表时 `blockSignals` + `setUpdatesEnabled(False)`，一次性插完再重绘

### 7. 无边框窗口

拖动移动、拖边缩放都交给系统（`startSystemMove` / `startSystemResize`），  
而不是自己算"鼠标位移 → 窗口坐标"。后者在 125%/150% 缩放下会漂，也拿不到 Windows 的贴边吸附。

---

## 🧵 并发与状态一致性

播放器同时有 **四个执行上下文**，这是最容易出 bug 的地方，代码里按下面的规矩处理：

| 上下文                      | 负责                | 约束                                                                   |
| ------------------------ | ----------------- | -------------------------------------------------------------------- |
| 主线程（Qt）                  | 所有 QWidget、所有状态决策 | 唯一允许碰界面的线程                                                           |
| libvlc 事件线程              | 自然结束、播放错误         | **只做一件事**：`QMetaObject.invokeMethod(..., QueuedConnection)` 把处理排到主线程 |
| `Scanner`（QThread）       | 遍历目录              | 只发 `done(list)` / `error(str)`，不碰任何控件                                |
| `DurationProbe`（QThread） | 逐首读时长             | 独立 libvlc 实例 + `--no-audio`，不与正在播的播放器抢设备                             |

### 关键约束

1. **绝不在 libvlc 线程里改界面。** 直接在事件回调里 `emit` 信号，Qt 无法保证按队列投递，  
   槽函数可能跑在 libvlc 线程上改 QWidget，随机崩溃。所以回调里只做 `invokeMethod` 排队。
2. **QThread 运行中不能被销毁。** 退出时先 `requestInterruption()` → 断开信号 → `wait()`，  
   否则 Qt 会直接 abort 整个进程。
3. **`_quitting` 守卫**：`playback_failed` 之后有一个 250ms 的延迟换曲，退出途中这个回调必须自己放弃。

### 状态一致性

- **单一事实来源**：播放状态、位置、时长都来自引擎；UI 只做展示，不自己推算进度
- **`_playing_path` 归属标记**：libvlc 的错误事件是异步的、带不到"是哪一首"，所以起播时记下当前曲目；  
  收到错误先把它置空。否则迟到的错误会把**下一首好歌**记成坏文件
- **坏文件集合（`_failed`）与列表同步**：只统计"仍在列表里"的坏曲目，删歌时一并移除。  
  不然删几首之后会误判"整个列表都放不了"
- **续播位置成对维护**：`_resume_ms` 必须和 `_resume_index` 一起用，索引一变（删行、排序、换列表）就作废，  
  否则会把 A 歌的播放位置套到 B 歌上
- **播放列表不变式**：`_index` 永远指向 `_items` 内的合法位置或 `-1`；  
  删行 / 排序都保持"当前曲目不变"；切模式、改结构时重置随机池；只有**真正起播**（`mark_started`）才写随机历史
- **配置写入防抖 + 守卫**：音量/模式/倍速改动后 500ms 落盘、列表变化后 800ms 落盘、退出时再兜一次；  
  初始化回填控件期间 `_prefs_ready = False`，不会因为"回填"反过来把配置写坏
- **原子写文件**：`session.json`、`durations.json` 都是"临时文件 + `os.replace`"，  
  进程被杀不会留下半截 JSON
- **单实例**：本地套接字（Windows 上是命名管道）保证只有一个进程写配置和占用音频设备；  
  第二个进程只负责把已有窗口叫到前面

---

## 🧪 测试

测试是**纯脚本 + 断言**，不需要 pytest，每个文件都能单独跑：

```bash
python tests/test_playlist.py     # 纯逻辑，无需 Qt
python tests/test_sorter.py       # 纯逻辑，无需 Qt
python tests/test_theme.py        # 纯逻辑，无需 Qt
python tests/test_fade.py         # 需要 PyQt5 + libvlc
python tests/test_ui_widgets.py   # 需要 PyQt5
python tests/test_layout.py       # 需要 PyQt5 + libvlc
```

无显示器/CI 环境下加 `QT_QPA_PLATFORM=offscreen` 即可跑全部。

`tests/isolate.py` 会把 QSettings 换到沙箱名（`HKCU\Software\OtoseekTest` 注册表键）并把  
`session.json`、`durations.json` 指到临时目录，**测试永远不会碰你真实的配置和播放列表**。

---

## 📦 打包成 exe（可选）

```bash
pip install pyinstaller
pyinstaller -F -w main.py ^
  --name Otoseek ^
  --icon assets/logo.ico ^
  --add-data "assets;assets" ^
  --version-file version_info.py
```

- `-w` 不带控制台；`--add-data` 用 `;` 分隔（Windows），Linux/macOS 用 `:`。  
  上面的续行符 `^` 是 cmd 的写法；用 PowerShell 的话换成长反引号 `` ` ``，或者直接写成一行
- 打出来的 exe **不包含 VLC**：目标机器上要先自己装 VLC（位数与打包用的 Python 一致），
  否则启动时会弹窗提示找不到 libvlc。把 libvlc 打进包里会触发 LGPL / GPL 的随附义务，所以这里刻意不带
- `version_info.py` 只是让 exe 的"文件属性"里不像个匿名程序（里面写的是 `Otoseek 1.0.0`，
  改版本号要和 `config/settings.py` 的 `APP_VERSION` 一起改），**不替代代码签名**，  
  SmartScreen 的"未知发布者"提示仍会出现

---


## 🗂 数据与配置存放位置

|内容|位置|
|-|-|
|音量、模式、倍速、主题、开关、窗口位置/大小|`HKCU\Software\Otoseek\MediaPlayer`（QSettings，注册表）|
|播放列表 + 当前曲目 + 播放位置|`%APPDATA%\Otoseek\MediaPlayer\session.json`|
|时长缓存|`%APPDATA%\Otoseek\MediaPlayer\durations.json`|
|程序图标|程序目录（打包后在 `_MEIPASS`）|
|libvlc|你自己安装的 VLC（不随本程序分发）|

> 配置类的小值走 QSettings；成千上万条路径走 JSON——避免在注册表里堆几千个键。
> 想备份或迁移，把上面两个 json 拷走即可。

---

## ⚠️ 已知限制

* 视频渲染依赖 Windows 的 `set_hwnd`；非 Windows 平台只能听声音
* 全屏只对视频开放（音频全屏没有画面可看）
* 视频文件的原生窗口会吃掉鼠标事件，所以双击画面全屏暂未支持（用 `F11`）
* 会话恢复只记住"一个"播放位置（不区分音频/视频），且不校验时长是否变化
* 屏幕分辨率变小后若窗口仍在某块屏幕内，可能部分超出可见区域（只处理了"整块屏幕消失"）
* 程序语言目前仅支持中文（简体）

---

## 🎞️ 实机演示
![主菜单](assets/main_display.png)