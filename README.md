# Userbot Riski — Pantau CV

Akun **Riski** membaca semua grup yang ia ikuti. Kalau ada pesan yang cocok dengan
kata kunci, Riski mengirim notif ke **grup notif** (grup berisi kamu, akun 2, dan Riski):

```
💬 open book francis 2300 set

👤 Jamess
🔗 @jamesdua
📨 https://t.me/GASZ121/5
📢 Disebar ke 5 grup        ← hanya muncul kalau disebar ke banyak grup
```

Riski **tidak pernah** mengirim apa pun ke grup. Akun Rendi tidak tersentuh.

## 1. Ambil API_ID & API_HASH akun Riski
1. Buka **https://my.telegram.org** → login pakai **nomor HP akun Riski**
   (kode masuk dikirim ke Telegram Riski)
2. Pilih **API development tools**
3. App title & Short name: bebas (contoh `pantau` / `pantaucv`) → **Create application**
4. Catat **api_id** (angka) dan **api_hash** (teks panjang). **Jangan dikirim ke siapa pun.**

## 2. Buat grup notif
Dari akun **RENDI || CV FILE**: buat grup baru (misal "NOTIF CV"), masukkan
**akun 2 (@Rendyax2)** dan **@Riskibaik**. Grup ini khusus untuk notif, jangan diisi orang lain.

## 3. Pasang di VPS (ketik di Termux)
Masuk ke VPS (`ssh ...` seperti biasa), lalu:
```
sudo apt-get install -y git
git clone https://github.com/drxrwr/userbot-riski
cd userbot-riski
nano config.py
```
Isi `API_ID = ...` (angka, tanpa tanda petik) dan `API_HASH = "..."` (pakai tanda petik).
Simpan: **Ctrl+O**, Enter, keluar **Ctrl+X**. Lalu:
```
bash pasang.sh
```
Di tengah proses ada pilihan login:
- ketik **1** → masukkan nomor Riski (contoh `+6281234567890`) → masukkan kode yang
  dikirim ke aplikasi Telegram akun Riski
- (Kalau Riski pakai verifikasi 2 langkah, nanti diminta password.)

Setelah userbot jalan, ketik **`/pasang`** di grup notif (dari akun Rendi atau akun 2).
Riski membalas **"✅ Grup ini sekarang jadi tempat notif"** — selesai.

## Perintah (ketik di grup notif, dari akun Rendi atau akun 2)
- `/pasang` — jadikan grup ini tempat notif
- `/kata` — lihat kata kunci
- `/tambah kata` — tambah, contoh `/tambah butuh data`
- `/hapus kata` — hapus, contoh `/hapus open book`
- `/blokir @username` — blokir orang (atau **balas notifnya** dengan `/blokir`)
- `/buka @username` — buka blokir
- `/blokir` — lihat daftar yang diblokir
- `/status` — ringkasan (jumlah grup Riski, notif hari ini)
- `/jeda` / `/lanjut` — matikan / nyalakan notif

## Aturan aman untuk akun Riski
- Masuk grup **pelan-pelan** (± 5 grup per jam, ± 40 per hari)
- Jangan pakai Riski untuk promosi / DM massal
- Kalau Riski kena limit, akun Rendi **tetap aman**

## Kalau ada masalah
- Catatan userbot: `sudo journalctl -u userbot-riski -n 30`
- Restart: `sudo systemctl restart userbot-riski`
- Setelah ubah `config.py`: `sudo systemctl restart userbot-riski`
- Update ke versi terbaru dari GitHub:
  ```
  cd ~/userbot-riski && git stash && git pull && git stash pop && sudo systemctl restart userbot-riski
  ```
