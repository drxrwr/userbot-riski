"""
USERBOT RISKI — PANTAU CV
Akun Riski membaca semua grup yang ia ikuti. Kalau ada pesan yang cocok
dengan kata kunci, notif dikirim ke grup notif (lewat bot kalau BOT_TOKEN diisi).
Riski TIDAK pernah mengirim apa pun ke grup.

Dengan PEMANTAU = "akun2" di config.py, yang memantau adalah akun 2 (hanya
membaca), Riski tidak dipakai: kata kunci tanpa "open book"/"[angka] set" dan
grup yang diarsipkan di akun 2 dilewati.

Jalankan login dulu sekali:  python login.py          (akun Riski)
                             python login.py akun2    (akun 2)
Lalu:                        python userbot.py
"""
import asyncio
import json
import logging
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from telethon import TelegramClient, errors, events

import config
from deteksi import KATA_BOOK, cocok, normal

logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s", level=logging.INFO)
log = logging.getLogger("userbot-riski")

WIB = timezone(timedelta(hours=7))
DIR = Path(__file__).parent
FILE_DATA = DIR / "data.json"
PEMANTAU = (getattr(config, "PEMANTAU", "riski") or "riski").strip().lower()
MODE_AKUN2 = PEMANTAU == "akun2"
SESI = str(DIR / ("akun2" if MODE_AKUN2 else "riski"))
NAMA_PEMANTAU = "akun 2" if MODE_AKUN2 else "Riski"
KUNCI_KATA = "kata_akun2" if MODE_AKUN2 else "kata"
BOT_TOKEN = (getattr(config, "BOT_TOKEN", "") or "").strip()
ARSIP_DETIK = 300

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
    # Akun 2: tanpa "open book" dan "[angka] set"
    data.setdefault("jam_bunyi", None)  # [mulai, selesai] jam WIB notif berbunyi; None = selalu bunyi
    data.setdefault("stay", False)      # True = selalu bunyi sampai /selesai
    data.setdefault("kata_akun2", [k for k in config.KATA_KUNCI_AWAL if normal(k) not in KATA_BOOK])
    return data


DATA = muat()


def simpan() -> None:
    FILE_DATA.write_text(json.dumps(DATA, ensure_ascii=False, indent=1), encoding="utf-8")


def senyap_sekarang(jam=None) -> bool:
    """True kalau notif dikirim tanpa bunyi: di luar jam bunyi dan tidak sedang /stay."""
    if DATA["stay"] or not DATA["jam_bunyi"]:
        return False
    mulai, selesai = DATA["jam_bunyi"]
    j = datetime.now(WIB).hour if jam is None else jam
    if mulai == selesai:
        return False
    bunyi = mulai <= j < selesai if mulai < selesai else (j >= mulai or j < selesai)
    return not bunyi


def teks_jam() -> str:
    if DATA["stay"]:
        return "🔔 Mode stay: notif selalu berbunyi (ketik /selesai untuk kembali ke jadwal)."
    if not DATA["jam_bunyi"]:
        return "🔔 Notif selalu berbunyi. Atur jam bunyi: /jam 19-02"
    m, s_ = DATA["jam_bunyi"]
    return (f"🔔 Notif berbunyi jam {m:02d}.00–{s_:02d}.00 WIB, di luar itu masuk tanpa bunyi.\n"
            f"Sekarang: {'🔕 senyap' if senyap_sekarang() else '🔔 berbunyi'}")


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


