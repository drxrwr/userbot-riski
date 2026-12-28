"""
Login akun Riski (sekali saja).
Pilih cara:
  1 = pakai NOMOR HP + kode (cocok kalau Riski ada di HP yang sama)
  2 = scan QR (butuh HP lain untuk scan)
"""
import asyncio
import getpass
from pathlib import Path

import qrcode
from telethon import TelegramClient
from telethon.errors import SessionPasswordNeededError

import config

import sys

AKUN = "akun2" if len(sys.argv) > 1 and sys.argv[1].lower() == "akun2" else "riski"
SESI = str(Path(__file__).parent / AKUN)
NAMA = "akun 2" if AKUN == "akun2" else "Riski"


def tampilkan_qr(url: str) -> None:
    qr = qrcode.QRCode(border=1)
    qr.add_data(url)
    qr.make(fit=True)
    qr.print_ascii(invert=True)
    print(f"\nScan pakai HP {NAMA}: Settings → Devices → Link Desktop Device\n")


async def login_qr(client):
    qr_login = await client.qr_login()
    while True:
        tampilkan_qr(qr_login.url)
        try:
            await qr_login.wait(timeout=60)
            return
        except asyncio.TimeoutError:
            print("QR kedaluwarsa, bikin QR baru...\n")
            await qr_login.recreate()
        except SessionPasswordNeededError:
            await client.sign_in(password=getpass.getpass(f"Password verifikasi 2 langkah {NAMA}: "))
            return


async def login_nomor(client):
    nomor = input(f"Nomor HP {NAMA} (contoh +6281234567890): ").strip()
    await client.send_code_request(nomor)
    print(f"Kode dikirim ke aplikasi Telegram {NAMA} (cek chat dari 'Telegram').")
    kode = input("Masukkan kode: ").strip().replace(" ", "")
    try:
        await client.sign_in(nomor, kode)
    except SessionPasswordNeededError:
        await client.sign_in(password=getpass.getpass(f"Password verifikasi 2 langkah {NAMA}: "))


async def main():
    client = TelegramClient(SESI, config.API_ID, config.API_HASH)
    await client.connect()
    if await client.is_user_authorized():
        me = await client.get_me()
        print(f"Sudah login sebagai {me.first_name} (@{me.username})")
        await client.disconnect()
        return
    pilih = input("Login pakai: 1 = nomor HP + kode,  2 = scan QR  → ketik 1 atau 2: ").strip()
    if pilih == "2":
        await login_qr(client)
    else:
        await login_nomor(client)
    me = await client.get_me()
    print(f"\n✅ BERHASIL login sebagai {me.first_name} (@{me.username})")
    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
