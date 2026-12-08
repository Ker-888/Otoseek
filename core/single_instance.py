# -*- coding: utf-8 -*-
"""单实例守卫。

第二个进程只做一件事：把"激活"消息发给已在运行的实例，然后自己退出。
否则两个播放器会同时占用音频设备，音量还会互相打架。

实现用 QtNetwork 的本地套接字（Windows 上就是命名管道）：
- 先尝试连已有服务 → 连上了说明有实例在跑
- 连不上说明是第一个，清理残留名字后监听
"""
from PyQt5.QtCore import QObject, pyqtSignal
from PyQt5.QtNetwork import QLocalServer, QLocalSocket

ACTIVATE = b"activate"


class SingleInstance(QObject):
    activated = pyqtSignal()

    def __init__(self, key: str, parent=None):
        super().__init__(parent)
        self._key = key
        self._server = None

    def try_acquire(self) -> bool:
        """拿到"唯一实例"身份返回 True；False 表示已有实例在跑。"""
        sock = QLocalSocket()
        sock.connectToServer(self._key)
        if sock.waitForConnected(300):
            sock.write(ACTIVATE)
            sock.flush()
            sock.waitForBytesWritten(300)
            sock.disconnectFromServer()
            return False

        # 上次异常退出可能留下同名服务，先清掉再监听
        QLocalServer.removeServer(self._key)
        self._server = QLocalServer(self)
        self._server.newConnection.connect(self._on_new_connection)
        if not self._server.listen(self._key):
            # 监听失败（比如同名管道被别人占着）也别拦着用户启动
            self._server = None
        return True

    def _on_new_connection(self):
        while self._server and self._server.hasPendingConnections():
            conn = self._server.nextPendingConnection()
            if conn is None:
                break
            # 消息内容不重要：能连上就是要激活。读完立刻回收，别堆积套接字。
            conn.readAll()
            conn.deleteLater()
            self.activated.emit()
