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

## Notif lewat bot (supaya akun 2 ikut dapat pemberitahuan)
1. Buat bot di **@BotFather** → `/newbot` → catat token-nya. **Jangan dikirim ke siapa pun.**
2. Masukkan bot itu ke **grup notif** (grup Info cv).
3. Di VPS, tambahkan satu baris di **akhir** `config.py` (`nano config.py`):
   ```
   BOT_TOKEN = "token-dari-botfather"
   ```
4. `sudo systemctl restart userbot-riski` → bot mengirim "✅ Userbot Riski aktif (notif lewat bot)" di grup notif.

Kalau bot gagal kirim, notif otomatis dikirim lewat akun Riski seperti biasa.

## Ganti pemantau ke akun 2 (Riski tidak dipakai)
Akun 2 hanya membaca, tidak pernah mengirim apa pun. Bedanya dengan Riski:
- kata kunci **tanpa** "open book" dan "[angka] set" (atur dengan `/kata`, `/tambah`, `/hapus` seperti biasa)
- grup yang **diarsipkan** di akun 2 tidak dipantau (daftar arsip dicek tiap 5 menit)
- notif sebaiknya lewat **bot** (lihat bagian di atas), supaya akun 2 ikut dapat pemberitahuan

Pasang sekali di VPS:
```
cd ~/userbot-riski
./venv/bin/python login.py akun2
```
Login pakai nomor akun 2 + kode yang dikirim ke Telegram akun 2. Lalu tambahkan di **akhir** `config.py`:
```
PEMANTAU = "akun2"
```
dan `sudo systemctl restart userbot-riski`. Untuk kembali ke Riski, hapus baris itu lalu restart.

## Perintah (ketik di grup notif, dari akun Rendi atau akun 2)
- `/pasang` — jadikan grup ini tempat notif
- `/kata` — lihat kata kunci
- `/tambah kata` — tambah, contoh `/tambah butuh data`
- `/hapus kata` — hapus, contoh `/hapus open book`
- `/blokir @username` — blokir orang (atau **balas notifnya** dengan `/blokir`)
- `/buka @username` — buka blokir
- `/blokir` — lihat daftar yang diblokir
- `/status` — ringkasan (jumlah grup Riski, notif hari ini)
- `/jam 19-02` — notif berbunyi hanya jam 19.00–02.00 WIB, di luar itu masuk tanpa bunyi (`/jam` lihat, `/jam off` selalu bunyi)
- `/stay` / `/selesai` — notif selalu berbunyi sampai /selesai, lalu kembali ke jadwal /jam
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
