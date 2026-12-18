import runpy
import sys
from pathlib import Path

import polars as pl
import pytest
from typer.testing import CliRunner

from jejak_dana import __version__
from jejak_dana.adapters.cli import aplikasi

PELARI = CliRunner()


def _teks(keluaran: str) -> str:
    """Satukan spasi agar pemeriksaan tidak bergantung pada lebar terminal."""
    return " ".join(keluaran.split())


@pytest.fixture(scope="module")
def folder_data(tmp_path_factory: pytest.TempPathFactory) -> Path:
    folder = tmp_path_factory.mktemp("data")
    hasil = PELARI.invoke(aplikasi, ["simulasi", str(folder)])
    assert hasil.exit_code == 0, hasil.output
    return folder


def test_versi() -> None:
    hasil = PELARI.invoke(aplikasi, ["--version"])
    assert hasil.exit_code == 0
    assert hasil.output.strip() == f"jejak-dana {__version__}"


def test_tanpa_argumen_menampilkan_bantuan() -> None:
    hasil = PELARI.invoke(aplikasi, [])
    assert "audit" in hasil.output
    assert "benford" in hasil.output


def test_simulasi_menulis_tiga_berkas(folder_data: Path) -> None:
    assert sorted(p.name for p in folder_data.iterdir()) == [
        "penawaran.csv",
        "penyaluran.csv",
        "tender.csv",
    ]


def test_audit_menulis_hasil(folder_data: Path, tmp_path: Path) -> None:
    hasil = PELARI.invoke(
        aplikasi, ["audit", str(folder_data), "--keluaran", str(tmp_path), "--baris", "3"]
    )
    assert hasil.exit_code == 0, hasil.output
    assert "PNY-051, PNY-052, PNY-053, PNY-054" in hasil.output
    assert "WILAYAH-SIM-07" in hasil.output
    assert "bukan bukti kecurangan" in _teks(hasil.output)
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "benford_wilayah.csv",
        "kelompok_penawar.csv",
        "laporan.html",
        "skor_tender.csv",
    ]


def test_audit_format_parquet(folder_data: Path, tmp_path: Path) -> None:
    hasil = PELARI.invoke(
        aplikasi,
        ["audit", str(folder_data), "--keluaran", str(tmp_path), "--format", "parquet"],
    )
    assert hasil.exit_code == 0, hasil.output
    assert pl.read_parquet(tmp_path / "skor_tender.parquet").height == 1200


def test_audit_format_tidak_sah(folder_data: Path) -> None:
    hasil = PELARI.invoke(aplikasi, ["audit", str(folder_data), "--format", "xlsx"])
    assert hasil.exit_code == 1
    assert "csv atau parquet" in hasil.output


def test_audit_folder_tanpa_tender(tmp_path: Path) -> None:
    hasil = PELARI.invoke(aplikasi, ["audit", str(tmp_path)])
    assert hasil.exit_code == 1
    assert "tender.csv" in hasil.output


def test_audit_tanpa_penyaluran(folder_data: Path, tmp_path: Path) -> None:
    for nama in ("tender.csv", "penawaran.csv"):
        (tmp_path / nama).write_bytes((folder_data / nama).read_bytes())
    hasil = PELARI.invoke(aplikasi, ["audit", str(tmp_path)])
    assert hasil.exit_code == 0, hasil.output
    assert "0 dari 0 wilayah" in hasil.output


def test_benford_per_kelompok(folder_data: Path) -> None:
    hasil = PELARI.invoke(
        aplikasi,
        [
            "benford",
            str(folder_data / "penyaluran.csv"),
            "--kolom",
            "nilai",
            "--kelompok",
            "wilayah",
        ],
    )
    assert hasil.exit_code == 0, hasil.output
    assert "WILAYAH-SIM-07" in hasil.output
    assert "menyimpang" in hasil.output


def test_benford_data_kecil_dan_kolom_salah(tmp_path: Path) -> None:
    jalur = tmp_path / "kecil.csv"
    jalur.write_text("nilai\n5\n150\n2300\n", encoding="utf-8")
    hasil = PELARI.invoke(aplikasi, ["benford", str(jalur), "--kolom", "nilai"])
    assert hasil.exit_code == 0, hasil.output
    assert "baca hati-hati" in hasil.output
    salah = PELARI.invoke(aplikasi, ["benford", str(jalur), "--kolom", "jumlah"])
    assert salah.exit_code == 1
    assert "kolom tidak ditemukan" in salah.output


def test_benford_seluruh_nilai_terlalu_kecil(tmp_path: Path) -> None:
    jalur = tmp_path / "kecil.csv"
    jalur.write_text("nilai\n1\n2\n", encoding="utf-8")
    hasil = PELARI.invoke(aplikasi, ["benford", str(jalur), "--kolom", "nilai"])
    assert hasil.exit_code == 0
    assert "dilewati" in hasil.output


def test_modul_dapat_dijalankan(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "argv", ["jejak-dana", "--version"])
    with pytest.raises(SystemExit) as keluar:
        runpy.run_module("jejak_dana", run_name="__main__")
    assert keluar.value.code == 0
