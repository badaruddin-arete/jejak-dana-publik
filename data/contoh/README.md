# Data contoh (simulasi)

Tiga berkas di folder ini dibangkitkan oleh `jejak-dana simulasi data/contoh --benih 2026`. **Seluruh isinya fiktif.** Kode satuan kerja (`SATKER-SIM-xx`), penyedia (`PNY-xxx`), wilayah (`WILAYAH-SIM-xx`), dan program bertanda *(simulasi)* tidak mewakili lembaga, perusahaan, daerah, atau penerima bantuan yang nyata. Nilai rupiah dibangkitkan dari distribusi acak berbenih dan bukan statistik resmi.

| Berkas | Baris | Isi |
| --- | --- | --- |
| `tender.csv` | 1.200 | Paket tender dengan satuan kerja, kategori, dan nilai HPS |
| `penawaran.csv` | 4.679 | Penawaran per penyedia beserta tanda pemenang |
| `penyaluran.csv` | 17.466 | Penyaluran bantuan per wilayah dan program |

Dua pola ditanam secara sengaja sebagai kunci jawaban:

1. Empat penyedia `PNY-051` sampai `PNY-054` hanya menawar di antara mereka sendiri pada 48 tender, bergiliran menang, dengan penawaran pendamping sedikit di atas pemenang.
2. Wilayah `WILAYAH-SIM-07` disusun dengan pembulatan buatan sehingga digit pertama tampak wajar tetapi digit kedua menyimpang.

Berkas memakai UTF-8 dengan BOM agar terbuka rapi di aplikasi lembar kerja. Data ini dilisensikan di bawah CC BY 4.0 (lihat `LICENSE-CONTENT` di akar repositori).
