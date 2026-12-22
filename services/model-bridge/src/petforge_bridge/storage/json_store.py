"""单档写入先落临时文件，再在同一目录原子替换。快照只用于显式恢复。"""

import hashlib
import json
import os
import threading
import time
import warnings
from collections.abc import Callable
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[3]
_GATE = threading.Lock()


class CorruptSave(Exception):
    """读取失败时保留原档，由玩家决定是否恢复镜像。"""


def _encode(state: dict) -> bytes:
    body = json.dumps(state, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(body).hexdigest().encode() + b"\n" + body


def _load(file: Path) -> dict:
    try:
        checksum, _, body = file.read_bytes().partition(b"\n")
        if hashlib.sha256(body).hexdigest().encode() != checksum:
            raise ValueError
        state = json.loads(body)
        if not isinstance(state, dict):
            raise TypeError("档案必须是对象")
        return state
    except (TypeError, ValueError, OSError, RecursionError) as exc:
        raise CorruptSave("档案校验失败，原件保留。可尝试从最近的镜像恢复。") from exc


def _replace(source: Path, destination: Path):
    # Windows 可能短时拒绝覆盖。只重试发布同一个已校验副本，不能再次运行交易。
    for delay in (0.015, 0.04, 0.10, 0.20):
        try:
            return source.replace(destination)
        except PermissionError as exc:
            if getattr(exc, "winerror", None) not in {5, 32, 33}:
                raise
            time.sleep(delay)
    return source.replace(destination)


def _atomic(dest: Path, data: bytes):
    with NamedTemporaryFile(dir=dest.parent, prefix=".save-", delete=False) as temp:
        pending = Path(temp.name)
        try:
            temp.write(data)
            temp.flush()
            os.fsync(temp.fileno())
        except OSError:
            temp.close()
            pending.unlink(missing_ok=True)
            raise
    try:
        _replace(pending, dest)
    finally:
        pending.unlink(missing_ok=True)


@contextmanager
def _exclusive(folder: Path):
    # MCP 和 Web 可以是两个进程。锁住读取、复查、写入整个过程。
    with _GATE, (folder / "profile.lock").open("a+b") as handle:
        if os.name == "nt":
            import msvcrt

            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        yield  # 退出上下文关闭句柄，操作系统释放锁。


class JsonStore:
    def __init__(self, directory: Path | None = None):
        folder = directory or Path(os.environ.get("PETFORGE_DATA", ROOT / "data" / "player"))
        folder.mkdir(parents=True, exist_ok=True)
        self.path = folder / "profile.save"
        self.backup = folder / "mirror.save"
        self.pending = folder / "pending.save"

    def _current(self) -> dict:
        if self.path.exists():
            return _load(self.path)
        if self.backup.exists() or self.pending.exists():
            raise CorruptSave("缺少主档，已保留镜像。请先恢复。")
        return {}

    def read(self) -> dict:
        with _exclusive(self.path.parent):
            return self._current()

    def update(self, transform: Callable[[dict], dict]) -> dict:
        with _exclusive(self.path.parent):
            previous = self._current()
            data = transform(previous)
            if data == previous:
                return previous
            encoded = _encode(data)
            # 镜像在提交前备好。若主档损坏且上次提交被打断，绝不拿旧镜像复活已扣资产。
            _atomic(self.pending, encoded)
            try:
                _atomic(self.path, encoded)
            except OSError:
                if not self.path.exists() and not self.backup.exists():
                    self.pending.unlink(missing_ok=True)
                raise
            try:
                _replace(self.pending, self.backup)
            except OSError:
                # 主档提交已完成，此处不重复执行扣费或判奖。
                warnings.warn("主档已保存，镜像写入失败。", RuntimeWarning, stacklevel=2)
            return data

    def recover(self) -> dict:
        with _exclusive(self.path.parent):
            try:
                self._current()
            except CorruptSave:
                if self.pending.exists():
                    raise CorruptSave("上次保存中断，不能确认镜像版本。已保留所有副本。") from None
                data = _load(self.backup)
                if self.path.exists():
                    _atomic(
                        self.path.with_name(f"damaged-{uuid4().hex}.save"), self.path.read_bytes()
                    )
                _atomic(self.path, _encode(data))
                return data
            raise CorruptSave("主档正常，无需恢复。")
