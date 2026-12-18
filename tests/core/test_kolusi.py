import pytest
from hypothesis import given
from hypothesis import strategies as st

from jejak_dana.core.kolusi import (
    bangun_graf_kopenawaran,
    deteksi_kelompok,
    peta_tender,
    ukur_kelompok,
)
from jejak_dana.core.model import Penawaran


def _tender(id_tender: str, penyedia: list[str], pemenang: str) -> list[Penawaran]:
    return [
        Penawaran(id_tender, p, 1_000_000 + i, pemenang=p == pemenang)
        for i, p in enumerate(penyedia)
    ]


def _data_dengan_cincin() -> list[Penawaran]:
    data: list[Penawaran] = []
    cincin = ["K1", "K2", "K3"]
    for i in range(6):
        data += _tender(f"K-{i}", cincin, cincin[i % 3])
    umum = [f"U{i}" for i in range(12)]
    for i in range(30):
        peserta = [umum[(i + j * 5) % 12] for j in range(3)]
        data += _tender(f"U-{i}", peserta, peserta[0])
    return data


def test_peta_dan_graf_kopenawaran() -> None:
    data = _tender("T1", ["A", "B", "C"], "A") + _tender("T2", ["A", "B"], "B")
    assert peta_tender(data) == {
        "A": frozenset({"T1", "T2"}),
        "B": frozenset({"T1", "T2"}),
        "C": frozenset({"T1"}),
    }
    graf = bangun_graf_kopenawaran(data)
    assert graf["A"]["B"]["weight"] == 2
    assert graf["A"]["C"]["weight"] == 1
    assert graf.number_of_edges() == 3


def test_cincin_tanam_terdeteksi() -> None:
    kelompok = deteksi_kelompok(_data_dengan_cincin())
    teratas = kelompok[0]
    assert teratas.anggota == ("K1", "K2", "K3")
    assert teratas.kohesi == pytest.approx(1.0)
    assert teratas.eksklusivitas == pytest.approx(1.0)
    assert teratas.pemenang_berbeda == 3
    assert teratas.mencurigakan
    assert len(teratas.tender_eksklusif) == 6


def test_tanpa_sisi_kuat_tidak_ada_kelompok() -> None:
    data = _tender("T1", ["A", "B", "C"], "A")
    assert deteksi_kelompok(data) == ()


@pytest.mark.parametrize(("minimum", "ukuran"), [(0, 3), (3, 1)])
def test_parameter_deteksi_tidak_sah(minimum: int, ukuran: int) -> None:
    with pytest.raises(ValueError, match="minimal"):
        deteksi_kelompok([], min_tender_bersama=minimum, ukuran_minimum=ukuran)


def test_kelompok_beranggota_satu_ditolak() -> None:
    with pytest.raises(ValueError, match="minimal dua"):
        ukur_kelompok(["A"], {"A": frozenset({"T1"})}, {"T1": frozenset({"A"})}, {})


@st.composite
def _penawaran_acak(draw: st.DrawFn) -> list[Penawaran]:
    penyedia = [f"P{i}" for i in range(draw(st.integers(4, 10)))]
    data: list[Penawaran] = []
    for t in range(draw(st.integers(3, 30))):
        peserta = draw(st.lists(st.sampled_from(penyedia), min_size=1, max_size=5, unique=True))
        data += _tender(f"T{t}", peserta, peserta[0])
    return data


@given(data=_penawaran_acak(), minimum=st.integers(1, 4))
def test_metrik_kelompok_dalam_rentang_dan_deterministik(
    data: list[Penawaran], minimum: int
) -> None:
    kelompok = deteksi_kelompok(data, min_tender_bersama=minimum, ukuran_minimum=2)
    assert kelompok == deteksi_kelompok(data, min_tender_bersama=minimum, ukuran_minimum=2)
    for k in kelompok:
        assert 0.0 <= k.kohesi <= 1.0
        assert 0.0 <= k.eksklusivitas <= 1.0
        assert 0 <= k.pemenang_berbeda <= len(k.anggota)
        assert len(k.tender_eksklusif) <= k.jumlah_tender
