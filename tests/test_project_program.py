"""Recognize uv launchers only when they invoke the interpreter of the verified slot."""

import shlex
from pathlib import Path

import pytest

from devkit.core.project_program import _uses_slot_python


@pytest.mark.parametrize("slot", ["short", "x" * 128, "with spaces", "owner's project", "literal-$HOME"])
def test_slot_python_in_uv_trampoline(slot):
    python = Path("/slots") / slot / "bin/python"
    word = shlex.quote(str(python))
    uv_word = "'" + word + "'" if word == str(python) else word
    lines = ["#!/bin/sh", "'''exec' " + uv_word + ' "$0" "$@"', "' '''"]
    assert _uses_slot_python(lines, python)
    assert _uses_slot_python(["#!" + str(python)], python)
    assert not _uses_slot_python(lines, Path("/wrong/bin/python"))
    assert not _uses_slot_python([lines[0], lines[1] + " | other", lines[2]], python)
