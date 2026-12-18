"""Fungsi statistik dasar yang tidak tersedia di pustaka standar Python."""

import math


def peluang_ekor_chi_kuadrat(statistik: float, derajat_bebas: int) -> float:
    """Kembalikan P(X >= statistik) untuk X berdistribusi chi-kuadrat.

    Memakai bentuk tertutup fungsi gamma tak lengkap atas untuk derajat bebas
    bilangan bulat: penjumlahan berhingga untuk derajat bebas genap, dan fungsi
    galat komplementer ditambah penjumlahan berhingga untuk derajat bebas ganjil.
    Setiap suku dihitung dalam ruang logaritma agar tidak meluap pada statistik besar.
    """
    if derajat_bebas < 1:
        raise ValueError("derajat bebas harus bilangan bulat positif")
    if math.isnan(statistik):
        raise ValueError("statistik chi-kuadrat tidak boleh NaN")
    if statistik <= 0:
        return 1.0
    if math.isinf(statistik):
        return 0.0

    y = statistik / 2
    if y == 0:  # statistik subnormal: setengahnya membulat ke nol
        return 1.0
    log_y = math.log(y)
    if derajat_bebas % 2 == 0:
        suku = (math.exp(-y + i * log_y - math.lgamma(i + 1)) for i in range(derajat_bebas // 2))
        peluang = math.fsum(suku)
    else:
        suku = (
            math.exp(-y + (i - 0.5) * log_y - math.lgamma(i + 0.5))
            for i in range(1, derajat_bebas // 2 + 1)
        )
        peluang = math.erfc(math.sqrt(y)) + math.fsum(suku)
    return min(1.0, max(0.0, peluang))
