"""隔离演练仅存在服务进程内。一个标签页的练习没有正式读写或模型入口。"""

import secrets
from threading import Lock

from petforge_bridge.battle.run import begin
from petforge_bridge.presenter import present
from petforge_bridge.service import Game


class MemoryStore:
    def __init__(self):
        self._data = {}
        self._lock = Lock()

    def read(self):
        with self._lock:
            return self._data

    def update(self, operation):
        with self._lock:
            self._data = operation(self._data)
            return self._data


class PracticePool:
    MAX_ACTIVE = 6

    def __init__(self):
        self._sessions = {}
        self._lock = Lock()

    def create(self, settings):
        token = secrets.token_hex(16)
        game = Game(MemoryStore())
        p = game.apply(begin, **settings)
        with self._lock:
            # 限制遗留标签页的内存，每个新练习都从空进度开始。
            remaining = list(self._sessions.items())[-(self.MAX_ACTIVE - 1) :]
            self._sessions = {**dict(remaining), token: game}
        return {"practice": token, **present(p)}

    def find(self, token):
        with self._lock:
            if token not in self._sessions:
                raise ValueError("此演练已结束，请重新打开页面")
            return self._sessions[token]

    def leave(self, token):
        with self._lock:
            self._sessions = {k: g for k, g in self._sessions.items() if k != token}

    def perform(self, token, command, perform):
        if command.action in {"configure", "offline", "recover", "practice"} or (
            command.action == "forge" and command.data.get("source") in {"cloud", "external"}
        ):
            raise ValueError("演练仅支持离线操作")
        result, _ = perform(self.find(token), command)
        return {**result, "practice": token}
