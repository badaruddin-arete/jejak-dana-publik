"""Struktur data yang dipakai bersama oleh seluruh modul inti."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Tender:
    """Satu paket pengadaan beserta nilai harga perkiraan sendiri (HPS) dalam rupiah."""

    id_tender: str
    satker: str
    kategori: str
    nilai_hps: int


@dataclass(frozen=True, slots=True)
class Penawaran:
    """Satu penawaran harga dari satu penyedia pada satu tender."""

    id_tender: str
    id_penyedia: str
    nilai: int
    pemenang: bool


@dataclass(frozen=True, slots=True)
class Penyaluran:
    """Satu catatan penyaluran bantuan sosial per wilayah dan program."""

    id_penyaluran: str
    wilayah: str
    program: str
    nilai: int
