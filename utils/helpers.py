# -*- coding: utf-8 -*-
"""纯工具函数，不依赖 Qt 控件（QtCore 也不依赖）。"""
import re


def fmt_time(ms: int) -> str:
    """毫秒 → mm:ss，超过一小时自动变成 h:mm:ss。负数/None 安全。

    旧写法一律输出 mm:ss，一首 75 分钟的现场或有声书会显示成 "75:00"，
    既不好读也不像"时长"。这里按需升级成小时段；一小时以内格式不变，
    进度标签不会因为切歌而左右跳动。
    """
    s = max(0, int((ms or 0) // 1000))
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    if h:
        return f"{h}:{m:02d}:{sec:02d}"
    return f"{m:02d}:{sec:02d}"


def natural_key(text: str):
    """给"按人眼顺序"排序用的键："第2集" 排在 "第10集" 前面。

    把字符串切成 数字段 / 非数字段 交替的列表，数字段转成 int 参与比较。
    每段都包成 (类型标记, 数字, 文本) 三元组，避免 int 和 str 直接比较报错
    （Python 3 里 'a' < 1 是 TypeError）。
    """
    key = []
    for part in re.split(r"(\d+)", text or ""):
        if not part:
            continue
        if part.isdigit():
            key.append((1, int(part), ""))
        else:
            key.append((0, 0, part.casefold()))
    return key

