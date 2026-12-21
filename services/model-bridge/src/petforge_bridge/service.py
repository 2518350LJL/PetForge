"""本机服务的单一事务入口。请求重放只读取现状。"""

import hashlib
import json
from collections.abc import Callable

from pydantic import TypeAdapter, ValidationError

from petforge_bridge.schema.models import Key
from petforge_bridge.schema.profile import Profile
from petforge_bridge.storage.json_store import CorruptSave, JsonStore

_RECEIPT = TypeAdapter(Key)


def fingerprint(operation, args, kwargs):
    payload = json.dumps(
        [operation.__name__, args, kwargs],
        sort_keys=True,
        default=lambda item: item.model_dump(mode="json"),
    )
    return hashlib.sha256(payload.encode()).hexdigest()


def decode(data: dict) -> Profile:
    try:
        return Profile.model_validate(data)
    except ValidationError as exc:
        raise CorruptSave("档案内容与当前版本不兼容，已保留原件。") from exc


class Game:
    def __init__(self, store: JsonStore | None = None):
        self.store = store or JsonStore()

    def read(self) -> Profile:
        return decode(self.store.read())

    def apply(self, operation: Callable, *args, **kwargs) -> Profile:
        return self.submit(operation, *args, **kwargs)[0]

    def submit(
        self,
        operation: Callable,
        *args,
        receipt: str | None = None,
        expected: int | None = None,
        **kwargs,
    ) -> tuple[Profile, bool]:
        fresh = False
        key = _RECEIPT.validate_python(receipt) if receipt is not None else None
        digest = fingerprint(operation, args, kwargs) if key else None

        def update(data: dict):
            nonlocal fresh
            profile = decode(data)
            if key and key in profile.receipts:
                if profile.receipts[key] != digest:
                    raise ValueError("重复请求编号对应不同操作，已拒绝")
                return data
            if expected is not None and expected != profile.revision:
                raise ValueError("当前状态已过期，请刷新查看")
            result = operation(profile, *args, **kwargs)
            if result == profile and not key:
                return data
            receipts = {**result.receipts, key: digest} if key else result.receipts
            revision = profile.revision + 1
            fresh = True
            output = result.model_copy(update={"revision": revision, "receipts": receipts})
            payload = output.model_dump(mode="json", warnings="error")
            decode(payload)
            return payload

        stored = self.store.update(update)
        return decode(stored), fresh
