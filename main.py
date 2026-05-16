"""
╔══════════════════════════════════════════════╗
║     BOT TELEGRAM KLIK INDOMARET              ║
║     Siap Pakai - Python + python-telegram-bot ║
╚══════════════════════════════════════════════╝

CARA DEPLOY KE RAILWAY (Online 24 jam):
1. Upload semua file ke GitHub
2. Connect repo di railway.app
3. Set environment variable BOT_TOKEN = token kamu
4. Deploy otomatis!

CARA JALANKAN LOKAL (Testing):
1. pip install python-telegram-bot==21.3
2. Set environment variable: export BOT_TOKEN=token_kamu
   ATAU isi langsung di bawah: FALLBACK_TOKEN = "isi_token_kamu"
3. python indomaret_bot.py
"""

import os
import logging
import json
from datetime import datetime
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    KeyboardButton,
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
    ConversationHandler,
)

# ═══════════════════════════════════════════
# KONFIGURASI TOKEN
# ═══════════════════════════════════════════
# Untuk Railway/Render: set environment variable BOT_TOKEN
# Untuk lokal: isi FALLBACK_TOKEN di bawah
FALLBACK_TOKEN = ""  # ← Isi token di sini jika test lokal

BOT_TOKEN = os.environ.get("BOT_TOKEN", FALLBACK_TOKEN)

if not BOT_TOKEN:
    raise ValueError(
        "❌ BOT_TOKEN tidak ditemukan!\n"
        "Set environment variable BOT_TOKEN, atau isi FALLBACK_TOKEN di kode."
    )

# ═══════════════════════════════════════════
# DATA PROMO & PRODUK (Update sesuai promo terbaru)
# ═══════════════════════════════════════════
PROMO_DATA = [
    {
        "id": "P001",
        "nama": "Indomie Goreng 85g",
        "harga_normal": 3500,
        "harga_promo": 2800,
        "berlaku": "s/d 20 Mei 2026",
        "syarat": "Min. beli 5 pcs",
        "kategori": "Mie Instan",
        "emoji": "🍜",
    },
    {
        "id": "P002",
        "nama": "Aqua 600ml",
        "harga_normal": 4000,
        "harga_promo": 3200,
        "berlaku": "s/d 25 Mei 2026",
        "syarat": "Beli 2 gratis 1",
        "kategori": "Minuman",
        "emoji": "💧",
    },
    {
        "id": "P003",
        "nama": "Roti Tawar Sari Roti",
        "harga_normal": 18500,
        "harga_promo": 15000,
        "berlaku": "s/d 18 Mei 2026",
        "syarat": "Tanpa syarat",
        "kategori": "Roti & Kue",
        "emoji": "🍞",
    },
    {
        "id": "P004",
        "nama": "Pocari Sweat 500ml",
        "harga_normal": 8500,
        "harga_promo": 6500,
        "berlaku": "s/d 22 Mei 2026",
        "syarat": "Min. beli 2 pcs",
        "kategori": "Minuman",
        "emoji": "🥤",
    },
    {
        "id": "P005",
        "nama": "Minyak Goreng Bimoli 2L",
        "harga_normal": 42000,
        "harga_promo": 35000,
        "berlaku": "s/d 31 Mei 2026",
        "syarat": "Tanpa syarat",
        "kategori": "Bahan Masak",
        "emoji": "🫙",
    },
    {
        "id": "P006",
        "nama": "Susu Ultra 250ml",
        "harga_normal": 5500,
        "harga_promo": 4200,
        "berlaku": "s/d 28 Mei 2026",
        "syarat": "Beli 4 bayar 3",
        "kategori": "Susu & Dairy",
        "emoji": "🥛",
    },
    {
        "id": "P007",
        "nama": "Chitato 68g",
        "harga_normal": 12000,
        "harga_promo": 9500,
        "berlaku": "s/d 24 Mei 2026",
        "syarat": "Tanpa syarat",
        "kategori": "Snack",
        "emoji": "🥔",
    },
    {
        "id": "P008",
        "nama": "Sabun Lifebuoy 110g",
        "harga_normal": 7500,
        "harga_promo": 5500,
        "berlaku": "s/d 30 Mei 2026",
        "syarat": "Min. beli 3 pcs",
        "kategori": "Kebersihan",
        "emoji": "🧼",
    },
]

KATEGORI_LIST = [
    "Mie Instan", "Minuman", "Roti & Kue",
    "Bahan Masak", "Susu & Dairy", "Snack", "Kebersihan"
]

# Keranjang belanja per user
keranjang = {}  # {user_id: [{produk, qty}]}

