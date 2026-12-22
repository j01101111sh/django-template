"""A pytest plugin that fails the run when ``services/`` is not tested enough.

``fail_under`` in ``[tool.coverage.report]`` covers the whole project. The business logic
in ``services/`` has a higher minimum, which coverage.py cannot express. This reads the
data that pytest-cov has just saved. The minimum is ``services_cov_fail_under`` in
``[tool.pytest.ini_options]``.
"""

import io
from collections.abc import Generator

import pytest
from coverage import Coverage
from coverage.exceptions import NoDataError

SERVICES = "*/services/*"


def pytest_addoption(parser: pytest.Parser) -> None:
    """Register the setting."""
    parser.addini(
        "services_cov_fail_under",
        "Lowest coverage of services/, in percent.",
        default="95",
    )


def services_coverage(cov: Coverage) -> tuple[float | None, str]:
    """Return the coverage of ``services/`` in percent, and the report.

    The percentage is ``None`` if nothing there was measured.
    """
    report = io.StringIO()
    try:
        percent = cov.report(include=[SERVICES], file=report, skip_covered=True)
    except NoDataError:
        return None, ""
    return percent, report.getvalue()


def _is_measured(config: pytest.Config) -> bool:
    """Return whether this process has the coverage of the whole run."""
    # An xdist worker has only its own part.
    return (
        not hasattr(config, "workerinput")
        and not config.getoption("no_cov", default=False)
        and not config.getoption("collectonly", default=False)
        and bool(config.getoption("cov_source", default=None))
    )


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtestloop(session: pytest.Session) -> Generator[None, object, object]:
    """Check the coverage once pytest-cov has saved it.

    ``tryfirst`` puts this around pytest-cov's own wrapper, which is then finished.
    """
    result = yield
    config = session.config
    if not _is_measured(config):
        return result
    required = float(str(config.getini("services_cov_fail_under")))
    cov = Coverage(config_file=str(config.rootpath / "pyproject.toml"))
    cov.load()
    percent, report = services_coverage(cov)
    if percent is None:
        return result
    failed = percent < required
    reporter = config.pluginmanager.getplugin("terminalreporter")
    if reporter is not None:
        message = f"Coverage of services/: {percent:.2f}%, required {required:g}%"
        reporter.write(
            f"\n{report}\nFAIL {message}\n" if failed else f"\n{message}\n",
            red=failed,
            green=not failed,
        )
    if failed:
        session.testsfailed += 1
    return result
