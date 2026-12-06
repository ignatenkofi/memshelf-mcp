"""Shared fixtures.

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


@pytest.fixture(autouse=True)
def _isolated_instance_registry(tmp_path_factory, monkeypatch):
    monkeypatch.setenv(instances.STATE_DIR_ENV, str(tmp_path_factory.mktemp("memshelf-state")))
    instances._reset_for_tests()
    yield
    instances._reset_for_tests()


@pytest.fixture(autouse=True)
def _fresh_served_code_caches(monkeypatch):
    monkeypatch.delenv(served.WARNING_ENV, raising=False)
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
