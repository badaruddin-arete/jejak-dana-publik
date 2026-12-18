"""Uji kesesuaian Hukum Benford untuk digit pertama dan digit kedua.

Hasil uji adalah sinyal penyaringan untuk memprioritaskan pemeriksaan, bukan
bukti kecurangan. Data dengan nilai yang ditetapkan (misalnya bantuan bernilai
tetap) atau dibatasi ambang tidak diharapkan mengikuti Hukum Benford.
"""

import math
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum

from jejak_dana.core.statistik import peluang_ekor_chi_kuadrat

Z_KRITIS_5_PERSEN = 1.96
NILAI_MINIMUM = 10
UKURAN_MINIMUM = 1000
ALFA_BAKU = 0.01
RENTANG_ORDE_MINIMUM = 2.0


class JenisDigit(StrEnum):
    """Posisi digit yang diuji."""

    PERTAMA = "pertama"
    KEDUA = "kedua"


class Kesesuaian(StrEnum):
    """Kelas kesesuaian berdasarkan simpangan absolut rata-rata (MAD)."""

    SANGAT_SESUAI = "sangat sesuai"
    DAPAT_DITERIMA = "dapat diterima"
    MARGINAL = "marginal"
    TIDAK_SESUAI = "tidak sesuai"


# Batas atas MAD untuk tiga kelas pertama (Nigrini, 2012); di atasnya tidak sesuai.
AMBANG_MAD: dict[JenisDigit, tuple[float, float, float]] = {
    JenisDigit.PERTAMA: (0.006, 0.012, 0.015),
    JenisDigit.KEDUA: (0.008, 0.010, 0.012),
}

DIGIT: dict[JenisDigit, tuple[int, ...]] = {
    JenisDigit.PERTAMA: tuple(range(1, 10)),
    JenisDigit.KEDUA: tuple(range(10)),
}


class DataTidakCukupError(ValueError):
    """Tidak ada nilai yang memenuhi syarat untuk diuji."""


@dataclass(frozen=True, slots=True)
class HasilBenford:
    """Ringkasan satu uji Benford atas sekumpulan nilai."""

    jenis: JenisDigit
    n: int
    dikeluarkan: int
    digit: tuple[int, ...]
    frekuensi: tuple[int, ...]
    proporsi: tuple[float, ...]
    harapan: tuple[float, ...]
    z: tuple[float, ...]
    mad: float
    chi_kuadrat: float
    p_nilai: float
    kesesuaian: Kesesuaian
    rentang_orde: float

    @property
    def digit_menyimpang(self) -> tuple[int, ...]:
        """Digit dengan statistik Z di atas nilai kritis dua sisi 5 persen."""
        return tuple(d for d, z in zip(self.digit, self.z, strict=True) if z > Z_KRITIS_5_PERSEN)

    def menyimpang(self, alfa: float = ALFA_BAKU) -> bool:
        """Tandai penyimpangan bila MAD tidak sesuai dan uji chi-kuadrat menolak pada taraf alfa.

        MAD cenderung membesar pada sampel kecil, sedangkan chi-kuadrat cenderung
        menolak pada sampel sangat besar; mensyaratkan keduanya menahan kedua bias.
        """
        return self.kesesuaian is Kesesuaian.TIDAK_SESUAI and self.p_nilai < alfa

    def layak_diuji(self, ukuran_minimum: int = UKURAN_MINIMUM) -> bool:
        """Periksa syarat praktis: sampel cukup besar dan nilai mencakup beberapa orde besaran."""
        return self.n >= ukuran_minimum and self.rentang_orde >= RENTANG_ORDE_MINIMUM


def proporsi_harapan(jenis: JenisDigit) -> tuple[float, ...]:
    """Proporsi digit menurut Hukum Benford untuk posisi digit yang diminta."""
    if jenis is JenisDigit.PERTAMA:
        return tuple(math.log10(1 + 1 / d) for d in DIGIT[jenis])
    return tuple(
        math.fsum(math.log10(1 + 1 / (10 * k + d)) for k in range(1, 10)) for d in DIGIT[jenis]
    )


def digit_signifikan(nilai: float, posisi: int) -> int:
    """Ambil digit signifikan ke-``posisi`` (dimulai dari 1) dari bilangan positif berhingga."""
    if not math.isfinite(nilai) or nilai <= 0:
        raise ValueError("nilai harus bilangan positif berhingga")
    if not 1 <= posisi <= 15:
        raise ValueError("posisi digit harus antara 1 dan 15")
    mantisa = f"{nilai:.14e}".split("e", maxsplit=1)[0].replace(".", "")
    return int(mantisa[posisi - 1])


def klasifikasi_mad(mad: float, jenis: JenisDigit) -> Kesesuaian:
    """Petakan nilai MAD ke kelas kesesuaian."""
    sangat, diterima, marginal = AMBANG_MAD[jenis]
    if mad <= sangat:
        return Kesesuaian.SANGAT_SESUAI
    if mad <= diterima:
        return Kesesuaian.DAPAT_DITERIMA
    if mad <= marginal:
        return Kesesuaian.MARGINAL
    return Kesesuaian.TIDAK_SESUAI


def _statistik_z(teramati: float, harapan: float, n: int) -> float:
    selisih = abs(teramati - harapan)
    koreksi = 1 / (2 * n)
    pembilang = selisih - koreksi if koreksi < selisih else selisih
    return pembilang / math.sqrt(harapan * (1 - harapan) / n)


def uji_benford(
    nilai: Iterable[float],
    jenis: JenisDigit,
    nilai_minimum: float = NILAI_MINIMUM,
) -> HasilBenford:
    """Uji kesesuaian distribusi digit terhadap Hukum Benford.

    Nilai yang tidak berhingga, tidak positif, atau kurang dari ``nilai_minimum``
    dikeluarkan dan dihitung pada ``dikeluarkan``.
    """
    posisi = 1 if jenis is JenisDigit.PERTAMA else 2
    digit = DIGIT[jenis]
    frekuensi = dict.fromkeys(digit, 0)
    dikeluarkan = 0
    terkecil = math.inf
    terbesar = 0.0
    for x in nilai:
        if not math.isfinite(x) or x < nilai_minimum or x <= 0:
            dikeluarkan += 1
            continue
        frekuensi[digit_signifikan(x, posisi)] += 1
        terkecil = min(terkecil, x)
        terbesar = max(terbesar, x)

    n = sum(frekuensi.values())
    if n == 0:
        raise DataTidakCukupError("tidak ada nilai yang memenuhi syarat untuk uji Benford")

    harapan = proporsi_harapan(jenis)
    jumlah = tuple(frekuensi[d] for d in digit)
    proporsi = tuple(f / n for f in jumlah)
    mad = math.fsum(abs(p - e) for p, e in zip(proporsi, harapan, strict=True)) / len(digit)
    chi_kuadrat = math.fsum(
        (f - n * e) ** 2 / (n * e) for f, e in zip(jumlah, harapan, strict=True)
    )
    return HasilBenford(
        jenis=jenis,
        n=n,
        dikeluarkan=dikeluarkan,
        digit=digit,
        frekuensi=jumlah,
        proporsi=proporsi,
        harapan=harapan,
        z=tuple(_statistik_z(p, e, n) for p, e in zip(proporsi, harapan, strict=True)),
        mad=mad,
        chi_kuadrat=chi_kuadrat,
        p_nilai=peluang_ekor_chi_kuadrat(chi_kuadrat, len(digit) - 1),
        kesesuaian=klasifikasi_mad(mad, jenis),
        rentang_orde=math.log10(terbesar / terkecil),
    )
