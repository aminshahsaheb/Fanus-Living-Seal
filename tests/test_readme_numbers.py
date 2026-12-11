"""The README's counts are checked against the code instead of being kept by hand."""
import ast
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_the_readme_file_and_function_counts_match_the_code():
    files = functions = 0
    for path in (ROOT / "fanus").rglob("*.py"):
        if "__pycache__" in path.parts:
            continue
        files += 1
        functions += sum(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))))
    found = re.search(r"(\d+) Python files and (\d+) functions in `fanus/`", (ROOT / "README.md").read_text(encoding="utf-8"))
    assert found and (int(found.group(1)), int(found.group(2))) == (files, functions)
