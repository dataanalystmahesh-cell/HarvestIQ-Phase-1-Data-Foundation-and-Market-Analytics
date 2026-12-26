import importlib
import sys

import pytest


def test_python_version():
    assert sys.version_info >= (3, 11)


@pytest.mark.parametrize("name", ["duckdb", "pandas", "pyarrow", "pandera", "streamlit"])
def test_package_installed(name):
    importlib.import_module(name)
