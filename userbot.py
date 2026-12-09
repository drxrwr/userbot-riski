"""
USERBOT RISKI — PANTAU CV
Akun Riski membaca semua grup yang ia ikuti. Kalau ada pesan yang cocok
dengan kata kunci, Riski mengirim notif ke akun Rendi.
Riski TIDAK pernah mengirim apa pun ke grup.

Jalankan login dulu sekali:  python login.py
Lalu:                        python userbot.py
"""
import asyncio
import json
import logging
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from telethon import TelegramClient, errors, events

import config
from deteksi import cocok, normal

logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s", level=logging.INFO)
log = logging.getLogger("userbot-riski")

WIB = timezone(timedelta(hours=7))
DIR = Path(__file__).parent
FILE_DATA = DIR / "data.json"
SESI = str(DIR / "riski")

ID_SENDIRI = set(config.ID_AKUN_SENDIRI)
UNAME_SENDIRI = {u.lower() for u in config.USERNAME_AKUN_SENDIRI}


# ---------- penyimpanan ----------
def muat() -> dict:
    data = {}
    if FILE_DATA.exists():
        try:
            data = json.loads(FILE_DATA.read_text(encoding="utf-8"))
        except Exception:
            data = {}
    data.setdefault("jeda", False)
    data.setdefault("hitung", {})
    data.setdefault("kata", list(config.KATA_KUNCI_AWAL))
    data.setdefault("blokir_id", {})
    data.setdefault("blokir_username", [u.lower() for u in config.BLOKIR_AWAL])
    data.setdefault("grup_notif", None)  # id grup tempat notif (diisi lewat /pasang)
    return data


DATA = muat()


def simpan() -> None:
    FILE_DATA.write_text(json.dumps(DATA, ensure_ascii=False, indent=1), encoding="utf-8")


def hari_ini() -> str:
    return datetime.now(WIB).strftime("%Y-%m-%d")


# ---------- bentuk notif ----------
def link_pesan(chat, msg_id: int) -> str:
    uname = getattr(chat, "username", None)
    if uname:
        return f"https://t.me/{uname}/{msg_id}"
    return f"https://t.me/c/{chat.id}/{msg_id}"


def buat_notif(teks: str, nama: str, username: str, link: str, n_grup: int = 1) -> str:
    baris = [
        f"💬 {teks.strip()[:700]}",
        "",
        f"👤 {nama or '-'}",
        f"🔗 @{username}" if username else "🔗 (tanpa username)",
        f"📨 {link}",
    ]
    if n_grup > 1:
        baris.append(f"📢 Disebar ke {n_grup} grup")
    return "\n".join(baris)


def diblokir(user_id: int, username: str) -> bool:
    if str(user_id) in DATA["blokir_id"]:
        return True
    return bool(username) and username.lower() in DATA["blokir_username"]


# ---------- userbot ----------
client = TelegramClient(SESI, config.API_ID, config.API_HASH)
CADANGAN = []          # entity akun Rendi (dipakai kalau grup notif belum dipasang)
ID_PEMILIK = set(config.ID_PEMILIK)  # id akun yang boleh kasih perintah
TERAKHIR = {}          # user_id -> {"waktu", "grup": set, "notif": {pemilik_id: msg_id}, "isi": (...)}
NOTIF_KE_ORANG = {}    # "chat_id:msg_id" -> [user_id, label, username]
KUNCI_KIRIM = asyncio.Lock()


async def kirim_aman(coro_fn):
    """Kirim/edit pesan pelan-pelan; tunggu kalau kena FloodWait."""
    async with KUNCI_KIRIM:
        for _ in range(3):
            try:
                hasil = await coro_fn()
                await asyncio.sleep(config.JEDA_KIRIM_DETIK)
                return hasil
            except errors.FloodWaitError as e:
                log.warning("FloodWait %s detik, menunggu...", e.seconds)
                await asyncio.sleep(e.seconds + 2)
            except Exception as e:
                log.warning("Gagal kirim: %s", e)
                return None


async def tujuan_notif() -> list:
    """Grup notif kalau sudah dipasang, kalau belum chat pribadi ke akun Rendi."""
    if DATA["grup_notif"]:
        try:
            return [await client.get_entity(DATA["grup_notif"])]
        except Exception as e:
            log.warning("Grup notif tidak bisa dibuka (%s), pakai chat pribadi.", e)
    return CADANGAN


