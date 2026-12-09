"""Mencocokkan pesan grup dengan kata kunci."""
import re
import unicodedata

ANGKA_SET = "[angka] set"
_POLA_ANGKA_SET = r"\d{1,5}(?:[.,]\d{3})?\s*set"
# Kata kunci jenis "book/set": baru dinotif kalau set-nya >= MIN_SET
KATA_BOOK = {"open book", "book", ANGKA_SET}

_SET = re.compile(r"(\S+\s+)?(\d{1,5}(?:[.,]\d{3})?)\s*(set|sett)\b")
_BUKAN_STOK = {"take", "min", "minim", "mintake", "minimal", "done", "ambil", "sat"}


def normal(teks: str) -> str:
    """Huruf gaya/font aneh jadi huruf biasa, lalu huruf kecil, spasi dirapikan."""
    t = unicodedata.normalize("NFKC", teks or "").lower()
    return re.sub(r"\s+", " ", t).strip()


def jumlah_set(t: str) -> int:
    """Angka set terbesar yang disebut. 'min take 10 set' tidak dihitung."""
    terbesar = 0
    for m in _SET.finditer(t):
        if (m.group(1) or "").strip() in _BUKAN_STOK:
            continue
        n = int(re.sub(r"[.,]", "", m.group(2)))
        if 0 < n < 20000:
            terbesar = max(terbesar, n)
    return terbesar


def _pola(kata: str) -> str:
    kata = normal(kata)
    if kata == ANGKA_SET:
        inti = _POLA_ANGKA_SET
    else:
        inti = r"\s+".join(re.escape(b) for b in kata.split(" "))
    return r"(?<![\w])" + inti + r"(?![\w])"


def cocok(teks: str, kata_kunci: list, min_set: int = 100):
    """Kembalikan kata kunci yang cocok, atau None.
    Kata kunci book/set hanya dihitung kalau jumlah set >= min_set."""
    t = normal(teks)
    if not t:
        return None
    n_set = None
    for k in kata_kunci:
        if not re.search(_pola(k), t):
            continue
        if normal(k) in KATA_BOOK:
            if n_set is None:
                n_set = jumlah_set(t)
            if n_set < min_set:
                continue
        return k
    return None
