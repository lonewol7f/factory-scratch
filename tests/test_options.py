import argparse

import pytest

from wordtally.options import positive_int


def test_positive_int_accepts_a_number_of_at_least_one() -> None:
    assert positive_int("1") == 1
    assert positive_int("12") == 12


@pytest.mark.parametrize("value", ["0", "-3"])
def test_positive_int_refuses_a_smaller_number(value: str) -> None:
    with pytest.raises(argparse.ArgumentTypeError, match="must be at least 1"):
        positive_int(value)
