"""Deteksi kelompok penawar pada graf ko-penawaran.

Dua penyedia terhubung bila mengikuti tender yang sama; bobot sisi adalah
jumlah tender bersama. Komunitas dicari dengan algoritma Louvain berbenih tetap
sehingga hasilnya dapat direproduksi. Ukuran kohesi dan eksklusivitas di sini
adalah operasionalisasi proyek ini, diilhami pendekatan Wachs dan Kertész (2019).
"""

from __future__ import annotations

import itertools
from collections import defaultdict
from dataclasses import dataclass
from typing import TYPE_CHECKING

import networkx as nx

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping, Sequence

    from jejak_dana.core.model import Penawaran

MIN_TENDER_BERSAMA = 3
UKURAN_KELOMPOK_MINIMUM = 3
AMBANG_KOHESI = 0.5
AMBANG_EKSKLUSIVITAS = 0.5


@dataclass(frozen=True, slots=True)
class KelompokPenawar:
    """Satu komunitas penyedia beserta ukuran keterikatannya."""

    anggota: tuple[str, ...]
    jumlah_tender: int
    tender_eksklusif: tuple[str, ...]
    kohesi: float
    eksklusivitas: float
    pemenang_berbeda: int

    @property
    def mencurigakan(self) -> bool:
        """Kohesi dan eksklusivitas sama-sama melewati ambang."""
        return self.kohesi >= AMBANG_KOHESI and self.eksklusivitas >= AMBANG_EKSKLUSIVITAS


def peta_tender(penawaran: Iterable[Penawaran]) -> dict[str, frozenset[str]]:
    """Petakan setiap penyedia ke himpunan tender yang diikutinya."""
    peta: defaultdict[str, set[str]] = defaultdict(set)
    for p in penawaran:
        peta[p.id_penyedia].add(p.id_tender)
    return {penyedia: frozenset(tender) for penyedia, tender in peta.items()}


def bangun_graf_kopenawaran(penawaran: Iterable[Penawaran]) -> nx.Graph[str]:
    """Bangun graf penyedia dengan bobot sisi sama dengan jumlah tender bersama."""
    peserta: defaultdict[str, set[str]] = defaultdict(set)
    for p in penawaran:
        peserta[p.id_tender].add(p.id_penyedia)

    bobot: defaultdict[tuple[str, str], int] = defaultdict(int)
    for penyedia in peserta.values():
        for pasangan in itertools.combinations(sorted(penyedia), 2):
            bobot[pasangan] += 1

    graf: nx.Graph[str] = nx.Graph()
    graf.add_nodes_from(sorted({p for penyedia in peserta.values() for p in penyedia}))
    for (a, b), w in sorted(bobot.items()):
        graf.add_edge(a, b, weight=w)
    return graf


def _jaccard(a: frozenset[str], b: frozenset[str]) -> float:
    return len(a & b) / len(a | b)


def ukur_kelompok(
    anggota: Sequence[str],
    tender_penyedia: Mapping[str, frozenset[str]],
    peserta_tender: Mapping[str, frozenset[str]],
    pemenang_tender: Mapping[str, frozenset[str]],
) -> KelompokPenawar:
    """Hitung kohesi, eksklusivitas, dan rotasi pemenang untuk satu himpunan penyedia.

    Kohesi adalah rata-rata indeks Jaccard himpunan tender antarpasangan anggota.
    Eksklusivitas adalah porsi tender yang diikuti anggota, dengan minimal dua
    penawar, yang seluruh penawarnya berasal dari kelompok.
    """
    if len(anggota) < 2:
        raise ValueError("kelompok harus beranggota minimal dua penyedia")
    himpunan = frozenset(anggota)
    pasangan = list(itertools.combinations(sorted(himpunan), 2))
    kohesi = sum(_jaccard(tender_penyedia[a], tender_penyedia[b]) for a, b in pasangan) / len(
        pasangan
    )
    tender = sorted(set().union(*(tender_penyedia[a] for a in himpunan)))
    eksklusif = tuple(
        t for t in tender if len(peserta_tender[t]) >= 2 and peserta_tender[t] <= himpunan
    )
    pemenang = set().union(*(pemenang_tender.get(t, frozenset()) for t in eksklusif))
    return KelompokPenawar(
        anggota=tuple(sorted(himpunan)),
        jumlah_tender=len(tender),
        tender_eksklusif=eksklusif,
        kohesi=kohesi,
        eksklusivitas=len(eksklusif) / len(tender),
        pemenang_berbeda=len(pemenang & himpunan),
    )


def deteksi_kelompok(
    penawaran: Sequence[Penawaran],
    min_tender_bersama: int = MIN_TENDER_BERSAMA,
    ukuran_minimum: int = UKURAN_KELOMPOK_MINIMUM,
    benih: int = 0,
) -> tuple[KelompokPenawar, ...]:
    """Cari komunitas penyedia yang sering menawar bersama.

    Sisi dengan tender bersama kurang dari ``min_tender_bersama`` dibuang sebelum
    komunitas dicari. Hasil diurutkan dari kelompok paling terikat.
    """
    if min_tender_bersama < 1 or ukuran_minimum < 2:
        raise ValueError("min_tender_bersama minimal 1 dan ukuran_minimum minimal 2")
    graf = bangun_graf_kopenawaran(penawaran)
    lemah = [
        (a, b)
        for a, b, atribut in graf.edges(data=True)
        if int(atribut["weight"]) < min_tender_bersama
    ]
    graf.remove_edges_from(lemah)
    graf.remove_nodes_from([n for n, derajat in graf.degree() if derajat == 0])
    if graf.number_of_edges() == 0:
        return ()

    peserta: defaultdict[str, set[str]] = defaultdict(set)
    pemenang: defaultdict[str, set[str]] = defaultdict(set)
    for p in penawaran:
        peserta[p.id_tender].add(p.id_penyedia)
        if p.pemenang:
            pemenang[p.id_tender].add(p.id_penyedia)
    peserta_beku = {t: frozenset(s) for t, s in peserta.items()}
    pemenang_beku = {t: frozenset(s) for t, s in pemenang.items()}
    tender_penyedia = peta_tender(penawaran)

    komunitas = nx.community.louvain_communities(graf, weight="weight", seed=benih)
    kelompok = [
        ukur_kelompok(sorted(k), tender_penyedia, peserta_beku, pemenang_beku)
        for k in komunitas
        if len(k) >= ukuran_minimum
    ]
    return tuple(sorted(kelompok, key=lambda k: (-k.kohesi * k.eksklusivitas, k.anggota)))
