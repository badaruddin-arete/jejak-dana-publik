from collections import Counter

import pytest

from jejak_dana.simulasi import DatasetSimulasi, bangkitkan


def test_benih_sama_menghasilkan_data_sama(dataset: DatasetSimulasi) -> None:
    assert bangkitkan() == dataset
    assert bangkitkan(benih=1).penawaran != dataset.penawaran


def test_ukuran_dan_penanda_simulasi(dataset: DatasetSimulasi) -> None:
    assert len(dataset.tender) == 1200
    assert len(dataset.tender_kartel) == 48
    assert all("-SIM-" in t.satker for t in dataset.tender)
    assert all("-SIM-" in p.wilayah for p in dataset.penyaluran)
    assert all("(simulasi)" in p.program for p in dataset.penyaluran)


def test_setiap_tender_tepat_satu_pemenang(dataset: DatasetSimulasi) -> None:
    pemenang = Counter(p.id_tender for p in dataset.penawaran if p.pemenang)
    assert set(pemenang) == {t.id_tender for t in dataset.tender}
    assert set(pemenang.values()) == {1}


def test_nilai_rupiah_positif(dataset: DatasetSimulasi) -> None:
    assert min(t.nilai_hps for t in dataset.tender) > 0
    assert min(p.nilai for p in dataset.penawaran) > 0
    assert min(p.nilai for p in dataset.penyaluran) > 0


@pytest.mark.parametrize(("tender", "kartel", "wilayah"), [(10, 10, 10), (100, 5, 6)])
def test_parameter_tidak_sah_ditolak(tender: int, kartel: int, wilayah: int) -> None:
    with pytest.raises(ValueError, match="kartel"):
        bangkitkan(jumlah_tender=tender, jumlah_tender_kartel=kartel, jumlah_wilayah=wilayah)
