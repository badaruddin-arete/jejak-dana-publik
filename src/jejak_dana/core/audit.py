"""Alur audit lengkap: menyatukan penyaring harga, graf kolusi, dan uji Benford."""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field

from jejak_dana.core.benford import DataTidakCukupError, HasilBenford, JenisDigit, uji_benford
from jejak_dana.core.kolusi import (
    MIN_TENDER_BERSAMA,
    UKURAN_KELOMPOK_MINIMUM,
    KelompokPenawar,
    deteksi_kelompok,
)
from jejak_dana.core.model import Penawaran, Penyaluran, Tender
from jejak_dana.core.penawaran import ringkas_tender
from jejak_dana.core.skor import Ambang, SkorTender, skor_tender


@dataclass(frozen=True, slots=True)
class Konfigurasi:
    """Parameter audit yang dapat diubah dari baris perintah."""

    ambang: Ambang = field(default_factory=Ambang)
    min_tender_bersama: int = MIN_TENDER_BERSAMA
    ukuran_kelompok_minimum: int = UKURAN_KELOMPOK_MINIMUM
    benih: int = 0


@dataclass(frozen=True, slots=True)
class BenfordWilayah:
    """Hasil uji digit pertama dan kedua untuk satu wilayah penyaluran."""

    wilayah: str
    pertama: HasilBenford
    kedua: HasilBenford


@dataclass(frozen=True, slots=True)
class HasilAudit:
    """Keluaran audit yang siap diekspor atau ditampilkan."""

    skor: tuple[SkorTender, ...]
    kelompok: tuple[KelompokPenawar, ...]
    benford_wilayah: tuple[BenfordWilayah, ...]
    benford_penawaran_menang: HasilBenford | None
    jumlah_tender: int
    jumlah_penawaran: int
    jumlah_penyaluran: int


def _uji_wilayah(penyaluran: Sequence[Penyaluran]) -> tuple[BenfordWilayah, ...]:
    per_wilayah: defaultdict[str, list[float]] = defaultdict(list)
    for p in penyaluran:
        per_wilayah[p.wilayah].append(p.nilai)
    hasil = []
    for wilayah, nilai in sorted(per_wilayah.items()):
        try:
            pertama = uji_benford(nilai, JenisDigit.PERTAMA)
            kedua = uji_benford(nilai, JenisDigit.KEDUA)
        except DataTidakCukupError:
            continue
        if not kedua.layak_diuji():
            continue
        hasil.append(BenfordWilayah(wilayah=wilayah, pertama=pertama, kedua=kedua))
    return tuple(sorted(hasil, key=lambda h: (-h.kedua.mad, h.wilayah)))


def _uji_penawaran_menang(penawaran: Sequence[Penawaran]) -> HasilBenford | None:
    try:
        return uji_benford([p.nilai for p in penawaran if p.pemenang], JenisDigit.PERTAMA)
    except DataTidakCukupError:
        return None


def jalankan_audit(
    tender: Sequence[Tender],
    penawaran: Sequence[Penawaran],
    penyaluran: Sequence[Penyaluran],
    konfigurasi: Konfigurasi | None = None,
) -> HasilAudit:
    """Jalankan seluruh penyaring dan kembalikan hasil yang terurut menurut prioritas."""
    konfigurasi = konfigurasi or Konfigurasi()
    id_dikenal = {t.id_tender for t in tender}
    if len(id_dikenal) != len(tender):
        raise ValueError("id_tender pada data tender harus unik")
    yatim = sorted({p.id_tender for p in penawaran} - id_dikenal)
    if yatim:
        raise ValueError(f"penawaran merujuk tender yang tidak ada: {yatim[:5]}")

    kelompok = deteksi_kelompok(
        penawaran,
        min_tender_bersama=konfigurasi.min_tender_bersama,
        ukuran_minimum=konfigurasi.ukuran_kelompok_minimum,
        benih=konfigurasi.benih,
    )
    tender_eksklusif = {t for k in kelompok if k.mencurigakan for t in k.tender_eksklusif}

    per_tender: defaultdict[str, list[Penawaran]] = defaultdict(list)
    for p in penawaran:
        per_tender[p.id_tender].append(p)
    skor = [
        skor_tender(
            ringkas_tender(t, per_tender[t.id_tender]),
            konfigurasi.ambang,
            dalam_kelompok_eksklusif=t.id_tender in tender_eksklusif,
        )
        for t in tender
        if per_tender[t.id_tender]
    ]
    return HasilAudit(
        skor=tuple(sorted(skor, key=lambda s: (-s.skor, s.ringkasan.id_tender))),
        kelompok=kelompok,
        benford_wilayah=_uji_wilayah(penyaluran),
        benford_penawaran_menang=_uji_penawaran_menang(penawaran),
        jumlah_tender=len(tender),
        jumlah_penawaran=len(penawaran),
        jumlah_penyaluran=len(penyaluran),
    )
