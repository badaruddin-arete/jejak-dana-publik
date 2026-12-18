"""Laporan HTML statis satu berkas untuk GitHub Pages atau dibuka langsung di peramban.

Seluruh teks dari data masukan melewati :func:`html.escape`. Halaman tidak memuat
skrip, fon, atau sumber daya eksternal sehingga aman dibuka tanpa jaringan.
"""

from __future__ import annotations

from html import escape
from typing import TYPE_CHECKING

from jejak_dana import __version__
from jejak_dana.adapters.angka import bulat, desimal
from jejak_dana.adapters.gaya import GAYA
from jejak_dana.adapters.grafik import grafik_digit, skala_atas
from jejak_dana.core.skor import Tingkat

if TYPE_CHECKING:
    from pathlib import Path

    from jejak_dana.adapters.basisdata import RingkasanSatker
    from jejak_dana.core.audit import BenfordWilayah, HasilAudit
    from jejak_dana.core.benford import HasilBenford

BARIS_PRIORITAS = 25
RUJUKAN = (
    (
        "Diekmann, A. (2007). Not the First Digit! Using Benford's Law to Detect "
        "Fraudulent Scientific Data. Journal of Applied Statistics, 34(3), 321–329.",
        "10.1080/02664760601004940",
    ),
    (
        "Kössler, W., Lenz, H.-J., & Wang, X. D. (2024). Some new invariant sum tests "
        "and MAD tests for the assessment of Benford's law. Computational Statistics, "
        "39(7), 3779–3800.",
        "10.1007/s00180-024-01463-8",
    ),
    (
        "Wachs, J., & Kertész, J. (2019). A network approach to cartel detection in "
        "public auction markets. Scientific Reports, 9, 10818.",
        "10.1038/s41598-019-47198-1",
    ),
    (
        "Imhof, D., Karagök, Y., & Rutz, S. (2018). Screening for Bid Rigging: Does It "
        "Work? Journal of Competition Law & Economics, 14(2), 235–261.",
        "10.1093/joclec/nhy006",
    ),
    (
        "Lyra, M. S., Damásio, B., Pinheiro, F. L., & Bacao, F. (2022). Fraud, corruption, "
        "and collusion in public procurement activities, a systematic literature review "
        "on data-driven methods. Applied Network Science, 7, 83.",
        "10.1007/s41109-022-00523-6",
    ),
    (
        "Nigrini, M. J. (2012). Benford's Law: Applications for Forensic Accounting, "
        "Auditing, and Fraud Detection. Wiley.",
        "10.1002/9781119203094",
    ),
)


def _miliar(rupiah: int) -> str:
    return f"{desimal(rupiah / 1e9, 1)}\u00a0M"


def _status_benford(hasil: HasilBenford) -> str:
    if hasil.menyimpang():
        return '<span class="label label-tinggi">menyimpang</span>'
    return f'<span class="label">{escape(hasil.kesesuaian.value)}</span>'


def _kartu(angka: str, label: str, catatan: str) -> str:
    return (
        f'<div class="kartu"><p class="kartu-angka">{angka}</p>'
        f'<p class="kartu-label">{label}</p><p class="kartu-catatan">{catatan}</p></div>'
    )


def _bagian_ringkasan(hasil: HasilAudit) -> str:
    tinggi = sum(1 for s in hasil.skor if s.tingkat is Tingkat.TINGGI)
    curiga = sum(1 for k in hasil.kelompok if k.mencurigakan)
    menyimpang = sum(
        1 for b in hasil.benford_wilayah if b.pertama.menyimpang() or b.kedua.menyimpang()
    )
    return (
        '<section class="kartu-baris" aria-label="Ringkasan">'
        + "".join(
            (
                _kartu(
                    bulat(hasil.jumlah_tender),
                    "tender diperiksa",
                    f"{bulat(hasil.jumlah_penawaran)} penawaran",
                ),
                _kartu(bulat(tinggi), "prioritas tinggi", "skor gabungan 50 ke atas"),
                _kartu(
                    bulat(curiga),
                    "kelompok penawar eksklusif",
                    f"dari {bulat(len(hasil.kelompok))} komunitas terdeteksi",
                ),
                _kartu(
                    bulat(menyimpang),
                    "wilayah menyimpang dari Benford",
                    f"dari {bulat(len(hasil.benford_wilayah))} wilayah layak uji",
                ),
            )
        )
        + "</section>"
    )


def _pilih_wilayah(baris: tuple[BenfordWilayah, ...]) -> list[tuple[str, HasilBenford]]:
    """Wilayah menyimpang lebih dulu, lalu satu wilayah paling sesuai sebagai pembanding."""
    menyimpang = [b for b in baris if b.pertama.menyimpang() or b.kedua.menyimpang()]
    sesuai = [b for b in baris if b not in menyimpang]
    pilihan = [(f"{b.wilayah}, digit kedua", b.kedua) for b in menyimpang[:2]]
    if sesuai:
        pembanding = min(sesuai, key=lambda b: b.kedua.mad)
        pilihan.append((f"{pembanding.wilayah}, digit kedua (pembanding)", pembanding.kedua))
    return pilihan


