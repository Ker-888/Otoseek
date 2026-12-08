# -*- coding: utf-8 -*-
"""时长缓存：把探测过的曲目时长落在磁盘上，避免每次启动重新解析。

条目是 ``{曲目路径: {"mtime": 文件修改时间, "dur": 毫秒}}``（键用播放列表里的
原始路径，和 UI 的 _durations 保持同一套键）。
读出时不做 stat（几千次 stat 会拖慢启动）；真正要用的时候由调用方比对
mtime，只有变过的文件才会重新探测。

写入同样走"临时文件 + os.replace"：中途被杀不会留下半截 JSON。
"""
import json
import os

from core.session import session_path

VERSION = 1
FILENAME = "durations.json"
MAX_ENTRIES = 20000          # 上限，防止长期使用无限膨胀


def cache_path() -> str:
    """和 session.json 放同一个目录（系统标准的 AppData 目录）。"""
    return os.path.join(os.path.dirname(session_path()), FILENAME)


def load() -> dict:
    """读缓存。文件缺失/损坏/版本不符都返回空表，不抛异常。"""
    path = cache_path()
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict) or data.get("version") != VERSION:
        return {}
    items = data.get("items")
    if not isinstance(items, dict):
        return {}

    out = {}
    for key, val in items.items():
        if not isinstance(key, str) or not isinstance(val, dict):
            continue
        dur = val.get("dur")
        mtime = val.get("mtime")
        if isinstance(dur, int) and dur >= 0 and isinstance(mtime, (int, float)):
            out[key] = {"mtime": int(mtime), "dur": dur}
    return out


def save(items: dict) -> bool:
    """整体落盘。返回 False 表示写失败（磁盘满/没权限）。"""
    if len(items) > MAX_ENTRIES:
        # 简单裁剪：丢掉最早的一批键（dict 保持插入顺序），不做 LRU 统计
        items = dict(list(items.items())[-MAX_ENTRIES:])

    data = {"version": VERSION, "items": items}
    path = cache_path()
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
