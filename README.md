# Peek Future

**Sistem trading Bitcoin berbasis statistik yang saya bangun untuk diri sendiri: keputusan masuk dan keluar diambil oleh aturan, bukan oleh ego.**

> Status per Desember 2026: mesin sinyal harian berjalan setiap pagi dan diuji maju. Tahap berikutnya: eksekusi otomatis ke Binance.

---

## Kenapa dibuat

Trading manual mudah terseret emosi: masuk karena takut ketinggalan, menahan rugi karena berharap, keluar terlalu cepat karena takut. Peek Future memindahkan semua keputusan itu ke aturan tertulis yang dijalankan sekali sehari pada jam yang sama. Tugas saya tinggal satu: mengikuti perintahnya.

## Cara kerja strategi

Harga Bitcoin sering jatuh tajam, lalu memantul. Sistem tidak menebak dasar; sistem **menunggu harga berhenti jatuh**, baru masuk setelah ada tanda bertahan, lalu keluar dalam hitungan hari. Spot tanpa leverage, satu posisi sekaligus, sekitar 2-3 trade per bulan.

### Yang diputuskan engine setiap pagi

| Keputusan | Cara engine menentukan |
| --- | --- |
| **Hari masuk** | Menandai hari dengan titik terendah baru, lalu menunggu beberapa hari konfirmasi bahwa titik itu bertahan. Masuk hanya kalau konfirmasi lolos; kalau titik itu tembus, kandidat gugur dan pencarian mulai lagi. |
| **Kondisi pasar** | Membaca karakter pasar dari data harian terakhir, lalu menggolongkannya ke salah satu dari beberapa kondisi. |
| **Titik masuk** | Engine menghitung harga masuk sendiri; cara dan harganya menyesuaikan kondisi pasar hari itu. Order yang tidak terisi dibatalkan, tidak dikejar. |
| **Ukuran posisi** | Modal penuh, atau separuh kalau risiko trade dinilai lebih besar. |
| **Titik ambil untung (TP)** | Dihitung per trade, lalu dipasang sebagai order jual di bursa begitu posisi terbuka. Kena kapan saja = trade selesai. |
| **Rem 1 (SL B)** | Keluar kalau struktur harga yang menjadi dasar trade rusak. |
| **Rem 2 (REM)** | Untuk kondisi tertentu: keluar lebih awal kalau hari pertama sudah menunjukkan kelemahan. |
| **Batas waktu** | Posisi yang tidak kena TP atau rem ditutup sesuai jadwal setelah beberapa hari. |
| **Kunci slot** | Setelah keluar lebih awal, sistem tidak langsung masuk lagi sampai periode trade itu habis. Mencegah balas dendam ke pasar. |

Setiap pagi outputnya satu perintah: **tidak ada aksi**, **beli**, **pasang TP**, **jual**, atau **batalkan TP lalu jual**. Parameter persisnya (angka, rumus, ambang) ada di repo engine yang tidak dipublikasikan.

## Perjalanan versi

Setiap versi dikunci dulu, lalu diuji ulang di seluruh data 2018-2026. Arah pengembangannya: rugi per trade makin kecil, hasil makin besar.

![Evolusi versi](assets/evolusi_versi.png)

| Versi | Tambahan | Hasil total | Per tahun | Trade terburuk |
| --- | --- | --- | --- | --- |
| v3 | Rem pertama (SL B) + modal separuh di posisi berisiko | +230% | +14,6% | -14,4% |
| v4 | Rem kedua (REM) | +233% | +14,7% | -13,8% |
| v5 | Ambil untung otomatis | **+273%** | **+16,2%** | **-13,8%** |

Reka ulang BTC/USDT harian Binance, Feb 2018 - Nov 2026, 247 trade, biaya 0,15% per sisi, saldo diputar tiap trade.

![Hasil per tahun](assets/hasil_per_tahun.png)

