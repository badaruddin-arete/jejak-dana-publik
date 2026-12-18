# Arsitektur

`jejak-dana-publik` memisahkan perhitungan dari masukan dan keluaran. Paket `jejak_dana.core` hanya berisi fungsi murni atas objek Python: tanpa berkas, jaringan, basis data, atau waktu sistem. Seluruh interaksi dengan dunia luar berada di `jejak_dana.adapters`. Aturan ini ditegakkan oleh Ruff (`flake8-tidy-imports`): modul inti yang mengimpor `duckdb`, `polars`, `typer`, `rich`, atau `jejak_dana.adapters` gagal di CI.

## Alur data

```mermaid
flowchart LR
    subgraph masuk["Masukan"]
        CSV["tender, penawaran,<br/>penyaluran<br/>(.csv atau .parquet)"]
    end
    subgraph adaptor["jejak_dana.adapters"]
        G["Gudang DuckDB<br/>validasi skema, tipe,<br/>kunci unik, rujukan"]
        K["Kunci koneksi:<br/>akses berkas eksternal mati"]
        CLI["CLI Typer + Rich"]
        EKS["Ekspor Polars<br/>CSV ternetralkan / Parquet"]
        WEB["Laporan HTML statis<br/>+ grafik SVG"]
    end
    subgraph inti["jejak_dana.core (murni)"]
        B["benford"]
        P["penawaran"]
        KO["kolusi (NetworkX)"]
        S["skor"]
        A["audit"]
    end
    CSV --> G --> K --> A
    CLI --> G
    A --> B & P & KO
    B & P & KO --> S --> A
    A --> EKS --> OUT1["skor_tender, kelompok_penawar,<br/>benford_wilayah"]
    A --> WEB --> OUT2["laporan.html<br/>(GitHub Pages)"]
```

## Urutan eksekusi `jejak-dana audit`

```mermaid
sequenceDiagram
    autonumber
    actor P as Pemeriksa
    participant CLI as CLI Typer
    participant G as Gudang DuckDB
    participant A as core.audit
    participant K as core.kolusi
    participant S as core.skor
    participant E as Ekspor dan laporan
    P->>CLI: jejak-dana audit data/contoh --keluaran hasil
    CLI->>G: muat tender, penawaran, penyaluran
    G->>G: validasi skema, tipe, kunci unik, rujukan
    CLI->>G: kunci koneksi
    G-->>CLI: rekaman Tender, Penawaran, Penyaluran
    CLI->>A: jalankan_audit(rekaman, konfigurasi)
    A->>K: deteksi_kelompok(penawaran)
    K-->>A: kelompok penawar beserta kohesi dan eksklusivitas
    loop setiap tender yang memiliki penawaran
        A->>S: skor_tender(ringkasan, ambang)
        S-->>A: skor 0–100, indikator, tingkat
    end
    A->>A: uji Benford per wilayah penyaluran
    A-->>CLI: HasilAudit terurut menurut skor
    CLI->>E: tulis tabel CSV atau Parquet dan laporan.html
    CLI-->>P: ringkasan prioritas dan catatan bahwa hasil bukan bukti
```

## Struktur paket

| Modul | Tanggung jawab |
| --- | --- |
| `core/model.py` | Rekaman tak berubah `Tender`, `Penawaran`, `Penyaluran` |
| `core/statistik.py` | Peluang ekor khi-kuadrat dengan fungsi gamma tak lengkap bentuk tertutup |
| `core/benford.py` | Proporsi harapan, ekstraksi digit, Z, MAD, khi-kuadrat, kelas kesesuaian |
| `core/penawaran.py` | Koefisien variasi, jarak relatif, rasio pemenang terhadap HPS |
| `core/kolusi.py` | Graf ko-penawaran, komunitas Louvain, kohesi, eksklusivitas, rotasi pemenang |
| `core/skor.py` | Indikator, bobot, dan tingkat prioritas per tender |
| `core/audit.py` | Orkestrasi seluruh penyaring menjadi `HasilAudit` terurut |
| `simulasi.py` | Pembangkit data sintetis berbenih dengan dua pola tertanam |
| `adapters/basisdata.py` | Pembacaan dan validasi berkas dengan DuckDB |
| `adapters/ekspor.py` | Tabel hasil Polars dan penetralan sel CSV |
| `adapters/grafik.py`, `situs.py`, `gaya.py` | Grafik SVG, laporan HTML, dan lembar gaya tanpa sumber daya eksternal |
| `adapters/cli.py` | Perintah `simulasi`, `benford`, dan `audit` |

## Skema masukan

| Tabel | Kolom | Kunci unik |
| --- | --- | --- |
| `tender` | `id_tender`, `satker`, `kategori`, `nilai_hps` | `id_tender` |
| `penawaran` | `id_tender`, `id_penyedia`, `nilai_penawaran`, `pemenang` | `id_tender` + `id_penyedia` |
| `penyaluran` (opsional) | `id_penyaluran`, `wilayah`, `program`, `nilai` | `id_penyaluran` |

Nilai rupiah harus bilangan bulat lebih dari nol. Kolom `pemenang` menerima `true/false`, `1/0`, `ya/tidak`, atau `benar/salah`. Setiap `id_tender` di tabel penawaran harus ada di tabel tender. Pelanggaran menghentikan proses dengan pesan yang menyebut berkas, kolom, dan nomor baris.

## Keputusan rancangan

1. **DuckDB untuk membaca, Polars untuk menulis.** DuckDB membaca CSV dan Parquet langsung dengan kueri berparameter dan melaporkan baris yang salah tipe. Polars menulis tabel hasil. Kedua pustaka bekerja tanpa `pyarrow`, sehingga ukuran instalasi tetap kecil.
2. **Inti tanpa I/O.** Seluruh logika penilaian dapat diuji dengan data buatan di memori. Uji properti Hypothesis memeriksa sifat yang harus selalu berlaku, misalnya proporsi Benford berjumlah satu, MAD tidak berubah oleh urutan data, dan skor berada di rentang 0–100.
3. **Hasil dapat diulang.** Simulasi memakai benih tetap dan deteksi komunitas memakai benih tetap. Data dan laporan yang sama dihasilkan pada Windows, Linux, dan macOS.
4. **Laporan tanpa jaringan.** Laporan HTML memuat gaya dan grafik di dalam satu berkas, tanpa skrip atau fon eksternal, sehingga dapat dibuka di komputer yang tidak terhubung internet.
