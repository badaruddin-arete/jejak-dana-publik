import math
import random

import pytest
from hypothesis import assume, given
from hypothesis import strategies as st

from jejak_dana.core.model import Penawaran, Tender
from jejak_dana.core.penawaran import (
    jarak_relatif,
    koefisien_variasi,
    rasio_pemenang_hps,
    ringkas_tender,
)

HARGA = st.lists(st.integers(min_value=1_000, max_value=10**10), min_size=3, max_size=12)
TENDER = Tender("TDR-1", "SATKER-SIM-01", "Barang", 1_000_000)


def test_koefisien_variasi_contoh_hitung() -> None:
    assert koefisien_variasi([90, 110]) == pytest.approx(0.1)
    assert koefisien_variasi([500, 500, 500]) == 0.0


@pytest.mark.parametrize("harga", [[], [100], [0, 0]])
def test_koefisien_variasi_tidak_terdefinisi(harga: list[int]) -> None:
    assert koefisien_variasi(harga) is None


def test_jarak_relatif_contoh_hitung() -> None:
    assert jarak_relatif([120, 100, 110]) == pytest.approx(2.0)


def test_jarak_relatif_harga_kalah_identik() -> None:
    assert jarak_relatif([100, 150, 150]) == math.inf
    assert jarak_relatif([150, 150, 150]) is None
    assert jarak_relatif([100, 150]) is None


def test_rasio_pemenang_hps() -> None:
    penawaran = [
        Penawaran("TDR-1", "A", 950_000, pemenang=True),
        Penawaran("TDR-1", "B", 990_000, pemenang=False),
    ]
    assert rasio_pemenang_hps(TENDER, penawaran) == pytest.approx(0.95)
    assert rasio_pemenang_hps(TENDER, penawaran[1:]) is None
    assert rasio_pemenang_hps(Tender("TDR-1", "S", "Barang", 0), penawaran) is None


def test_ringkas_tender_menghitung_penyedia_berbeda() -> None:
    penawaran = [
        Penawaran("TDR-1", "A", 900_000, pemenang=True),
        Penawaran("TDR-1", "B", 950_000, pemenang=False),
        Penawaran("TDR-1", "C", 970_000, pemenang=False),
    ]
    ringkasan = ringkas_tender(TENDER, penawaran)
    assert ringkasan.jumlah_penawar == 3
    assert ringkasan.rasio_pemenang_hps == pytest.approx(0.9)
    assert ringkasan.jarak_relatif == pytest.approx(5.0)


def test_ringkas_tender_menolak_penawaran_tender_lain() -> None:
    with pytest.raises(ValueError, match="tender lain"):
        ringkas_tender(TENDER, [Penawaran("TDR-2", "A", 1, pemenang=True)])


@given(harga=HARGA, faktor=st.integers(min_value=2, max_value=1000))
def test_penyaring_tidak_bergantung_satuan_mata_uang(harga: list[int], faktor: int) -> None:
    dikali = [h * faktor for h in harga]
    cv, cv_kali = koefisien_variasi(harga), koefisien_variasi(dikali)
    assert cv is not None
    assert cv_kali is not None
    assert cv_kali == pytest.approx(cv, rel=1e-9, abs=1e-12)
    rd, rd_kali = jarak_relatif(harga), jarak_relatif(dikali)
    if rd is None or math.isinf(rd):
        assert rd_kali == rd
    else:
        assert rd_kali == pytest.approx(rd, rel=1e-9)


@given(harga=HARGA, benih=st.integers())
def test_penyaring_tidak_bergantung_urutan(harga: list[int], benih: int) -> None:
    diacak = harga.copy()
    random.Random(benih).shuffle(diacak)
    assert koefisien_variasi(diacak) == pytest.approx(koefisien_variasi(harga))
    rd = jarak_relatif(harga)
    assume(rd is not None)
    assert jarak_relatif(diacak) == pytest.approx(rd)


@given(harga=HARGA)
def test_penyaring_tidak_negatif(harga: list[int]) -> None:
    cv = koefisien_variasi(harga)
    rd = jarak_relatif(harga)
    assert cv is not None
    assert cv >= 0
    assert rd is None or rd >= 0
