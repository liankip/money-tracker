# 💰 MoneyTracker Bot — Telegram

Bot Telegram untuk mencatat keuangan pribadi dengan fitur lengkap, database SQLite, dan visualisasi grafik.

---

## ✨ Fitur

- ➕ **Tambah Pemasukan** — Catat pemasukan dengan kategori (Gaji, Freelance, Investasi, dll.)
- ➖ **Tambah Pengeluaran** — Catat pengeluaran dengan 14+ kategori
- 📊 **Ringkasan Bulanan** — Lihat total pemasukan, pengeluaran, dan saldo
- 📈 **Grafik** — Pie chart kategori & bar chart 6 bulan terakhir
- 📋 **Riwayat Transaksi** — Daftar transaksi bulan ini
- 🎯 **Atur Anggaran** — Set batas pengeluaran per kategori + peringatan otomatis
- 🗑 **Hapus Transaksi** — Hapus data yang salah input
- 💡 **Format Jumlah Fleksibel** — `50000`, `50rb`, `50k`, `1.5jt` semua diterima

---

## 🚀 Cara Instalasi

### 1. Clone / Download project

```bash
cd telegram-money-tracker
```

### 2. Buat virtual environment

```bash
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Buat file `.env`

```bash
cp .env.example .env
```

Edit file `.env` dan masukkan token bot kamu:

```env
TELEGRAM_BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrSTUvwxYZ
```

### 5. Cara mendapatkan Bot Token

1. Buka Telegram, cari **@BotFather**
2. Ketik `/newbot`
3. Ikuti instruksi — masukkan nama dan username bot
4. Copy token yang diberikan ke file `.env`

### 6. Jalankan bot

```bash
python bot.py
```

---

## 📁 Struktur Project

```
telegram-money-tracker/
├── bot.py                  # File utama bot
├── requirements.txt        # Dependensi Python
├── .env.example            # Template konfigurasi
├── .env                    # Konfigurasi (buat sendiri)
├── data/
│   └── money_tracker.db    # Database SQLite (auto-created)
└── utils/
    ├── database.py         # Operasi database
    ├── charts.py           # Pembuatan grafik
    └── helpers.py          # Helper & konstanta
```

---

## 🤖 Perintah Bot

| Perintah | Fungsi |
|----------|--------|
| `/start` | Mulai bot & tampilkan menu |
| `/ringkasan` | Ringkasan bulan ini |
| `/riwayat` | Daftar transaksi bulan ini |
| `/hapus <id>` | Hapus transaksi berdasarkan ID |
| `/anggaran` | Lihat status anggaran |
| `/batal` | Batalkan operasi saat ini |

---

## 🗄 Database

Menggunakan **SQLite** via `aiosqlite`. Data disimpan di `data/money_tracker.db`.

Database mendukung multiple user — setiap user memiliki data terpisah berdasarkan `user_id` Telegram.

---

## 📦 Dependensi

| Package | Versi | Kegunaan |
|---------|-------|----------|
| `python-telegram-bot` | 20.7 | Framework bot Telegram |
| `aiosqlite` | 0.19.0 | Database async SQLite |
| `matplotlib` | 3.8.2 | Pembuatan grafik |
| `pandas` | 2.1.4 | Manipulasi data |
| `python-dotenv` | 1.0.0 | Konfigurasi environment |
| `Pillow` | 10.2.0 | Pemrosesan gambar |

---

## 🔧 Deploy ke Server (Opsional)

Untuk menjalankan bot 24/7, kamu bisa menggunakan:

- **Systemd** (Linux server)
- **Docker**
- **Railway / Render / Fly.io** (cloud gratis)
- **VPS** (DigitalOcean, Vultr, dll.)

### Contoh systemd service:

```ini
[Unit]
Description=MoneyTracker Telegram Bot
After=network.target

[Service]
WorkingDirectory=/path/to/telegram-money-tracker
ExecStart=/path/to/venv/bin/python bot.py
Restart=always

[Install]
WantedBy=multi-user.target
```
# money-tracker
