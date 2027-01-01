import pathlib

# Check imports to ensure packages are installed before running tests
import pypackage  # noqa: F401
import pytest

ROOT_PATH = pathlib.Path(__file__).parent
PROJECT_PATH = ROOT_PATH.joinpath("example-project")
PACKAGE_PATH = PROJECT_PATH.joinpath("src", "pypackage")

IMPORT_MODES = ["append", "prepend", "importlib"]


def get_module(basename: str, suffix=".pyx") -> pathlib.Path:
    return PACKAGE_PATH.joinpath(basename + suffix)


def run_pytest(
    pytester: pytest.Pytester, module: pathlib.Path, import_mode
) -> pytest.RunResult:
    return pytester.runpytest(
        "-vv",
        "--doctest-modules",
        "--doctest-cython",
        "--import-mode",
        import_mode,
        str(module),
    )


def test_importlib_package(pytester):
    # Use a fresh interpreter so the import of pypackage above cannot hide
    # the source __init__.py shadowing a non-editable install.
    result = pytester.runpytest_subprocess(
        "--import-mode=importlib",
        "--doctest-modules",
        "--doctest-cython",
        str(PACKAGE_PATH),
    )
    result.assert_outcomes(passed=8, failed=1)
    result.stdout.fnmatch_lines(["*Eggs.failing_test*"])


def test_importlib_requires_an_extension(pytester, monkeypatch):
    monkeypatch.syspath_prepend(pytester.path)
    pytester.makepyfile(unbuilt_module="raise AssertionError('wrong module')")
    source = pytester.makefile(".pyx", unbuilt_module="")
    result = pytester.runpytest(
        "--import-mode=importlib",
        "--doctest-cython",
        str(source),
    )
    result.assert_outcomes(errors=1)
    result.stdout.fnmatch_lines(["*No compiled extension*unbuilt_module*"])


def test_importlib_ignore_missing_extension(pytester):
    source = pytester.makefile(".pyx", missing_cython_extension="")
    result = pytester.runpytest(
        "--import-mode=importlib",
        "--doctest-cython",
        "--doctest-ignore-import-errors",
        str(source),
    )
    result.assert_outcomes(skipped=1)


@pytest.mark.parametrize("import_mode", IMPORT_MODES)
def test_cython_ext_module(pytester, import_mode):
    module = get_module("cython_ext_module")
    assert module.exists()

    result = run_pytest(pytester, module, import_mode)
    result.stdout.fnmatch_lines(
        [
            "*Eggs.__init__*PASSED*",
            "*Eggs.blarg*PASSED*",
            "*Eggs.failing_test*FAILED*",
            "*Eggs.fubar*PASSED*",
            "*",
            "*FAILURES*",
            "*pypackage.cython_ext_module.Eggs.failing_test*",
            "078*",
            "079         >>> eggs = Eggs(1, 1)*",
            "080         >>> eggs.failing_test()*",
            "Expected:*",
            "    False*",
            "Got:*",
            "    True*",
        ]
    )
    assert result.ret == 1


@pytest.mark.parametrize("import_mode", IMPORT_MODES)
def test_wrap_c_ext_module(pytester, import_mode):
    module = get_module("wrap_c_ext_module")
    assert module.exists()

    result = run_pytest(pytester, module, import_mode)
    result.stdout.fnmatch_lines(
        [
            "*sqr*PASSED*",
        ]
    )
    assert result.ret == 0


@pytest.mark.parametrize("import_mode", IMPORT_MODES)
def test_wrap_cpp_ext_module(pytester, import_mode):
    module = get_module("wrap_cpp_ext_module")
    assert module.exists()

    result = run_pytest(pytester, module, import_mode)
    result.stdout.fnmatch_lines(
        [
            "*sqr*PASSED*",
        ]
    )
    assert result.ret == 0


@pytest.mark.parametrize("import_mode", IMPORT_MODES)
def test_pure_py_module(pytester, import_mode):
    module = get_module("pure_py_module", suffix=".py")
    assert module.exists()

    result = run_pytest(pytester, module, import_mode)
    result.stdout.fnmatch_lines(
        [
            "*Eggs.__init__*PASSED*",
            "*Eggs.foo*PASSED*",
            "*foo*PASSED*",
        ]
    )
    assert result.ret == 0
