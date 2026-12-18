"""Pembaca CSV dan Parquet berbasis DuckDB dengan validasi skema dan kueri ringkasan.

Jalur berkas selalu dikirim sebagai parameter kueri, tidak pernah disisipkan ke
teks SQL. Nama kolom yang disisipkan hanya berasal dari daftar tetap di modul ini
atau dari daftar kolom berkas yang sudah diperiksa. Setelah seluruh berkas dimuat,
akses berkas eksternal dimatikan dan konfigurasi dikunci.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

import duckdb

from jejak_dana.core.model import Penawaran, Penyaluran, Tender

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

TipeKolom = Literal["teks", "rupiah", "logika"]

SKEMA: dict[str, tuple[tuple[str, TipeKolom], ...]] = {
    "tender": (
        ("id_tender", "teks"),
        ("satker", "teks"),
        ("kategori", "teks"),
        ("nilai_hps", "rupiah"),
    ),
    "penawaran": (
        ("id_tender", "teks"),
        ("id_penyedia", "teks"),
        ("nilai_penawaran", "rupiah"),
        ("pemenang", "logika"),
    ),
    "penyaluran": (
        ("id_penyaluran", "teks"),
        ("wilayah", "teks"),
        ("program", "teks"),
        ("nilai", "rupiah"),
    ),
}
KUNCI_UNIK: dict[str, tuple[str, ...]] = {
    "tender": ("id_tender",),
    "penawaran": ("id_tender", "id_penyedia"),
    "penyaluran": ("id_penyaluran",),
}
NILAI_BENAR = ("true", "1", "ya", "benar")
NILAI_SALAH = ("false", "0", "tidak", "salah")
EKSTENSI = {".csv": "read_csv", ".parquet": "read_parquet"}
KONFIGURASI: dict[str, str | bool | int | float | list[str]] = {
    "autoinstall_known_extensions": False,
    "autoload_known_extensions": False,
}


class GalatDataError(ValueError):
    """Berkas masukan tidak dapat dibaca atau tidak lolos validasi."""


@dataclass(frozen=True, slots=True)
class RingkasanSatker:
    """Rekap tender per satuan kerja."""

    satker: str
    jumlah_tender: int
    total_hps: int
    rata_rata_penawar: float
    porsi_penawar_tunggal: float


def _kutip(identitas: str) -> str:
    return '"' + identitas.replace('"', '""') + '"'


def _pembaca(jalur: Path) -> str:
    if not jalur.is_file():
        raise GalatDataError(f"berkas tidak ditemukan: {jalur}")
    pembaca = EKSTENSI.get(jalur.suffix.lower())
    if pembaca is None:
        raise GalatDataError(f"format berkas tidak didukung (gunakan .csv atau .parquet): {jalur}")
    return pembaca


def _ekspresi_kolom(kolom: str, tipe: TipeKolom) -> tuple[str, str]:
    """Kembalikan ekspresi konversi dan syarat baris tidak sah untuk satu kolom."""
    nilai = f"trim(CAST({_kutip(kolom)} AS VARCHAR))"
    if tipe == "teks":
        return nilai, f"{nilai} IS NULL OR {nilai} = ''"
    if tipe == "rupiah":
        konversi = f"TRY_CAST({nilai} AS BIGINT)"
        return konversi, f"{konversi} IS NULL OR {konversi} <= 0"
    benar = ", ".join(f"'{v}'" for v in NILAI_BENAR)
    salah = ", ".join(f"'{v}'" for v in NILAI_SALAH)
    huruf_kecil = f"lower({nilai})"
    return (
        f"{huruf_kecil} IN ({benar})",
        f"{nilai} IS NULL OR {huruf_kecil} NOT IN ({benar}, {salah})",
    )


PESAN_TIPE: dict[TipeKolom, str] = {
    "teks": "tidak boleh kosong",
    "rupiah": "harus bilangan bulat rupiah lebih dari nol",
    "logika": "harus bernilai true/false, 1/0, atau ya/tidak",
}


class Gudang:
    """Basis data DuckDB dalam memori yang menampung tabel tender, penawaran, dan penyaluran."""

    def __init__(self) -> None:
        """Buka koneksi dalam memori tanpa pemuatan ekstensi otomatis."""
        self._koneksi = duckdb.connect(
            ":memory:",
            config=dict(KONFIGURASI),
        )
        self._terkunci = False

    def __enter__(self) -> Gudang:
        """Kembalikan gudang untuk dipakai dalam blok ``with``."""
        return self

    def __exit__(self, *_: object) -> None:
        """Tutup koneksi."""
        self._koneksi.close()

    def muat(self, tabel: str, jalur: Path) -> int:
        """Muat dan validasi satu berkas ke tabel bernama ``tabel``; kembalikan jumlah baris."""
        if self._terkunci:
            raise GalatDataError("gudang sudah dikunci; berkas baru tidak dapat dimuat")
        skema = SKEMA[tabel]
        pembaca = _pembaca(jalur)
        try:
            self._koneksi.execute(
                f"CREATE OR REPLACE TEMP TABLE mentah AS "  # noqa: S608 - nama pembaca dari daftar tetap
                f"SELECT row_number() OVER () AS baris, * FROM {pembaca}(?)",
                [str(jalur)],
            )
        except duckdb.Error as galat:
            raise GalatDataError(f"berkas {jalur.name} tidak dapat dibaca: {galat}") from galat

        kolom_ada = {
            baris[0]
            for baris in self._koneksi.execute(
                "SELECT column_name FROM (DESCRIBE mentah)"
            ).fetchall()
        }
        hilang = [k for k, _ in skema if k not in kolom_ada]
        if hilang:
            raise GalatDataError(f"berkas {jalur.name} tidak memiliki kolom: {', '.join(hilang)}")

        pilihan = []
        for kolom, tipe in skema:
            konversi, tidak_sah = _ekspresi_kolom(kolom, tipe)
            salah = self._koneksi.execute(
                f"SELECT baris FROM mentah WHERE {tidak_sah} ORDER BY baris LIMIT 3"  # noqa: S608
            ).fetchall()
            if salah:
                nomor = ", ".join(str(b[0]) for b in salah)
                raise GalatDataError(
                    f"berkas {jalur.name}, kolom {kolom} {PESAN_TIPE[tipe]} (baris data {nomor})"
                )
            pilihan.append(f"{konversi} AS {_kutip(kolom)}")

        kunci = ", ".join(_kutip(k) for k in KUNCI_UNIK[tabel])
        self._koneksi.execute(
            f"CREATE OR REPLACE TABLE {_kutip(tabel)} AS "  # noqa: S608
            f"SELECT {', '.join(pilihan)} FROM mentah ORDER BY baris"
        )
        self._koneksi.execute("DROP TABLE mentah")
        ganda = self._koneksi.execute(
            f"SELECT {kunci} FROM {_kutip(tabel)} GROUP BY ALL HAVING count(*) > 1 LIMIT 1"  # noqa: S608
        ).fetchone()
        if ganda is not None:
            raise GalatDataError(
                f"berkas {jalur.name} memiliki baris ganda untuk ({', '.join(KUNCI_UNIK[tabel])}):"
                f" {', '.join(map(str, ganda))}"
            )
        hasil = self._koneksi.execute(f"SELECT count(*) FROM {_kutip(tabel)}").fetchone()  # noqa: S608
        return int(hasil[0]) if hasil else 0

    def kunci(self) -> None:
        """Matikan akses berkas eksternal dan kunci konfigurasi koneksi."""
        self._koneksi.execute("SET enable_external_access = false")
        self._koneksi.execute("SET lock_configuration = true")
        self._terkunci = True

    def periksa_rujukan(self) -> None:
        """Pastikan setiap penawaran merujuk tender yang ada."""
        yatim = self._koneksi.execute(
            "SELECT DISTINCT p.id_tender FROM penawaran p ANTI JOIN tender t USING (id_tender) "
            "ORDER BY 1 LIMIT 3"
        ).fetchall()
        if yatim:
            daftar = ", ".join(str(b[0]) for b in yatim)
            raise GalatDataError(f"penawaran merujuk tender yang tidak ada: {daftar}")

    def tender(self) -> tuple[Tender, ...]:
        """Ambil seluruh tender sebagai objek inti."""
        baris = self._koneksi.execute(
            "SELECT id_tender, satker, kategori, nilai_hps FROM tender"
        ).fetchall()
        return tuple(Tender(str(a), str(b), str(c), int(d)) for a, b, c, d in baris)

    def penawaran(self) -> tuple[Penawaran, ...]:
        """Ambil seluruh penawaran sebagai objek inti."""
        baris = self._koneksi.execute(
            "SELECT id_tender, id_penyedia, nilai_penawaran, pemenang FROM penawaran"
        ).fetchall()
        return tuple(Penawaran(str(a), str(b), int(c), bool(d)) for a, b, c, d in baris)

    def penyaluran(self) -> tuple[Penyaluran, ...]:
        """Ambil seluruh catatan penyaluran sebagai objek inti."""
        baris = self._koneksi.execute(
            "SELECT id_penyaluran, wilayah, program, nilai FROM penyaluran"
        ).fetchall()
        return tuple(Penyaluran(str(a), str(b), str(c), int(d)) for a, b, c, d in baris)

    def ringkas_satker(self) -> tuple[RingkasanSatker, ...]:
        """Rekap jumlah tender, total HPS, dan porsi tender berpenawar tunggal per satker."""
        baris = self._koneksi.execute(
            """
            WITH peserta AS (
                SELECT id_tender, count(DISTINCT id_penyedia) AS n
                FROM penawaran GROUP BY id_tender
            )
            SELECT t.satker,
                   count(*) AS jumlah_tender,
                   sum(t.nilai_hps)::BIGINT AS total_hps,
                   avg(p.n) AS rata_rata_penawar,
                   avg(CASE WHEN p.n = 1 THEN 1.0 ELSE 0.0 END) AS porsi_tunggal
            FROM tender t JOIN peserta p USING (id_tender)
            GROUP BY t.satker ORDER BY t.satker
            """
        ).fetchall()
        return tuple(
            RingkasanSatker(str(s), int(j), int(h), float(r), float(p)) for s, j, h, r, p in baris
        )


def baca_kolom_angka(
    jalur: Path, kolom: str, kelompok: str | None = None
) -> dict[str, list[float]]:
    """Baca satu kolom angka dari berkas apa pun, opsional dikelompokkan menurut kolom lain.

    Nilai yang tidak dapat diubah menjadi angka dilewati. Tanpa ``kelompok``,
    seluruh nilai berada di bawah kunci ``"semua"``.
    """
    pembaca = _pembaca(jalur)
    with duckdb.connect(":memory:", config=dict(KONFIGURASI)) as koneksi:
        try:
            koneksi.execute(
                f"CREATE TEMP TABLE sumber AS SELECT * FROM {pembaca}(?)",  # noqa: S608
                [str(jalur)],
            )
        except duckdb.Error as galat:
            raise GalatDataError(f"berkas {jalur.name} tidak dapat dibaca: {galat}") from galat
        koneksi.execute("SET enable_external_access = false")
        tersedia = {
            b[0] for b in koneksi.execute("SELECT column_name FROM (DESCRIBE sumber)").fetchall()
        }
        diminta: Sequence[str] = [kolom] if kelompok is None else [kolom, kelompok]
        tidak_ada = [k for k in diminta if k not in tersedia]
        if tidak_ada:
            raise GalatDataError(
                f"kolom tidak ditemukan: {', '.join(tidak_ada)}; "
                f"kolom tersedia: {', '.join(sorted(tersedia))}"
            )
        angka = f"TRY_CAST(trim(CAST({_kutip(kolom)} AS VARCHAR)) AS DOUBLE)"
        label = "'semua'" if kelompok is None else f"CAST({_kutip(kelompok)} AS VARCHAR)"
        baris = koneksi.execute(
            f"SELECT {label} AS label, {angka} AS nilai FROM sumber WHERE {angka} IS NOT NULL"  # noqa: S608
        ).fetchall()
    hasil: defaultdict[str, list[float]] = defaultdict(list)
    for label_baris, nilai in baris:
        hasil[str(label_baris)].append(float(nilai))
    return dict(hasil)
