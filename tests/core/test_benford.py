import math
import random

import pytest
from hypothesis import given
from hypothesis import strategies as st

from jejak_dana.core.benford import (
    DataTidakCukupError,
    JenisDigit,
    Kesesuaian,
    digit_signifikan,
    klasifikasi_mad,
    proporsi_harapan,
    uji_benford,
)

NILAI_RUPIAH = st.integers(min_value=10, max_value=10**12)


def _deret_log_seragam(n: int, orde: float) -> list[float]:
    """Deret geometris yang menyebar rata pada skala logaritma, sehingga mengikuti Benford."""
    return [10 ** (1 + orde * (i + 0.5) / n) for i in range(n)]


@pytest.mark.parametrize("jenis", list(JenisDigit))
def test_proporsi_harapan_berjumlah_satu(jenis: JenisDigit) -> None:
    assert math.fsum(proporsi_harapan(jenis)) == pytest.approx(1.0)


def test_proporsi_harapan_digit_pertama_dan_kedua() -> None:
    pertama = proporsi_harapan(JenisDigit.PERTAMA)
    kedua = proporsi_harapan(JenisDigit.KEDUA)
    assert pertama[0] == pytest.approx(math.log10(2))
    assert pertama[8] == pytest.approx(math.log10(10 / 9))
    assert kedua[0] == pytest.approx(0.11968, abs=1e-5)
    assert kedua[9] == pytest.approx(0.08500, abs=1e-5)


@pytest.mark.parametrize(
    ("nilai", "posisi", "harapan"),
    [
        (123.45, 1, 1),
        (123.45, 2, 2),
        (0.00987, 1, 9),
        (1000, 2, 0),
        (9_999_999, 2, 9),
    ],
)
def test_digit_signifikan(nilai: float, posisi: int, harapan: int) -> None:
    assert digit_signifikan(nilai, posisi) == harapan


@pytest.mark.parametrize("nilai", [0.0, -5.0, math.nan, math.inf])
def test_digit_signifikan_menolak_nilai_tidak_sah(nilai: float) -> None:
    with pytest.raises(ValueError, match="positif berhingga"):
        digit_signifikan(nilai, 1)


@pytest.mark.parametrize("posisi", [0, 16])
def test_digit_signifikan_menolak_posisi_tidak_sah(posisi: int) -> None:
    with pytest.raises(ValueError, match="posisi"):
        digit_signifikan(42.0, posisi)


@given(nilai=NILAI_RUPIAH, pangkat=st.integers(min_value=0, max_value=3))
def test_digit_signifikan_sama_dengan_teks_desimal(nilai: int, pangkat: int) -> None:
    teks = str(nilai)
    dikali = nilai * 10**pangkat
    assert digit_signifikan(dikali, 1) == int(teks[0])
    assert digit_signifikan(dikali, 2) == int(teks[1])


@pytest.mark.parametrize(
    ("mad", "jenis", "harapan"),
    [
        (0.006, JenisDigit.PERTAMA, Kesesuaian.SANGAT_SESUAI),
        (0.0061, JenisDigit.PERTAMA, Kesesuaian.DAPAT_DITERIMA),
        (0.015, JenisDigit.PERTAMA, Kesesuaian.MARGINAL),
        (0.0151, JenisDigit.PERTAMA, Kesesuaian.TIDAK_SESUAI),
        (0.008, JenisDigit.KEDUA, Kesesuaian.SANGAT_SESUAI),
        (0.010, JenisDigit.KEDUA, Kesesuaian.DAPAT_DITERIMA),
        (0.012, JenisDigit.KEDUA, Kesesuaian.MARGINAL),
        (0.0121, JenisDigit.KEDUA, Kesesuaian.TIDAK_SESUAI),
    ],
)
def test_klasifikasi_mad_pada_batas_nigrini(
    mad: float, jenis: JenisDigit, harapan: Kesesuaian
) -> None:
    assert klasifikasi_mad(mad, jenis) is harapan


