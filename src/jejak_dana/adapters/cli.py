"""Antarmuka baris perintah ``jejak-dana``."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console, JustifyMethod
from rich.table import Table

from jejak_dana import __version__
from jejak_dana.adapters.angka import bulat, desimal
from jejak_dana.adapters.basisdata import EKSTENSI, GalatDataError, Gudang, baca_kolom_angka
from jejak_dana.adapters.ekspor import (
    tabel_benford,
    tabel_kelompok,
    tabel_skor,
    tulis_dataset,
    tulis_tabel,
)
from jejak_dana.adapters.situs import tulis_laporan
from jejak_dana.core.audit import HasilAudit, Konfigurasi, jalankan_audit
from jejak_dana.core.benford import (
    ALFA_BAKU,
    DataTidakCukupError,
    HasilBenford,
    JenisDigit,
    uji_benford,
)
from jejak_dana.core.skor import Ambang, Tingkat
from jejak_dana.simulasi import bangkitkan

PERINGATAN = (
    "Hasil ini penyaringan statistik untuk memprioritaskan pemeriksaan, "
    "bukan bukti kecurangan. Setiap temuan wajib diverifikasi dengan dokumen sumber."
)

aplikasi = typer.Typer(
    name="jejak-dana",
    help="Penyaring anomali pengadaan dan penyaluran bantuan berbasis hukum Benford dan graf.",
    no_args_is_help=True,
    add_completion=False,
)
konsol = Console(highlight=False)
konsol_galat = Console(stderr=True, highlight=False)


def _versi(nilai: bool) -> None:
    if nilai:
        konsol.print(f"jejak-dana {__version__}")
        raise typer.Exit


@aplikasi.callback()
def utama(
    versi: Annotated[
        bool,
        typer.Option("--version", callback=_versi, is_eager=True, help="Tampilkan versi."),
    ] = False,
) -> None:
    """Penyaring anomali pengadaan dan penyaluran bantuan berbasis hukum Benford dan graf."""


def _gagal(pesan: str) -> typer.Exit:
    konsol_galat.print(f"[bold red]Galat:[/] {pesan}")
    return typer.Exit(code=1)


def _cari_berkas(folder: Path, nama: str) -> Path | None:
    for akhiran in EKSTENSI:
        jalur = folder / f"{nama}{akhiran}"
        if jalur.is_file():
            return jalur
    return None


def _berkas_wajib(folder: Path, nama: str) -> Path:
    jalur = _cari_berkas(folder, nama)
    if jalur is None:
        pilihan = " atau ".join(f"{nama}{a}" for a in EKSTENSI)
        raise GalatDataError(f"folder {folder} tidak memuat {pilihan}")
    return jalur


@aplikasi.command()
def simulasi(
    folder: Annotated[
        Path, typer.Argument(help="Folder tujuan tender.csv, penawaran.csv, penyaluran.csv.")
    ] = Path("data/contoh"),
    benih: Annotated[
        int, typer.Option(help="Benih acak; benih sama menghasilkan data sama.")
    ] = 2026,
) -> None:
    """Bangkitkan dataset simulasi berisi satu kartel tanam dan satu wilayah rekayasa."""
    data = bangkitkan(benih=benih)
    for jalur in tulis_dataset(data, folder):
        konsol.print(f"ditulis  {jalur}")
    konsol.print(
        f"{bulat(len(data.tender))} tender, {bulat(len(data.penawaran))} penawaran, "
        f"{bulat(len(data.penyaluran))} penyaluran; seluruh entitas fiktif"
    )


def _cetak_benford(label: str, hasil: HasilBenford, alfa: float) -> None:
    status = "[bold red]menyimpang[/]" if hasil.menyimpang(alfa) else "sesuai"
    konsol.print(
        f"{label:<14} n {bulat(hasil.n):>7}   MAD {desimal(hasil.mad, 4)} "
        f"({hasil.kesesuaian.value})   p {desimal(hasil.p_nilai, 4)}   {status}"
    )
    if not hasil.layak_diuji():
        konsol.print(
            "  [yellow]data kurang dari 1.000 nilai atau rentang < 2 orde; baca hati-hati[/]"
        )
    if hasil.digit_menyimpang:
        konsol.print(f"  digit di luar batas Z 5%: {', '.join(map(str, hasil.digit_menyimpang))}")


@aplikasi.command()
def benford(
    berkas: Annotated[Path, typer.Argument(help="Berkas .csv atau .parquet.")],
    kolom: Annotated[str, typer.Option(help="Nama kolom nilai rupiah.")],
    kelompok: Annotated[
        str | None, typer.Option(help="Kolom pengelompokan, misalnya wilayah.")
    ] = None,
    alfa: Annotated[
        float, typer.Option(min=1e-6, max=0.2, help="Taraf uji khi-kuadrat.")
    ] = ALFA_BAKU,
) -> None:
    """Uji kesesuaian digit pertama dan kedua terhadap hukum Benford."""
    try:
        data = baca_kolom_angka(berkas, kolom, kelompok)
    except GalatDataError as galat:
        raise _gagal(str(galat)) from galat
    for label, nilai in sorted(data.items()):
        konsol.print(f"\n[bold]{label}[/]")
        for jenis in JenisDigit:
            try:
                _cetak_benford(f"digit {jenis.value}", uji_benford(nilai, jenis), alfa)
            except DataTidakCukupError as galat:
                konsol.print(f"digit {jenis.value:<12} dilewati: {galat}")
    konsol.print(f"\n[dim]{PERINGATAN}[/]")


def _ringkas_hasil(hasil: HasilAudit, baris: int) -> None:
    per_tingkat = {t: sum(1 for s in hasil.skor if s.tingkat is t) for t in Tingkat}
    konsol.print(
        f"{bulat(hasil.jumlah_tender)} tender, {bulat(hasil.jumlah_penawaran)} penawaran, "
        f"{bulat(hasil.jumlah_penyaluran)} penyaluran diperiksa"
    )
    konsol.print(
        "prioritas: "
        + ", ".join(
            f"{t.value} {per_tingkat[t]}" for t in (Tingkat.TINGGI, Tingkat.SEDANG, Tingkat.RENDAH)
        )
    )

    tabel = Table(title="Tender dengan skor tertinggi", title_justify="left", header_style="bold")
    kolom: tuple[tuple[str, JustifyMethod], ...] = (
        ("Tender", "left"),
        ("Penawar", "right"),
        ("KV", "right"),
        ("JR", "right"),
        ("Menang/HPS", "right"),
        ("Skor", "right"),
        ("Tingkat", "left"),
    )
    for judul, rata in kolom:
        tabel.add_column(judul, justify=rata)
    for s in hasil.skor[:baris]:
        r = s.ringkasan
        tabel.add_row(
            r.id_tender,
            str(r.jumlah_penawar),
            desimal(r.koefisien_variasi, 3),
            desimal(r.jarak_relatif, 2),
            desimal(r.rasio_pemenang_hps, 3),
            str(s.skor),
            s.tingkat.value,
        )
    konsol.print(tabel)

    curiga = [k for k in hasil.kelompok if k.mencurigakan]
    konsol.print(
        f"\nkelompok penawar eksklusif: {len(curiga)} dari {len(hasil.kelompok)} komunitas"
    )
    for k in curiga:
        konsol.print(
            f"  {', '.join(k.anggota)}\n"
            f"    kohesi {desimal(k.kohesi)}, eksklusivitas {desimal(k.eksklusivitas)}, "
            f"{len(k.tender_eksklusif)} tender eksklusif, {k.pemenang_berbeda} pemenang berbeda"
        )
    menyimpang = [
        b for b in hasil.benford_wilayah if b.pertama.menyimpang() or b.kedua.menyimpang()
    ]
    konsol.print(
        f"\nwilayah penyaluran menyimpang dari Benford: {len(menyimpang)} dari "
        f"{len(hasil.benford_wilayah)} wilayah yang layak diuji"
    )
    for b in menyimpang:
        konsol.print(
            f"  {b.wilayah}\n"
            f"    MAD digit 1 {desimal(b.pertama.mad, 4)} ({b.pertama.kesesuaian.value}), "
            f"digit 2 {desimal(b.kedua.mad, 4)} ({b.kedua.kesesuaian.value})"
        )


@aplikasi.command()
def audit(
    folder: Annotated[
        Path, typer.Argument(help="Folder berisi tender, penawaran, dan (opsional) penyaluran.")
    ],
    keluaran: Annotated[
        Path | None, typer.Option(help="Folder hasil: tabel skor, kelompok, Benford, laporan.")
    ] = None,
    format_tabel: Annotated[
        str, typer.Option("--format", help="Format tabel hasil: csv atau parquet.")
    ] = "csv",
    ambang_variasi: Annotated[float, typer.Option(help="Koefisien variasi rendah.")] = 0.03,
    ambang_jarak: Annotated[float, typer.Option(help="Jarak relatif tinggi.")] = 1.0,
    ambang_hps: Annotated[float, typer.Option(help="Rasio pemenang terhadap HPS.")] = 0.98,
    min_tender_bersama: Annotated[
        int, typer.Option(min=1, help="Minimum tender bersama agar dua penyedia terhubung.")
    ] = 3,
    benih: Annotated[int, typer.Option(help="Benih deteksi komunitas Louvain.")] = 0,
    baris: Annotated[int, typer.Option(min=1, help="Jumlah tender teratas yang ditampilkan.")] = 10,
) -> None:
    """Jalankan audit lengkap dan tulis tabel hasil serta laporan HTML."""
    if format_tabel not in {"csv", "parquet"}:
        raise _gagal("--format harus csv atau parquet")
    try:
        konfigurasi = Konfigurasi(
            ambang=Ambang(
                variasi_rendah=ambang_variasi,
                jarak_relatif_tinggi=ambang_jarak,
                rasio_hps_tinggi=ambang_hps,
            ),
            min_tender_bersama=min_tender_bersama,
            benih=benih,
        )
        with Gudang() as gudang:
            gudang.muat("tender", _berkas_wajib(folder, "tender"))
            gudang.muat("penawaran", _berkas_wajib(folder, "penawaran"))
            jalur_penyaluran = _cari_berkas(folder, "penyaluran")
            if jalur_penyaluran is not None:
                gudang.muat("penyaluran", jalur_penyaluran)
            gudang.periksa_rujukan()
            gudang.kunci()
            hasil = jalankan_audit(
                gudang.tender(),
                gudang.penawaran(),
                gudang.penyaluran() if jalur_penyaluran is not None else (),
                konfigurasi,
            )
            satker = gudang.ringkas_satker()
    except (GalatDataError, ValueError) as galat:
        raise _gagal(str(galat)) from galat

    _ringkas_hasil(hasil, baris)
    if keluaran is not None:
        keluaran.mkdir(parents=True, exist_ok=True)
        for nama, tabel in (
            ("skor_tender", tabel_skor(hasil)),
            ("kelompok_penawar", tabel_kelompok(hasil)),
            ("benford_wilayah", tabel_benford(hasil)),
        ):
            tulis_tabel(tabel, keluaran / f"{nama}.{format_tabel}")
        tulis_laporan(hasil, satker, keluaran / "laporan.html")
        konsol.print(f"\nhasil ditulis ke {keluaran}")
    konsol.print(f"\n[dim]{PERINGATAN}[/]")
