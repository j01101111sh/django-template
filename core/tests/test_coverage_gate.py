"""Tests for the separate coverage minimum of services."""

from pathlib import Path

import pytest

pytest_plugins = ["pytester"]

SERVICE = """
def double(number):
    if number:
        return number * 2
    return 0
"""


@pytest.fixture
def project(
    pytester: pytest.Pytester,
    monkeypatch: pytest.MonkeyPatch,
) -> pytest.Pytester:
    """Create a small project with one service and a test for half of it."""
    pytester.makepyprojecttoml(
        """
        [tool.pytest.ini_options]
        addopts = "-p core.tests.support.coverage_gate -p no:django --cov"
        pythonpath = ["."]
        services_cov_fail_under = "90"
        [tool.coverage.run]
        source = ["app"]
        """,
    )
    services = pytester.mkpydir("app") / "services"
    services.mkdir()
    (services / "__init__.py").touch()
    (services / "double.py").write_text(SERVICE)
    pytester.makepyfile(
        test_double="""
        from app.services.double import double

        def test_a_number():
            assert double(2) == 4
        """,
    )
    monkeypatch.delenv("COVERAGE_FILE", raising=False)
    monkeypatch.setenv("PYTHONPATH", str(Path(__file__).parents[2]))
    return pytester


def test_the_run_fails_below_the_minimum(project: pytest.Pytester) -> None:
    """Every test passes, and the run fails and names the file."""
    result = project.runpytest_subprocess()
    result.stdout.fnmatch_lines(["*double.py*", "FAIL Coverage of services/: 75.00%*"])
    assert result.ret == pytest.ExitCode.TESTS_FAILED


def test_the_run_passes_at_the_minimum(project: pytest.Pytester) -> None:
    """It says what was measured."""
    result = project.runpytest_subprocess("-o", "services_cov_fail_under=75")
    result.stdout.fnmatch_lines(["Coverage of services/: 75.00%, required 75%"])
    assert result.ret == pytest.ExitCode.OK


@pytest.mark.parametrize("option", ["--no-cov", "--collect-only"])
def test_a_run_without_coverage_is_not_checked(
    project: pytest.Pytester,
    option: str,
) -> None:
    """Running a few tests while working on them stays possible."""
    result = project.runpytest_subprocess(option)
    result.stdout.no_fnmatch_line("*Coverage of services/*")
    assert result.ret == pytest.ExitCode.OK


def test_a_project_without_services_is_not_checked(project: pytest.Pytester) -> None:
    """There is nothing to hold to the minimum yet."""
    project.makepyfile(test_double="def test_nothing():\n    pass\n")
    project.makepyprojecttoml(
        """
        [tool.pytest.ini_options]
        addopts = "-p core.tests.support.coverage_gate -p no:django --cov"
        [tool.coverage.run]
        source = ["app"]
        omit = ["*/services/*"]
        """,
    )
    result = project.runpytest_subprocess()
    result.stdout.no_fnmatch_line("*Coverage of services/*")
    assert result.ret == pytest.ExitCode.OK
