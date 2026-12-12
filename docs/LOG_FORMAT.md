# Format log forward-test (`pf.*.v1`)

Log forward-test Peek Future adalah satu file **JSON Lines** (`*.jsonl`): satu record JSON per baris, hanya ditambah (append-only), tidak pernah diedit. Format ini juga menjadi kontrak output untuk modul bot.

## Prinsip

| Prinsip | Cara |
| --- | --- |
| Status terlihat setiap hari | Record `run` memuat `state`, `event`, `trade_id`, `tp_set` |
| Angka baru terlihat setelah posisi selesai | Angka hari itu (`detail`) hanya diterbitkan sebagai `commit` = hash; dibuka lewat `reveal` saat trade ditutup |
| Tidak bisa diubah diam-diam | Tiap record menyimpan `hash` dirinya dan `prev_hash` record sebelumnya (SHA-256 berantai) |
| Bisa dicek siapa saja | `tools/pflog.py verify <file>`, hanya Python standar |

## Tiga jenis record

| `type` | `schema` | Kapan | Isi |
| --- | --- | --- | --- |
| `run` | `pf.run.v1` | Tiap run pagi | `run_date`, `engine_version`, `data_through`, `state`, `event`, `trade_id`, `tp_set`, `commit` |
| `reveal` | `pf.reveal.v1` | Saat trade ditutup, untuk semua run yang belum dibuka | `run_seq`, `salt`, `detail` |
| `trade` | `pf.trade.v1` | Saat trade ditutup, sesudah reveal | tanggal, `entry_mode`, `entry_price`, `tp_price`, `exit_price`, `exit_reason`, `size_fraction`, `return_pct` |

Field bersama: `seq` (1, 2, 3, ... tanpa lompat), `recorded_at` (dengan zona waktu), `prev_hash`, `hash`. Skema: [`schema/`](../schema).

## Status dan kejadian

```
IDLE --CANDIDATE--> WATCHING --ENTRY--> HOLDING --HOLD--> ... --EXIT--> IDLE
                       |                                   |
                       +-- kandidat gugur --> IDLE         +-- keluar lebih awal (rem / TP) --> COOLDOWN --> IDLE
```

| `state` | Arti |
| --- | --- |
| `IDLE` | Tidak ada pola, tidak ada posisi |
| `WATCHING` | Pola awal terdeteksi, menunggu konfirmasi |
| `HOLDING` | Posisi terbuka (`tp_set: true` = order ambil untung terpasang) |
| `COOLDOWN` | Posisi sudah ditutup lebih awal; slot tetap terkunci sampai periode 5 hari selesai |

`event`: `NONE`, `CANDIDATE`, `ENTRY`, `HOLD`, `EXIT`. `exit_reason`: `TAKE_PROFIT`, `STOP_B`, `REM`, `SCHEDULE`.

Isi `detail` (dibuka lewat `reveal`):

| Hari | Field |
| --- | --- |
| Hari masuk | `entry_mode`, `order_price` (kalau limit), `entry_price`, `tp_price` |
| Hari keluar | `exit_price`, `exit_reason` |
| Hari lain | hanya `run_date` |

## Cara hash dihitung

```text
canon(x)    = JSON dengan kunci diurutkan, tanpa spasi, UTF-8
hash        = SHA-256( canon(record tanpa field "hash") )
prev_hash   = hash record sebelumnya; record pertama memakai 64 angka nol
commit      = SHA-256( salt + canon(detail) ),  salt = 16 byte acak (hex)
```

Reveal valid kalau `SHA-256(salt + canon(detail))` sama dengan `commit` milik run `run_seq`, dan `detail.run_date` sama dengan `run_date` run itu.

## Contoh: satu trade dari awal sampai selesai

[`examples/forward_log.example_v5_2024Q1.jsonl`](../examples/forward_log.example_v5_2024Q1.jsonl) berisi 184 record yang dibangkitkan dari reka ulang aturan v5, Januari-Maret 2024 (91 run, 6 trade, keempat alasan keluar).

Hari masuk: publik hanya melihat status, angka masih berupa hash.

```json
{"seq": 83, "type": "run", "schema": "pf.run.v1", "run_date": "2024-02-26", "engine_version": "aturan60-v5.0", "data_through": "2024-02-25", "state": "HOLDING", "event": "ENTRY", "trade_id": "T0004", "tp_set": true, "commit": "3f5ac921...583b", "recorded_at": "2024-02-26T07:06:00+07:00", "prev_hash": "d10e5d1f...2b9c", "hash": "b5005575...459f"}
```

Hari selesai: angka hari masuk dibuka.

```json
{"seq": 119, "type": "reveal", "schema": "pf.reveal.v1", "run_seq": 83, "salt": "8b28029d...12da", "detail": {"entry_mode": "MARKET", "entry_price": 51728.85, "run_date": "2024-02-26", "tp_price": 62074.62}, "recorded_at": "2024-02-28T07:07:00+07:00", "prev_hash": "70bc3e72...9ccc", "hash": "9bf3a2ca...bd84"}
```

Ringkasan trade:

```json
{"seq": 122, "type": "trade", "schema": "pf.trade.v1", "trade_id": "T0004", "rule_version": 5, "entry_date": "2024-02-26", "exit_date": "2024-02-28", "holding_days": 3, "entry_mode": "MARKET", "entry_price": 51728.85, "tp_price": 62074.62, "exit_price": 62074.62, "exit_reason": "TAKE_PROFIT", "size_fraction": 1.0, "return_pct": 19.64, "recorded_at": "2024-02-28T07:07:00+07:00", "prev_hash": "1d8f80b6...0ad6", "hash": "dd0ebe6b...f277"}
```

## Verifikasi

```bash
python tools/pflog.py verify examples/forward_log.example_v5_2024Q1.jsonl
# examples/forward_log.example_v5_2024Q1.jsonl: 184 record (run 91, reveal 87, trade 6)
# VALID
```

Satu karakter yang diubah di baris mana pun membuat hasilnya `TIDAK VALID` dan menunjuk baris yang rusak.

## Versi

Perubahan yang mematahkan format menaikkan versi skema (`pf.trade.v2`, dst.); record lama tetap di versi lamanya.
