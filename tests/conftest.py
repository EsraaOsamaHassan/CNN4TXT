import os
import runpy
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]


def run_script(script, argv=(), cwd=None, monkeypatch=None, env=None):
    """Execute a repo script as __main__ and return its exit code (0 if it ran to completion)."""
    script_path = REPO_ROOT / script
    old_cwd = Path.cwd()
    old_argv = sys.argv
    old_env = dict(os.environ)
    sys.argv = [str(script_path), *[str(a) for a in argv]]
    if env:
        os.environ.update({k: str(v) for k, v in env.items()})
    if cwd is not None:
        os.chdir(cwd)
    try:
        runpy.run_path(str(script_path), run_name="__main__")
        return 0
    except SystemExit as exc:
        return 0 if exc.code is None else exc.code
    finally:
        os.chdir(old_cwd)
        sys.argv = old_argv
        os.environ.clear()
        os.environ.update(old_env)


@pytest.fixture
def script_runner():
    return run_script


@pytest.fixture
def rsa_keypair(tmp_path):
    """Generate a key pair using the repo's own generateKeys script."""
    key_dir = tmp_path / "keys"
    key_dir.mkdir()
    run_script("encryption/generateKeys.py", cwd=key_dir)
    return key_dir / "private_key.pem", key_dir / "public_key.pem"
