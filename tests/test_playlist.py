"""播放列表逻辑的最小单元测试。不依赖 Qt / VLC，直接跑：

    python tests/test_playlist.py

覆盖：模式决策、刚从列表加载时"下一首"落点、随机一轮不重复、
随机"上一首"沿历史回退、删除后索引修正、追加去重。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.settings import PlayMode           # noqa: E402
from core.playlist import Playlist             # noqa: E402

_failed = []


def check(name, got, want):
    ok = got == want
    print(f"  {'ok  ' if ok else 'FAIL'} {name}: {got!r}")
    if not ok:
        _failed.append(f"{name}: got {got!r}, want {want!r}")


def test_fresh_next():
    print("刚从列表加载（index == -1）时按下一首")
    for mode in (PlayMode.LIST_LOOP, PlayMode.SINGLE_LOOP, PlayMode.SEQUENTIAL):
        pl = Playlist(mode)
        pl.set_items(["a", "b", "c"])
        check(f"{mode.name} next", pl.manual_next_index(), 0)

    # 随机模式下第一首本来就是随机的，只要求落在合法范围内
    pl = Playlist(PlayMode.SHUFFLE)
    pl.set_items(["a", "b", "c"])
    check("SHUFFLE next 落在范围内", 0 <= pl.manual_next_index() < 3, True)


def test_modes():
    print("四种模式的下一首/上一首")
    pl = Playlist(PlayMode.LIST_LOOP)
    pl.set_items(["a", "b", "c"])
    pl.set_index(2)
    check("列表循环 next 回绕", pl.next_index(), 0)
    check("列表循环 prev", pl.manual_prev_index(), 1)

    pl.set_mode(PlayMode.SINGLE_LOOP)
    pl.set_index(1)
    check("单曲循环 next 是自己", pl.next_index(), 1)
    check("单曲循环手动 next 切歌", pl.manual_next_index(), 2)

    pl.set_mode(PlayMode.SEQUENTIAL)
    pl.set_index(2)
    check("顺序播放到头 next 为 None", pl.next_index(), None)
    check("顺序播放手动 next 到头为 None", pl.manual_next_index(), None)
    pl.set_index(0)
    check("顺序播放开头 prev 为 None", pl.manual_prev_index(), None)


def test_shuffle_round():
    print("随机播放：一轮内不重复，相邻不重复")
    pl = Playlist(PlayMode.SHUFFLE)
    pl.set_items([str(i) for i in range(8)])
    played = []

    def start(i):
        pl.set_index(i)
        pl.mark_started(i)
        played.append(i)

    start(0)
    for _ in range(7):
        start(pl.next_index())
    check("前 8 首覆盖全表", sorted(played[:8]), list(range(8)))
    check("相邻不重复", [played[i] != played[i + 1] for i in range(7)], [True] * 7)
    # 第 9 首开启新一轮，不能等于刚播完的那首
    ninth = pl.next_index()
    check("新一轮首曲不等于刚播完的", ninth != played[-1], True)


def test_shuffle_prev():
    print("随机播放：上一首沿历史回退")
    pl = Playlist(PlayMode.SHUFFLE)
    pl.set_items([str(i) for i in range(6)])
    played = []

    def start(i):
        pl.set_index(i)
        pl.mark_started(i)
        played.append(i)

    start(0)
    for _ in range(5):
        start(pl.next_index())
    want = [played[-2], played[-3]]
    got = []
    for _ in range(2):
        nxt = pl.manual_prev_index()
        start(nxt)
        got.append(nxt)
    check("连按两次上一首", got, want)


def test_remove_and_append():
    print("删除修正索引 / 追加去重")
    pl = Playlist()
    pl.set_items(["a", "b", "c", "d"])
    pl.set_index(2)
    pl.remove_at(0)
    check("删前面的条目后索引减一", pl.index, 1)
    check("删完剩余项", list(pl.items), ["b", "c", "d"])
    pl.set_index(1)
    pl.remove_at(1)
    check("删当前项后下一首顶上", pl.index, 1)

    added = pl.append_items(["d", "e", "E", ""])
    check("去重后新增数量（大小写不敏感）", added, 1)
    check("追加不动当前索引", pl.index, 1)


def main():
    for fn in (test_fresh_next, test_modes, test_shuffle_round,
               test_shuffle_prev, test_remove_and_append):
        fn()
    print()
    if _failed:
        print(f"{len(_failed)} 个断言失败：")
        for f in _failed:
            print("  -", f)
        return 1
    print("全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
