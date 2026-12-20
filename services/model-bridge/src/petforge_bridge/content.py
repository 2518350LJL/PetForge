"""随源代码分发的只读版本数据，玩家进度永远不写入这里。"""

import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data" / "balance"
WORLD = json.loads((DATA / "world.json").read_text(encoding="utf-8"))
if WORLD["version"] != 1:
    raise RuntimeError("不支持的数值表版本")