def _bagian_benford(hasil: HasilAudit) -> str:
    panel = _pilih_wilayah(hasil.benford_wilayah)
    if hasil.benford_penawaran_menang is not None:
        panel.append(("Penawaran pemenang, digit pertama", hasil.benford_penawaran_menang))
    if not panel:
        return ""
    batas = skala_atas(tuple(h for _, h in panel))
    gambar = "".join(
        f'<figure class="panel"><figcaption>{escape(judul)}</figcaption>'
        f"{grafik_digit(h, judul, batas)}"
        f'<p class="panel-catatan">n {bulat(h.n)} · MAD {desimal(h.mad, 4)} · '
        f"{_status_benford(h)}</p></figure>"
        for judul, h in panel
    )
    baris_tabel = "".join(
        f'<tr><th scope="row">{escape(b.wilayah)}</th><td>{bulat(b.kedua.n)}</td>'
        f"<td>{desimal(b.pertama.mad, 4)}</td><td>{desimal(b.kedua.mad, 4)}</td>"
        f"<td>{desimal(b.kedua.p_nilai, 4)}</td>"
        f"<td>{_status_benford(b.kedua if b.kedua.menyimpang() else b.pertama)}</td></tr>"
        for b in hasil.benford_wilayah
    )
    return f"""
<section id="benford">
  <h2>Uji Benford per wilayah penyaluran</h2>
  <p class="pengantar">Wilayah yang nilainya direkayasa dapat lolos pada digit pertama, tetapi
  gagal pada digit kedua (Diekmann, 2007). Batang menunjukkan proporsi teramati; garis putus-putus
  menunjukkan proporsi harapan hukum Benford. Sebuah wilayah ditandai menyimpang bila MAD berada pada
  kelas <em>tidak sesuai</em> (Nigrini, 2012) <em>dan</em> uji khi-kuadrat menolak pada taraf 1%.</p>
  <div class="legenda" aria-hidden="true"><span><i class="kunci-batang"></i>Proporsi teramati</span>
  <span><i class="kunci-acuan"></i>Harapan Benford</span></div>
  <div class="panel-baris">{gambar}</div>
  <details><summary>Tabel seluruh wilayah</summary>
  <div class="gulir"><table>
    <thead><tr><th scope="col">Wilayah</th><th scope="col">n</th><th scope="col">MAD digit 1</th>
    <th scope="col">MAD digit 2</th><th scope="col">p digit 2</th><th scope="col">Status</th></tr></thead>
    <tbody>{baris_tabel}</tbody>
  </table></div></details>
</section>"""


def _bagian_kelompok(hasil: HasilAudit) -> str:
    if not hasil.kelompok:
        return ""
    baris = "".join(
        f'<tr><th scope="row">{escape(", ".join(k.anggota))}</th>'
        f"<td>{bulat(k.jumlah_tender)}</td><td>{bulat(len(k.tender_eksklusif))}</td>"
        f"<td>{desimal(k.kohesi)}</td><td>{desimal(k.eksklusivitas)}</td>"
        f"<td>{bulat(k.pemenang_berbeda)}</td>"
        f"<td>{'<span class="label label-tinggi">eksklusif</span>' if k.mencurigakan else '<span class="label">terbuka</span>'}</td></tr>"
        for k in hasil.kelompok
    )
    return f"""
<section id="kelompok">
  <h2>Kelompok penawar</h2>
  <p class="pengantar">Penyedia dihubungkan bila mengikuti sedikitnya tiga tender yang sama; komunitas
  dicari dengan algoritme Louvain. Kohesi adalah rerata kemiripan Jaccard himpunan tender antaranggota;
  eksklusivitas adalah porsi tender kelompok yang seluruh pesertanya anggota kelompok itu sendiri.
  Pola keduanya tinggi dengan pemenang bergiliran mengikuti temuan Wachs dan Kertész (2019).</p>
  <div class="gulir"><table>
    <thead><tr><th scope="col">Anggota</th><th scope="col">Tender</th><th scope="col">Eksklusif</th>
    <th scope="col">Kohesi</th><th scope="col">Eksklusivitas</th><th scope="col">Pemenang berbeda</th>
    <th scope="col">Status</th></tr></thead>
    <tbody>{baris}</tbody>
  </table></div>
</section>"""


