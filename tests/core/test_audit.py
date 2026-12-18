import pytest

from jejak_dana.core.audit import HasilAudit, Konfigurasi, jalankan_audit
from jejak_dana.core.model import Penawaran, Penyaluran, Tender
from jejak_dana.core.skor import Indikator
from jejak_dana.simulasi import DatasetSimulasi


def test_kartel_tanam_menjadi_kelompok_teratas(
    dataset: DatasetSimulasi, hasil_audit: HasilAudit
) -> None:
    teratas = hasil_audit.kelompok[0]
    assert teratas.anggota == dataset.anggota_kartel
    assert teratas.mencurigakan
    assert set(teratas.tender_eksklusif) == set(dataset.tender_kartel)


def test_seluruh_tender_kartel_berindikator_kelompok(
    dataset: DatasetSimulasi, hasil_audit: HasilAudit
) -> None:
    ditandai = {
        s.ringkasan.id_tender
        for s in hasil_audit.skor
        if Indikator.KELOMPOK_EKSKLUSIF in s.indikator
    }
    assert ditandai == set(dataset.tender_kartel)


def test_hanya_wilayah_rekayasa_yang_menyimpang(
    dataset: DatasetSimulasi, hasil_audit: HasilAudit
) -> None:
    menyimpang = [
        b for b in hasil_audit.benford_wilayah if b.pertama.menyimpang() or b.kedua.menyimpang()
    ]
    assert [b.wilayah for b in menyimpang] == [dataset.wilayah_rekayasa]
    rekayasa = menyimpang[0]
    assert not rekayasa.pertama.menyimpang()
    assert rekayasa.kedua.menyimpang()
    assert hasil_audit.benford_wilayah[0] is rekayasa


def test_penawaran_menang_mengikuti_benford(hasil_audit: HasilAudit) -> None:
    assert hasil_audit.benford_penawaran_menang is not None
    assert not hasil_audit.benford_penawaran_menang.menyimpang()


def test_skor_terurut_menurun(hasil_audit: HasilAudit) -> None:
    kunci = [(-s.skor, s.ringkasan.id_tender) for s in hasil_audit.skor]
    assert kunci == sorted(kunci)
    assert hasil_audit.jumlah_tender == len(hasil_audit.skor)


def test_tender_tanpa_penawaran_dilewati() -> None:
    tender = [Tender("T1", "S", "Barang", 100_000), Tender("T2", "S", "Barang", 100_000)]
    penawaran = [Penawaran("T1", "A", 90_000, pemenang=True)]
    hasil = jalankan_audit(tender, penawaran, ())
    assert [s.ringkasan.id_tender for s in hasil.skor] == ["T1"]
    assert hasil.benford_wilayah == ()


def test_tanpa_pemenang_tidak_ada_uji_penawaran_menang() -> None:
    tender = [Tender("T1", "S", "Barang", 100_000)]
    hasil = jalankan_audit(tender, [Penawaran("T1", "A", 90_000, pemenang=False)], ())
    assert hasil.benford_penawaran_menang is None


def test_id_tender_ganda_ditolak() -> None:
    tender = [Tender("T1", "S", "Barang", 1), Tender("T1", "S", "Barang", 2)]
    with pytest.raises(ValueError, match="unik"):
        jalankan_audit(tender, [], ())


def test_penawaran_yatim_ditolak() -> None:
    with pytest.raises(ValueError, match="tidak ada"):
        jalankan_audit([], [Penawaran("T9", "A", 1, pemenang=True)], ())


def test_konfigurasi_diteruskan(dataset: DatasetSimulasi) -> None:
    longgar = Konfigurasi(min_tender_bersama=10_000)
    hasil = jalankan_audit(dataset.tender, dataset.penawaran, (), longgar)
    assert hasil.kelompok == ()
    assert all(Indikator.KELOMPOK_EKSKLUSIF not in s.indikator for s in hasil.skor)


def test_wilayah_kecil_tidak_ikut_uji() -> None:
    penyaluran = [Penyaluran(f"A{i}", "KECIL", "X", 5) for i in range(20)]
    penyaluran += [Penyaluran(f"B{i}", "SEDANG", "X", 1_000 + 37 * i) for i in range(50)]
    hasil = jalankan_audit([], [], penyaluran)
    assert hasil.benford_wilayah == ()
    assert hasil.jumlah_penyaluran == 70
