"""The package says which version it is."""

from importlib.metadata import version

import wordtally


def test_the_package_version_is_the_projects() -> None:
    assert wordtally.__version__ == version("wordtally")