@client.on(events.NewMessage(incoming=True, func=lambda e: e.is_group))
async def pesan_grup(event):
    if DATA["jeda"] or event.chat_id == DATA["grup_notif"]:
        return
    teks = event.raw_text or ""
    if not teks.strip():
        return
    if not cocok(teks, DATA["kata"], config.MIN_SET):
        return
    sender = await event.get_sender()
    if sender is None or getattr(sender, "bot", False):
        return
    uid = sender.id
    uname = getattr(sender, "username", None) or ""
    if uid in ID_SENDIRI or uname.lower() in UNAME_SENDIRI or diblokir(uid, uname):
        return

    chat = await event.get_chat()
    sekarang = time.time()

    # orang yang sama sebar ke banyak grup → perbarui notif pertama saja
    lama = TERAKHIR.get(uid)
    if lama and sekarang - lama["waktu"] < config.JEDA_MENIT * 60:
        lama["waktu"] = sekarang
        if chat.id in lama["grup"]:
            return
        lama["grup"].add(chat.id)
        teks_baru = buat_notif(*lama["isi"], n_grup=len(lama["grup"]))
        for ent, mid in lama["notif"]:
            await kirim_aman(lambda ent=ent, mid=mid: client.edit_message(ent, mid, teks_baru, link_preview=False))
        return

    nama = " ".join(x for x in [getattr(sender, "first_name", ""), getattr(sender, "last_name", "")] if x)
    isi = (teks, nama, uname, link_pesan(chat, event.id))
    teks_notif = buat_notif(*isi)
    notif = []
    for ent in await tujuan_notif():
        m = await kirim_aman(lambda ent=ent: client.send_message(ent, teks_notif, link_preview=False))
        if m:
            notif.append((ent, m.id))
            label = f"{nama} " + (f"@{uname}" if uname else f"(id {uid})")
            NOTIF_KE_ORANG[f"{m.chat_id}:{m.id}"] = [uid, label, uname.lower()]
    while len(NOTIF_KE_ORANG) > 5000:
        NOTIF_KE_ORANG.pop(next(iter(NOTIF_KE_ORANG)))

    TERAKHIR[uid] = {"waktu": sekarang, "grup": {chat.id}, "notif": notif, "isi": isi}
    for k in [k for k, v in TERAKHIR.items() if sekarang - v["waktu"] > config.JEDA_MENIT * 60]:
        TERAKHIR.pop(k, None)

    DATA["hitung"][hari_ini()] = DATA["hitung"].get(hari_ini(), 0) + 1
    simpan()


# ---------- perintah dari akun Rendi (chat pribadi ke Riski) ----------
BANTUAN = (
    "Perintah:\n"
    "/pasang – jadikan grup ini tempat notif (ketik di grup notif)\n"
    "/kata – lihat kata kunci\n"
    "/tambah kata – tambah kata kunci (contoh: /tambah butuh data)\n"
    "/hapus kata – hapus kata kunci\n"
    "/blokir @username – blokir orang (atau balas notifnya dengan /blokir)\n"
    "/buka @username – buka blokir\n"
    "/blokir – lihat daftar yang diblokir\n"
    "/status – ringkasan\n"
    "/jeda – hentikan notif sementara\n"
    "/lanjut – nyalakan notif lagi"
)


def target_dari(event, args: list) -> list:
    hasil = []
    if event.reply_to_msg_id:
        data = NOTIF_KE_ORANG.get(f"{event.chat_id}:{event.reply_to_msg_id}")
        if data:
            hasil.append(("id", str(data[0]), data[1]))
    for a in args:
        u = a.strip().lstrip("@").lower()
        if u:
            hasil.append(("username", u, "@" + u))
    return hasil


def boleh_perintah(e) -> bool:
    if e.sender_id not in ID_PEMILIK or not (e.raw_text or "").startswith("/"):
        return False
    if e.is_private or e.chat_id == DATA["grup_notif"]:
        return True
    return e.is_group and e.raw_text.strip().lower().startswith("/pasang")