def _bot_api(method: str, payload: dict):
    req = urllib.request.Request(f"https://api.telegram.org/bot{BOT_TOKEN}/{method}",
                                 data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            hasil = json.load(r)
    except urllib.error.HTTPError as e:
        try:
            info = json.loads(e.read(2048))
        except Exception:
            info = {}
        if e.code == 429:
            raise errors.FloodWaitError(request=None, capture=int(info.get("parameters", {}).get("retry_after", 5)))
        if "not modified" in str(info.get("description", "")):
            return True
        raise RuntimeError(f"bot {method} HTTP {e.code}") from None
    if not hasil.get("ok"):
        raise RuntimeError(f"bot {method} ditolak")
    return hasil["result"]


async def bot_api(method: str, payload: dict):
    return await asyncio.to_thread(_bot_api, method, payload)


PENDING_BOT = {}  # teks notif -> [user_id, label, username], menunggu terlihat oleh Riski


async def kirim_notif(teks_notif: str, data_orang: list) -> list:
    """Kirim notif baru. Hasil: daftar (tujuan, msg_id) untuk diedit nanti."""
    hasil = []
    if BOT_TOKEN and DATA["grup_notif"]:
        m = await kirim_aman(lambda: bot_api("sendMessage", {
            "chat_id": DATA["grup_notif"], "text": teks_notif,
            "disable_notification": senyap_sekarang(),
            "link_preview_options": {"is_disabled": True}}))
        if m:
            hasil.append(("bot", m["message_id"]))
            NOTIF_KE_ORANG[f"{DATA['grup_notif']}:{m['message_id']}"] = data_orang
            PENDING_BOT[teks_notif] = data_orang
            while len(PENDING_BOT) > 200:
                PENDING_BOT.pop(next(iter(PENDING_BOT)))
            return hasil
        log.warning("Bot gagal kirim notif, pakai akun Riski.")
    for ent in await tujuan_notif():
        m = await kirim_aman(lambda ent=ent: client.send_message(ent, teks_notif, link_preview=False,
                                                                 silent=senyap_sekarang()))
        if m:
            hasil.append((ent, m.id))
            NOTIF_KE_ORANG[f"{m.chat_id}:{m.id}"] = data_orang
    return hasil


async def edit_notif(notif: list, teks_baru: str) -> None:
    for ent, mid in notif:
        if ent == "bot":
            await kirim_aman(lambda mid=mid: bot_api("editMessageText", {
                "chat_id": DATA["grup_notif"], "message_id": mid, "text": teks_baru,
                "link_preview_options": {"is_disabled": True}}))
        else:
            await kirim_aman(lambda ent=ent, mid=mid: client.edit_message(ent, mid, teks_baru, link_preview=False))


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
    if event.chat_id == DATA["grup_notif"]:
        await lihat_notif_bot(event)
        return
    if MODE_AKUN2 and event.chat_id in ARSIP:
        return
    await proses_pesan(event, DATA[KUNCI_KATA])


async def lihat_notif_bot(event):
    """Catat id notif bot seperti yang dilihat Riski, supaya balas /blokir tetap jalan."""
    teks = event.raw_text or ""
    data_orang = PENDING_BOT.pop(teks, None)
    if data_orang:
        NOTIF_KE_ORANG[f"{event.chat_id}:{event.id}"] = data_orang


async def proses_pesan(event, kata_kunci):
    if DATA["jeda"] or event.chat_id == DATA["grup_notif"]:
        return
    teks = event.raw_text or ""
    if not teks.strip():
        return
    if not cocok(teks, kata_kunci, config.MIN_SET):
        return
    sender = await event.get_sender()
    if sender is None or getattr(sender, "bot", False):
        return
    uid = sender.id
    uname = getattr(sender, "username", None) or ""
    if uid in ID_SENDIRI or uname.lower() in UNAME_SENDIRI or diblokir(uid, uname):
        return

    chat = await event.get_chat()
    # pesan orang yang sama bisa masuk barengan dari banyak grup;
    # diproses satu per satu supaya jadi 1 notif (bukan dobel)
    async with KUNCI_ORANG.setdefault(uid, asyncio.Lock()):
        await _catat_notif(chat, event, sender, teks, uid, uname)
    if len(KUNCI_ORANG) > 2000:
        for k in [k for k, v in KUNCI_ORANG.items() if not v.locked()][:1000]:
            KUNCI_ORANG.pop(k, None)


KUNCI_ORANG = {}


async def _catat_notif(chat, event, sender, teks, uid, uname):
    sekarang = time.time()

    # orang yang sama sebar ke banyak grup → perbarui notif pertama saja
    lama = TERAKHIR.get(uid)
    if lama and sekarang - lama["waktu"] < config.JEDA_MENIT * 60:
        lama["waktu"] = sekarang
        if chat.id in lama["grup"]:
            return
        lama["grup"].add(chat.id)
        teks_baru = buat_notif(*lama["isi"], n_grup=len(lama["grup"]))
        await edit_notif(lama["notif"], teks_baru)
        return

    nama = " ".join(x for x in [getattr(sender, "first_name", ""), getattr(sender, "last_name", "")] if x)
    isi = (teks, nama, uname, link_pesan(chat, event.id))
    teks_notif = buat_notif(*isi)
    label = f"{nama} " + (f"@{uname}" if uname else f"(id {uid})")
    notif = await kirim_notif(teks_notif, [uid, label, uname.lower()])
    while len(NOTIF_KE_ORANG) > 5000:
        NOTIF_KE_ORANG.pop(next(iter(NOTIF_KE_ORANG)))

    TERAKHIR[uid] = {"waktu": sekarang, "grup": {chat.id}, "notif": notif, "isi": isi}
    for k in [k for k, v in TERAKHIR.items() if sekarang - v["waktu"] > config.JEDA_MENIT * 60]:
        TERAKHIR.pop(k, None)

    DATA["hitung"][hari_ini()] = DATA["hitung"].get(hari_ini(), 0) + 1
    simpan()


# ---------- grup yang diarsipkan (hanya untuk mode akun 2) ----------
ARSIP = set()


async def segarkan_arsip():
    """Daftar grup yang diarsipkan di akun 2; diperbarui tiap 5 menit."""
    global ARSIP
    while True:
        try:
            ARSIP = {d.id async for d in client.iter_dialogs(folder=1) if d.is_group}
        except errors.FloodWaitError as e:
            await asyncio.sleep(e.seconds + 2)
            continue
        except Exception as e:
            log.warning("Gagal membaca arsip: %s", e)
        await asyncio.sleep(ARSIP_DETIK)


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
    "/jam 19-02 – notif berbunyi hanya jam segitu (/jam off = selalu bunyi)\n"
    "/stay – notif selalu berbunyi sampai /selesai\n"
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
    if e.chat_id == DATA["grup_notif"]:
        return True
    # Pesan keluar akun pemantau (mode akun 2) hanya dihitung di grup notif / saat /pasang,
    # supaya "/start" ke bot lain atau chat pelanggan tidak dibalas.
    if e.is_private:
        return not e.out
    return e.is_group and e.raw_text.strip().lower().startswith("/pasang")


@client.on(events.NewMessage(func=boleh_perintah))
async def perintah(event):
    bagian = event.raw_text.strip().split()
    cmd = bagian[0].lower().split("@")[0]
    args = bagian[1:]

    async def balas(t):
        if BOT_TOKEN and DATA["grup_notif"] and event.chat_id == DATA["grup_notif"]:
            hasil = await kirim_aman(lambda: bot_api("sendMessage", {
                "chat_id": DATA["grup_notif"], "text": t,
                "link_preview_options": {"is_disabled": True}}))
            if hasil:
                return
        await kirim_aman(lambda: event.reply(t, link_preview=False))

    if cmd == "/pasang":
        DATA["grup_notif"] = event.chat_id
        simpan()
        await balas("✅ Grup ini sekarang jadi tempat notif.\n\n" + BANTUAN)
        return

    if cmd in ("/start", "/bantuan", "/help"):
        await balas("✅ Userbot Riski aktif.\n\n" + BANTUAN)

    elif cmd == "/kata":
        daftar = "\n".join(f"• {k}" for k in DATA[KUNCI_KATA]) or "(kosong)"
        await balas(f"Kata kunci ({len(DATA[KUNCI_KATA])}):\n{daftar}\n\n"
                    + ("Grup yang diarsipkan di akun 2 tidak dipantau.\n" if MODE_AKUN2 else "")
                    + 
                    f"“[angka] set” & “open book” hanya dinotif kalau minimal {config.MIN_SET} set.")

    elif cmd == "/tambah":
        kata = normal(" ".join(args))
        if not kata:
            await balas("Contoh: /tambah butuh data")
        elif kata in DATA[KUNCI_KATA]:
            await balas(f"“{kata}” sudah ada.")
        else:
            DATA[KUNCI_KATA].append(kata)
            simpan()
            await balas(f"✅ Ditambah: “{kata}”")

    elif cmd == "/hapus":
        kata = normal(" ".join(args))
        if kata in DATA[KUNCI_KATA]:
            DATA[KUNCI_KATA].remove(kata)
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
        arsip = f" ({len(ARSIP)} grup diarsipkan dilewati)" if MODE_AKUN2 else ""
        await balas(f"Status: {'⏸ dijeda' if DATA['jeda'] else '▶️ aktif'}\n"
                    f"Yang memantau: {NAMA_PEMANTAU}\n"
                    f"Grup yang diikuti {NAMA_PEMANTAU}: {n_grup}{arsip}\n"
                    f"Notif lewat: {'bot' if BOT_TOKEN else 'akun Riski'}\n"
                    f"Tempat notif: {'grup ini' if event.chat_id == DATA['grup_notif'] else ('grup notif' if DATA['grup_notif'] else 'chat pribadi (grup belum dipasang)')}\n"
                    f"Kata kunci: {len(DATA['kata'])}\n"
                    f"Diblokir: {len(DATA['blokir_id']) + len(DATA['blokir_username'])}\n"
                    f"Notif hari ini: {DATA['hitung'].get(hari_ini(), 0)}")

    elif cmd == "/jam":
        if not args:
            await balas(teks_jam())
        elif args[0].lower() in ("off", "mati"):
            DATA["jam_bunyi"] = None
            simpan()
            await balas(teks_jam())
        else:
            angka = [int(x) for x in re.findall(r"\d{1,2}", " ".join(args))][:2]
            if len(angka) < 2 or any(x > 24 for x in angka):
                await balas("Contoh: /jam 19-02  (notif berbunyi jam 19.00 sampai 02.00)")
                return
            a, b = (x % 24 for x in angka)
            DATA["jam_bunyi"] = [a, b]
            simpan()
            await balas(teks_jam())

    elif cmd == "/stay":
        DATA["stay"] = True
        simpan()
        await balas(teks_jam())

    elif cmd == "/selesai":
        DATA["stay"] = False
        simpan()
        await balas("✅ Stay selesai.\n" + teks_jam())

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
        raise SystemExit("Belum login. Jalankan dulu:  python login.py" + (" akun2" if MODE_AKUN2 else ""))
    me = await client.get_me()
    log.info("Login sebagai %s (@%s)", me.first_name, me.username)

    await client.get_dialogs()  # isi cache supaya grup & akun Rendi dikenali
    for p in config.PENERIMA_CADANGAN:
        try:
            CADANGAN.append(await client.get_entity(p))
        except Exception as e:
            log.warning("Akun %s belum dikenali Riski (%s).", p, e)

    if MODE_AKUN2:
        if me.id not in ID_SENDIRI:
            raise SystemExit("Sesi akun2 bukan akun sendiri. Login ulang: python login.py akun2")
        asyncio.create_task(segarkan_arsip())

    tujuan = await tujuan_notif()
    if BOT_TOKEN and DATA["grup_notif"]:
        try:
            await bot_api("sendMessage", {"chat_id": DATA["grup_notif"],
                                          "text": f"✅ Pemantau CV aktif lewat {NAMA_PEMANTAU} (notif lewat bot)."})
        except Exception as e:
            log.warning("Bot belum bisa kirim ke grup notif (%s). Masukkan bot ke grup notif.", e)
    elif tujuan:
        for ent in tujuan:
            await kirim_aman(lambda ent=ent: client.send_message(ent, "✅ Userbot Riski aktif.\n\n" + BANTUAN))
    else:
        log.warning("Belum ada tempat notif. Buat grup (kamu + akun 2 + Riski) lalu ketik /pasang di grup itu.")
    log.info("Userbot jalan. Memantau semua grup Riski...")
    await client.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