# State untuk ConversationHandler
CARI_PRODUK, TAMBAH_QTY = range(2)

# Logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════
# HELPER FUNCTIONS
# ═══════════════════════════════════════════

def format_rupiah(angka: int) -> str:
    return f"Rp {angka:,.0f}".replace(",", ".")

def get_keranjang(user_id: int) -> list:
    return keranjang.get(user_id, [])

def hitung_total(user_id: int) -> int:
    total = 0
    for item in get_keranjang(user_id):
        total += item["harga"] * item["qty"]
    return total

def main_keyboard():
    keyboard = [
        [KeyboardButton("🏷️ Lihat Promo"), KeyboardButton("🔍 Cari Produk")],
        [KeyboardButton("🛒 Keranjang"), KeyboardButton("📂 Kategori")],
        [KeyboardButton("💳 Checkout"), KeyboardButton("ℹ️ Bantuan")],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


# ═══════════════════════════════════════════
# COMMAND HANDLERS
# ═══════════════════════════════════════════

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    nama = user.first_name or "Kak"

    teks = (
        f"🏪 *Selamat datang di Bot Klik Indomaret!*\n"
        f"Halo, *{nama}*! 👋\n\n"
        f"Saya membantu kamu:\n"
        f"✅ Cek promo & diskon terbaru\n"
        f"✅ Cari produk & harga\n"
        f"✅ Buat daftar belanja\n"
        f"✅ Hitung total belanjaan\n\n"
        f"Pilih menu di bawah untuk mulai! 👇"
    )
    await update.message.reply_text(
        teks,
        parse_mode="Markdown",
        reply_markup=main_keyboard()
    )

async def bantuan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    teks = (
        "ℹ️ *PANDUAN BOT INDOMARET*\n\n"
        "*/start* — Mulai bot\n"
        "*/promo* — Lihat semua promo\n"
        "*/cari [nama]* — Cari produk\n"
        "*/keranjang* — Lihat keranjang\n"
        "*/checkout* — Selesaikan belanja\n"
        "*/reset* — Kosongkan keranjang\n\n"
        "Atau gunakan tombol menu di bawah! 👇\n\n"
        "📌 *Catatan:* Bot ini adalah alat bantu daftar belanja. "
        "Transaksi dilakukan langsung di toko/app Klik Indomaret."
    )
    await update.message.reply_text(teks, parse_mode="Markdown", reply_markup=main_keyboard())


# ═══════════════════════════════════════════
# PROMO HANDLER
# ═══════════════════════════════════════════

async def lihat_promo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    teks = "🏷️ *PROMO INDOMARET MINGGU INI*\n"
    teks += f"_{datetime.now().strftime('%d %B %Y')}_\n\n"

    for p in PROMO_DATA:
        diskon = int((1 - p["harga_promo"] / p["harga_normal"]) * 100)
        teks += (
            f"{p['emoji']} *{p['nama']}*\n"
            f"   ~~{format_rupiah(p['harga_normal'])}~~ → *{format_rupiah(p['harga_promo'])}*\n"
            f"   💰 Hemat {diskon}% | {p['syarat']}\n"
            f"   📅 Berlaku: {p['berlaku']}\n\n"
        )

    teks += "👆 Ketik nama produk untuk dicari, atau pilih kategori!"

    # Tombol tambah ke keranjang
    keyboard = []
    for i in range(0, len(PROMO_DATA), 2):
        row = []
        row.append(InlineKeyboardButton(
            f"➕ {PROMO_DATA[i]['nama'][:15]}...",
            callback_data=f"tambah_{PROMO_DATA[i]['id']}"
        ))
        if i + 1 < len(PROMO_DATA):
            row.append(InlineKeyboardButton(
                f"➕ {PROMO_DATA[i+1]['nama'][:15]}...",
                callback_data=f"tambah_{PROMO_DATA[i+1]['id']}"
            ))
        keyboard.append(row)

    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        teks,
        parse_mode="Markdown",
        reply_markup=reply_markup
    )

async def lihat_kategori(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = []
    for kat in KATEGORI_LIST:
        keyboard.append([InlineKeyboardButton(
            f"📂 {kat}",
            callback_data=f"kat_{kat}"
        )])
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "📂 *Pilih Kategori Produk:*",
        parse_mode="Markdown",
        reply_markup=reply_markup
    )


# ═══════════════════════════════════════════
# CARI PRODUK
# ═══════════════════════════════════════════

