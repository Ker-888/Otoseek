# 🎬 Otoseek — Local Audio / Video Player

|                   |             |
| ----------------- | ----------- |
| [简体中文](README.md) | **English** |

A desktop media player built with **Python + PyQt5 + libvlc**: picture on the left, playlist on the right,  
audio and video in the same list. Small, starts fast, no network access — settings and playback position stay on your machine.

- **Language**: Python 3.10+
- **UI**: PyQt5 (>=5.15,<6)
- **Playback core**: libvlc, driven through python-vlc (>=3.0.18)
- **Third-party dependencies**: only the two above — everything else is the standard library
- **Target platform**: Windows (video uses `set_hwnd`, window dragging uses `startSystemMove`;  
  other platforms degrade to audio-only)

> All decoding is delegated to libvlc, so **anything VLC can play works here**  
> (mp3 / flac / ape / dsf / mkv / mp4 / ts / rmvb …). No extra codec packs required.

> 🈶 **The UI is currently Chinese-only** — i18n is not implemented yet. UI labels are shown below  
> with an English gloss so you can follow along.

---

## ✨ Features

- 🎬 **One list for audio and video**: video plays in the left pane; audio shows a large **▷** placeholder
- 🖥 **Fullscreen**: press `F11` while a video is on screen (title bar and playlist are hidden), `Esc` to leave
- 📂 **Two ways to import**: *Open folder* replaces the whole list, *Add* appends without touching what is playing;  
  files and folders can also be dropped onto the window
- 🔀 **Four play modes**: list loop, single loop, shuffle, sequential
- ⏩ **Speed without pitch change**: seven steps from 0.5× to 2.0×
- 🔉 **Fade in / fade out** on track change (~0.2 s) to avoid the "pop"
- 🔍 **Instant search**: filtering as you type, the list itself is never modified
- ↕️ **Three sort keys**: name (natural order, "Episode 2" before "Episode 10"), modified date, duration  
  (the first time it probes each file silently and caches the result)
- 🪟 **Floating mini player**: always-on-top bar, draggable, its progress bar is clickable
- 📌 **System tray**: keep switching tracks after the window is tucked away
- 🎨 **10 presets + any custom color**: pick one seed color and the whole palette is derived from it
- 💾 **Session restore**: next launch returns to the same list, track and playback position
- 🚫 **Single instance**: launching again just raises the existing window instead of fighting over the audio device

---

## 🧱 Project layout

```
Otoseek/
├── main.py                  # entry point: locate libvlc → create QApplication → single instance → main window
├── version_info.py          # PyInstaller version resource (company/version shown in exe properties)
├── requirements.txt
│
├── assets/                  # icons
│   ├── logo.png
│   ├── logo.ico
│   └── main_display.png
│
├── config/                  # constants and persistence, no widgets here
│   ├── settings.py          # global constants: extensions, play modes, defaults, window size, theme names, QSettings keys
│   ├── store.py             # QSettings wrapper: volume / mode / rate / theme / toggles / window geometry
│   ├── theme.py             # seed color → semantic palette (HSV derivation + WCAG contrast correction)
│   └── styles.py            # all QSS: 10 preset themes + the custom-theme templates
│
├── core/                    # business logic; never imports from ui
│   ├── app_context.py       # hub: aggregates store / engine / playlist, persists everything on exit
│   ├── player_engine.py     # libvlc wrapper: play, pause, seek, volume, rate, fades, video output attachment
│   ├── playlist.py          # pure Python: items, index, next/prev for all four modes, shuffle bag and history
│   ├── scanner.py           # QThread: walks folders for audio + video, dedupes by normalized path
│   ├── duration_probe.py    # QThread: probes durations (parse first, then a muted short play), separate libvlc instance
│   ├── duration_cache.py    # on-disk duration cache (path + mtime)
│   ├── session.py           # session JSON: list, current track, position (atomic write)
│   ├── sorter.py            # name (natural) / modified date / duration sorting
│   └── single_instance.py   # QLocalServer-based single-instance guard
│
├── ui/                      # widgets and signal wiring; never calls vlc or reads QSettings directly
│   ├── main_window.py       # main window: two-pane layout, list, transport, scan/probe scheduling, session saving
│   ├── frameless.py         # frameless resize-by-edge (delegated to the system's startSystemResize)
│   ├── title_bar.py         # custom title bar (minimize / maximize / close + drag to move)
│   ├── seek_slider.py       # click-or-drag-to-position slider (a plain QSlider only steps 10 ms per groove click)
│   ├── floating_window.py   # floating mini player + hand-painted thin progress bar
│   ├── settings_dialog.py   # settings: theme, custom color (the dialog is its own live preview), behavior toggles
│   ├── tray.py              # system tray icon and context menu
│   └── icons.py             # icon path (PyInstaller's _MEIPASS aware)
│
├── utils/
│   └── helpers.py           # fmt_time (switches to h:mm:ss past one hour), natural_key (natural sort key)
│
└── tests/                   # plain script assertions, no pytest needed
    ├── isolate.py           # test sandbox: renamed registry key + temp dir for session/cache
    ├── test_playlist.py     # mode decisions, one shuffle round without repeats, index fix-up after removal, append dedupe
    ├── test_sorter.py       # natural order, date, duration (unknowns last)
    ├── test_theme.py        # hex parsing tolerance, readable-contrast floor, no placeholder leftovers in QSS
    ├── test_fade.py         # fades (fake clock + fake volume output)
    ├── test_ui_widgets.py   # click-to-seek slider, per-theme accent color, time formatting
    └── test_layout.py       # two-pane geometry fits, bottom rows aligned, video/audio detection, fullscreen toggle
```

