"""Tests for scripts/check-tests-unchanged.py, run against throwaway git repositories."""

import importlib.util
import subprocess
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "check-tests-unchanged.py"


def load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("check_tests_unchanged", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check = load_script()


def git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
        cwd=repo,
        check=True,
        capture_output=True,
    )


def commit(repo: Path, message: str) -> None:
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A repository on main with one test file in each test folder."""
    (tmp_path / "tests").mkdir()
    (tmp_path / "py" / "tests").mkdir(parents=True)
    (tmp_path / "tests" / "a.test.ts").write_text(
        'it("a", () => { assert(1); });\nit("b", () => { assert(2); });\n'
    )
    (tmp_path / "py" / "tests" / "test_a.py").write_text("def test_a():\n    assert 1\n")
    git(tmp_path, "init", "-q", "-b", "main")
    commit(tmp_path, "base")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def branch(repo: Path, name: str, change: Callable[[Path], None]) -> None:
    """Create a branch from main, apply one change, and commit it."""
    git(repo, "switch", "-q", "-c", name)
    change(repo)
    commit(repo, name)
    git(repo, "switch", "-q", "main")


def test_new_test_file_passes(repo: Path) -> None:
    def add_file(r: Path) -> None:
        (r / "tests" / "new.test.ts").write_text('it("c", () => {});\n')

    branch(repo, "new", add_file)
    git(repo, "switch", "-q", "new")
    assert check.run("main") == 0


def test_added_line_to_existing_file_passes(repo: Path) -> None:
    def add(r: Path) -> None:
        with (r / "tests" / "a.test.ts").open("a") as f:
            f.write('it("d", () => {});\n')

    branch(repo, "add", add)
    git(repo, "switch", "-q", "add")
    assert check.run("main") == 0


def test_edited_existing_line_fails(repo: Path) -> None:
    def edit(r: Path) -> None:
        path = r / "tests" / "a.test.ts"
        path.write_text(path.read_text().replace("assert(2)", "assert(3)"))

    branch(repo, "edit", edit)
    git(repo, "switch", "-q", "edit")
    assert check.run("main") == 1


def test_edited_existing_line_passes_with_label(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def edit(r: Path) -> None:
        path = r / "tests" / "a.test.ts"
        path.write_text(path.read_text().replace("assert(2)", "assert(3)"))

    branch(repo, "edit", edit)
    git(repo, "switch", "-q", "edit")
    monkeypatch.setenv("ALLOW_TEST_CHANGES", "true")
    assert check.run("main") == 0


def test_skip_fails_even_with_label(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def skip(r: Path) -> None:
        path = r / "tests" / "a.test.ts"
        # Written as SKIP and changed at runtime, so this file never contains the
        # literal text the check looks for.
        switched_off = 'it.SKIP("b"'.replace("SKIP", "skip")
        path.write_text(path.read_text().replace('it("b"', switched_off))

    branch(repo, "skip", skip)
    git(repo, "switch", "-q", "skip")
    monkeypatch.setenv("ALLOW_TEST_CHANGES", "true")
    assert check.run("main") == 1


def test_bare_return_fails(repo: Path) -> None:
    def add_return(r: Path) -> None:
        with (r / "py" / "tests" / "test_a.py").open("a") as f:
            f.write("def test_b():\n    return\n")

    branch(repo, "ret", add_return)
    git(repo, "switch", "-q", "ret")
    assert check.run("main") == 1


def test_missing_base_branch_fails(repo: Path) -> None:
    assert check.run("no-such-branch") == 1


def test_main_exits_2_on_wrong_arguments() -> None:
    assert check.main(["check-tests-unchanged.py"]) == 2
