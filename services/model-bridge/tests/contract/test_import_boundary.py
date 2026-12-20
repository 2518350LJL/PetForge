import ast
from pathlib import Path

import petforge_bridge


def test_battle_and_progress_have_no_model_http_or_compiler_dependencies():
    root = Path(petforge_bridge.__file__).parent
    for sub in ("battle", "meta", "schema"):
        files = [p for p in (root / sub).rglob("*.py") if p.name != "__init__.py"]
        assert files
        for file in files:
            for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Import):
                    names = [i.name for i in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [node.module or ""]
                    names.extend(i.name for i in node.names)
                else:
                    continue
                for name in names:
                    assert not set(name.split(".")) & {
                        "llm",
                        "httpx",
                        "requests",
                        "http",
                        "compiler",
                        "urllib",
                        "mcp",
                        "mcp_server",
                    }, (file, name)