---

## 📦 Installation

### 1) Python dependencies

```bash
# a virtual environment is recommended
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux

pip install -r requirements.txt
```

`requirements.txt` is just two lines:

```
PyQt5>=5.15,<6
python-vlc>=3.0.18
```

### 2) libvlc — just install VLC

Decoding comes from libvlc, and **VLC's binaries are not distributed with this project**
(they are VideoLAN's work; shipping them would mean taking on LGPL / GPL obligations), so install it yourself:

1. Download and install VLC from <https://www.videolan.org/vlc/> (the regular Windows installer is fine)
2. **The bitness must match your Python**: 64-bit Python needs 64-bit VLC
3. Run the app — `python-vlc` finds `libvlc.dll` on the system path automatically

> Advanced: if VLC lives in a non-standard location, set the `PYTHON_VLC_LIB_PATH` environment variable
> to point at `libvlc.dll` and the app will prefer it. Neither the repository nor any release contains VLC files.

---

## ▶️ Running

```bash
python main.py          # keeps a console window
pythonw main.py         # no console (recommended for daily use)
```

If startup fails (missing libvlc, wrong bitness, corrupt DLL), a dialog explains why instead of exiting silently.

---

## 🎧 Usage

### Main window

```
┌────────────────────────────────────────┬────────────────────┐
│                                        │ Search     Sort    │
│ video / large ▷                        │ N items            │
│                                        │                    │
│                                        │ playlist           │
├────────────────────────────────────────┤                    │
│ title                        00:00 / … │                    │
│ ──────── progress ────────             │ Open folder  Add   │
│ Prev  Play/Pause  Stop  Next   Vol === │                    │
│ Mode▾  Speed▾           Float Set Tray │                    │
└────────────────────────────────────────┴────────────────────┘
```

<sub>Labels are shown in English here; the actual UI currently renders Chinese text.</sub>

- **Single click** only selects, **double click** (or `Enter`) starts playback — so right-clicking to delete  
  a row never switches the song first
- The playing row is prefixed with `▶` and bolded; the selection highlight just means "selected"
- Both the progress bar and the volume bar support **click-to-jump**, not only dragging the handle
- Default window is 1100×700, minimum 960×540; the playlist is a fixed 340 px, the picture pane flexes

### Keyboard shortcuts

| Key            | Action                            |
| -------------- | --------------------------------- |
| `Space`        | play / pause                      |
| `←` / `→`      | seek back / forward 5 s           |
| `Enter`        | play the selected row             |
| `Delete`       | remove the selected row           |
| `Ctrl+F`       | focus search (`Esc` clears it)    |
| `Ctrl+O`       | open a folder (replaces the list) |
| `Ctrl+Shift+O` | add files (appends)               |
| `Ctrl+G`       | scroll to the playing track       |
| `F11`          | fullscreen for video; `Esc` exits |

### Other details

- 🖱 **Drag & drop**: drop files or folders onto the window or the list (a dashed highlight appears while hovering)
- 🖱 **Right-click the list**: play, remove from list, show in Explorer, copy path, sort, add, clear
- ⏱ **Sort by duration**: the first run pops a progress dialog and probes each file  
  (separate libvlc instance with audio output disabled, so the playing track is unaffected).  
  Results are cached on disk keyed by "path + mtime"; files with an unknown duration always sort last
- 🎨 **Custom themes**: choose *Custom color…* in settings, pick a seed color (or type `#RRGGBB`)  
  plus a dark/light base — the dialog restyles itself as a live preview
- 🪟 **Floating player**: a small always-on-top bar that can be dragged; its progress bar seeks; position is remembered
- 📌 **Tray**: by default the ✕ button quits; enable "minimize to tray on close" in settings to hide instead  
  (if the tray is unavailable the app always quits, so the window can never become unreachable)

---

## 🔧 Implementation notes


### 1. Playback engine (`core/player_engine.py`)

- A single `media_player` is reused for the whole session; before every track change it is brought back to
  `stop()` before `set_media()`. Otherwise some libvlc builds carry the previous track's error/end events
  over to the new one, and it is misjudged as failed the moment it starts
- The result of `media_new()` **must be `release()`d** after `set_media()`: `set_media` retains its own
  reference, and skipping the release leaks one media descriptor per track change
- `play()` returning `-1` means libvlc explicitly refused: no polling is started, no `playing` is emitted,
  and the error is handed up so the caller can skip to the next track
- The playback rate is **re-applied after every media change** — some versions reset it to 1.0

### 2. No rewinding progress bar

`_tick` samples the real position every 100 ms. Decoder jitter can make `get_time()` stall or even go backwards, so:

- **Only the first tick after an explicit jump** (seek / track change / resume) may take the engine value as-is
  (`_jump_pending`)
- Otherwise the displayed value only moves forward — it may hold, never step back
- For resume-on-start, `set_time` is ignored while the media is still opening, so the target is remembered and
  applied on the first tick that actually reaches `playing`

### 3. Fades (`fade_out` / `fade_in`)

- `_volume` is always the **target** volume; a fade only nudges the hardware volume. That's why saving on exit
  or displaying the floating window never stores a 0 because a fade happened to be running
- Fade-in **waits for actual audio output** before it starts counting; if that never happens (bad header, slow
  device init) it falls back after 1.5 s and jumps straight to the target — otherwise you get
  "shows as playing but is completely silent"
- The track is only switched inside the fade-out completion callback, so the two tracks never overlap;
  cancelling a fade also discards the callback, so it can't switch tracks behind your back

### 4. Theme system (`config/theme.py` + `styles.py`)

- The 10 presets are **hand-written QSS**, each tuned individually. *Custom* is derived by
  `derive_palette(seed, dark)`: HSV buckets produce background / surface / border / text / accent, then
  WCAG relative luminance **pushes contrast above a floor** (body text ≥7:1, button text ≥3:1), so even a pale
  yellow or pure white seed stays readable
- Achromatic seeds (white / gray / black) stay grayscale — no phantom red accent appears out of nowhere
- One template set handles custom themes, instead of duplicating ten more QSS blobs

Preset names: Light (简素), Dark (深幽), Spring (樱粉), Summer (沧浪), Autumn (落枫),
Winter (凛风), Celadon (青瓷), Dusk (暮山), Ink Jade (墨玉), Paper (纸月).

### 5. Video surface

- The picture widget is a `WA_NativeWindow` native window; its `HWND` is handed to libvlc via `set_hwnd`, and
  libvlc paints into it directly — Qt never draws a frame
- Video and audio are two pages of a `QStackedWidget` (switching pages hides the native window); the audio page
  holds the large ▷
- The handle is **re-attached** on media change, page switch and window re-show. This is the standard fix for
  "the second video plays audio only" and "black screen after minimizing and restoring"
- "Is this a video?" is decided **by file extension, not by vout count** — an mp3 with embedded cover art also
  makes libvlc create a video output, so vout would misclassify it

### 6. List performance

- The search key (file name + path, lowercased) is computed once at insert time and stored on the item, so
  filtering never calls `lower()` per row
- The "now playing" marker only rewrites **the previously marked row and the newly marked row** instead of
  walking the whole list (with 5000 items: 50 ms per track change before, 0.03 ms now)
- Rebuilding the list uses `blockSignals` + `setUpdatesEnabled(False)`, then inserts everything in one batch

### 7. Frameless window

Moving and edge-resizing are delegated to the system (`startSystemMove` / `startSystemResize`) rather than
computing "mouse delta → window coordinates" by hand. The manual approach drifts at 125%/150% scaling and
loses Windows' snap-to-edge behavior.

---

## 🧵 Concurrency and state consistency

The player runs **four execution contexts** at once, which is where most bugs would come from. The rules are:

| Context | Responsibility | Constraint |
|---|---|---|
| Main thread (Qt) | every QWidget, every state decision | the only thread allowed to touch the UI |
| libvlc event thread | end-of-stream, playback errors | does exactly one thing: `QMetaObject.invokeMethod(..., QueuedConnection)` to hand work to the main thread |
| `Scanner` (QThread) | walking folders | only emits `done(list)` / `error(str)`, touches no widgets |
| `DurationProbe` (QThread) | reading durations | its own libvlc instance with `--no-audio`, so it never contends with the live player |

### Hard constraints

1. **Never touch the UI from the libvlc thread.** Emitting a signal straight from the event callback gives Qt
   no guarantee of queued delivery; the slot may run on the libvlc thread and mutate a QWidget, crashing at
   random. The callback therefore only does an `invokeMethod` hand-off.
2. **A running QThread must never be destroyed.** On exit: `requestInterruption()` → disconnect signals →
   `wait()`. Otherwise Qt aborts the whole process.
3. **The `_quitting` guard.** After `playback_failed` there is a 250 ms delayed track switch; that callback
   must bail out if the app is already shutting down.

### State consistency

- **Single source of truth**: playback state, position and duration come from the engine. The UI only renders
  them and never extrapolates progress on its own
- **`_playing_path` ownership marker**: libvlc error events are asynchronous and don't say *which* track failed.
  The current track is recorded when playback starts and cleared as soon as an error arrives — otherwise a late
  error marks the **next, perfectly good** track as broken
- **The broken-file set (`_failed`) tracks the list**: it only counts entries still present in the playlist, and
  removing a row drops it from the set. Otherwise deleting a few files could make the app believe the whole list
  is unplayable
- **The resume position is a pair**: `_resume_ms` is only valid together with `_resume_index`. Any index change
  (row removal, sorting, new list) invalidates it, so track A's position is never applied to track B
- **Playlist invariants**: `_index` always points inside `_items` or is `-1`; removal and sorting preserve
  "the current track stays current"; changing modes or structure resets the shuffle pool; only an **actually
  started** track (`mark_started`) is written into the shuffle history
- **Debounced, guarded persistence**: volume / mode / rate are flushed 500 ms after a change, the list 800 ms
  after a change, plus one last flush on exit. While controls are being populated at startup `_prefs_ready` is
  `False`, so the "restore" pass can't write bogus values back
- **Atomic file writes**: `session.json` and `durations.json` are written as "temp file + `os.replace`", so a
  killed process never leaves half a JSON behind
- **Single instance**: a local socket (a named pipe on Windows) guarantees only one process writes settings and
  owns the audio device; the second process just raises the existing window

---

## 🧪 Tests

Tests are **plain scripts with asserts** — no pytest required, each file runs standalone:

```bash
python tests/test_playlist.py     # pure logic, no Qt
python tests/test_sorter.py       # pure logic, no Qt
python tests/test_theme.py        # pure logic, no Qt
python tests/test_fade.py         # needs PyQt5 + libvlc
python tests/test_ui_widgets.py   # needs PyQt5
python tests/test_layout.py       # needs PyQt5 + libvlc
```

On a headless machine or in CI, prefix with `QT_QPA_PLATFORM=offscreen` to run them all.

`tests/isolate.py` renames the QSettings key (a sandbox `HKCU\Software\OtoseekTest` registry key) and points
`session.json` / `durations.json` at a temp directory, so **tests never touch your real settings or playlist**.

---

## 📦 Building an .exe (optional)

```bash
pip install pyinstaller
pyinstaller -F -w main.py ^
  --name Otoseek ^
  --icon assets/logo.ico ^
  --add-data "assets;assets" ^
  --version-file version_info.py
```

- `-w` drops the console; `--add-data` uses `;` on Windows and `:` on Linux/macOS.
  The `^` continuation is cmd syntax — in PowerShell use a backtick, or put it all on one line
- The resulting exe **does not contain VLC**: the target machine must have VLC installed
  (same bitness as the Python used to build), otherwise startup shows a "libvlc not found" dialog.
  Bundling libvlc would trigger LGPL / GPL redistribution obligations, so it is deliberately left out
- `version_info.py` only fills in the exe's Properties dialog so it doesn't look anonymous (it says
  `Otoseek 1.0.0`; bump it together with `APP_VERSION` in `config/settings.py`). It is **not a
  substitute for code signing** — SmartScreen will still warn about an unknown publisher

---

## 🗂 Where settings and data live

| What | Where |
|---|---|
| Volume, mode, rate, theme, toggles, window position/size | `HKCU\Software\Otoseek\MediaPlayer` (QSettings → registry) |
| Playlist + current track + position | `%APPDATA%\Otoseek\MediaPlayer\session.json` |
| Duration cache | `%APPDATA%\Otoseek\MediaPlayer\durations.json` |
| Icons | the program directory (under `_MEIPASS` when packaged) |
| libvlc | the VLC you installed yourself (not shipped with this app) |

> Small config values go through QSettings; thousands of paths go into JSON — that keeps the registry from
> growing thousands of keys. To back up or migrate, just copy those two JSON files.

---


## ⚠️ Known limitations

- Video rendering relies on Windows' `set_hwnd`; on other platforms the app is audio-only
- Fullscreen is only offered for video (there is nothing to look at for audio)
- The native video window swallows mouse events, so double-click-to-fullscreen isn't supported yet (use `F11`)
- Session restore keeps a **single** playback position (not per audio/video) and doesn't validate it against the
  file's duration
- If the display resolution shrinks while the window is still inside a screen, part of the window can end up
  off-screen (only the "entire screen disappeared" case is handled)
- The UI is currently **Chinese-only**; no i18n layer yet

---

## 🎞️ Real-machine demonstration
![main](assets/main_display.png)