# ============================================================
#  PENGATURAN USERBOT RISKI  —  cukup ubah file ini saja
# ============================================================

# 1) Dari https://my.telegram.org  (login pakai NOMOR akun Riski)
#    → API development tools → isi App title bebas → simpan
API_ID = 123456                  # angka api_id
API_HASH = "ISI_API_HASH_RISKI"  # teks api_hash

# 2) Akun yang boleh kasih perintah ke Riski (/pasang, /kata, /blokir, dll).
#    6986438811 = RENDI || CV FILE,  7801404830 = RENDI CV (akun 2)
ID_PEMILIK = [6986438811, 7801404830]

#    Notif dikirim ke GRUP NOTIF (grup berisi kamu, akun 2, dan Riski).
#    Cara pasang: buat grupnya, masukkan Riski, lalu ketik /pasang di grup itu.
#    Kalau grup notif belum dipasang, notif dikirim lewat chat pribadi ke akun-akun ini:
PENERIMA_CADANGAN = [6986438811, "Rendyax2"]

# 3) Akun kamu sendiri — pesannya di grup tidak pernah dinotif
ID_AKUN_SENDIRI = [6986438811, 7801404830, 1280749235]
USERNAME_AKUN_SENDIRI = ["Rendyax2", "AllziroZSF", "Riskibaik"]

# 4) Kata kunci AWAL (hanya dipakai saat pertama kali jalan).
#    Setelah itu atur lewat chat ke Riski: /kata, /tambah, /hapus
#    "[angka] set" = angka apa saja + kata set, contoh "500 set"
KATA_KUNCI_AWAL = [
    "kang cv", "kng cv", "tukang cv", "need cv", "need kang cv", "need kng cv",
    "butuh cv", "cari cv", "jasa cv",
    "open book", "[angka] set",
]

# 5) Pesan "open book" / "... set" baru dinotif kalau set-nya minimal segini
MIN_SET = 100

# 6) Username yang langsung diblokir dari awal (saingan). Buka dengan /buka @username
BLOKIR_AWAL = [
    "Kaizoooo19", "Irfharal", "ryujincvfast", "shishinxx",
    "santiagocv13", "eLvanoakun2", "ryzenfiles",
]

# 7) Orang yang sama posting lagi dalam X menit (sebar ke banyak grup) →
#    tidak ada notif baru, notif pertamanya diperbarui "Disebar ke N grup"
JEDA_MENIT = 60

# 8) Jeda antar notif (detik) supaya Riski tidak kirim pesan terlalu cepat
JEDA_KIRIM_DETIK = 3
