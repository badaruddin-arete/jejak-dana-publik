# Kebijakan Keamanan

## Versi yang didukung

| Versi | Dukungan perbaikan keamanan |
| --- | --- |
| 1.0.x | Ya |
| < 1.0 | Tidak |

## Sifat data

`jejak-dana-publik` membaca tabel tender, penawaran, dan penyaluran dari berkas CSV atau Parquet di komputer pengguna, lalu menulis tabel skor, tabel kelompok, tabel Benford, dan laporan HTML ke folder keluaran. Program tidak mengirim data ke jaringan, tidak menyimpan kredensial, dan tidak membutuhkan akun.

Data contoh di `data/contoh/` sepenuhnya sintetis. Data pengadaan atau penyaluran yang nyata dapat memuat nama penyedia, nomor rekening, atau identitas penerima. Data seperti itu tidak boleh dimasukkan ke repositori ini, ke *issue*, atau ke laporan keamanan.

## Model ancaman

| Ancaman | Dampak | Perlindungan pada v1.0 | Rencana |
| --- | --- | --- | --- |
| Sel CSV hasil ekspor diawali `=`, `+`, `-`, `@`, tab, atau *carriage return* | Lembar kerja mengeksekusi rumus dari data masukan (*CSV formula injection*) | Setiap kolom teks pada tabel hasil dinetralkan dengan awalan tanda kutip tunggal sebelum ditulis; properti ini diuji dengan Hypothesis | Tidak ada |
| Nama kolom atau nilai jahat pada berkas masukan | Injeksi SQL ke kueri DuckDB | Jalur berkas dikirim sebagai parameter kueri. Nama kolom yang disisipkan ke SQL hanya berasal dari skema tetap dan dikutip ulang. Nilai teks tidak pernah disisipkan ke teks SQL | Tidak ada |
| Berkas masukan memicu pemuatan ekstensi atau pembacaan berkas lain | DuckDB memuat kode atau membaca berkas di luar folder kerja | Pemasangan dan pemuatan ekstensi otomatis dimatikan sejak koneksi dibuka. Setelah seluruh berkas dimuat, `enable_external_access` dimatikan dan konfigurasi dikunci, sehingga kueri ringkasan tidak dapat membuka berkas baru | Tidak ada |
| Teks berisi tag HTML pada kolom satker, penyedia, atau wilayah | Skrip berjalan saat laporan dibuka (XSS) | Seluruh teks dari data melewati `html.escape`. Laporan tidak memuat skrip, fon, atau sumber daya eksternal | Kebijakan CSP melalui tag `meta` |
| Data rusak, kolom hilang, nilai negatif, atau kunci ganda | Skor keliru yang tampak meyakinkan | Validasi skema, tipe, nilai rupiah, kunci unik, dan rujukan tender dijalankan sebelum analisis. Pesan galat menyebut berkas, kolom, dan nomor baris | Validasi rentang tanggal tender |
| Hasil penyaring dibaca sebagai tuduhan | Penyedia atau wilayah dicap curang tanpa pemeriksaan | Laporan, CLI, dan README menyatakan bahwa hasil adalah prioritas pemeriksaan, bukan bukti. Uji Benford menolak menilai sampel di bawah 1.000 nilai atau rentang kurang dari dua orde besaran | Interval kepercayaan *bootstrap* untuk MAD |
| Berkas masukan sangat besar | Memori komputer habis | DuckDB memproses berkas di dalam proses; tabel dimuat ke memori sesuai ukuran data | Batas ukuran berkas yang dapat diatur |

## Batasan Teknis v1.0 & Peta Jalan v1.1

1. Jalur berkas masukan dipercaya sebagai pilihan pengguna. Pola *glob* pada jalur ikut diperluas oleh DuckDB. Jangan menjalankan `jejak-dana audit` dengan jalur dari sumber yang tidak tepercaya.
2. Laporan HTML adalah berkas statis. Siapa pun yang menerima berkas itu dapat membaca seluruh isinya.
3. Uji Benford dan penyaring penawaran tidak membedakan pola wajar yang jarang dari kecurangan. Setiap temuan membutuhkan pemeriksaan dokumen sumber.

## Pemeliharaan dependensi

Dependabot (`.github/dependabot.yml`) memeriksa dependensi `uv` dan GitHub Actions setiap pekan. Seluruh *action* di alur kerja dipasang pada *commit* SHA. `uv.lock` mengunci versi dependensi yang diuji di CI.

## Di luar cakupan

Keamanan sistem operasi pengguna, kebenaran data sumber, dan keputusan audit yang diambil berdasarkan hasil penyaring.

## Melaporkan celah keamanan

Mohon jangan membuka *issue* publik untuk celah keamanan. Laporkan secara privat melalui **Security → Report a vulnerability** (GitHub Private Vulnerability Reporting) pada repositori ini. Sertakan:

1. Versi atau *commit* yang diuji.
2. Langkah reproduksi dengan data sintetis, bukan data asli.
3. Dampak yang diperkirakan.

Penyusun akan mengonfirmasi penerimaan laporan dan membahas jadwal perbaikan melalui kanal yang sama.
