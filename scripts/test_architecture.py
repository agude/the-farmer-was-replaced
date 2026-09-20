#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Enforce the final Save0 module graph and Run-button boundaries."""

from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SAVE_DIRECTORY = ROOT / "Save0"
SCRIPTS_DIRECTORY = ROOT / "scripts"
EXPECTED_FILES = {
    "Save0/field.py",
    "Save0/farming.py",
    "Save0/goals.py",
    "Save0/reset_progression.py",
    "Save0/run_farm.py",
    "Save0/run_goal.py",
    "Save0/run_reset.py",
}
PRODUCTION_MODULES = {
    "field",
    "farming",
    "goals",
    "reset_progression",
    "run_farm",
    "run_goal",
    "run_reset",
}
ALLOWED_DEPENDENCIES = {
    "field": set(),
    "farming": {"field"},
    "goals": {"field", "farming"},
    "reset_progression": {"field", "farming", "goals"},
    "run_farm": {"farming"},
    "run_goal": {"goals"},
    "run_reset": set(),
}
IMPORT_TIME_EXECUTION = {"reset_progression", "run_farm", "run_goal", "run_reset"}


def tracked_python_files() -> set[str]:
    result = subprocess.run(
        ["git", "ls-files", "--", "Save0"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return {path for path in result.stdout.splitlines() if path.endswith(".py")}


def filesystem_python_files() -> set[str]:
    return {
        str(path.relative_to(ROOT))
        for path in SAVE_DIRECTORY.rglob("*.py")
        if path.name != "__builtins__.py"
    }


def parse_production_module(module_name: str) -> ast.Module:
    return ast.parse((SAVE_DIRECTORY / (module_name + ".py")).read_text())


def imported_modules(tree: ast.AST) -> set[str]:
    modules = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                raise AssertionError("relative imports are not allowed")
            if node.module:
                modules.add(node.module.split(".")[0])
    return modules


def project_module_exists(module_name: str) -> bool:
    return any(
        (directory / (module_name + ".py")).is_file()
        or (directory / module_name / "__init__.py").is_file()
        for directory in (SAVE_DIRECTORY, SCRIPTS_DIRECTORY)
    )


def assert_repository_imports_resolve() -> None:
    known_stdlib = sys.stdlib_module_names
    for path in (SAVE_DIRECTORY, SCRIPTS_DIRECTORY):
        for source_path in path.rglob("*.py"):
            tree = ast.parse(source_path.read_text())
            for module_name in imported_modules(tree):
                if module_name in known_stdlib or project_module_exists(module_name):
                    continue
                raise AssertionError(f"{source_path} imports missing module {module_name}")


def assert_inventory(files: set[str]) -> None:
    if files != EXPECTED_FILES:
        raise AssertionError(f"Save0 Python inventory changed: {sorted(files)}")


def assert_dependency_direction(module_name: str, tree: ast.Module) -> None:
    imports = imported_modules(tree) & PRODUCTION_MODULES
    allowed = ALLOWED_DEPENDENCIES[module_name]
    if imports != allowed:
        raise AssertionError(f"{module_name} imports {sorted(imports)}, expected {sorted(allowed)}")


def assert_import_time_boundary(module_name: str, tree: ast.Module) -> None:
    if module_name in IMPORT_TIME_EXECUTION:
        return

    for statement in tree.body:
        if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        if any(isinstance(node, ast.Call) for node in ast.walk(statement)):
            raise AssertionError(f"{module_name} performs work at import time")


def test_final_inventory() -> None:
    assert_inventory(tracked_python_files())
    assert_inventory(filesystem_python_files())


def test_dependency_direction_and_import_safety() -> None:
    for module_name in PRODUCTION_MODULES:
        tree = parse_production_module(module_name)
        assert_dependency_direction(module_name, tree)
        assert_import_time_boundary(module_name, tree)


def test_repository_imports_resolve_without_deleted_modules() -> None:
    assert_repository_imports_resolve()


def test_architecture_rules_reject_invalid_changes() -> None:
    try:
        assert_inventory(EXPECTED_FILES | {"Save0/run_one_off.py"})
    except AssertionError:
        pass
    else:
        raise AssertionError("architecture test accepts an extra one-off runner")

    try:
        assert_dependency_direction("farming", ast.parse("from goals import run_goal"))
    except AssertionError:
        pass
    else:
        raise AssertionError("architecture test accepts an upward import")

    try:
        assert_import_time_boundary("farming", ast.parse("farm()"))
    except AssertionError:
        pass
    else:
        raise AssertionError("architecture test accepts support-module side effects")


def main() -> None:
    test_final_inventory()
    test_dependency_direction_and_import_safety()
    test_repository_imports_resolve_without_deleted_modules()
    test_architecture_rules_reject_invalid_changes()
    print("Passed final inventory, dependency, import-safety, and rejection tests")


if __name__ == "__main__":
    main()
