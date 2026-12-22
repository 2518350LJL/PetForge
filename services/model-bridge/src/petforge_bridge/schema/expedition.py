"""可复现的冒险设置。数字种子兼容原有命令行，文本种子跨进程稳定。"""

import hashlib
import re
import unicodedata
from typing import Literal
from uuid import uuid4

from petforge_bridge.content import EXPEDITIONS

Difficulty = Literal["calm", "normal", "hard", "nightmare"]
LEVELS = EXPEDITIONS["levels"]
FORMAT = EXPEDITIONS["version"]
TAGS = {entry["tag"]: level for level, entry in LEVELS.items()}


def parse(code, level):
    if not isinstance(code, str) or len(code) > 40 or level not in LEVELS:
        raise ValueError("请检查难度与冒险种子")
    value = unicodedata.normalize("NFKC", code).strip()
    if not value.isascii() and not re.fullmatch("[a-zA-Z0-9一-鿿-]+", value):
        raise ValueError("种子只支持中文、英文字母、数字和短横线")
    value = value.upper()
    if re.match(r"^PF[0-9]+-", value):
        parts = value.split("-", 2)
        if len(parts) != 3 or parts[0] != FORMAT or parts[1] not in TAGS:
            raise ValueError("分享码的版本或难度无效")
        level = TAGS[parts[1]]
        value = parts[2]
    if (
        not re.fullmatch(r"[A-Z0-9一-鿿][A-Z0-9一-鿿-]{0,23}", value)
        or value.endswith("-")
        or re.match(r"^PF[0-9]+-", value)
    ):
        raise ValueError("种子限 1～24 个文字或数字，中间可以有短横线")
    if value.isascii() and value.isdecimal():
        seed = int(value)
        if seed > 4294967295:
            raise ValueError("数字种子上限是 4294967295")
        value = str(seed)
    else:
        seed = int.from_bytes(hashlib.sha256(value.encode()).digest()[:4], "big")
    return seed, level, value


def choose(run, seed, level, code):
    level = level or run.difficulty
    if code is not None and code.strip():
        if seed is not None:
            raise ValueError("不能同时指定两种种子")
        return parse(code, level)
    if level not in LEVELS:
        raise ValueError("难度无效")
    if seed is None:
        seed = run.seed if run.uid != "first" else int(uuid4().hex[:8], 16)
    if type(seed) is not int or not 0 <= seed <= 4294967295:
        raise ValueError("数字种子超出范围")
    return seed, level, str(seed)


def share(run):
    return f"{FORMAT}-{LEVELS[run.difficulty]['tag']}-{run.seed_text or run.seed}"


def describe(run):
    return {
        "code": share(run) if run.phase != "ready" else "",
        "difficulty": run.difficulty,
        "previous": run.previous_code,
        "levels": LEVELS,
        "version": FORMAT,
    }
