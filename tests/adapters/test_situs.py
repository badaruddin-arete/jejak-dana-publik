from dataclasses import replace
from pathlib import Path
from xml.etree import ElementTree as ET

from jejak_dana.adapters.basisdata import RingkasanSatker
from jejak_dana.adapters.grafik import grafik_digit, skala_atas
from jejak_dana.adapters.situs import render_laporan, tulis_laporan
from jejak_dana.core.audit import HasilAudit

SATKER = (RingkasanSatker("SATKER-SIM-01", 10, 5_000_000_000, 3.2, 0.1),)


def test_grafik_adalah_svg_sah_dengan_sembilan_batang(hasil_audit: HasilAudit) -> None:
    hasil = hasil_audit.benford_wilayah[0].pertama
    svg = grafik_digit(hasil, "Digit <pertama>", skala_atas((hasil,)))
    akar = ET.fromstring(svg)
    ns = "{http://www.w3.org/2000/svg}"
    assert akar.get("aria-label") == "Digit <pertama>"
    assert len(akar.findall(f".//{ns}path")) + len(akar.findall(".//path")) == 9
    assert 'fill="' not in svg


def test_skala_atas_kelipatan_lima_persen(hasil_audit: HasilAudit) -> None:
    hasil = tuple(b.kedua for b in hasil_audit.benford_wilayah)
    batas = skala_atas(hasil)
    assert round(batas / 0.05, 9).is_integer()
    assert batas >= max(max(h.proporsi) for h in hasil)


def test_laporan_memuat_peringatan_dan_rujukan(hasil_audit: HasilAudit) -> None:
    html = render_laporan(hasil_audit, SATKER)
    assert html.startswith("<!doctype html>")
    assert '<html lang="id">' in html
    assert "Bukan bukti kecurangan." in html
    assert "https://doi.org/10.1080/02664760601004940" in html
    assert "WILAYAH-SIM-07" in html
    assert "<script" not in html


def test_teks_dari_data_di_escape(hasil_audit: HasilAudit) -> None:
    pertama = hasil_audit.skor[0]
    jahat = replace(
        pertama, ringkasan=replace(pertama.ringkasan, satker="<script>alert(1)</script>")
    )
    hasil = replace(hasil_audit, skor=(jahat, *hasil_audit.skor[1:]))
    satker = (replace(SATKER[0], satker="<img src=x onerror=1>"),)
    html = render_laporan(hasil, satker)
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html
    assert "<img src=x" not in html


def test_laporan_tanpa_kelompok_dan_benford(hasil_audit: HasilAudit, tmp_path: Path) -> None:
    kosong = replace(hasil_audit, kelompok=(), benford_wilayah=())
    jalur = tmp_path / "laporan.html"
    tulis_laporan(kosong, (), jalur)
    html = jalur.read_text(encoding="utf-8")
    assert "Prioritas pemeriksaan" in html or "prioritas" in html


def test_tanpa_data_benford_bagian_dilewati(hasil_audit: HasilAudit) -> None:
    kosong = replace(hasil_audit, benford_wilayah=(), benford_penawaran_menang=None)
    assert 'id="benford"' not in render_laporan(kosong, SATKER)
