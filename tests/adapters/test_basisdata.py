from pathlib import Path

import polars as pl
import pytest

from jejak_dana.adapters.basisdata import GalatDataError, Gudang, baca_kolom_angka

TENDER = "id_tender,satker,kategori,nilai_hps\nT1,S1,Barang,1000000\nT2,S1,Barang,2000000\n"
PENAWARAN = (
    "id_tender;id_penyedia;nilai_penawaran;pemenang\n"
    "T1;A;900000;ya\nT1;B;950000;tidak\nT2;A;1900000;TRUE\n"
)


def _tulis(folder: Path, nama: str, isi: str) -> Path:
    jalur = folder / nama
    jalur.write_text(isi, encoding="utf-8")
    return jalur


def test_muat_dan_baca_objek_inti(tmp_path: Path) -> None:
    with Gudang() as gudang:
        assert gudang.muat("tender", _tulis(tmp_path, "tender.csv", TENDER)) == 2
        assert gudang.muat("penawaran", _tulis(tmp_path, "penawaran.csv", PENAWARAN)) == 3
        gudang.periksa_rujukan()
        gudang.kunci()
        penawaran = gudang.penawaran()
        assert [p.pemenang for p in penawaran] == [True, False, True]
        assert gudang.tender()[1].nilai_hps == 2_000_000
        rekap = gudang.ringkas_satker()
    assert len(rekap) == 1
    assert rekap[0].jumlah_tender == 2
    assert rekap[0].porsi_penawar_tunggal == pytest.approx(0.5)


def test_muat_parquet(tmp_path: Path) -> None:
    jalur = tmp_path / "penyaluran.parquet"
    pl.DataFrame(
        {"id_penyaluran": ["P1"], "wilayah": ["W"], "program": ["X"], "nilai": [1500]}
    ).write_parquet(jalur)
    with Gudang() as gudang:
        assert gudang.muat("penyaluran", jalur) == 1
        assert gudang.penyaluran()[0].nilai == 1500


@pytest.mark.parametrize(
    ("isi", "pesan"),
    [
        ("id_tender,satker,kategori\nT1,S1,Barang\n", "tidak memiliki kolom: nilai_hps"),
        ("id_tender,satker,kategori,nilai_hps\nT1, ,Barang,1000\n", "satker tidak boleh kosong"),
        ("id_tender,satker,kategori,nilai_hps\nT1,S1,Barang,-5\n", "nilai_hps harus bilangan"),
        ("id_tender,satker,kategori,nilai_hps\nT1,S1,Barang,abc\n", "baris data 1"),
        ("id_tender,satker,kategori,nilai_hps\nT1,S1,Barang,1\nT1,S2,Barang,2\n", "baris ganda"),
    ],
)
def test_validasi_skema(tmp_path: Path, isi: str, pesan: str) -> None:
    with Gudang() as gudang, pytest.raises(GalatDataError, match=pesan):
        gudang.muat("tender", _tulis(tmp_path, "tender.csv", isi))


def test_nilai_logika_tidak_dikenal_ditolak(tmp_path: Path) -> None:
    isi = "id_tender,id_penyedia,nilai_penawaran,pemenang\nT1,A,100,mungkin\n"
    with Gudang() as gudang, pytest.raises(GalatDataError, match="pemenang"):
        gudang.muat("penawaran", _tulis(tmp_path, "penawaran.csv", isi))


def test_rujukan_yatim_ditolak(tmp_path: Path) -> None:
    yatim = "id_tender,id_penyedia,nilai_penawaran,pemenang\nT9,A,100,1\n"
    with Gudang() as gudang:
        gudang.muat("tender", _tulis(tmp_path, "tender.csv", TENDER))
        gudang.muat("penawaran", _tulis(tmp_path, "penawaran.csv", yatim))
        with pytest.raises(GalatDataError, match="T9"):
            gudang.periksa_rujukan()


def test_gudang_terkunci_menolak_berkas_baru(tmp_path: Path) -> None:
    with Gudang() as gudang:
        gudang.kunci()
        with pytest.raises(GalatDataError, match="dikunci"):
            gudang.muat("tender", _tulis(tmp_path, "tender.csv", TENDER))


@pytest.mark.parametrize("nama", ["tidak-ada.csv", "tender.xlsx"])
def test_berkas_hilang_atau_format_asing(tmp_path: Path, nama: str) -> None:
    jalur = tmp_path / nama
    if nama.endswith(".xlsx"):
        jalur.write_bytes(b"PK")
    with Gudang() as gudang, pytest.raises(GalatDataError):
        gudang.muat("tender", jalur)


def test_berkas_rusak_dilaporkan(tmp_path: Path) -> None:
    jalur = tmp_path / "tender.parquet"
    jalur.write_bytes(b"bukan parquet")
    with Gudang() as gudang, pytest.raises(GalatDataError, match="tidak dapat dibaca"):
        gudang.muat("tender", jalur)


def test_baca_kolom_angka(tmp_path: Path) -> None:
    jalur = _tulis(tmp_path, "data.csv", "wilayah,nilai\nA,100\nA,x\nB,250\n")
    assert baca_kolom_angka(jalur, "nilai") == {"semua": [100.0, 250.0]}
    assert baca_kolom_angka(jalur, "nilai", "wilayah") == {"A": [100.0], "B": [250.0]}
    with pytest.raises(GalatDataError, match="kolom tersedia"):
        baca_kolom_angka(jalur, "jumlah")


def test_baca_kolom_angka_berkas_rusak(tmp_path: Path) -> None:
    jalur = tmp_path / "rusak.parquet"
    jalur.write_bytes(b"bukan parquet")
    with pytest.raises(GalatDataError, match="tidak dapat dibaca"):
        baca_kolom_angka(jalur, "nilai")
