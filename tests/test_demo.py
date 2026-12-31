"""The demo is a claim about the system, so it is run as a test (offline) and must not touch the repository's memory."""
import os
import runpy
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_the_demo_runs_offline_and_shows_its_limits():
    before = os.path.exists(os.path.join(ROOT, "fanus_state.json"))
    run = subprocess.run([sys.executable, "scripts/demo_v0.py", "--offline"], cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert run.returncode == 0, run.stdout + run.stderr
    for expected in ("declared source Nature; unverified", "still unchecked", "NOT RUN: scene 2 (sources); scene 3 (model reply)", "BROKEN", "LEGACY_RECHAINED",
                     "[ok] known limit still holds: the forged text is used", "every check that ran was as expected", "NOT PREVENTED", "IDENTICAL", "EXTENDED_UNATTESTED", "UNDECIDABLE", "DIVERGED", "proves neither identity nor truth"):
        assert expected in run.stdout, expected
    assert os.path.exists(os.path.join(ROOT, "fanus_state.json")) == before


@pytest.mark.parametrize("items, expected, absent", [
    ([], "no result available", "RETRIEVED, NOT ASSESSED"),
    ([{"source": "crossref", "title": "A title", "url": ""}], "(this source returned no URL)", "no result available")])
def test_scene_two_says_only_what_happened(monkeypatch, tmp_path, capsys, items, expected, absent):
    from fanus.adapters.knowledge_gateway import KnowledgeGateway
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(KnowledgeGateway, "quick_search", lambda self, query: {"items": items})
    demo = runpy.run_path(os.path.join(ROOT, "scripts", "demo_v0.py"), run_name="demo_under_test")
    demo["scene_2"].__globals__["OFFLINE"] = False
    demo["scene_2"]()
    out = capsys.readouterr().out
    assert expected in out and absent not in out