async def cari_produk_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if not args:
        await update.message.reply_text(
            "🔍 Ketik nama produk yang dicari:\nContoh: `/cari indomie`",
            parse_mode="Markdown"
        )
        return

    query = " ".join(args).lower()
    hasil = [p for p in PROMO_DATA if query in p["nama"].lower() or query in p["kategori"].lower()]

    if not hasil:
        await update.message.reply_text(
            f"😔 Produk '*{query}*' tidak ditemukan dalam daftar promo.\n\n"
            f"Coba kata kunci lain atau lihat /promo untuk semua produk.",
            parse_mode="Markdown"
        )
        return

    teks = f"🔍 *Hasil pencarian: '{query}'*\n\n"
    keyboard = []
    for p in hasil:
        diskon = int((1 - p["harga_promo"] / p["harga_normal"]) * 100)
        teks += (
            f"{p['emoji']} *{p['nama']}*\n"
            f"   ~~{format_rupiah(p['harga_normal'])}~~ → *{format_rupiah(p['harga_promo'])}* (-{diskon}%)\n"
            f"   {p['syarat']} | {p['berlaku']}\n\n"
        )
        keyboard.append([InlineKeyboardButton(
            f"➕ Tambah ke Keranjang",
            callback_data=f"tambah_{p['id']}"
        )])

    await update.message.reply_text(
        teks,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# ═══════════════════════════════════════════
# KERANJANG BELANJA
# ═══════════════════════════════════════════

async def lihat_keranjang(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    isi = get_keranjang(user_id)

    if not isi:
        await update.message.reply_text(
            "🛒 *Keranjang kamu kosong!*\n\n"
            "Lihat promo dan tambahkan produk ke keranjang.",
            parse_mode="Markdown"
        )
        return

    teks = "🛒 *KERANJANG BELANJA KAMU*\n\n"
    for i, item in enumerate(isi, 1):
        subtotal = item["harga"] * item["qty"]
        teks += (
            f"{i}. {item['emoji']} *{item['nama']}*\n"
            f"   {format_rupiah(item['harga'])} × {item['qty']} = *{format_rupiah(subtotal)}*\n\n"
        )

    total = hitung_total(user_id)
    teks += f"━━━━━━━━━━━━━━━━\n"
    teks += f"💰 *TOTAL: {format_rupiah(total)}*\n\n"
    teks += f"_Estimasi belanja {len(isi)} jenis produk_"

    keyboard = [
        [
            InlineKeyboardButton("🗑️ Kosongkan", callback_data="reset_keranjang"),
            InlineKeyboardButton("✅ Checkout", callback_data="checkout"),
        ]
    ]

    await update.message.reply_text(
        teks,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def reset_keranjang_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    keranjang[user_id] = []
    await update.message.reply_text(
        "🗑️ Keranjang berhasil dikosongkan!",
        reply_markup=main_keyboard()
    )


# ═══════════════════════════════════════════
# CHECKOUT
# ═══════════════════════════════════════════

async def checkout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    isi = get_keranjang(user_id)

    if not isi:
        await update.message.reply_text(
            "🛒 Keranjang kosong! Tambahkan produk dulu.",
            reply_markup=main_keyboard()
        )
        return

    total = hitung_total(user_id)
    waktu = datetime.now().strftime("%d/%m/%Y %H:%M")

    teks = (
        "✅ *RINGKASAN BELANJA*\n"
        f"_{waktu}_\n\n"
    )
    for item in isi:
        subtotal = item["harga"] * item["qty"]
        teks += f"• {item['emoji']} {item['nama']} ×{item['qty']} = {format_rupiah(subtotal)}\n"

    teks += (
        f"\n━━━━━━━━━━━━━━━━\n"
        f"💰 *TOTAL BELANJA: {format_rupiah(total)}*\n\n"
        f"📲 *Langkah selanjutnya:*\n"
        f"1. Buka app *Klik Indomaret*\n"
        f"2. Cari produk sesuai daftar di atas\n"
        f"3. Gunakan kode promo jika tersedia\n"
        f"4. Pilih metode pembayaran\n\n"
        f"_Terima kasih sudah berbelanja! 🛍️_"
    )

    # Reset keranjang setelah checkout
    keranjang[user_id] = []

    keyboard = [[InlineKeyboardButton(
        "🏪 Buka Klik Indomaret",
        url="https://www.indomaret.co.id/klik/"
    )]]

    await update.message.reply_text(
        teks,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# ═══════════════════════════════════════════
# CALLBACK QUERY HANDLER
# ═══════════════════════════════════════════

async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    data = query.data

    # Tambah produk ke keranjang
    if data.startswith("tambah_"):
        prod_id = data.replace("tambah_", "")
        produk = next((p for p in PROMO_DATA if p["id"] == prod_id), None)

        if produk:
            if user_id not in keranjang:
                keranjang[user_id] = []

            # Cek apakah sudah ada di keranjang
            existing = next((i for i in keranjang[user_id] if i["id"] == prod_id), None)
            if existing:
                existing["qty"] += 1
            else:
                keranjang[user_id].append({
                    "id": prod_id,
                    "nama": produk["nama"],
                    "harga": produk["harga_promo"],
                    "emoji": produk["emoji"],
                    "qty": 1,
                })

            total_item = sum(i["qty"] for i in keranjang[user_id])
            await query.answer(
                f"✅ {produk['nama']} ditambahkan! (Total: {total_item} item)",
                show_alert=False
            )

    # Filter kategori
    elif data.startswith("kat_"):
        kategori = data.replace("kat_", "")
        produk_kat = [p for p in PROMO_DATA if p["kategori"] == kategori]

        if not produk_kat:
            await query.edit_message_text(f"Tidak ada promo untuk kategori *{kategori}*", parse_mode="Markdown")
            return

        teks = f"📂 *Kategori: {kategori}*\n\n"
        keyboard = []
        for p in produk_kat:
            diskon = int((1 - p["harga_promo"] / p["harga_normal"]) * 100)
            teks += (
                f"{p['emoji']} *{p['nama']}*\n"
                f"   ~~{format_rupiah(p['harga_normal'])}~~ → *{format_rupiah(p['harga_promo'])}* (-{diskon}%)\n"
                f"   {p['syarat']}\n\n"
            )
            keyboard.append([InlineKeyboardButton(
                f"➕ {p['nama'][:20]}",
                callback_data=f"tambah_{p['id']}"
            )])

        await query.edit_message_text(
            teks,
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    # Reset keranjang
    elif data == "reset_keranjang":
        keranjang[user_id] = []
        await query.edit_message_text("🗑️ Keranjang berhasil dikosongkan!")

    # Checkout dari inline button
    elif data == "checkout":
        isi = get_keranjang(user_id)
        if not isi:
            await query.edit_message_text("Keranjang sudah kosong.")
            return

        total = hitung_total(user_id)
        teks = "✅ *CHECKOUT*\n\n"
        for item in isi:
            teks += f"• {item['emoji']} {item['nama']} ×{item['qty']} = {format_rupiah(item['harga'] * item['qty'])}\n"
        teks += f"\n💰 *TOTAL: {format_rupiah(total)}*\n\nBuka app Klik Indomaret untuk menyelesaikan order!"

        keranjang[user_id] = []
        keyboard = [[InlineKeyboardButton("🏪 Klik Indomaret", url="https://www.indomaret.co.id/klik/")]]
        await query.edit_message_text(teks, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))


# ═══════════════════════════════════════════
# MESSAGE HANDLER (untuk tombol keyboard)
# ═══════════════════════════════════════════

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    if text == "🏷️ Lihat Promo":
        await lihat_promo(update, context)
    elif text == "🛒 Keranjang":
        await lihat_keranjang(update, context)
    elif text == "📂 Kategori":
        await lihat_kategori(update, context)
    elif text == "💳 Checkout":
        await checkout(update, context)
    elif text == "ℹ️ Bantuan":
        await bantuan(update, context)
    elif text == "🔍 Cari Produk":
        await update.message.reply_text(
            "🔍 Ketik `/cari [nama produk]`\nContoh: `/cari indomie` atau `/cari susu`",
            parse_mode="Markdown"
        )
    else:
        # Auto-search jika user mengetik nama produk
        hasil = [p for p in PROMO_DATA if text.lower() in p["nama"].lower()]
        if hasil:
            context.args = text.split()
            await cari_produk_cmd(update, context)
        else:
            await update.message.reply_text(
                f"Saya tidak mengerti '{text}'. Gunakan menu di bawah atau ketik `/cari [produk]`",
                reply_markup=main_keyboard()
            )


# ═══════════════════════════════════════════
# MAIN - JALANKAN BOT
# ═══════════════════════════════════════════

def main():
    print("🏪 Bot Indomaret sedang berjalan...")
    print("   Tekan Ctrl+C untuk berhenti\n")

    app = Application.builder().token(BOT_TOKEN).build()

    # Command handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", bantuan))
    app.add_handler(CommandHandler("promo", lihat_promo))
    app.add_handler(CommandHandler("cari", cari_produk_cmd))
    app.add_handler(CommandHandler("keranjang", lihat_keranjang))
    app.add_handler(CommandHandler("checkout", checkout))
    app.add_handler(CommandHandler("reset", reset_keranjang_cmd))

    # Callback & message handlers
    app.add_handler(CallbackQueryHandler(callback_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
