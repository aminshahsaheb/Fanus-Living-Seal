"""A3 (F-68): dependencies are bounded, the image does not run as root, and CI no longer pretends to deploy."""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def requirement_lines(text):
    return [line.strip() for line in text.splitlines() if line.strip() and not line.strip().startswith(("#", "-r"))]


def normalise(requirement):
    """(package name, specifier) with the extras removed: fastapi[standard]>=0.1,<1 -> ('fastapi', '>=0.1,<1')."""
    match = re.match(r"^([A-Za-z0-9_.-]+)(\[[^\]]*\])?\s*(.*)$", requirement)
    return match.group(1).lower().replace("_", "-"), match.group(3).replace(" ", "")


def pyproject_dependencies():
    block = re.search(r"(?ms)^dependencies\s*=\s*\[\n(.*?)\n\]", read("pyproject.toml")).group(1)      # the closing bracket is alone on its line: fastapi[standard] has one too
    return [line.strip().strip(",").strip('"') for line in block.splitlines() if line.strip()]


def test_every_runtime_dependency_has_a_lower_and_an_upper_bound():
    lines = requirement_lines(read("requirements.txt"))
    assert len(lines) >= 12
    unbounded = [line for line in lines if not (re.search(r">=\s*\d", line) and re.search(r"<\s*\d", line))]
    assert unbounded == []


def test_requirements_and_pyproject_list_the_same_packages_with_the_same_bounds():
    requirements = dict(normalise(line) for line in requirement_lines(read("requirements.txt")))
    pyproject = dict(normalise(line) for line in pyproject_dependencies())
    assert requirements == pyproject


def test_pytest_lives_in_the_dev_requirements_only():
    assert "pytest" not in read("requirements.txt").lower()
    dev = read("requirements-dev.txt")
    assert re.search(r"(?m)^-r requirements\.txt\s*$", dev) and re.search(r"(?m)^pytest>=\d.*<\d", dev)


def test_the_image_does_not_run_as_root_and_has_a_health_check():
    dockerfile = read("Dockerfile")
    users = re.findall(r"(?m)^USER\s+(\S+)", dockerfile)
    assert users and users[-1] not in ("root", "0")
    assert re.search(r"(?m)^HEALTHCHECK\b", dockerfile) and "/status" in dockerfile
    assert re.search(r"(?m)^FROM python:\d+\.\d+", dockerfile) and ":latest" not in dockerfile


def test_ci_installs_the_dev_requirements_and_no_longer_pretends_to_deploy():
    ci = read(".github/workflows/ci.yml")
    assert "requirements-dev.txt" in ci and "3.13" in ci
    assert "Railway" not in ci and not re.search(r"(?m)^  deploy:", ci)


def test_the_readme_describes_how_the_tests_and_the_settings_really_work():
    readme = read("README.md")
    assert "need network access" not in readme
    assert "requirements-dev.txt" in readme and "FANUS_CORS_ORIGINS" in readme


def test_the_failures_directory_says_how_it_differs_from_the_protocol_directory():
    text = read("failures/README.md")
    assert "failure/KNOWN_FAILURES.md" in text


def test_pyproject_is_valid_toml_and_lists_the_dev_extra():
    """A regex edit once cut the dependency list in half and left a file that pytest itself refused to read."""
    import pytest
    tomllib = pytest.importorskip("tomllib")
    parsed = tomllib.loads(read("pyproject.toml"))
    assert len(parsed["project"]["dependencies"]) == 12 and parsed["project"]["optional-dependencies"]["dev"]
