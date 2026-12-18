"""Format angka gaya Indonesia: koma desimal, titik pemisah ribuan."""

TAK_HINGGA = float("inf")


def desimal(nilai: float | None, angka: int = 2) -> str:
    """Bilangan desimal dengan koma, misalnya ``0,771``; ``None`` menjadi tanda pisah."""
    if nilai is None:
        return "–"
    if nilai == TAK_HINGGA:
        return "∞"
    teks = f"{nilai:,.{angka}f}"
    return teks.replace(",", "\u2009").replace(".", ",")


def bulat(nilai: int) -> str:
    """Bilangan bulat dengan titik pemisah ribuan, misalnya ``17.466``."""
    return f"{nilai:,}".replace(",", ".")
