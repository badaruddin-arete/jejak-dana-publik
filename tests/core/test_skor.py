import pytest
from hypothesis import given
from hypothesis import strategies as st

from jejak_dana.core.penawaran import RingkasanTender
from jejak_dana.core.skor import (
    BOBOT_BAKU,
    Ambang,
    Indikator,
    Tingkat,
    indikator_tender,
    skor_tender,
    tingkat_skor,
)


def _ringkasan(
    jumlah: int = 3,
    cv: float | None = 0.1,
    rd: float | None = 0.5,
    rasio: float | None = 0.9,
) -> RingkasanTender:
    return RingkasanTender("TDR-1", "SATKER-SIM-01", jumlah, cv, rd, rasio)


def test_tender_wajar_bernilai_nol() -> None:
    hasil = skor_tender(_ringkasan(), Ambang(), dalam_kelompok_eksklusif=False)
    assert (hasil.skor, hasil.tingkat, hasil.indikator) == (0, Tingkat.RENDAH, ())


def test_seluruh_indikator_menyala_bernilai_seratus() -> None:
    ringkasan = _ringkasan(jumlah=1, cv=0.01, rd=3.0, rasio=0.99)
    hasil = skor_tender(ringkasan, Ambang(), dalam_kelompok_eksklusif=True)
    assert hasil.skor == 100
    assert hasil.tingkat is Tingkat.TINGGI
    assert hasil.indikator == tuple(Indikator)


def test_ambang_bersifat_batas() -> None:
    ambang = Ambang()
    tepat = _ringkasan(cv=0.03, rd=1.0, rasio=0.98)
    assert indikator_tender(tepat, ambang, dalam_kelompok_eksklusif=False) == {Indikator.DEKAT_HPS}


@pytest.mark.parametrize(
    ("skor", "harapan"),
    [
        (0, Tingkat.RENDAH),
        (24, Tingkat.RENDAH),
        (25, Tingkat.SEDANG),
        (49, Tingkat.SEDANG),
        (50, Tingkat.TINGGI),
        (100, Tingkat.TINGGI),
    ],
)
def test_tingkat_skor(skor: int, harapan: Tingkat) -> None:
    assert tingkat_skor(skor) is harapan


@pytest.mark.parametrize("skor", [-1, 101])
def test_tingkat_skor_di_luar_rentang(skor: int) -> None:
    with pytest.raises(ValueError, match="skor"):
        tingkat_skor(skor)


@pytest.mark.parametrize(
    "bobot",
    [
        dict.fromkeys(list(Indikator)[:4], 25),
        {**BOBOT_BAKU, Indikator.DEKAT_HPS: 16},
        {**BOBOT_BAKU, Indikator.DEKAT_HPS: -5, Indikator.PENAWAR_TUNGGAL: 45},
    ],
)
def test_bobot_tidak_sah_ditolak(bobot: dict[Indikator, int]) -> None:
    with pytest.raises(ValueError, match="bobot"):
        Ambang(bobot=bobot)


NILAI_OPSIONAL = st.one_of(st.none(), st.floats(0, 5, allow_nan=False))


@given(
    jumlah=st.integers(1, 10),
    cv=NILAI_OPSIONAL,
    rd=st.one_of(NILAI_OPSIONAL, st.just(float("inf"))),
    rasio=st.one_of(st.none(), st.floats(0.5, 1.2)),
    eksklusif=st.booleans(),
)
def test_skor_sama_dengan_jumlah_bobot_indikator(
    jumlah: int, cv: float | None, rd: float | None, rasio: float | None, eksklusif: bool
) -> None:
    ambang = Ambang()
    hasil = skor_tender(
        _ringkasan(jumlah, cv, rd, rasio), ambang, dalam_kelompok_eksklusif=eksklusif
    )
    assert 0 <= hasil.skor <= 100
    assert hasil.skor == sum(ambang.bobot[i] for i in hasil.indikator)
    assert hasil.tingkat is tingkat_skor(hasil.skor)
    tanpa = skor_tender(_ringkasan(jumlah, cv, rd, rasio), ambang, dalam_kelompok_eksklusif=False)
    assert hasil.skor >= tanpa.skor
