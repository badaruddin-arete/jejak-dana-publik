"""Skor prioritas pemeriksaan per tender dari gabungan indikator penyaring.

Skor 0 sampai 100 adalah urutan prioritas pemeriksaan, bukan peluang terjadinya
kecurangan. Setiap indikator memiliki bobot tetap yang terdokumentasi.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum

from jejak_dana.core.penawaran import RingkasanTender


class Indikator(StrEnum):
    """Sinyal penyaring yang dapat menyala pada satu tender."""

    PENAWAR_TUNGGAL = "penawar tunggal"
    VARIASI_RENDAH = "variasi harga rendah"
    JARAK_RELATIF_TINGGI = "jarak relatif tinggi"
    DEKAT_HPS = "harga pemenang dekat HPS"
    KELOMPOK_EKSKLUSIF = "seluruh penawar dari satu kelompok"


class Tingkat(StrEnum):
    """Tingkat prioritas pemeriksaan."""

    RENDAH = "rendah"
    SEDANG = "sedang"
    TINGGI = "tinggi"


BOBOT_BAKU: Mapping[Indikator, int] = {
    Indikator.PENAWAR_TUNGGAL: 25,
    Indikator.VARIASI_RENDAH: 20,
    Indikator.JARAK_RELATIF_TINGGI: 20,
    Indikator.DEKAT_HPS: 15,
    Indikator.KELOMPOK_EKSKLUSIF: 20,
}


@dataclass(frozen=True, slots=True)
class Ambang:
    """Ambang penyaring harga. Nilai baku adalah titik awal yang perlu dikalibrasi."""

    variasi_rendah: float = 0.03
    jarak_relatif_tinggi: float = 1.0
    rasio_hps_tinggi: float = 0.98
    bobot: Mapping[Indikator, int] = field(default_factory=lambda: dict(BOBOT_BAKU))

    def __post_init__(self) -> None:
        """Tolak bobot yang tidak lengkap, negatif, atau tidak berjumlah 100."""
        if set(self.bobot) != set(Indikator):
            raise ValueError("bobot harus mencakup setiap indikator tepat satu kali")
        if any(b < 0 for b in self.bobot.values()) or sum(self.bobot.values()) != 100:
            raise ValueError("bobot harus bilangan bulat tidak negatif yang berjumlah 100")


@dataclass(frozen=True, slots=True)
class SkorTender:
    """Skor prioritas satu tender beserta indikator yang menyala."""

    ringkasan: RingkasanTender
    indikator: tuple[Indikator, ...]
    skor: int
    tingkat: Tingkat


def indikator_tender(
    ringkasan: RingkasanTender, ambang: Ambang, *, dalam_kelompok_eksklusif: bool
) -> frozenset[Indikator]:
    """Tentukan indikator yang menyala untuk satu tender."""
    nyala: set[Indikator] = set()
    if ringkasan.jumlah_penawar == 1:
        nyala.add(Indikator.PENAWAR_TUNGGAL)
    cv = ringkasan.koefisien_variasi
    if cv is not None and cv < ambang.variasi_rendah:
        nyala.add(Indikator.VARIASI_RENDAH)
    rd = ringkasan.jarak_relatif
    if rd is not None and rd > ambang.jarak_relatif_tinggi:
        nyala.add(Indikator.JARAK_RELATIF_TINGGI)
    rasio = ringkasan.rasio_pemenang_hps
    if rasio is not None and rasio >= ambang.rasio_hps_tinggi:
        nyala.add(Indikator.DEKAT_HPS)
    if dalam_kelompok_eksklusif:
        nyala.add(Indikator.KELOMPOK_EKSKLUSIF)
    return frozenset(nyala)


def tingkat_skor(skor: int) -> Tingkat:
    """Petakan skor ke tingkat prioritas."""
    if not 0 <= skor <= 100:
        raise ValueError("skor harus di antara 0 dan 100")
    if skor >= 50:
        return Tingkat.TINGGI
    if skor >= 25:
        return Tingkat.SEDANG
    return Tingkat.RENDAH


def skor_tender(
    ringkasan: RingkasanTender, ambang: Ambang, *, dalam_kelompok_eksklusif: bool
) -> SkorTender:
    """Gabungkan indikator menjadi skor prioritas 0 sampai 100."""
    nyala = indikator_tender(ringkasan, ambang, dalam_kelompok_eksklusif=dalam_kelompok_eksklusif)
    skor = sum(ambang.bobot[i] for i in nyala)
    return SkorTender(
        ringkasan=ringkasan,
        indikator=tuple(i for i in Indikator if i in nyala),
        skor=skor,
        tingkat=tingkat_skor(skor),
    )