@client.on(events.NewMessage(incoming=True, func=boleh_perintah))
async def perintah(event):
    bagian = event.raw_text.strip().split()
    cmd = bagian[0].lower().split("@")[0]
    args = bagian[1:]

    async def balas(t):
        await kirim_aman(lambda: event.reply(t, link_preview=False))

    if cmd == "/pasang":
        DATA["grup_notif"] = event.chat_id
        simpan()
        await balas("✅ Grup ini sekarang jadi tempat notif.\n\n" + BANTUAN)
        return

    if cmd in ("/start", "/bantuan", "/help"):
        await balas("✅ Userbot Riski aktif.\n\n" + BANTUAN)

    elif cmd == "/kata":
        daftar = "\n".join(f"• {k}" for k in DATA["kata"]) or "(kosong)"
        await balas(f"Kata kunci ({len(DATA['kata'])}):\n{daftar}\n\n"
                    f"“[angka] set” & “open book” hanya dinotif kalau minimal {config.MIN_SET} set.")

    elif cmd == "/tambah":
        kata = normal(" ".join(args))
        if not kata:
            await balas("Contoh: /tambah butuh data")
        elif kata in DATA["kata"]:
            await balas(f"“{kata}” sudah ada.")
        else:
            DATA["kata"].append(kata)
            simpan()
            await balas(f"✅ Ditambah: “{kata}”")

    elif cmd == "/hapus":
        kata = normal(" ".join(args))
        if kata in DATA["kata"]:
            DATA["kata"].remove(kata)
            simpan()
            await balas(f"🗑 Dihapus: “{kata}”")
        else:
            await balas("Kata itu tidak ada. Cek dengan /kata")

    elif cmd == "/blokir":
        target = target_dari(event, args)
        if not target:
            daftar = list(DATA["blokir_id"].values()) + ["@" + u for u in DATA["blokir_username"]]
            await balas(("Diblokir (%d):\n" % len(daftar) + "\n".join(f"• {d}" for d in daftar)
                         + "\n\nBuka: /buka @username") if daftar else "Belum ada yang diblokir.")
            return
        for jenis, nilai, label in target:
            if jenis == "id":
                DATA["blokir_id"][nilai] = label
            elif nilai not in DATA["blokir_username"]:
                DATA["blokir_username"].append(nilai)
        simpan()
        await balas("🚫 Diblokir: " + ", ".join(t[2] for t in target))

    elif cmd == "/buka":
        target = target_dari(event, args)
        dibuka = []
        for jenis, nilai, label in target:
            if jenis == "id" and DATA["blokir_id"].pop(nilai, None):
                dibuka.append(label)
            if jenis == "username":
                if nilai in DATA["blokir_username"]:
                    DATA["blokir_username"].remove(nilai)
                    dibuka.append(label)
                for k, lab in list(DATA["blokir_id"].items()):
                    if lab.lower().endswith("@" + nilai):
                        DATA["blokir_id"].pop(k)
                        dibuka.append(lab)
        simpan()
        await balas("↩️ Dibuka: " + ", ".join(dict.fromkeys(dibuka)) if dibuka
                    else "Contoh: /buka @username (atau balas notifnya dengan /buka)")

    elif cmd == "/status":
        n_grup = sum(1 for d in await client.get_dialogs() if d.is_group)
        await balas(f"Status: {'⏸ dijeda' if DATA['jeda'] else '▶️ aktif'}\n"
                    f"Grup yang diikuti Riski: {n_grup}\n"
                    f"Tempat notif: {'grup ini' if event.chat_id == DATA['grup_notif'] else ('grup notif' if DATA['grup_notif'] else 'chat pribadi (grup belum dipasang)')}\n"
                    f"Kata kunci: {len(DATA['kata'])}\n"
                    f"Diblokir: {len(DATA['blokir_id']) + len(DATA['blokir_username'])}\n"
                    f"Notif hari ini: {DATA['hitung'].get(hari_ini(), 0)}")

    elif cmd == "/jeda":
        DATA["jeda"] = True
        simpan()
        await balas("⏸ Notif dijeda. /lanjut untuk menyalakan lagi.")

    elif cmd == "/lanjut":
        DATA["jeda"] = False
        simpan()
        await balas("▶️ Notif aktif lagi.")


async def main():
    if "ISI_API_HASH" in config.API_HASH:
        raise SystemExit("Isi dulu API_ID dan API_HASH di config.py")
    await client.connect()
    if not await client.is_user_authorized():
        raise SystemExit("Belum login. Jalankan dulu:  python login.py")
    me = await client.get_me()
    log.info("Login sebagai %s (@%s)", me.first_name, me.username)

    await client.get_dialogs()  # isi cache supaya grup & akun Rendi dikenali
    for p in config.PENERIMA_CADANGAN:
        try:
            CADANGAN.append(await client.get_entity(p))
        except Exception as e:
            log.warning("Akun %s belum dikenali Riski (%s).", p, e)

    tujuan = await tujuan_notif()
    if tujuan:
        for ent in tujuan:
            await kirim_aman(lambda ent=ent: client.send_message(ent, "✅ Userbot Riski aktif.\n\n" + BANTUAN))
    else:
        log.warning("Belum ada tempat notif. Buat grup (kamu + akun 2 + Riski) lalu ketik /pasang di grup itu.")
    log.info("Userbot jalan. Memantau semua grup Riski...")
    await client.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
