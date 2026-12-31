"""The demo is a claim about the system, so it is run as a test (offline) and must not touch the repository's memory."""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_the_demo_runs_offline_and_shows_its_limits():
    before = os.path.exists(os.path.join(ROOT, "fanus_state.json"))
    run = subprocess.run([sys.executable, "scripts/demo_v0.py", "--offline"], cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert run.returncode == 0, run.stdout + run.stderr
    for expected in ("declared source Nature; unverified", "open gap", "skipped (offline)", "BROKEN", "LEGACY_RECHAINED",
                     "NOT PREVENTED", "IDENTICAL", "EXTENDED_UNATTESTED", "UNDECIDABLE", "DIVERGED", "proves neither identity nor truth"):
        assert expected in run.stdout, expected
    assert os.path.exists(os.path.join(ROOT, "fanus_state.json")) == before
