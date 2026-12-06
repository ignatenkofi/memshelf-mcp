"""The suite does not inherit the caller's memshelf configuration.

The docs offer ``MEMSHELF_CHECKOUT`` to point doctor at a checkout and
``MEMSHELF_SHELF_PATH`` to give the CLI and the server a shelf. With both
exported, ``pytest`` on a developer's machine failed in doctor-backed tests
that CI, which exports neither, passed: doctor judged the code under test
against the exported checkout and reported ``served-code-differs``.
``conftest._hermetic_memshelf_environment`` drops every ``MEMSHELF_*``
variable but the suite's own opt-in switches.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from conftest import is_test_switch

from memshelf_mcp import instances

REPO = Path(__file__).resolve().parents[1]
PACKAGE = REPO / "src" / "memshelf_mcp"

#: Doctor-backed; failed on main with MEMSHELF_CHECKOUT naming another checkout.
SENSITIVE = "tests/test_resolve.py::test_no_conflict_degrades_to_rebuild"


def test_no_memshelf_configuration_reaches_a_test():
    leaked = sorted(
        name
        for name in os.environ
        if name.startswith("MEMSHELF_")
        and not is_test_switch(name)
        and name != instances.STATE_DIR_ENV
    )
    assert leaked == []


def test_opt_in_switches_pass_through():
    # Read inside tests (MEMSHELF_CONFORMANCE) or at collection
    # (MEMSHELF_TEST_REAL_MODEL); dropping them would turn the opt-in runs
    # into silent skips.
    assert is_test_switch("MEMSHELF_CONFORMANCE")
    assert is_test_switch("MEMSHELF_TEST_REAL_MODEL")
    assert not is_test_switch("MEMSHELF_CHECKOUT")
    assert not is_test_switch("MEMSHELF_SHELF_PATH")


def test_an_exported_checkout_does_not_reach_the_suite(tmp_path):
    other = tmp_path / "other" / "memshelf_mcp"
    shutil.copytree(PACKAGE, other, ignore=shutil.ignore_patterns("__pycache__"))
    init = other / "__init__.py"
    init.write_text(init.read_text(encoding="utf-8") + "# another checkout\n", encoding="utf-8")
    env = {
        **os.environ,
        "MEMSHELF_CHECKOUT": str(other),
        "MEMSHELF_SHELF_PATH": str(tmp_path / "no-shelf"),
    }
    r = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            "tests/test_hermetic_env.py::test_no_memshelf_configuration_reaches_a_test",
            SENSITIVE,
        ],
        cwd=REPO,
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-2000:]
    assert "2 passed" in r.stdout, r.stdout[-3000:]
