# Metodologi

Dokumen ini menjelaskan tiga penyaring yang dijalankan `jejak-dana audit`, ambang bakunya, dan alasan pemilihannya. Ketiganya adalah **penyaring** untuk menyusun prioritas pemeriksaan. Tidak satu pun membuktikan kecurangan atau persekongkolan.

## Alur deteksi

```mermaid
flowchart TD
    A["Penyaluran per wilayah"] --> B{"n ≥ 1.000 dan<br/>rentang ≥ 2 orde?"}
    B -- tidak --> B0["Dilewati:<br/>sampel tidak layak uji"]
    B -- ya --> C["Digit pertama dan kedua:<br/>proporsi, Z, MAD, khi-kuadrat"]
    C --> D{"MAD tidak sesuai<br/>dan p < 0,01?"}
    D -- ya --> D1["Wilayah ditandai<br/>menyimpang"]
    D -- tidak --> D0["Tidak ditandai"]

    E["Penawaran per tender"] --> F["Graf ko-penawaran:<br/>sisi bila ≥ 3 tender bersama"]
    F --> G["Komunitas Louvain<br/>(benih tetap)"]
    G --> H{"Kohesi ≥ 0,5 dan<br/>eksklusivitas ≥ 0,5?"}
    H -- ya --> H1["Kelompok eksklusif"]
    E --> I["Penyaring harga:<br/>KV, JR, menang/HPS, penawar tunggal"]
    H1 --> J["Skor tender 0–100"]
    I --> J
    J --> K["Prioritas: tinggi ≥ 50,<br/>sedang 25–49, rendah < 25"]
```

## 1. Uji hukum Benford

Untuk setiap wilayah penyaluran, nilai rupiah diuji pada digit pertama (1–9) dan digit kedua (0–9). Proporsi harapan digit pertama adalah log₁₀(1 + 1/d). Proporsi harapan digit kedua dijumlahkan dari seluruh kemungkinan digit pertama.

Statistik yang dihitung:

| Statistik | Rumus singkat | Kegunaan |
| --- | --- | --- |
| Z per digit | selisih proporsi terhadap galat baku, dengan koreksi kontinuitas | Menunjuk digit yang paling menyimpang |
| MAD | rata-rata selisih absolut proporsi teramati dan harapan | Ukuran kesesuaian yang tidak membesar seiring ukuran sampel |
| Khi-kuadrat | Σ (teramati − harapan)² / harapan, derajat bebas 8 atau 9 | Uji hipotesis formal |

Kelas MAD mengikuti Nigrini (2012):

| Digit | Sangat sesuai | Dapat diterima | Marginal | Tidak sesuai |
| --- | --- | --- | --- | --- |
| Pertama | ≤ 0,006 | ≤ 0,012 | ≤ 0,015 | > 0,015 |
| Kedua | ≤ 0,008 | ≤ 0,010 | ≤ 0,012 | > 0,012 |

Satu wilayah ditandai **menyimpang** hanya bila MAD berada di kelas *tidak sesuai* **dan** uji khi-kuadrat menolak pada taraf 0,01. MAD cenderung membesar pada sampel kecil, sedangkan khi-kuadrat hampir selalu menolak pada sampel sangat besar. Syarat ganda menahan kedua bias itu. Wilayah dengan kurang dari 1.000 nilai, atau dengan nilai yang mencakup kurang dari dua orde besaran, tidak dinilai sama sekali. Nilai di bawah 10 dikeluarkan karena tidak memiliki digit kedua.

Digit kedua diuji karena Diekmann (2007) menemukan bahwa data rekaan cenderung tetap menurun pada digit pertama, sedangkan digit kedua dan berikutnya kurang sesuai dengan hukum Benford. Pada data simulasi, wilayah `WILAYAH-SIM-07` dirancang dengan pola ini: MAD digit pertama 0,0051 (*sangat sesuai*), tetapi MAD digit kedua 0,0751 (*tidak sesuai*). Uji digit pertama saja tidak akan menandainya.

Kössler, Lenz, dan Wang (2024) mengusulkan uji MAD dengan nilai kritis yang tidak bergantung pada ukuran sampel. Uji itu belum diterapkan pada v1.0 dan masuk peta jalan v1.1.

**Batas penerapan.** Bantuan bernilai tetap (misalnya paket bernilai sama untuk setiap keluarga), nilai yang dibatasi pagu, atau nilai hasil rumus tidak diharapkan mengikuti hukum Benford. Penyimpangan pada data seperti itu bukan sinyal.

## 2. Penyaring harga penawaran

Imhof, Karagök, dan Rutz (2018) menunjukkan bahwa beberapa penyaring statistik yang digabungkan saling menguatkan untuk mendeteksi persekongkolan, termasuk penawaran pendamping yang sengaja dibuat kalah. Empat indikator per tender:

