"""Ekspor hasil audit ke CSV atau Parquet melalui Polars.

Sel teks yang diawali ``=``, ``+``, ``-``, ``@``, tab, atau carriage return diberi
awalan tanda kutip tunggal agar tidak dijalankan sebagai rumus saat berkas CSV
dibuka di aplikasi lembar kerja (OWASP: CSV Injection). Kolom angka tidak diubah.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import polars as pl

if TYPE_CHECKING:
    from pathlib import Path

    from jejak_dana.core.audit import HasilAudit
    from jejak_dana.simulasi import DatasetSimulasi

AWALAN_BERBAHAYA = ("=", "+", "-", "@", "\t", "\r")


def netralkan_sel(teks: str) -> str:
    """Kembalikan teks yang aman dibuka di lembar kerja."""
    return "'" + teks if teks.startswith(AWALAN_BERBAHAYA) else teks


def netralkan_tabel(tabel: pl.DataFrame) -> pl.DataFrame:
    """Terapkan :func:`netralkan_sel` pada seluruh kolom teks."""
    pola = "^[" + "".join(["=", r"\+", r"\-", "@", r"\t", r"\r"]) + "]"
    return tabel.with_columns(
        pl.when(pl.col(nama).str.contains(pola))
        .then(pl.lit("'") + pl.col(nama))
        .otherwise(pl.col(nama))
        .alias(nama)
        for nama, tipe in tabel.schema.items()
        if tipe == pl.String
    )


def tabel_skor(hasil: HasilAudit) -> pl.DataFrame:
    """Satu baris per tender, diurutkan dari skor tertinggi."""
    return pl.DataFrame(
        {
            "id_tender": [s.ringkasan.id_tender for s in hasil.skor],
            "satker": [s.ringkasan.satker for s in hasil.skor],
            "jumlah_penawar": [s.ringkasan.jumlah_penawar for s in hasil.skor],
            "koefisien_variasi": [s.ringkasan.koefisien_variasi for s in hasil.skor],
            "jarak_relatif": [s.ringkasan.jarak_relatif for s in hasil.skor],
            "rasio_pemenang_hps": [s.ringkasan.rasio_pemenang_hps for s in hasil.skor],
            "indikator": ["; ".join(sorted(i.value for i in s.indikator)) for s in hasil.skor],
            "skor": [s.skor for s in hasil.skor],
            "tingkat": [s.tingkat.value for s in hasil.skor],
        },
        schema={
            "id_tender": pl.String,
            "satker": pl.String,
            "jumlah_penawar": pl.Int64,
            "koefisien_variasi": pl.Float64,
            "jarak_relatif": pl.Float64,
            "rasio_pemenang_hps": pl.Float64,
            "indikator": pl.String,
            "skor": pl.Int64,
            "tingkat": pl.String,
        },
    )


def tabel_kelompok(hasil: HasilAudit) -> pl.DataFrame:
    """Satu baris per kelompok penawar hasil deteksi komunitas."""
    return pl.DataFrame(
        {
            "anggota": [", ".join(k.anggota) for k in hasil.kelompok],
            "jumlah_anggota": [len(k.anggota) for k in hasil.kelompok],
            "jumlah_tender": [k.jumlah_tender for k in hasil.kelompok],
            "tender_eksklusif": [len(k.tender_eksklusif) for k in hasil.kelompok],
            "kohesi": [k.kohesi for k in hasil.kelompok],
            "eksklusivitas": [k.eksklusivitas for k in hasil.kelompok],
            "pemenang_berbeda": [k.pemenang_berbeda for k in hasil.kelompok],
            "mencurigakan": [k.mencurigakan for k in hasil.kelompok],
        },
        schema={
            "anggota": pl.String,
            "jumlah_anggota": pl.Int64,
            "jumlah_tender": pl.Int64,
            "tender_eksklusif": pl.Int64,
            "kohesi": pl.Float64,
            "eksklusivitas": pl.Float64,
            "pemenang_berbeda": pl.Int64,
            "mencurigakan": pl.Boolean,
        },
    )


def tabel_benford(hasil: HasilAudit) -> pl.DataFrame:
    """Satu baris per wilayah penyaluran dengan hasil uji digit pertama dan kedua."""
    baris = hasil.benford_wilayah
    return pl.DataFrame(
        {
            "wilayah": [b.wilayah for b in baris],
            "n": [b.kedua.n for b in baris],
            "mad_digit_pertama": [b.pertama.mad for b in baris],
            "kesesuaian_digit_pertama": [b.pertama.kesesuaian.value for b in baris],
            "mad_digit_kedua": [b.kedua.mad for b in baris],
            "kesesuaian_digit_kedua": [b.kedua.kesesuaian.value for b in baris],
            "p_nilai_digit_kedua": [b.kedua.p_nilai for b in baris],
            "menyimpang": [b.pertama.menyimpang() or b.kedua.menyimpang() for b in baris],
        },
        schema={
            "wilayah": pl.String,
            "n": pl.Int64,
            "mad_digit_pertama": pl.Float64,
            "kesesuaian_digit_pertama": pl.String,
            "mad_digit_kedua": pl.Float64,
            "kesesuaian_digit_kedua": pl.String,
            "p_nilai_digit_kedua": pl.Float64,
            "menyimpang": pl.Boolean,
        },
    )


def tulis_tabel(tabel: pl.DataFrame, jalur: Path) -> None:
    """Tulis tabel ke ``.csv`` (UTF-8 dengan BOM, sel teks dinetralkan) atau ``.parquet``."""
    akhiran = jalur.suffix.lower()
    if akhiran == ".csv":
        netralkan_tabel(tabel).write_csv(jalur, include_bom=True)
    elif akhiran == ".parquet":
        tabel.write_parquet(jalur)
    else:
        msg = f"format keluaran tidak didukung (gunakan .csv atau .parquet): {jalur}"
        raise ValueError(msg)


def tulis_dataset(dataset: DatasetSimulasi, folder: Path) -> tuple[Path, ...]:
    """Tulis tiga tabel dataset simulasi ke ``folder`` dengan skema masukan audit."""
    folder.mkdir(parents=True, exist_ok=True)
    tabel = {
        "tender.csv": pl.DataFrame(
            {
                "id_tender": [t.id_tender for t in dataset.tender],
                "satker": [t.satker for t in dataset.tender],
                "kategori": [t.kategori for t in dataset.tender],
                "nilai_hps": [t.nilai_hps for t in dataset.tender],
            }
        ),
        "penawaran.csv": pl.DataFrame(
            {
                "id_tender": [p.id_tender for p in dataset.penawaran],
                "id_penyedia": [p.id_penyedia for p in dataset.penawaran],
                "nilai_penawaran": [p.nilai for p in dataset.penawaran],
                "pemenang": [p.pemenang for p in dataset.penawaran],
            }
        ),
        "penyaluran.csv": pl.DataFrame(
            {
                "id_penyaluran": [p.id_penyaluran for p in dataset.penyaluran],
                "wilayah": [p.wilayah for p in dataset.penyaluran],
                "program": [p.program for p in dataset.penyaluran],
                "nilai": [p.nilai for p in dataset.penyaluran],
            }
        ),
    }
    jalur = []
    for nama, isi in tabel.items():
        tujuan = folder / nama
        tulis_tabel(isi, tujuan)
        jalur.append(tujuan)
    return tuple(jalur)
