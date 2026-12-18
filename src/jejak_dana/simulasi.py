"""Pembangkit data simulasi pengadaan dan penyaluran bantuan sosial.

Seluruh entitas bersifat fiktif: satuan kerja, penyedia, wilayah, dan program
diberi kode simulasi, dan nilai rupiah dibangkitkan dari distribusi acak berbenih.
Data ini tidak mewakili statistik resmi kementerian atau lembaga mana pun.
Dua pola ditanam secara sengaja agar alur deteksi dapat diperiksa:

1. Satu kelompok empat penyedia yang hanya menawar di antara mereka sendiri,
   bergiliran menang, dengan penawaran pendamping sedikit di atas pemenang.
2. Satu wilayah penyaluran yang nilainya disusun dengan pembulatan buatan,
   sehingga digit pertama tampak wajar tetapi digit kedua menyimpang.
"""

import math
import random
from dataclasses import dataclass

from jejak_dana.core.model import Penawaran, Penyaluran, Tender

KATEGORI = ("Barang", "Pekerjaan Konstruksi", "Jasa Konsultansi", "Jasa Lainnya")
PROGRAM = (
    "Bantuan pangan (simulasi)",
    "Bantuan pendidikan (simulasi)",
    "Rehabilitasi rumah (simulasi)",
)
ANGGOTA_KARTEL = ("PNY-051", "PNY-052", "PNY-053", "PNY-054")
SATKER_KARTEL = ("SATKER-SIM-03", "SATKER-SIM-06")
WILAYAH_REKAYASA = "WILAYAH-SIM-07"


@dataclass(frozen=True, slots=True)
class DatasetSimulasi:
    """Data simulasi beserta pola yang ditanam sebagai kunci jawaban."""

    tender: tuple[Tender, ...]
    penawaran: tuple[Penawaran, ...]
    penyaluran: tuple[Penyaluran, ...]
    anggota_kartel: tuple[str, ...]
    tender_kartel: tuple[str, ...]
    wilayah_rekayasa: str


def _ribuan(nilai: float) -> int:
    return max(1000, round(nilai / 1000) * 1000)


def _log_seragam(acak: random.Random, orde_bawah: float, orde_atas: float) -> float:
    return float(10 ** acak.uniform(orde_bawah, orde_atas))


def _tender_wajar(
    acak: random.Random, tender: Tender, penyedia_satker: list[str]
) -> list[Penawaran]:
    jumlah = acak.choices(range(1, 8), weights=(8, 14, 22, 22, 16, 10, 8))[0]
    peserta = acak.sample(penyedia_satker, jumlah)
    harga = {p: _ribuan(tender.nilai_hps * acak.uniform(0.80, 0.995)) for p in peserta}
    pemenang = min(harga, key=lambda p: (harga[p], p))
    return [Penawaran(tender.id_tender, p, h, p == pemenang) for p, h in harga.items()]


def _tender_kartel(acak: random.Random, tender: Tender, giliran: str) -> list[Penawaran]:
    harga_menang = _ribuan(tender.nilai_hps * acak.uniform(0.968, 0.992))
    pendamping = [p for p in ANGGOTA_KARTEL if p != giliran]
    peserta = acak.sample(pendamping, acak.choice((2, 3)))
    hasil = [Penawaran(tender.id_tender, giliran, harga_menang, pemenang=True)]
    hasil.extend(
        Penawaran(
            tender.id_tender, p, _ribuan(harga_menang * acak.uniform(1.021, 1.034)), pemenang=False
        )
        for p in peserta
    )
    return hasil


def _nilai_rekayasa(acak: random.Random) -> int:
    nilai = _log_seragam(acak, 6.0, 9.0)
    orde = math.floor(math.log10(nilai))
    digit_pertama = int(nilai // 10**orde)
    digit_kedua = acak.choices(range(10), weights=(30, 4, 6, 4, 4, 24, 4, 6, 4, 14))[0]
    return int((digit_pertama * 10 + digit_kedua) * 10 ** (orde - 1))


def bangkitkan(
    benih: int = 2026,
    jumlah_tender: int = 1200,
    jumlah_tender_kartel: int = 48,
    jumlah_wilayah: int = 10,
) -> DatasetSimulasi:
    """Bangkitkan dataset simulasi yang sama persis untuk benih yang sama."""
    if jumlah_tender_kartel >= jumlah_tender or jumlah_wilayah < 7:
        raise ValueError("jumlah tender kartel harus lebih kecil dari jumlah tender, wilayah >= 7")
    acak = random.Random(benih)  # noqa: S311 - data simulasi, bukan kriptografi
    satker = [f"SATKER-SIM-{i:02d}" for i in range(1, 9)]
    penyedia_umum = [f"PNY-{i:03d}" for i in range(1, 51)]
    penyedia_per_satker = {s: acak.sample(penyedia_umum, 22) for s in satker}

    indeks_kartel = set(acak.sample(range(jumlah_tender), jumlah_tender_kartel))
    tender: list[Tender] = []
    penawaran: list[Penawaran] = []
    tender_kartel: list[str] = []
    for i in range(jumlah_tender):
        kartel = i in indeks_kartel
        t = Tender(
            id_tender=f"TDR-2025-{i + 1:04d}",
            satker=acak.choice(SATKER_KARTEL if kartel else satker),
            kategori=acak.choice(KATEGORI),
            nilai_hps=_ribuan(_log_seragam(acak, 7.0, 10.0)),
        )
        tender.append(t)
        if kartel:
            giliran = ANGGOTA_KARTEL[len(tender_kartel) % len(ANGGOTA_KARTEL)]
            penawaran.extend(_tender_kartel(acak, t, giliran))
            tender_kartel.append(t.id_tender)
        else:
            penawaran.extend(_tender_wajar(acak, t, penyedia_per_satker[t.satker]))

    penyaluran: list[Penyaluran] = []
    for w in range(1, jumlah_wilayah + 1):
        wilayah = f"WILAYAH-SIM-{w:02d}"
        for _ in range(acak.randint(1500, 2200)):
            nilai = (
                _nilai_rekayasa(acak)
                if wilayah == WILAYAH_REKAYASA
                else _ribuan(_log_seragam(acak, 6.0, 9.0))
            )
            penyaluran.append(
                Penyaluran(
                    id_penyaluran=f"SAL-{len(penyaluran) + 1:05d}",
                    wilayah=wilayah,
                    program=acak.choice(PROGRAM),
                    nilai=nilai,
                )
            )

    return DatasetSimulasi(
        tender=tuple(tender),
        penawaran=tuple(penawaran),
        penyaluran=tuple(penyaluran),
        anggota_kartel=ANGGOTA_KARTEL,
        tender_kartel=tuple(tender_kartel),
        wilayah_rekayasa=WILAYAH_REKAYASA,
    )
