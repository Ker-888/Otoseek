# -*- coding: utf-8 -*-
"""点击即定位的滑块。

QSlider 默认点凹槽只走一格 ``pageStep``（默认 10），而主进度条的量程是整首
曲子的毫秒数 —— 于是"点进度条"实际只跳 10ms，看起来像点了没反应。
这里把按下位置先换算成数值，再交给父类继续处理：滑块此时已经挪到光标
下方，父类会把这次按下当成"抓住了把手"，后续拖动照常有效。
"""
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QSlider, QStyle


class JumpSlider(QSlider):
    """水平滑块：按下（含点击凹槽）直接跳到对应位置。"""

    def mousePressEvent(self, ev):
        if ev.button() == Qt.LeftButton and self.maximum() > self.minimum():
            # 量程退化成 0 时（未加载/无时长）没有可跳的位置，保持原行为
            self.setValue(QStyle.sliderValueFromPosition(
                self.minimum(), self.maximum(), ev.pos().x(), self.width()))
        super().mousePressEvent(ev)
