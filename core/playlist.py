# -*- coding: utf-8 -*-
"""
播放列表 + 索引 + 模式决策。纯 Python，可单测。

- next_index()：一首播完自动接下一首，受模式影响
- manual_next_index() / manual_prev_index()：用户手动点击，单曲循环也切歌
  手动边界对称：顺序模式到头/到尾，返回 None
- append_items()：拖拽/添加文件用，追加 + 去重，不改动当前播放位置

随机播放（SHUFFLE）的实现方式：
- ``_shuffle_bag``：本轮"还没唱过"的下标池。一轮唱完才补满，所以不会出现
  "随机随到刚播完那首"的观感问题；
- ``_shuffle_past``：真实起播顺序，``上一首``沿它回退（回到"刚才那首"，
  而不是重新随机一首）。
两个池子只在 ``mark_started()``（真正起播时）和结构性改动时更新：
``next_index()`` / ``manual_next_index()`` 只是查询，可以被反复调用
（``_next_playable_index`` 就会循环调用），不能有副作用。
"""
import os
import random

from config.settings import PlayMode

# 随机历史最多留这么多条：防止长时间挂机后列表无限长
_MAX_HISTORY = 500


class Playlist:
    def __init__(self, mode: PlayMode = PlayMode.LIST_LOOP):
        self._items: list[str] = []
        self._index: int = -1
        self._mode: PlayMode = mode
        self._shuffle_bag: list[int] = []
        self._shuffle_past: list[int] = []

    # ---------- 数据 ----------
    def set_items(self, items: list[str]):
        self._items = list(items)
        self._index = -1
        self._reset_shuffle()

    def append_items(self, items: list[str]) -> int:
        """追加曲目，跳过已在列表中的（大小写/分隔符不敏感）。

        返回真正新增的数量。刻意不动 _index：拖拽导入不该打断当前播放。
        """
        seen = {os.path.normcase(p) for p in self._items}
        added = 0
        for p in items:
            if not p:
                continue
            key = os.path.normcase(p)
            if key in seen:
                continue
            seen.add(key)
            self._items.append(p)
            added += 1
        # 追加只会加在末尾，已有下标不会移位，所以随机池可以就地补：
        # 不必清掉历史（清掉的话"上一首"在导入几首歌后就失效了）。
        if added:
            self._shuffle_bag.extend(range(len(self._items) - added, len(self._items)))
        return added

    @property
    def items(self) -> tuple[str, ...]:
        return tuple(self._items)

    def __len__(self):
        return len(self._items)

    def __bool__(self):
        return bool(self._items)

    # ---------- 索引 ----------
    @property
    def index(self) -> int:
        return self._index

    @property
    def current(self) -> str | None:
        if 0 <= self._index < len(self._items):
            return self._items[self._index]
        return None

    def set_index(self, idx: int) -> bool:
        if 0 <= idx < len(self._items):
            self._index = idx
            return True
        return False

    def reorder(self, ordered: list[str]) -> bool:
        """按给定顺序重排，**当前曲目保持不变**（索引跟到新位置）。

        只接受"同一批曲目的另一种排列"：长度不同、或出现新路径都返回 False，
        免得调用方把列表改坏了还不知道。
        """
        if not ordered or len(ordered) != len(self._items):
            return False
        if set(ordered) != set(self._items):
            return False
        if list(ordered) == self._items:
            return True                      # 已经是这个顺序，不必重建

        cur = self.current
        self._items = list(ordered)
        self._index = self._items.index(cur) if cur is not None else -1
        # 下标整体变了，随机池里的旧下标不再可信 —— 重来一轮
        self._reset_shuffle()
        return True

    def mark_started(self, idx: int):
        """一首歌真的开始播了。随机模式靠它维护"未播池"和"播放历史"。

        由 UI 在 ``_after_play_started`` 里调用 —— 只有真的起播才算，
        ``set_index`` 不算（挑曲过程中会临时改索引，不该写进历史）。
        """
        if self._mode != PlayMode.SHUFFLE:
            return
        n = len(self._items)
        if not (0 <= idx < n):
            return

        if idx in self._shuffle_bag:
            self._shuffle_bag.remove(idx)
        if not self._shuffle_bag and n > 1:
            # 一轮唱完，补满下一轮。当前这首排除在外，避免刚唱完又轮到它
            self._shuffle_bag = [i for i in range(n) if i != idx]

        if not self._shuffle_past or self._shuffle_past[-1] != idx:
            self._shuffle_past.append(idx)
            if len(self._shuffle_past) > _MAX_HISTORY:
                del self._shuffle_past[:-_MAX_HISTORY]

    def remove_at(self, idx: int) -> bool:
        """删掉某一首，并把当前索引跟着挪对位置。

        删的是当前曲目之前的条目时索引要减一；删的就是当前曲目时，
        让"下一首"顶上来（到头则退回最后一项）。这一步不做对，
        删除后播放的就会是别的歌。
        """
        if not (0 <= idx < len(self._items)):
            return False
        del self._items[idx]
        if self._index > idx:
            self._index -= 1
        elif self._index == idx:
            self._index = min(idx, len(self._items) - 1)
        if not self._items:
            self._index = -1
        # 下面的下标整体移位了，随机池里的旧下标不再可信，直接重来一轮
        self._reset_shuffle()
        return True

    # ---------- 模式 ----------
    @property
    def mode(self) -> PlayMode:
        return self._mode

    def set_mode(self, mode: PlayMode):
        if mode is self._mode:
            return
        self._mode = mode
        # 切进/切出随机都重置：否则带着上一个模式的池子，第一首会莫名其妙
        self._reset_shuffle()

    # ---------- 随机内部 ----------
    def _reset_shuffle(self):
        n = len(self._items)
        self._shuffle_bag = list(range(n))
        cur = self._index
        self._shuffle_past = [cur] if 0 <= cur < n else []

    def _shuffle_pick(self, exclude: int | None = None) -> int | None:
        """随机取一首（不修改任何状态）。优先取本轮没唱过的。"""
        n = len(self._items)
        if n == 0:
            return None
        if n == 1:
            return 0
        pool = [i for i in self._shuffle_bag if i != exclude]
        if not pool:
            # 池子空了（刚切到随机 / 上一轮已唱完但还没补）：
            # 退化成全表随机，至少排除"正在播的这首"
            pool = [i for i in range(n) if i != exclude]
        return random.choice(pool)

    def _shuffle_prev(self) -> int | None:
        """沿播放历史回退。历史见底时随便给一首，不返回 None。"""
        n = len(self._items)
        if n == 0:
            return None
        if self._shuffle_past and self._shuffle_past[-1] == self._index:
            self._shuffle_past.pop()
        if self._shuffle_past:
            idx = self._shuffle_past[-1]
            if 0 <= idx < n:
                return idx
        return self._shuffle_pick(exclude=self._index)

    # ---------- 自动决策（ended 触发） ----------
    def next_index(self) -> int | None:
        n = len(self._items)
        if n == 0:
            return None
        if self._mode == PlayMode.SHUFFLE:
            return self._shuffle_pick(exclude=self._index)
        # 还没播过（index == -1，例如刚扫描完列表）时"下一首"就是第一首。
        # 旧写法把 cur 兜底成 0 再加一，会从第二首开始，白白跳过列表开头。
        if not (0 <= self._index < n):
            return 0
        cur = self._index

        if self._mode == PlayMode.SINGLE_LOOP:
            return cur
        if self._mode == PlayMode.LIST_LOOP:
            return (cur + 1) % n
        if cur + 1 < n:
            return cur + 1
        return None

    # ---------- 手动决策（用户点击，单曲循环也切歌） ----------
    def manual_next_index(self) -> int | None:
        n = len(self._items)
        if n == 0:
            return None
        if self._mode == PlayMode.SHUFFLE:
            return self._shuffle_pick(exclude=self._index)
        # 同 next_index()：列表刚加载、还没选过歌时，下一首应该落到第 0 项
        if not (0 <= self._index < n):
            return 0
        cur = self._index
        if self._mode == PlayMode.SEQUENTIAL and cur + 1 >= n:
            return None
        return (cur + 1) % n

    def manual_prev_index(self) -> int | None:
        n = len(self._items)
        if n == 0:
            return None
        if self._mode == PlayMode.SHUFFLE:
            return self._shuffle_prev()
        cur = self._index if 0 <= self._index < n else 0
        if self._mode == PlayMode.SEQUENTIAL and cur <= 0:
            return None          # 与 next 的边界对称
        return (cur - 1) % n