@pytest.mark.parametrize("jenis", list(JenisDigit))
def test_deret_benford_dinilai_sesuai(jenis: JenisDigit) -> None:
    hasil = uji_benford(_deret_log_seragam(20_000, 5), jenis)
    assert hasil.kesesuaian is Kesesuaian.SANGAT_SESUAI
    assert hasil.p_nilai > 0.5
    assert not hasil.menyimpang()
    assert hasil.layak_diuji()
    assert hasil.digit_menyimpang == ()


def test_digit_pertama_seragam_dinilai_menyimpang() -> None:
    acak = random.Random(7)
    nilai = [d * 10**6 + acak.randrange(10**6) for d in range(1, 10) for _ in range(300)]
    hasil = uji_benford(nilai, JenisDigit.PERTAMA)
    assert hasil.kesesuaian is Kesesuaian.TIDAK_SESUAI
    assert hasil.menyimpang()
    assert {1, 9} <= set(hasil.digit_menyimpang)


def test_nilai_tidak_memenuhi_syarat_dikeluarkan() -> None:
    hasil = uji_benford([5, 0, -3, math.nan, math.inf, 15], JenisDigit.PERTAMA)
    assert (hasil.n, hasil.dikeluarkan) == (1, 5)
    assert not hasil.layak_diuji()


def test_tanpa_nilai_sah_memicu_galat() -> None:
    with pytest.raises(DataTidakCukupError):
        uji_benford([1, 2, 3], JenisDigit.KEDUA)


def test_sampel_kecil_tidak_layak_diuji() -> None:
    hasil = uji_benford(_deret_log_seragam(500, 4), JenisDigit.PERTAMA)
    assert not hasil.layak_diuji()
    assert hasil.layak_diuji(ukuran_minimum=500)


def test_rentang_sempit_tidak_layak_diuji() -> None:
    hasil = uji_benford(_deret_log_seragam(5_000, 1), JenisDigit.PERTAMA)
    assert hasil.rentang_orde < 2
    assert not hasil.layak_diuji()


@given(
    nilai=st.lists(
        st.one_of(NILAI_RUPIAH, st.floats(allow_nan=True, allow_infinity=True)), min_size=1
    ),
    jenis=st.sampled_from(JenisDigit),
)
def test_invarian_hasil_uji(nilai: list[float], jenis: JenisDigit) -> None:
    try:
        hasil = uji_benford(nilai, jenis)
    except DataTidakCukupError:
        return
    assert hasil.n + hasil.dikeluarkan == len(nilai)
    assert sum(hasil.frekuensi) == hasil.n
    assert math.fsum(hasil.proporsi) == pytest.approx(1.0)
    assert hasil.mad >= 0
    assert 0.0 <= hasil.p_nilai <= 1.0
    assert hasil.rentang_orde >= 0
    assert len(hasil.z) == len(hasil.digit) == len(hasil.harapan)


@given(nilai=st.lists(NILAI_RUPIAH, min_size=1, max_size=200), benih=st.integers())
def test_urutan_nilai_tidak_berpengaruh(nilai: list[int], benih: int) -> None:
    acak = random.Random(benih)
    diacak = nilai.copy()
    acak.shuffle(diacak)
    for jenis in JenisDigit:
        assert uji_benford(nilai, jenis).frekuensi == uji_benford(diacak, jenis).frekuensi


@given(nilai=st.lists(NILAI_RUPIAH, min_size=1, max_size=200), pangkat=st.integers(1, 3))
def test_perkalian_pangkat_sepuluh_tidak_mengubah_digit(nilai: list[int], pangkat: int) -> None:
    for jenis in JenisDigit:
        asal = uji_benford(nilai, jenis)
        dikali = uji_benford([x * 10**pangkat for x in nilai], jenis)
        assert asal.frekuensi == dikali.frekuensi
        assert asal.mad == pytest.approx(dikali.mad)
