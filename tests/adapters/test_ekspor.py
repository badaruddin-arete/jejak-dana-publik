from pathlib import Path

import polars as pl
import pytest
from hypothesis import given
from hypothesis import strategies as st

from jejak_dana.adapters.ekspor import (
    netralkan_sel,
    netralkan_tabel,
    tabel_benford,
    tabel_kelompok,
    tabel_skor,
    tulis_dataset,
    tulis_tabel,
)
from jejak_dana.core.audit import HasilAudit
from jejak_dana.simulasi import DatasetSimulasi

TEKS = st.text(alphabet=st.sampled_from("=+-@\t\r 'aZ1;,\""), max_size=8)


@pytest.mark.parametrize(
    ("teks", "harapan"),
    [
        ('=HYPERLINK("x")', '\'=HYPERLINK("x")'),
        ("+1", "'+1"),
        ("-2+3", "'-2+3"),
        ("@SUM(A1)", "'@SUM(A1)"),
        ("\tisi", "'\tisi"),
        ("SATKER-SIM-01", "SATKER-SIM-01"),
        ("", ""),
    ],
)
def test_netralkan_sel(teks: str, harapan: str) -> None:
    assert netralkan_sel(teks) == harapan


@given(kolom=st.lists(TEKS, min_size=1, max_size=20))
def test_netralkan_tabel_sama_dengan_per_sel(kolom: list[str]) -> None:
    tabel = pl.DataFrame({"teks": kolom, "angka": list(range(len(kolom)))})
    hasil = netralkan_tabel(tabel)
    assert hasil["teks"].to_list() == [netralkan_sel(t) for t in kolom]
    assert hasil["angka"].to_list() == list(range(len(kolom)))


def test_tabel_hasil_sejajar_dengan_audit(hasil_audit: HasilAudit) -> None:
    skor = tabel_skor(hasil_audit)
    assert skor.height == len(hasil_audit.skor)
    assert skor["skor"].to_list() == sorted(skor["skor"].to_list(), reverse=True)
    assert tabel_kelompok(hasil_audit).height == len(hasil_audit.kelompok)
    benford = tabel_benford(hasil_audit)
    assert benford.filter(pl.col("menyimpang"))["wilayah"].to_list() == ["WILAYAH-SIM-07"]


def test_csv_dinetralkan_dan_berbom(tmp_path: Path) -> None:
    jalur = tmp_path / "hasil.csv"
    tulis_tabel(pl.DataFrame({"satker": ["=1+1", "aman"], "n": [1, 2]}), jalur)
    isi = jalur.read_bytes()
    assert isi.startswith(b"\xef\xbb\xbf")
    assert "'=1+1" in isi.decode("utf-8-sig")


def test_parquet_menyimpan_nilai_asli(tmp_path: Path) -> None:
    jalur = tmp_path / "hasil.parquet"
    tabel = pl.DataFrame({"satker": ["=1+1"], "n": [1]})
    tulis_tabel(tabel, jalur)
    assert pl.read_parquet(jalur).equals(tabel)


def test_format_lain_ditolak(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="tidak didukung"):
        tulis_tabel(pl.DataFrame({"a": [1]}), tmp_path / "hasil.xlsx")


def test_tulis_dataset(tmp_path: Path, dataset: DatasetSimulasi) -> None:
    jalur = tulis_dataset(dataset, tmp_path / "data")
    assert [j.name for j in jalur] == ["tender.csv", "penawaran.csv", "penyaluran.csv"]
    penawaran = pl.read_csv(jalur[1])
    assert penawaran.columns == ["id_tender", "id_penyedia", "nilai_penawaran", "pemenang"]
    assert penawaran.height == len(dataset.penawaran)
