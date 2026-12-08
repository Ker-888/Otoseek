# -*- coding: utf-8 -*-
"""
core 层中枢：聚合 store / engine / playlist。
UI 层通过它拿所有依赖，避免全局单例和循环 import。
"""
from config.settings import StoreKeys
from config.store import Store
from core.player_engine import PlayerEngine
from core.playlist import Playlist


class AppContext:
    def __init__(self):
        self.store = Store()
        self.engine = PlayerEngine(
            volume=self.store.load_volume(),
            rate=self.store.load_rate(),
            fade=self.store.load_option(StoreKeys.FADE),
        )
        self.playlist = Playlist(mode=self.store.load_mode())

    def shutdown(self):
        self.store.save_volume(self.engine.volume)
        self.store.save_mode(self.playlist.mode)
        self.store.save_rate(self.engine.rate)
        self.store.sync()
        self.engine.release()