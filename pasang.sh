#!/usr/bin/env bash
# Pasang Userbot Riski di VPS (Ubuntu) dan jalankan 24 jam.
# Cara pakai:  bash pasang.sh
set -e
cd "$(dirname "$0")"
DIR="$(pwd)"

if grep -q "ISI_API_HASH" config.py; then
  echo "❌ Isi dulu API_ID dan API_HASH di config.py  (ketik: nano config.py)"
  exit 1
fi

echo "➡️  Memasang Python..."
sudo apt-get update -qq
sudo apt-get install -y -qq python3 python3-venv >/dev/null

echo "➡️  Menyiapkan userbot..."
python3 -m venv venv
./venv/bin/pip install -q --upgrade pip
./venv/bin/pip install -q -r requirements.txt

echo
echo "➡️  LOGIN AKUN RISKI"
./venv/bin/python login.py

echo "➡️  Membuat layanan supaya userbot jalan terus (juga setelah VPS restart)..."
sudo tee /etc/systemd/system/userbot-riski.service >/dev/null <<EOF
[Unit]
Description=Userbot Riski Pantau CV
After=network-online.target

[Service]
User=$USER
WorkingDirectory=$DIR
ExecStart=$DIR/venv/bin/python $DIR/userbot.py
Restart=always
RestartSec=15

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now userbot-riski
sleep 6
echo
sudo systemctl --no-pager status userbot-riski | head -n 5
echo
echo "✅ Selesai. Akun Rendi akan dapat pesan 'Userbot Riski aktif'."
echo "   Lihat catatan:  sudo journalctl -u userbot-riski -n 30"