def _bagian_prioritas(hasil: HasilAudit) -> str:
    baris = "".join(
        f'<tr><th scope="row">{escape(s.ringkasan.id_tender)}</th>'
        f"<td>{escape(s.ringkasan.satker)}</td><td>{bulat(s.ringkasan.jumlah_penawar)}</td>"
        f"<td>{desimal(s.ringkasan.koefisien_variasi, 3)}</td>"
        f"<td>{desimal(s.ringkasan.jarak_relatif)}</td>"
        f"<td>{desimal(s.ringkasan.rasio_pemenang_hps, 3)}</td>"
        f'<td class="indikator">{escape("; ".join(i.value for i in s.indikator)) or "–"}</td>'
        f"<td><strong>{s.skor}</strong></td>"
        f'<td><span class="label label-{s.tingkat.value}">{s.tingkat.value}</span></td></tr>'
        for s in hasil.skor[:BARIS_PRIORITAS]
    )
    return f"""
<section id="prioritas">
  <h2>Prioritas pemeriksaan tender</h2>
  <p class="pengantar">Skor 0–100 menjumlahkan bobot indikator yang menyala: penawar tunggal (25),
  koefisien variasi harga rendah (20), jarak relatif dua harga terendah tinggi (20), harga pemenang
  dekat HPS (15), dan seluruh penawar berasal dari satu kelompok eksklusif (20). Penyaring tunggal
  mudah menyala pada tender wajar; kombinasi beberapa penyaring jauh lebih tajam (Imhof dkk., 2018).
  Ditampilkan {BARIS_PRIORITAS} tender teratas.</p>
  <div class="gulir"><table class="padat">
    <thead><tr><th scope="col">Tender</th><th scope="col">Satker</th><th scope="col">Penawar</th>
    <th scope="col">KV</th><th scope="col">JR</th><th scope="col">Menang/HPS</th>
    <th scope="col">Indikator</th><th scope="col">Skor</th><th scope="col">Tingkat</th></tr></thead>
    <tbody>{baris}</tbody>
  </table></div>
</section>"""


def _bagian_satker(satker: tuple[RingkasanSatker, ...]) -> str:
    if not satker:
        return ""
    baris = "".join(
        f'<tr><th scope="row">{escape(s.satker)}</th><td>{bulat(s.jumlah_tender)}</td>'
        f"<td>{_miliar(s.total_hps)}</td><td>{desimal(s.rata_rata_penawar, 1)}</td>"
        f"<td>{desimal(s.porsi_penawar_tunggal * 100, 1)}%</td></tr>"
        for s in satker
    )
    return f"""
<section id="satker">
  <h2>Rekap satuan kerja</h2>
  <div class="gulir"><table>
    <thead><tr><th scope="col">Satker</th><th scope="col">Tender</th><th scope="col">Total HPS</th>
    <th scope="col">Rerata penawar</th><th scope="col">Penawar tunggal</th></tr></thead>
    <tbody>{baris}</tbody>
  </table></div>
</section>"""


def _bagian_rujukan() -> str:
    daftar = "".join(
        f'<li>{escape(teks)} <a href="https://doi.org/{doi}">doi:{doi}</a></li>'
        for teks, doi in RUJUKAN
    )
    return f'<section id="rujukan"><h2>Rujukan</h2><ol class="rujukan">{daftar}</ol></section>'


def render_laporan(hasil: HasilAudit, satker: tuple[RingkasanSatker, ...]) -> str:
    """Susun dokumen HTML lengkap dari hasil audit."""
    return f"""<!doctype html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="Laporan penyaringan anomali pengadaan dan penyaluran bantuan atas data simulasi.">
<title>Jejak Dana Publik · Laporan penyaringan</title>
<style>{GAYA}</style>
</head>
<body>
<header class="kepala">
  <div class="wadah">
    <p class="alis">Kemanusiaan · Akuntabilitas belanja publik</p>
    <h1>Jejak Dana Publik</h1>
    <p class="lede">Penyaringan anomali pengadaan dan penyaluran bantuan dengan hukum Benford,
    indikator harga penawaran, dan graf kopenawaran.</p>
    <p class="meta">jejak-dana {escape(__version__)} · data simulasi · seluruh entitas fiktif</p>
  </div>
</header>
<main class="wadah">
  <aside class="peringatan" role="note">
    <strong>Bukan bukti kecurangan.</strong> Halaman ini memprioritaskan pemeriksaan. Setiap temuan
    wajib dicocokkan dengan dokumen sumber sebelum disimpulkan. Data pada halaman ini dibangkitkan
    oleh perintah <code>jejak-dana simulasi</code> dan tidak mewakili instansi, penyedia, atau wilayah nyata.
  </aside>
  {_bagian_ringkasan(hasil)}
  {_bagian_benford(hasil)}
  {_bagian_kelompok(hasil)}
  {_bagian_prioritas(hasil)}
  {_bagian_satker(satker)}
  {_bagian_rujukan()}
</main>
<footer class="kaki"><div class="wadah">
  <p>Kode berlisensi Apache-2.0; dokumentasi, data simulasi, dan diagram berlisensi CC BY 4.0.
  © 2026 M. Badaruddin.</p>
</div></footer>
</body>
</html>
"""


def tulis_laporan(hasil: HasilAudit, satker: tuple[RingkasanSatker, ...], jalur: Path) -> None:
    """Tulis laporan HTML ke ``jalur`` dengan pengodean UTF-8."""
    jalur.write_text(render_laporan(hasil, satker), encoding="utf-8")
