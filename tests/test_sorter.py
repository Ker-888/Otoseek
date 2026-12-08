"""排序逻辑单元测试。不依赖 Qt / VLC，直接跑：

    python tests/test_sorter.py

覆盖：自然序（第2集 < 第10集）、日期正反序、时长排序（未知排最后）、
菜单选项表完整性。
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.sorter import SORT_OPTIONS, SortKey, describe, sort_items  # noqa: E402

_failed = []


def check(name, got, want):
    ok = got == want
    print(f"  {'ok  ' if ok else 'FAIL'} {name}: {got!r}")
    if not ok:
        _failed.append(f"{name}: got {got!r}, want {want!r}")


def make_files(names, base_time=1_000_000):
    """在临时目录造一批空文件，并为每个设置递增的 mtime。"""
    d = tempfile.mkdtemp()
    paths = []
    for i, n in enumerate(names):
        p = os.path.join(d, n)
        open(p, "wb").close()
        stamp = base_time + i * 100
        os.utime(p, (stamp, stamp))
        paths.append(p)
    return paths


def base(paths):
    return [os.path.basename(p) for p in paths]


def test_name():
    print("按名称（自然序）")
    paths = make_files(["第10集.mp3", "第2集.mp3", "b.mp3", "A.mp3"])
    check("A→Z", base(sort_items(paths, SortKey.NAME)),
          ["A.mp3", "b.mp3", "第2集.mp3", "第10集.mp3"])
    check("Z→A", base(sort_items(paths, SortKey.NAME, True)),
          ["第10集.mp3", "第2集.mp3", "b.mp3", "A.mp3"])
    check("不改动入参", base(paths),
          ["第10集.mp3", "第2集.mp3", "b.mp3", "A.mp3"])


def test_date():
    print("按修改日期")
    paths = make_files(["a.mp3", "b.mp3", "c.mp3"])   # mtime 递增
    check("最早在前", base(sort_items(paths, SortKey.DATE)), ["a.mp3", "b.mp3", "c.mp3"])
    check("最新在前", base(sort_items(paths, SortKey.DATE, True)),
          ["c.mp3", "b.mp3", "a.mp3"])

    # 文件已删除：当作最早，正序排最前（一眼看出来），不抛异常
    ghost = paths + [os.path.join(os.path.dirname(paths[0]), "gone.mp3")]
    check("缺失文件不报错", sort_items(ghost, SortKey.DATE)[0].endswith("gone.mp3"), True)


def test_duration():
    print("按时长（未知的一律排最后）")
    paths = make_files(["a.mp3", "b.mp3", "c.mp3", "d.mp3"])
    dur = {paths[0]: 180_000, paths[1]: 60_000, paths[2]: 0, paths[3]: 95_000}
    check("短→长", base(sort_items(paths, SortKey.DURATION, False, dur)),
          ["b.mp3", "d.mp3", "a.mp3", "c.mp3"])
    check("长→短", base(sort_items(paths, SortKey.DURATION, True, dur)),
          ["a.mp3", "d.mp3", "b.mp3", "c.mp3"])

    # 完全没有时长数据：整表按名称排，不该崩
    check("没有时长数据", base(sort_items(paths, SortKey.DURATION)),
          ["a.mp3", "b.mp3", "c.mp3", "d.mp3"])


def test_options():
    print("菜单选项表")
    check("六项（三种键 × 两个方向）", len(SORT_OPTIONS), 6)
    keys = {k for _, k, _ in SORT_OPTIONS}
    check("三种键都覆盖", keys, {SortKey.NAME, SortKey.DATE, SortKey.DURATION})
    check("每项文案唯一", len({label for label, _, _ in SORT_OPTIONS}), 6)
    check("describe 能还原文案", describe(SortKey.DURATION, True),
          "按时长（长 → 短）")


def main():
    for fn in (test_name, test_date, test_duration, test_options):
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