## Log forward-test

Setiap run pagi dicatat ke log JSON Lines yang hanya bisa ditambah dan dirantai dengan hash SHA-256.

- **Saat posisi berjalan**, log hanya menampilkan **status**: sedang mengamati, posisi terbuka, ambil untung terpasang, atau posisi ditutup. Angkanya disimpan sebagai hash.
- **Saat posisi selesai**, semua angkanya dibuka: harga masuk, target ambil untung, harga keluar, alasan keluar, dan hasil. Hash membuktikan angka itu sudah tercatat sejak hari pertama dan tidak diubah.

| Record | Ditulis | Terlihat publik |
| --- | --- | --- |
| `run` | tiap pagi | status, kejadian, ambil untung terpasang atau tidak, hash angka |
| `reveal` | saat posisi selesai | angka tiap hari yang tadinya di-hash |
| `trade` | saat posisi selesai | ringkasan lengkap: harga masuk, target, harga keluar, alasan, hasil % |

Log asli ada di [`log/forward_log.jsonl`](log/forward_log.jsonl), diperbarui tiap pagi mulai 13 Desember 2026.

```bash
python tools/pflog.py verify log/forward_log.jsonl
python tools/pflog.py verify examples/forward_log.example_v5_2024Q1.jsonl
# 184 record (run 91, reveal 87, trade 6) -> VALID
```

Contoh enam trade (reka ulang v5, Januari-Maret 2024):

| Trade | Masuk | Keluar | Alasan keluar | Hasil |
| --- | --- | --- | --- | --- |
| T0001 | 6 Jan | 7 Jan | Rem kedua | -0,70% |
| T0002 | 15 Jan | 19 Jan | Rem pertama | -1,27% |
| T0003 | 22 Jan | 23 Jan | Rem pertama | -5,12% |
| T0004 | 26 Feb | 28 Feb | Ambil untung | **+19,64%** |
| T0005 | 8 Mar | 12 Mar | Jadwal | **+7,42%** |
| T0006 | 23 Mar | 27 Mar | Jadwal | **+9,67%** |

Rugi kecil dipotong cepat, untung dibiarkan berjalan: total sekitar +29,6% dalam satu kuartal.

Spesifikasi lengkap: [docs/LOG_FORMAT.md](docs/LOG_FORMAT.md) · skema: [schema/](schema) · contoh: [examples/](examples)

## Cara kerja proyek

- **Disiplin uji:** setiap aturan baru dikunci dulu, syarat lulus ditulis sebelum hasil dilihat, lalu diuji di dua periode dan di koin lain. Ide yang gagal tetap dicatat.
- **Kode diaudit:** hitungan mesin dicocokkan dengan perhitungan independen; hasilnya harus sama persis.
- **Catatan maju:** setiap pagi dicatat sebelum hasilnya diketahui, sehingga tidak bisa diubah belakangan.

## Peta jalan

- [x] Mesin sinyal harian + uji ulang (backtest) + catatan uji maju
- [x] Strategi dikunci (versi 5)
- [x] Format log forward-test berantai hash (`pf.*.v1`)
- [ ] Uji dengan uang nyata (Januari 2027)
- [ ] Modul eksekusi Binance (API trading tanpa izin tarik dana)
- [ ] Dashboard: hasil aturan vs eksekusi nyata

## Struktur repo

```text
peek-future/
├── README.md
├── assets/                  grafik perjalanan versi dan hasil per tahun
├── docs/LOG_FORMAT.md       spesifikasi log
├── schema/                  JSON Schema: run, reveal, trade
├── log/forward_log.jsonl    log forward-test asli (tiap pagi)
├── examples/                contoh log (reka ulang v5, Jan-Mar 2024)
└── tools/pflog.py           tulis + verifikasi log (Python standar)
```

Dibangun oleh **Arif**. Kode mesin dan aturan lengkap tidak dipublikasikan.
