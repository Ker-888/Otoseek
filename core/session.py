# -*- coding: utf-8 -*-
"""播放会话的持久化：把上次的列表、当前曲目、播放位置存成一个 JSON 文件。

为什么不放 QSettings：几千首路径会在注册表里堆出几千个键，而这里是一次性
整体读写，JSON 更直白，也方便用户自己备份/排查。配置类的小值（音量、模式、
主题）仍然留在 config/store.py 的 QSettings 里，两者职责不重叠。

写入走"临时文件 + os.replace"，避免写到一半进程被杀留下半截文件。
"""
import json
import os

from PyQt5.QtCore import QStandardPaths

VERSION = 1
FILENAME = "session.json"


def session_path() -> str:
    """会话文件路径：随应用走系统标准的 AppData 目录。"""
    base = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
    if not base:
        base = os.path.expanduser("~")
    return os.path.join(base, FILENAME)


def save(items, index: int, position_ms: int) -> bool:
    """整体落盘。返回 False 表示写失败（磁盘满/没权限），调用方可以提示。"""
    items = list(items)
    data = {
        "version": VERSION,
        "items": items,
        "index": int(index),
        # 冗余存一份当前曲目路径：过滤掉已删除文件后，光靠下标会指到别的歌上
        "current": items[index] if 0 <= index < len(items) else "",
        "position_ms": max(0, int(position_ms)),
    }

    path = session_path()
    # 这里刻意不用 tempfile.mkstemp：打包成 exe 之后，mkstemp 内部的
    # os.open(O_CREAT|O_EXCL, 随机名) 会在某些环境（杀软实时扫描/受控文件夹）
    # 直接挂住，整个关闭流程卡死。写死了同目录下的 .tmp 更简单：
    # 本程序是单实例，不会有第二个写者，os.replace 仍然是原子的。
    tmp = path + ".tmp"
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        os.replace(tmp, path)
        return True
    except (OSError, TypeError, ValueError):
        try:
            os.unlink(tmp)
        except OSError:
            pass
        return False


def load():
    """读回上次的会话。文件不存在、版本不符、内容坏掉都返回 None。"""
    path = session_path()
    if not os.path.isfile(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("version") != VERSION:
        return None

    items = data.get("items")
    if not isinstance(items, list):
        return None
    items = [p for p in items if isinstance(p, str) and p]

    index = data.get("index", -1)
    if not isinstance(index, int):
        index = -1
    position = data.get("position_ms", 0)
    if not isinstance(position, int) or position < 0:
        position = 0
    current = data.get("current")
    if not isinstance(current, str):
        current = ""

    return {
        "items": items,
        "index": index,
        "current": current,
        "position_ms": position,
    }


def remove():
    """删掉会话文件（列表失效时用）。"""
    try:
        os.unlink(session_path())
    except OSError:
        pass