| Indikator | Definisi | Menyala bila | Bobot |
| --- | --- | --- | --- |
| Penawar tunggal | hanya satu penawaran | jumlah penawar = 1 | 25 |
| Variasi rendah | koefisien variasi (KV) = simpangan baku populasi / rata-rata seluruh penawaran | KV < 0,03 (minimal 2 penawar) | 20 |
| Jarak relatif tinggi | JR = (penawaran terendah kedua − terendah) / simpangan baku penawaran kalah | JR > 1,0 (minimal 3 penawar) | 20 |
| Dekat HPS | penawaran pemenang / nilai HPS | rasio ≥ 0,98 | 15 |
| Kelompok eksklusif | seluruh penawar berasal dari satu kelompok eksklusif (bagian 3) | ya | 20 |

KV rendah menandai harga yang berkumpul rapat. JR tinggi menandai jarak lebar antara pemenang dan penawaran pendamping yang saling berdekatan. Ambang di atas adalah titik awal dan dapat diubah lewat `--ambang-variasi`, `--ambang-jarak`, dan `--ambang-hps`. Kalibrasi terhadap data historis setempat tetap diperlukan.

## 3. Kelompok penawar pada graf ko-penawaran

Wachs dan Kertész (2019) memodelkan pasar lelang publik sebagai jaringan ko-penawaran dan menemukan bahwa kelompok penawar dengan kohesi dan eksklusivitas tinggi lebih mungkin menunjukkan penanda kartel. Pendekatan ini tidak membutuhkan data berlabel. Tinjauan sistematis Lyra dkk. (2022) mencatat bahwa analisis jaringan makin relevan justru karena data kasus terbukti jarang tersedia.

Langkah pada v1.0:

1. Setiap penyedia menjadi simpul. Dua penyedia dihubungkan bila menawar bersama pada sedikitnya tiga tender (`--min-tender-bersama`).
2. Komunitas dicari dengan algoritma Louvain dari NetworkX dengan benih tetap, sehingga hasil dapat diulang.
3. Untuk setiap komunitas beranggota sedikitnya tiga penyedia dihitung:
   - **kohesi**: rata-rata indeks Jaccard himpunan tender antaranggota;
   - **eksklusivitas**: proporsi tender yang diikuti anggota kelompok dan seluruh penawarnya, minimal dua, berasal dari kelompok itu.
4. Kelompok dengan kohesi ≥ 0,5 dan eksklusivitas ≥ 0,5 ditandai *eksklusif*. Pada data simulasi, satu kelompok empat penyedia (`PNY-051`–`PNY-054`) tertandai dengan kohesi 0,77, eksklusivitas 1,00, 48 tender eksklusif, dan empat pemenang berbeda (pola rotasi).

## Dasar hukum

- Undang-Undang Nomor 5 Tahun 1999, Pasal 22, melarang persekongkolan untuk mengatur atau menentukan pemenang tender.
- Peraturan Presiden Nomor 16 Tahun 2018 tentang Pengadaan Barang/Jasa Pemerintah sebagaimana telah diubah dengan Peraturan Presiden Nomor 12 Tahun 2021 dan Peraturan Presiden Nomor 46 Tahun 2025 mengatur penyusunan HPS dan evaluasi penawaran.

Penetapan persekongkolan berada pada kewenangan lembaga yang berwenang melalui pemeriksaan bukti. Penyaring ini hanya membantu menentukan dokumen mana yang diperiksa lebih dulu.

## Rujukan

1. Diekmann, A. (2007). Not the first digit! Using Benford's law to detect fraudulent scientific data. *Journal of Applied Statistics*, 34(3), 321–329. https://doi.org/10.1080/02664760601004940
2. Kössler, W., Lenz, H.-J., & Wang, X. D. (2024). Some new invariant sum tests and MAD tests for the assessment of Benford's law. *Computational Statistics*, 39(7), 3779–3800. https://doi.org/10.1007/s00180-024-01463-8
3. Wachs, J., & Kertész, J. (2019). A network approach to cartel detection in public auction markets. *Scientific Reports*, 9, 10818. https://doi.org/10.1038/s41598-019-47198-1
4. Imhof, D., Karagök, Y., & Rutz, S. (2018). Screening for bid rigging—does it work? *Journal of Competition Law & Economics*, 14(2), 235–261. https://doi.org/10.1093/joclec/nhy006
5. Lyra, M. S., Damásio, B., Pinheiro, F. L., & Bacao, F. (2022). Fraud, corruption, and collusion in public procurement activities, a systematic literature review on data-driven methods. *Applied Network Science*, 7, 83. https://doi.org/10.1007/s41109-022-00523-6
6. Nigrini, M. J. (2012). *Benford's Law: Applications for Forensic Accounting, Auditing, and Fraud Detection*. John Wiley & Sons. https://doi.org/10.1002/9781119203094
