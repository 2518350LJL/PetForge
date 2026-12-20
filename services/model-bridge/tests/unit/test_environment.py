import os
from pathlib import Path

import petforge_bridge


def test_each_case_starts_in_an_empty_isolated_directory():
    root = Path(petforge_bridge.__file__).resolve().parents[2]
    folder = Path(os.environ.get("PETFORGE_DATA", root / "data")).resolve()
    assert folder.is_relative_to(root / "data" / "isolated-test")
    assert folder.is_dir() and not list(folder.iterdir())
    (folder / "sample.save").write_text("test", encoding="utf-8")
