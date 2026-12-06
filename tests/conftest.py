"""Shared fixtures.

The suite runs without the caller's memshelf configuration. memshelf reads it
from ``MEMSHELF_*`` variables, and the docs offer two that a developer is
likely to keep exported: ``MEMSHELF_CHECKOUT`` for doctor and
``MEMSHELF_SHELF_PATH`` for the CLI and the server. Inherited by the suite,
they changed what the code under test did. With ``MEMSHELF_CHECKOUT`` naming
another checkout, doctor judged the code under test against it, and every
doctor-backed test saw ``served-code-differs``. A test that needs one of these
variables sets it with ``monkeypatch``. Only the switches that opt in to extra
tests pass through.

The instance registry (#115) writes a small record per process. Without this
fixture every test that builds a shelf-scoped input would leave one in the
real state directory of whoever ran the suite.

The served-code caches (#125, #158) are per process too: a hash computed by
one test must not stand in for the fixture of the next, and an opt-out left in
the environment must not silence a test that expects the warning.

`venv_consumer` builds a consumer the way installers leave one (#215).
"""

from __future__ import annotations

import os
import subprocess
import venv
from pathlib import Path

import pytest

from memshelf_mcp import instances, served

#: Opt-in switches of the suite itself, not configuration of the code under test.
TEST_SWITCHES = frozenset({"MEMSHELF_CONFORMANCE"})
TEST_SWITCH_PREFIX = "MEMSHELF_TEST_"


def is_test_switch(name: str) -> bool:
    return name in TEST_SWITCHES or name.startswith(TEST_SWITCH_PREFIX)


@pytest.fixture(autouse=True)
def _hermetic_memshelf_environment(monkeypatch):
    for name in [n for n in os.environ if n.startswith("MEMSHELF_") and not is_test_switch(n)]:
        monkeypatch.delenv(name)


@pytest.fixture(autouse=True)
def _isolated_instance_registry(_hermetic_memshelf_environment, tmp_path_factory, monkeypatch):
    monkeypatch.setenv(instances.STATE_DIR_ENV, str(tmp_path_factory.mktemp("memshelf-state")))
    instances._reset_for_tests()
    yield
    instances._reset_for_tests()


@pytest.fixture(autouse=True)
def _fresh_served_code_caches(_hermetic_memshelf_environment):
    served._reset_for_tests()
    yield
    served._reset_for_tests()


@pytest.fixture
def venv_consumer():
    """Make a consumer as pipx and Claude Desktop leave one: a real venv.

    The venv sees the package through a `.pth` in its own site-packages, as an
    installed or editable package is seen, and not through `PYTHONPATH`. The
    earlier fake, a shell wrapper that set `PYTHONPATH` itself, overrode the
    one the probe inherited from its caller, and so hid #215: the probe read
    the caller's checkout and called a stale consumer fresh.

    Returns `make(venv_dir, package_parent) -> path of the venv's python`.
    """

    def make(venv_dir: Path, package_parent: Path) -> Path:
        venv.EnvBuilder(with_pip=False, symlinks=os.name != "nt").create(venv_dir)
        python = venv_dir / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        purelib = subprocess.run(
            [str(python), "-I", "-c", "import sysconfig; print(sysconfig.get_path('purelib'))"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        (Path(purelib) / "_consumer.pth").write_text(f"{package_parent}\n", encoding="utf-8")
        return python

    return make
