import numpy as np
import pytest
from mimvox_engine import marknumber


def test_any_two_numbers_differ_in_at_least_five_bits():
    codes = marknumber.codes()
    assert len(codes) == marknumber.COUNT
    assert np.bitwise_count(codes[1:] ^ codes[0]).min() == 5  # a linear code: the lightest word is the distance


@pytest.mark.parametrize("number", [0, 1, 427193, marknumber.COUNT - 1])
def test_two_wrong_bits_still_read_the_number(number):
    scores = marknumber.signs(number)
    assert marknumber.agreement(scores).max() == marknumber.agreement(scores)[number] == marknumber.BITS
    scores[[3, 21]] *= -1
    assert marknumber.agreement(scores).argmax() == number


def test_number_zero_is_not_flat():
    assert 10 <= (marknumber.signs(0) > 0).sum() <= 20


@pytest.mark.parametrize("number", [-1, marknumber.COUNT])
def test_a_number_outside_the_range_is_refused(number):
    with pytest.raises(ValueError, match="licence number"):
        marknumber.signs(number)
