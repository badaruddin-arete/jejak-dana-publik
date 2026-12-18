import math

import pytest
from hypothesis import given
from hypothesis import strategies as st

from jejak_dana.core.statistik import peluang_ekor_chi_kuadrat


@pytest.mark.parametrize(
    ("statistik", "derajat_bebas"),
    [
        (3.841458820694124, 1),
        (5.991464547107979, 2),
        (15.507313055865453, 8),
        (16.918977604620448, 9),
    ],
)
def test_nilai_kritis_lima_persen(statistik: float, derajat_bebas: int) -> None:
    assert peluang_ekor_chi_kuadrat(statistik, derajat_bebas) == pytest.approx(0.05, abs=1e-12)


@pytest.mark.parametrize("statistik", [0.5, 2.0, 7.3, 40.0])
def test_derajat_bebas_dua_berbentuk_eksponensial(statistik: float) -> None:
    assert peluang_ekor_chi_kuadrat(statistik, 2) == pytest.approx(math.exp(-statistik / 2))


def test_batas_nol_dan_tak_hingga() -> None:
    assert peluang_ekor_chi_kuadrat(0.0, 8) == 1.0
    assert peluang_ekor_chi_kuadrat(-3.0, 8) == 1.0
    assert peluang_ekor_chi_kuadrat(math.inf, 8) == 0.0


def test_statistik_sangat_besar_tidak_meluap() -> None:
    assert peluang_ekor_chi_kuadrat(1e6, 9) == pytest.approx(0.0, abs=1e-300)


@pytest.mark.parametrize("derajat_bebas", [0, -1])
def test_derajat_bebas_tidak_sah_ditolak(derajat_bebas: int) -> None:
    with pytest.raises(ValueError, match="derajat bebas"):
        peluang_ekor_chi_kuadrat(1.0, derajat_bebas)


def test_nan_ditolak() -> None:
    with pytest.raises(ValueError, match="NaN"):
        peluang_ekor_chi_kuadrat(math.nan, 3)


@given(
    a=st.floats(min_value=0, max_value=500, allow_nan=False),
    b=st.floats(min_value=0, max_value=500, allow_nan=False),
    derajat_bebas=st.integers(min_value=1, max_value=40),
)
def test_peluang_menurun_dan_dalam_rentang(a: float, b: float, derajat_bebas: int) -> None:
    kecil, besar = sorted((a, b))
    p_kecil = peluang_ekor_chi_kuadrat(kecil, derajat_bebas)
    p_besar = peluang_ekor_chi_kuadrat(besar, derajat_bebas)
    assert 0.0 <= p_besar <= p_kecil + 1e-12 <= 1.0 + 1e-12
