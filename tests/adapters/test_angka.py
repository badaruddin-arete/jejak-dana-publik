import pytest

from jejak_dana.adapters.angka import bulat, desimal


@pytest.mark.parametrize(
    ("nilai", "angka", "harapan"),
    [
        (0.771, 2, "0,77"),
        (0.00513, 4, "0,0051"),
        (12345.678, 1, "12\u2009345,7"),
        (None, 2, "–"),
        (float("inf"), 2, "∞"),
    ],
)
def test_desimal(nilai: float | None, angka: int, harapan: str) -> None:
    assert desimal(nilai, angka) == harapan


@pytest.mark.parametrize(("nilai", "harapan"), [(0, "0"), (999, "999"), (17466, "17.466")])
def test_bulat(nilai: int, harapan: str) -> None:
    assert bulat(nilai) == harapan
