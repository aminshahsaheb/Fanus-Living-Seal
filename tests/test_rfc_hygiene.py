"""F-74: the project's own rule (rfcs/README.md: RFC-XXXX, a sequential four-digit number) is checked, not only written down."""
import ast
import collections
import importlib.util
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
RFC_DIR = ROOT / "rfcs"
_spec = importlib.util.spec_from_file_location("rfc_index", ROOT / "scripts" / "rfc_index.py")
rfc_index = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rfc_index)


def documents():
    return [p for p in sorted(RFC_DIR.glob("*.md")) if p.name not in ("README.md", "INDEX.md")]


def test_no_file_uses_the_rfc_prefix_naming():
    assert not list(RFC_DIR.glob("RFC-*.md"))


def test_every_rfc_file_follows_the_number_and_slug_pattern():
    assert [p.name for p in documents() if not rfc_index.NAME.match(p.name)] == []


def test_each_number_has_exactly_one_base_document_and_revisions_share_its_slug():
    by_number = collections.defaultdict(list)
    for path in documents():
        number, slug, version = rfc_index.NAME.match(path.name).group(1, 2, 4)
        by_number[number].append((slug, version))
    for number, entries in by_number.items():
        bases = [slug for slug, version in entries if version is None]
        assert len(bases) == 1, f"RFC-{number} has {len(bases)} base documents: {entries}"
        assert all(slug == bases[0] for slug, _ in entries), f"RFC-{number}: a revision has a different slug"


def test_numbers_are_contiguous_from_0001():
    numbers = sorted({int(rfc_index.NAME.match(p.name).group(1)) for p in documents()})
    assert numbers == list(range(1, numbers[-1] + 1)), f"missing: {sorted(set(range(1, numbers[-1] + 1)) - set(numbers))}"


def test_the_index_is_current():
    assert (RFC_DIR / "INDEX.md").read_text(encoding="utf-8") == rfc_index.render()


def test_every_rfc_file_the_readme_links_exists():
    links = re.findall(r"rfcs/(\d{4}-[\w.-]+\.md)", (ROOT / "README.md").read_text(encoding="utf-8"))
    assert links and [name for name in links if not (RFC_DIR / name).exists()] == []


def test_the_readme_does_not_call_the_process_document_an_index():
    assert "the index is `rfcs/README.md`" not in (ROOT / "README.md").read_text(encoding="utf-8")


def test_the_renumbered_hayrat_rfc_says_what_it_used_to_be():
    text = (RFC_DIR / "0029-hayrat-cognitive-layer.md").read_text(encoding="utf-8")
    assert text.startswith("# RFC-0029") and "RFC-0015" in text


def test_the_replay_file_says_it_is_a_copy_of_source_code():
    first = next(line for line in (RFC_DIR / "0015-event-replay.md").read_text(encoding="utf-8").splitlines() if line.strip())
    assert "copy of the source" in first


def test_the_witness_auditor_rfc_keeps_the_docstring_verbatim():
    module = ast.parse((ROOT / "fanus" / "cognitive" / "witness_auditor.py").read_text(encoding="utf-8"))
    docstring = [line.strip() for line in ast.get_docstring(module).splitlines() if line.strip()]
    text = (RFC_DIR / "0016-witness-auditor.md").read_text(encoding="utf-8")
    assert docstring and all(line in text for line in docstring)
