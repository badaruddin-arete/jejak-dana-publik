# jejak-dana-publik

[![CI](https://github.com/badaruddin-arete/jejak-dana-publik/actions/workflows/ci.yml/badge.svg)](https://github.com/badaruddin-arete/jejak-dana-publik/actions/workflows/ci.yml)
[![Pages](https://github.com/badaruddin-arete/jejak-dana-publik/actions/workflows/pages.yml/badge.svg)](https://github.com/badaruddin-arete/jejak-dana-publik/actions/workflows/pages.yml)
[![codecov](https://codecov.io/gh/badaruddin-arete/jejak-dana-publik/graph/badge.svg)](https://codecov.io/gh/badaruddin-arete/jejak-dana-publik)
[![Kode: Apache-2.0](https://img.shields.io/badge/kode-Apache--2.0-blue.svg)](LICENSE)
[![Konten: CC BY 4.0](https://img.shields.io/badge/konten-CC%20BY%204.0-lightgrey.svg)](LICENSE-CONTENT)
[![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB.svg?logo=python&logoColor=white)](pyproject.toml)
[![Notion: pelacak riset](https://img.shields.io/badge/Notion-pelacak%20riset-000000?logo=notion&logoColor=white)](https://salt-pisces-192.notion.site/43995901f67181a7a98bd8befea240fe)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25375694.svg)](https://doi.org/10.5281/zenodo.25375694)

Penyaring statistik untuk audit pengadaan publik dan penyaluran bantuan sosial: uji hukum Benford pada digit pertama dan kedua, penyaring harga penawaran, dan deteksi kelompok penawar pada graf ko-penawaran.

> [!IMPORTANT]
> Keluaran `jejak-dana-publik` adalah **daftar prioritas pemeriksaan, bukan bukti kecurangan atau persekongkolan**. Pola yang ditandai bisa saja wajar. Setiap temuan wajib diverifikasi dengan dokumen sumber oleh pemeriksa yang berwenang. Seluruh data di repositori ini adalah simulasi.

## Ringkasan

`jejak-dana` membaca tiga tabel (tender, penawaran, dan penyaluran bantuan), lalu menjalankan tiga penyaring:

1. **Uji Benford dua digit per wilayah penyaluran.** Digit pertama dan kedua dinilai dengan MAD dan khi-kuadrat. Wilayah ditandai hanya bila kedua ukuran sepakat, dan hanya bila sampelnya layak diuji.
2. **Penyaring harga per tender.** Koefisien variasi penawaran, jarak relatif antara dua penawaran terendah, kedekatan harga pemenang dengan HPS, dan penawar tunggal.
3. **Kelompok penawar eksklusif.** Penyedia yang sering menawar bersama dihubungkan dalam graf, dikelompokkan dengan Louvain, lalu diperiksa kohesi dan eksklusivitasnya.

Hasilnya digabung menjadi skor 0–100 per tender dengan tiga tingkat prioritas, ditulis sebagai CSV atau Parquet, dan dirangkum dalam satu laporan HTML statis.

| Komponen | Isi |
| --- | --- |
| `src/jejak_dana/core` | Inti murni tanpa I/O: model data, uji Benford, penyaring harga, graf kolusi, skor |
| `src/jejak_dana/adapters` | DuckDB untuk membaca dan memvalidasi data, Polars untuk ekspor, CLI Typer, laporan HTML |
| `src/jejak_dana/simulasi.py` | Pembangkit dataset fiktif berbenih dengan dua pola tanam sebagai kunci jawaban |
| `data/contoh/` | 1.200 tender, 4.679 penawaran, 17.466 penyaluran simulasi |
| `tests/` | 152 uji unit dan uji properti Hypothesis |

## Masalah

Pemeriksa pengadaan dan penyaluran bantuan menghadapi ribuan transaksi dengan waktu pemeriksaan yang terbatas. Pemilihan sampel secara acak atau berdasarkan nilai terbesar mudah melewatkan pola yang hanya tampak bila banyak transaksi dibaca bersama: penawaran pendamping yang selalu sedikit lebih mahal, sekelompok penyedia yang bergiliran menang, atau nilai penyaluran yang dibulatkan secara buatan.

Tinjauan sistematis Lyra dkk. (2022) mencatat bahwa analisis jaringan makin relevan untuk persoalan ini karena data kasus yang sudah terbukti jarang tersedia, sehingga penyaring yang tidak membutuhkan data berlabel menjadi titik awal yang realistis. `jejak-dana-publik` menyatukan tiga penyaring yang dasar ilmiahnya jelas ke dalam satu perintah, dengan ambang yang dapat diperiksa dan diubah.

## Mulai cepat

Membutuhkan [uv](https://docs.astral.sh/uv/) dan Python 3.13.

```bash
git clone https://github.com/badaruddin-arete/jejak-dana-publik.git
cd jejak-dana-publik
uv sync
uv run jejak-dana audit data/contoh --keluaran hasil
```

Keluaran pada data contoh:

```text
1.200 tender, 4.679 penawaran, 17.466 penyaluran diperiksa
prioritas: tinggi 48, sedang 169, rendah 983

kelompok penawar eksklusif: 1 dari 4 komunitas
  PNY-051, PNY-052, PNY-053, PNY-054
    kohesi 0,77, eksklusivitas 1,00, 48 tender eksklusif, 4 pemenang berbeda

wilayah penyaluran menyimpang dari Benford: 1 dari 10 wilayah yang layak diuji
  WILAYAH-SIM-07
    MAD digit 1 0,0051 (sangat sesuai), digit 2 0,0751 (tidak sesuai)
```

Kedua temuan itu adalah pola yang sengaja ditanam pada data simulasi. `WILAYAH-SIM-07` lolos uji digit pertama dan hanya tertangkap pada digit kedua. Laporan lengkap dari data yang sama terbit di [GitHub Pages](https://badaruddin-arete.github.io/jejak-dana-publik/).

Perintah lain:

```bash
# Uji Benford pada satu kolom, dikelompokkan per wilayah
uv run jejak-dana benford data/contoh/penyaluran.csv --kolom nilai --kelompok wilayah

# Bangkitkan ulang dataset simulasi dengan benih lain
uv run jejak-dana simulasi data/coba --benih 7
```

Skema kolom masukan ada di [docs/ARSITEKTUR.md](docs/ARSITEKTUR.md#skema-masukan).

## Arsitektur

```mermaid
flowchart LR
    D["tender, penawaran,<br/>penyaluran"] --> G["Gudang DuckDB:<br/>validasi skema"]
    G --> B["Benford<br/>digit 1 dan 2"]
    G --> P["Penyaring harga<br/>KV, JR, HPS"]
    G --> K["Graf ko-penawaran<br/>Louvain"]
    B --> S["Skor 0–100<br/>per tender"]
    P --> S
    K --> S
    S --> O["CSV / Parquet<br/>laporan HTML"]
```

Inti perhitungan (`core`) tidak menyentuh berkas, jaringan, atau basis data, sehingga setiap fungsi dapat diuji dengan objek Python biasa. Ruff menolak impor `duckdb`, `polars`, `typer`, `rich`, atau lapisan adaptor dari dalam inti. Alur data lengkap ada di [docs/ARSITEKTUR.md](docs/ARSITEKTUR.md); alur deteksi dan ambang tiap penyaring ada di [docs/METODOLOGI.md](docs/METODOLOGI.md).

### Dokumentasi riset dan catatan desain

| Dokumen | Isi |
| --- | --- |
| [docs/METODOLOGI.md](docs/METODOLOGI.md) | Rumus, ambang, dan alur deteksi ketiga penyaring |
| [docs/ARSITEKTUR.md](docs/ARSITEKTUR.md) | Alur data, urutan eksekusi perintah `audit`, struktur paket, skema masukan, keputusan rancangan |
| [Halaman pelacak Notion](https://salt-pisces-192.notion.site/43995901f67181a7a98bd8befea240fe) | Konteks masalah, matriks literatur, arsitektur, keamanan, dan hasil pengujian |

## Landasan ilmiah

| Rujukan | Temuan yang dipakai |
| --- | --- |
| Nigrini (2012), [10.1002/9781119203094](https://doi.org/10.1002/9781119203094) | Ambang MAD untuk kelas kesesuaian digit pertama dan kedua |
| Diekmann (2007), [10.1080/02664760601004940](https://doi.org/10.1080/02664760601004940) | Data rekaan cenderung tetap menurun pada digit pertama, tetapi digit kedua kurang sesuai dengan hukum Benford |
| Kössler, Lenz & Wang (2024), [10.1007/s00180-024-01463-8](https://doi.org/10.1007/s00180-024-01463-8) | Uji MAD dengan nilai kritis yang tidak bergantung pada ukuran sampel (peta jalan v1.1) |
| Imhof, Karagök & Rutz (2018), [10.1093/joclec/nhy006](https://doi.org/10.1093/joclec/nhy006) | Gabungan beberapa penyaring harga saling menguatkan untuk mendeteksi persekongkolan tender |
| Wachs & Kertész (2019), [10.1038/s41598-019-47198-1](https://doi.org/10.1038/s41598-019-47198-1) | Graf ko-penawaran dan deteksi komunitas untuk menemukan kelompok kartel |
| Lyra dkk. (2022), [10.1007/s41109-022-00523-6](https://doi.org/10.1007/s41109-022-00523-6) | Tinjauan sistematis metode berbasis data untuk kecurangan dan kolusi pengadaan |

Dasar hukum yang dirujuk: UU No. 5 Tahun 1999 Pasal 22 tentang persekongkolan tender, serta Perpres No. 16 Tahun 2018 tentang Pengadaan Barang/Jasa Pemerintah beserta perubahannya.

## Pengujian

```bash
uv run ruff check src tests
uv run ruff format --check src tests
uv run mypy --strict src tests
uv run pytest --cov=jejak_dana
```

| Pemeriksaan | Hasil |
| --- | --- |
| Uji unit dan uji properti | 152 lulus |
| Cakupan paket inti | 100% |
| Cakupan keseluruhan | 99% |
| Ruff dan mypy `--strict` | bersih |

Uji properti Hypothesis memeriksa invarian seperti proporsi teramati yang selalu berjumlah satu, frekuensi digit yang tidak berubah bila nilai dikalikan pangkat sepuluh, penyaring harga yang tidak bergantung pada satuan mata uang, dan skor yang selalu sama dengan jumlah bobot indikator yang menyala. Salah satu uji ini menemukan *underflow* pada fungsi peluang ekor khi-kuadrat untuk nilai di sekitar 5 × 10⁻³²⁴, yang kini ditangani. CI menjalankan seluruh pemeriksaan di Ubuntu, Windows, dan macOS, dengan gerbang cakupan inti minimal 85%.

## Keamanan dan privasi

Data dibaca melalui kueri DuckDB berparameter. Setelah berkas dimuat, akses berkas eksternal dimatikan dan konfigurasi dikunci, dan pemasangan ekstensi otomatis tidak diizinkan. Sel CSV keluaran yang diawali `=`, `+`, `-`, `@`, tab, atau *carriage return* dinetralkan agar tidak dijalankan sebagai rumus oleh aplikasi lembar kerja. Laporan HTML tidak memuat skrip atau sumber daya eksternal. Model ancaman lengkap ada di [SECURITY.md](SECURITY.md).

Dataset contoh sepenuhnya fiktif dan tidak memuat NIK, NPWP, nama orang, atau nama lembaga yang nyata.

## Batasan Teknis v1.0 & Peta Jalan v1.1

**Batasan v1.0**

- Ambang dan bobot skor berasal dari literatur dan belum dikalibrasi terhadap kasus nyata yang sudah diputus.
- Uji Benford tidak cocok untuk bantuan bernilai tetap, nilai yang dibatasi pagu, atau nilai hasil rumus.
- Graf ko-penawaran hanya membaca kehadiran bersama dalam tender; kepemilikan bersama, alamat, dan subkontrak tidak dimodelkan.
- Masukan berupa CSV atau Parquet dengan skema sendiri; format pertukaran data pengadaan baku belum dibaca langsung.
- Jalur berkas masukan dipercaya sebagai pilihan pengguna.

**Peta jalan v1.1**

- Uji MAD invarian Kössler, Lenz & Wang (2024) sebagai pelengkap kelas MAD Nigrini.
- Uji dua digit pertama (10–99) untuk menangkap pembulatan pada angka tertentu.
- Adaptor untuk Open Contracting Data Standard (OCDS).
- Penyaring harga yang membandingkan tender dengan riwayat kategori dan satuan kerja yang sama.

## Sitasi

Metadata sitasi tersedia di [CITATION.cff](CITATION.cff) dan [codemeta.json](codemeta.json). Penulis: M. Badaruddin ([ORCID 0009-0003-4546-5522](https://orcid.org/0009-0003-4546-5522)).

DOI Zenodo untuk seluruh versi: [10.5281/zenodo.25375694](https://doi.org/10.5281/zenodo.25375694). DOI arsip versi 1.0.0: [10.5281/zenodo.25375695](https://doi.org/10.5281/zenodo.25375695). Tombol **Cite this repository** di GitHub memakai metadata yang sama.

## Lisensi

Repositori ini memakai lisensi ganda.

| Bagian | Lisensi | Berkas |
| --- | --- | --- |
| Kode sumber (`src/`, `tests/`), konfigurasi proyek, alur kerja `.github/`, metadata sitasi | Apache-2.0 | [LICENSE](LICENSE), [NOTICE](NOTICE) |
| Dokumentasi (`README.md`, `docs/`), data simulasi (`data/contoh/`), diagram, dan materi non-kode lainnya | CC BY 4.0 | [LICENSE-CONTENT](LICENSE-CONTENT) |
| Dependensi pihak ketiga (DuckDB, Polars, NetworkX, Typer, Rich, dan lainnya) | Lisensi masing-masing | Tidak didistribusikan ulang di repositori ini |

Copyright 2026 M. Badaruddin.
