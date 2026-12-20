"""Private directories for test state. Never fall back to the player's save."""

from pathlib import Path
from tempfile import TemporaryDirectory

import pytest


@pytest.fixture(autouse=True)
def isolated_data(monkeypatch):
    base = Path(__file__).resolve().parents[1] / "data" / "isolated-test"
    if base.resolve() != base:
        pytest.fail("测试目录不能指向工作区外部")
    base.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=base) as directory:
        monkeypatch.setenv("PETFORGE_DATA", directory)
        monkeypatch.delenv("PETFORGE_CLOUD_KEY", raising=False)
        yield Path(directory)
