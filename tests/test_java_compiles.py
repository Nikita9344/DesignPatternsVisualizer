"""Compile and run every pattern's Java with a real JDK.

This is what keeps the content honest. Each step shows the complete program as
it stands after that step, so every step (and every fork option) must compile
on its own, warning-free. The final program is then run, and its output must
match ``expected_output`` exactly, which proves the runtime claims the
walkthrough makes.

Marked ``javac`` and skipped when no JDK is on PATH.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from app.engine.java_structure import parse_snapshot
from app.schemas import JavaFile, Pattern
from tests.conftest import every_snapshot

pytestmark = [
    pytest.mark.javac,
    pytest.mark.skipif(shutil.which("javac") is None, reason="no JDK on PATH"),
]


def compile_files(files: list[JavaFile], destination: Path) -> subprocess.CompletedProcess:
    destination.mkdir(parents=True, exist_ok=True)
    paths = []
    for file in files:
        path = destination / file.name
        path.write_text(file.source, encoding="utf-8")
        paths.append(str(path))
    return subprocess.run(
        ["javac", "-Xlint:all", "-d", str(destination), *paths],
        capture_output=True,
        text=True,
        timeout=180,
    )


def test_every_snapshot_compiles_without_warnings(
    patterns: list[Pattern], tmp_path: Path
) -> None:
    problems = []
    seen: set[tuple[tuple[str, str], ...]] = set()
    for pattern in patterns:
        for label, files in every_snapshot(pattern):
            key = tuple((f.name, f.source) for f in files)
            if key in seen:  # steps that change no code share a snapshot
                continue
            seen.add(key)
            result = compile_files(files, tmp_path / f"build-{len(seen)}")
            if result.returncode != 0 or "warning" in result.stderr.lower():
                problems.append(f"{label}:\n{result.stderr}")
    assert not problems, "javac complained:\n\n" + "\n\n".join(problems)


@pytest.mark.skipif(shutil.which("java") is None, reason="no java runtime on PATH")
def test_every_final_program_prints_its_expected_output(
    patterns: list[Pattern], tmp_path: Path
) -> None:
    for pattern in patterns:
        files = pattern.steps[-1].files
        destination = tmp_path / pattern.id
        assert compile_files(files, destination).returncode == 0, pattern.id
        entry = next(
            info.name
            for info in parse_snapshot({f.name: f.source for f in files})
            if info.has_main
        )
        result = subprocess.run(
            ["java", "-cp", str(destination), entry],
            capture_output=True,
            text=True,
            timeout=180,
        )
        assert result.returncode == 0, f"{pattern.id}: {result.stderr}"
        assert result.stdout == pattern.expected_output, (
            f"{pattern.id} printed:\n{result.stdout!r}\nexpected:\n{pattern.expected_output!r}"
        )
