"""Grafik SVG statis untuk laporan HTML: batang digit teramati dan garis acuan Benford.

Warna tidak ditulis di sini; setiap elemen memakai kelas CSS yang nilainya
ditetapkan oleh lembar gaya laporan untuk mode terang dan gelap.
"""

from __future__ import annotations

from html import escape
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from jejak_dana.core.benford import HasilBenford

LEBAR = 320
TINGGI = 190
KIRI = 34
KANAN = 8
ATAS = 12
BAWAH = 26
TEBAL_BATANG = 18
SUDUT = 4


def _batang(x: float, y_atas: float, y_dasar: float, lebar: float) -> str:
    """Jalur batang dengan sudut membulat di ujung data dan siku di garis dasar."""
    tinggi = y_dasar - y_atas
    r = min(SUDUT, tinggi, lebar / 2)
    return (
        f"M{x:.1f},{y_dasar:.1f}V{y_atas + r:.1f}"
        f"Q{x:.1f},{y_atas:.1f} {x + r:.1f},{y_atas:.1f}"
        f"H{x + lebar - r:.1f}"
        f"Q{x + lebar:.1f},{y_atas:.1f} {x + lebar:.1f},{y_atas + r:.1f}"
        f"V{y_dasar:.1f}Z"
    )


def skala_atas(hasil: tuple[HasilBenford, ...]) -> float:
    """Batas atas sumbu proporsi bersama, dibulatkan ke kelipatan 0,05."""
    puncak = max(max(*h.proporsi, *h.harapan) for h in hasil)
    return max(0.05, -(-puncak // 0.05) * 0.05)


def grafik_digit(hasil: HasilBenford, judul: str, batas_atas: float) -> str:
    """Kembalikan elemen ``<svg>`` berisi batang proporsi teramati dan tanda harapan."""
    lebar_plot = LEBAR - KIRI - KANAN
    tinggi_plot = TINGGI - ATAS - BAWAH
    y_dasar = ATAS + tinggi_plot
    langkah = lebar_plot / len(hasil.digit)

    def y(proporsi: float) -> float:
        return y_dasar - proporsi / batas_atas * tinggi_plot

    bagian = [
        f'<svg class="grafik" viewBox="0 0 {LEBAR} {TINGGI}" role="img" '
        f'aria-label="{escape(judul)}">'
    ]
    jumlah_garis = round(batas_atas / 0.05)
    for i in range(jumlah_garis + 1):
        nilai = i * 0.05
        posisi = y(nilai)
        bagian.append(
            f'<line class="kisi" x1="{KIRI}" x2="{LEBAR - KANAN}" '
            f'y1="{posisi:.1f}" y2="{posisi:.1f}"/>'
            f'<text class="sumbu" x="{KIRI - 6}" y="{posisi + 3.5:.1f}" '
            f'text-anchor="end">{nilai * 100:.0f}%</text>'
        )
    for i, digit in enumerate(hasil.digit):
        tengah = KIRI + langkah * (i + 0.5)
        teramati, harapan = hasil.proporsi[i], hasil.harapan[i]
        keterangan = (
            f"Digit {digit}: teramati {teramati * 100:.1f}%, "
            f"harapan Benford {harapan * 100:.1f}%, Z {hasil.z[i]:.2f}"
        )
        y_acuan = y(harapan)
        bagian.append(
            f'<g class="titik-data" tabindex="0"><title>{keterangan}</title>'
            f'<rect class="sasaran" x="{tengah - langkah / 2:.1f}" y="{ATAS}" '
            f'width="{langkah:.1f}" height="{tinggi_plot}"/>'
            f'<path class="batang" '
            f'd="{_batang(tengah - TEBAL_BATANG / 2, y(teramati), y_dasar, TEBAL_BATANG)}"/>'
            f'<line class="acuan" x1="{tengah - langkah / 2 + 2:.1f}" '
            f'x2="{tengah + langkah / 2 - 2:.1f}" y1="{y_acuan:.1f}" y2="{y_acuan:.1f}"/></g>'
            f'<text class="sumbu" x="{tengah:.1f}" y="{TINGGI - 8}" '
            f'text-anchor="middle">{digit}</text>'
        )
    bagian.append(
        f'<line class="dasar" x1="{KIRI}" x2="{LEBAR - KANAN}" '
        f'y1="{y_dasar}" y2="{y_dasar}"/></svg>'
    )
    return "".join(bagian)
