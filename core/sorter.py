# -*- coding: utf-8 -*-
"""播放列表排序。纯 Python，不依赖 Qt / VLC，可单测。

三种键，每种族都支持正反两个方向（SORT_OPTIONS 就是 UI 菜单的全部选项）：

- 名称：取文件名（不含目录），自然序 —— "第2集" 排在 "第10集" 前面；
  大小写不敏感，同名再按完整路径兜底，保证稳定。
- 日期：文件修改时间。
- 时长：需要外部先探测（core/duration_probe.py）。**读不到时长的一律排在
  最后**，而且不参与倒序 —— 否则那些没探测到的条目会挤到最前面，
  看起来像"排序坏了"。

时长字典的键就是播放列表里的原始路径（和 UI 的 _durations 一致），
不做规范化，避免两处键名对不上。
"""
import os
from enum import Enum, auto

from utils.helpers import natural_key


class SortKey(Enum):
    NAME = auto()
    DATE = auto()
    DURATION = auto()


# (显示文案, 排序键, 是否倒序)。None = 不排序（保持当前顺序）
SORT_OPTIONS = (
    ("按名称（A→Z）", SortKey.NAME, False),
    ("按名称（Z→A）", SortKey.NAME, True),
    ("按修改日期（最早在前）", SortKey.DATE, False),
    ("按修改日期（最新在前）", SortKey.DATE, True),
    ("按时长（短 → 长）", SortKey.DURATION, False),
    ("按时长（长 → 短）", SortKey.DURATION, True),
)


def _mtime(path: str) -> float:
    try:
        return os.path.getmtime(path)
    except OSError:
        # 文件已经不在了：排最前（正序时），正好一眼看出来
        return 0.0


def sort_items(items, key: SortKey, reverse: bool = False,
               durations: dict | None = None) -> list:
    """返回排好序的新列表（不改动入参）。"""
    items = list(items)
    if key is SortKey.NAME:
        return sorted(items, reverse=reverse,
                      key=lambda p: (natural_key(os.path.basename(p)),
                                     p.casefold()))
    if key is SortKey.DATE:
        return sorted(items, reverse=reverse,
                      key=lambda p: (_mtime(p),
                                     natural_key(os.path.basename(p))))

    dur = durations or {}
    known, unknown = [], []
    for p in items:
        ms = dur.get(p, 0)
        (known if ms and ms > 0 else unknown).append((ms, p))
    known.sort(key=lambda t: (t[0], natural_key(os.path.basename(t[1]))),
               reverse=reverse)
    # 未知的保持彼此之间的名称顺序，且永远在末尾
    unknown.sort(key=lambda t: natural_key(os.path.basename(t[1])))
    return [p for _, p in known] + [p for _, p in unknown]


def describe(key: SortKey, reverse: bool) -> str:
    """给状态栏用的短文案，比如"按时长（短→长）"。"""
    for label, k, r in SORT_OPTIONS:
        if k is key and r == reverse:
            return label
    return "已排序"
