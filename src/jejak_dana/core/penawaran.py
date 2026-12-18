"""Penyaring harga penawaran per tender: jumlah penawar, sebaran harga, dan kedekatan dengan HPS."""

import math
import statistics
from collections.abc import Sequence
from dataclasses import dataclass

from jejak_dana.core.model import Penawaran, Tender


@dataclass(frozen=True, slots=True)
class RingkasanTender:
    """Statistik penawaran satu tender. ``None`` berarti statistik tidak terdefinisi."""

    id_tender: str
    satker: str
    jumlah_penawar: int
    koefisien_variasi: float | None
    jarak_relatif: float | None
    rasio_pemenang_hps: float | None


def koefisien_variasi(harga: Sequence[int]) -> float | None:
    """Simpangan baku populasi dibagi rata-rata; butuh minimal dua penawaran."""
    if len(harga) < 2:
        return None
    rata_rata = statistics.fmean(harga)
    if rata_rata <= 0:
        return None
    return statistics.pstdev(harga) / rata_rata


def jarak_relatif(harga: Sequence[int]) -> float | None:
    """Selisih dua harga terendah dibagi simpangan baku harga yang kalah.

    Butuh minimal tiga penawaran. Bila harga yang kalah identik tetapi ada
    selisih dengan harga terendah, hasilnya tak hingga.
    """
    if len(harga) < 3:
        return None
    urut = sorted(harga)
    selisih = urut[1] - urut[0]
    simpangan = statistics.pstdev(urut[1:])
    if simpangan == 0:
        return math.inf if selisih > 0 else None
    return selisih / simpangan


def rasio_pemenang_hps(tender: Tender, penawaran: Sequence[Penawaran]) -> float | None:
    """Harga pemenang terendah dibagi HPS; ``None`` bila tidak ada pemenang atau HPS nol."""
    harga_menang = [p.nilai for p in penawaran if p.pemenang]
    if not harga_menang or tender.nilai_hps <= 0:
        return None
    return min(harga_menang) / tender.nilai_hps


def ringkas_tender(tender: Tender, penawaran: Sequence[Penawaran]) -> RingkasanTender:
    """Hitung seluruh penyaring harga untuk satu tender."""
    asing = {p.id_tender for p in penawaran} - {tender.id_tender}
    if asing:
        raise ValueError(f"penawaran untuk tender lain ikut diberikan: {sorted(asing)}")
    harga = [p.nilai for p in penawaran]
    return RingkasanTender(
        id_tender=tender.id_tender,
        satker=tender.satker,
        jumlah_penawar=len({p.id_penyedia for p in penawaran}),
        koefisien_variasi=koefisien_variasi(harga),
        jarak_relatif=jarak_relatif(harga),
        rasio_pemenang_hps=rasio_pemenang_hps(tender, penawaran),
    )
