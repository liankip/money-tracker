import os
import logging
from datetime import datetime, timedelta
from dotenv import load_dotenv

from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup,
    ReplyKeyboardMarkup, ReplyKeyboardRemove
)
from telegram.ext import (
    Application, CommandHandler, MessageHandler, CallbackQueryHandler,
    ConversationHandler, ContextTypes, filters
)
from telegram.constants import ParseMode

from utils.database import (
    init_db, add_transaction, get_transactions, delete_transaction,
    get_summary, get_category_breakdown, set_budget, get_budgets
)
from utils.helpers import (
    format_currency, get_current_month, get_current_date,
    month_display, clean_category, build_summary_text,
    EXPENSE_CATEGORIES, INCOME_CATEGORIES
)
from utils.charts import generate_pie_chart, generate_bar_chart

load_dotenv()

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Conversation states
(
    CHOOSING_TYPE, ENTERING_AMOUNT, CHOOSING_CATEGORY,
    ENTERING_DESCRIPTION, ENTERING_DATE,
    BUDGET_CATEGORY, BUDGET_AMOUNT,
    DELETE_ID
) = range(8)


# ─── MAIN MENU ───────────────────────────────────────────────────────────────

def main_menu_keyboard():
    return ReplyKeyboardMarkup(
        [
            ["➕ Tambah Pemasukan", "➖ Tambah Pengeluaran"],
            ["📊 Ringkasan Bulan Ini", "📈 Grafik"],
            ["📋 Riwayat Transaksi", "🎯 Atur Anggaran"],
            ["❓ Bantuan"]
        ],
        resize_keyboard=True
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    await update.message.reply_text(
        f"👋 Halo *{user.first_name}*\\!\n\n"
        f"Selamat datang di *MoneyTracker Bot* 💰\n\n"
        f"Bot ini membantu kamu mencatat pemasukan dan pengeluaran dengan mudah\\.\n\n"
        f"Gunakan menu di bawah untuk mulai\\:",
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=main_menu_keyboard()
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = (
        "❓ *Panduan MoneyTracker Bot*\n\n"
        "📌 *Menu Utama:*\n"
        "➕ *Tambah Pemasukan* — Catat pemasukan baru\n"
        "➖ *Tambah Pengeluaran* — Catat pengeluaran baru\n"
        "📊 *Ringkasan* — Lihat ringkasan bulan ini\n"
        "📈 *Grafik* — Visualisasi data keuangan\n"
        "📋 *Riwayat* — Lihat daftar transaksi\n"
        "🎯 *Atur Anggaran* — Set batas pengeluaran per kategori\n\n"
        "📌 *Perintah:*\n"
        "/start — Mulai bot\n"
        "/ringkasan — Ringkasan bulan ini\n"
        "/riwayat — Riwayat transaksi\n"
        "/hapus \\<id\\> — Hapus transaksi\n"
        "/batal — Batalkan operasi saat ini\n\n"
        "💡 *Tips:* Saat memasukkan jumlah, kamu bisa tulis:\n"
        "`50000`, `50rb`, `50k`, `1.5jt`, `1500000`"
    )
    await update.message.reply_text(help_text, parse_mode=ParseMode.MARKDOWN_V2,
                                     reply_markup=main_menu_keyboard())


# ─── ADD TRANSACTION FLOW ─────────────────────────────────────────────────────

async def add_income_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["tx_type"] = "income"
    await update.message.reply_text(
        "💰 *Tambah Pemasukan*\n\nMasukkan jumlah pemasukan:\n_(contoh: 5000000, 5jt, 5rb)_",
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=ReplyKeyboardRemove()
    )
    return ENTERING_AMOUNT


async def add_expense_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["tx_type"] = "expense"
    await update.message.reply_text(
        "💸 *Tambah Pengeluaran*\n\nMasukkan jumlah pengeluaran:\n_(contoh: 50000, 50rb, 50k)_",
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=ReplyKeyboardRemove()
    )
    return ENTERING_AMOUNT


def parse_amount(text: str) -> float | None:
    """Parse various amount formats."""
    text = text.lower().replace(".", "").replace(",", "").replace(" ", "")
    try:
        if text.endswith("jt") or text.endswith("juta"):
            num = text.replace("jt", "").replace("juta", "")
            return float(num) * 1_000_000
        elif text.endswith("rb") or text.endswith("ribu"):
            num = text.replace("rb", "").replace("ribu", "")
            return float(num) * 1_000
        elif text.endswith("k"):
            num = text.replace("k", "")
            return float(num) * 1_000
        else:
            return float(text)
    except ValueError:
        return None


async def receive_amount(update: Update, context: ContextTypes.DEFAULT_TYPE):
    amount = parse_amount(update.message.text)
    if not amount or amount <= 0:
        await update.message.reply_text("❌ Jumlah tidak valid. Coba lagi:\n_(contoh: 50000, 50rb, 5jt)_",
                                         parse_mode=ParseMode.MARKDOWN_V2)
        return ENTERING_AMOUNT

    context.user_data["tx_amount"] = amount
    tx_type = context.user_data["tx_type"]
    categories = INCOME_CATEGORIES if tx_type == "income" else EXPENSE_CATEGORIES

    # Build keyboard
    keyboard = []
    row = []
    for i, cat in enumerate(categories):
        row.append(cat)
        if len(row) == 2:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)
    keyboard.append(["❌ Batal"])

    await update.message.reply_text(
        f"✅ Jumlah: *{format_currency(amount)}*\n\nPilih kategori:",
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    )
    return CHOOSING_CATEGORY


async def receive_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if text == "❌ Batal":
        return await cancel(update, context)

    tx_type = context.user_data["tx_type"]
    valid_cats = INCOME_CATEGORIES if tx_type == "income" else EXPENSE_CATEGORIES
    if text not in valid_cats:
        await update.message.reply_text("❌ Pilih kategori dari daftar yang tersedia.")
        return CHOOSING_CATEGORY

    context.user_data["tx_category"] = clean_category(text)
    await update.message.reply_text(
        "📝 Tambahkan deskripsi _(opsional)_\n\nKetik deskripsi atau kirim `/skip` untuk melewati:",
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=ReplyKeyboardRemove()
    )
    return ENTERING_DESCRIPTION


async def receive_description(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    context.user_data["tx_description"] = "" if text.lower() == "/skip" else text

    keyboard = ReplyKeyboardMarkup(
        [["📅 Hari Ini", "📅 Kemarin"], ["📅 Pilih Tanggal Lain"], ["❌ Batal"]],
        resize_keyboard=True
    )
    await update.message.reply_text(
        "📅 Pilih tanggal transaksi:", reply_markup=keyboard
    )
    return ENTERING_DATE


async def receive_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    if text == "❌ Batal":
        return await cancel(update, context)
    elif text == "📅 Hari Ini":
        date = get_current_date()
    elif text == "📅 Kemarin":
        date = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    elif text == "📅 Pilih Tanggal Lain":
        await update.message.reply_text(
            "Masukkan tanggal _(format: DD-MM-YYYY)_\nContoh: `25-05-2025`",
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=ReplyKeyboardRemove()
        )
        context.user_data["awaiting_custom_date"] = True
        return ENTERING_DATE
    else:
        # Try to parse custom date
        try:
            dt = datetime.strptime(text.strip(), "%d-%m-%Y")
            date = dt.strftime("%Y-%m-%d")
        except ValueError:
            await update.message.reply_text("❌ Format tanggal salah. Gunakan DD-MM-YYYY\nContoh: `25-05-2025`",
                                             parse_mode=ParseMode.MARKDOWN_V2)
            return ENTERING_DATE

    user_id = update.effective_user.id
    tx = context.user_data

    await add_transaction(
        user_id=user_id,
        type_=tx["tx_type"],
        amount=tx["tx_amount"],
        category=tx["tx_category"],
        description=tx.get("tx_description", ""),
        date=date
    )

    type_emoji = "💚" if tx["tx_type"] == "income" else "❤️"
    type_label = "Pemasukan" if tx["tx_type"] == "income" else "Pengeluaran"

    await update.message.reply_text(
        f"✅ *Transaksi berhasil disimpan\\!*\n\n"
        f"{type_emoji} *{type_label}*\n"
        f"💰 Jumlah: *{format_currency(tx['tx_amount'])}*\n"
        f"🏷 Kategori: {tx['tx_category']}\n"
        f"📅 Tanggal: {date}\n"
        f"📝 Catatan: {tx.get('tx_description', '\\-') or '\\-'}",
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=main_menu_keyboard()
    )

    # Clear user data
    for key in ["tx_type", "tx_amount", "tx_category", "tx_description", "awaiting_custom_date"]:
        context.user_data.pop(key, None)

    return ConversationHandler.END


# ─── SUMMARY ─────────────────────────────────────────────────────────────────

async def show_summary(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    month = get_current_month()
    summary = await get_summary(user_id, month)
    text = build_summary_text(summary, month, update.effective_user.first_name)

    # Show budget warnings
    budgets = await get_budgets(user_id, month)
    if budgets:
        breakdown = await get_category_breakdown(user_id, month, "expense")
        spent_by_cat = {d["category"]: d["total"] for d in breakdown}
        warnings = []
        for b in budgets:
            spent = spent_by_cat.get(b["category"], 0)
            pct = (spent / b["amount"] * 100) if b["amount"] > 0 else 0
            if pct >= 80:
                emoji = "🔴" if pct >= 100 else "🟡"
                warnings.append(f"{emoji} {b['category']}: {pct:.0f}% dari {format_currency(b['amount'])}")

        if warnings:
            text += "\n⚠️ *Peringatan Anggaran:*\n" + "\n".join(warnings)

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📊 Bulan Lalu", callback_data=f"summary_prev"),
            InlineKeyboardButton("🔄 Refresh", callback_data=f"summary_cur")
        ]
    ])
    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN_V2,
                                     reply_markup=keyboard)


async def summary_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id
    if query.data == "summary_prev":
        now = datetime.now()
        if now.month == 1:
            month = f"{now.year - 1}-12"
        else:
            month = f"{now.year}-{now.month - 1:02d}"
    else:
        month = get_current_month()

    summary = await get_summary(user_id, month)
    text = build_summary_text(summary, month)
    await query.edit_message_text(text, parse_mode=ParseMode.MARKDOWN_V2,
                                   reply_markup=query.message.reply_markup)


# ─── HISTORY ─────────────────────────────────────────────────────────────────

async def show_history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    month = get_current_month()
    transactions = await get_transactions(user_id, month=month)

    if not transactions:
        await update.message.reply_text(
            f"📋 Belum ada transaksi di {month_display(month)}\\.",
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=main_menu_keyboard()
        )
        return

    text = f"📋 *Transaksi {month_display(month)}*\n{'─' * 28}\n"
    for tx in transactions[:20]:  # Limit to 20
        emoji = "💚" if tx["type"] == "income" else "❤️"
        desc = f" _{tx['description']}_" if tx["description"] else ""
        text += (
            f"{emoji} `#{tx['id']}` *{format_currency(tx['amount'])}*\n"
            f"   🏷 {tx['category']} • 📅 {tx['date']}{desc}\n"
        )

    if len(transactions) > 20:
        text += f"\n_...dan {len(transactions) - 20} transaksi lainnya_"

    text += f"\n\n💡 Untuk hapus: `/hapus <id>`"

    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN_V2,
                                     reply_markup=main_menu_keyboard())


# ─── DELETE TRANSACTION ───────────────────────────────────────────────────────

async def delete_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if not args:
        await update.message.reply_text("❌ Gunakan: `/hapus <id>`\nContoh: `/hapus 5`",
                                         parse_mode=ParseMode.MARKDOWN_V2)
        return

    try:
        tx_id = int(args[0])
    except ValueError:
        await update.message.reply_text("❌ ID harus berupa angka.")
        return

    user_id = update.effective_user.id
    success = await delete_transaction(user_id, tx_id)

    if success:
        await update.message.reply_text(f"✅ Transaksi \\#{tx_id} berhasil dihapus\\.",
                                         parse_mode=ParseMode.MARKDOWN_V2)
    else:
        await update.message.reply_text(f"❌ Transaksi \\#{tx_id} tidak ditemukan\\.",
                                         parse_mode=ParseMode.MARKDOWN_V2)


# ─── CHARTS ──────────────────────────────────────────────────────────────────

async def show_charts_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🍕 Pengeluaran per Kategori", callback_data="chart_expense_pie"),
            InlineKeyboardButton("💚 Pemasukan per Kategori", callback_data="chart_income_pie"),
        ],
        [InlineKeyboardButton("📊 Grafik 6 Bulan Terakhir", callback_data="chart_bar_6m")]
    ])
    await update.message.reply_text("📈 *Pilih jenis grafik:*",
                                     parse_mode=ParseMode.MARKDOWN_V2,
                                     reply_markup=keyboard)


async def chart_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("Membuat grafik...")
    user_id = query.from_user.id
    month = get_current_month()

    if query.data == "chart_expense_pie":
        data = await get_category_breakdown(user_id, month, "expense")
        if not data:
            await query.message.reply_text("❌ Belum ada data pengeluaran bulan ini.")
            return
        buf = generate_pie_chart(data, f"Pengeluaran per Kategori\n{month_display(month)}")
        await query.message.reply_photo(buf, caption=f"🍕 Pengeluaran per Kategori — {month_display(month)}")

    elif query.data == "chart_income_pie":
        data = await get_category_breakdown(user_id, month, "income")
        if not data:
            await query.message.reply_text("❌ Belum ada data pemasukan bulan ini.")
            return
        buf = generate_pie_chart(data, f"Pemasukan per Kategori\n{month_display(month)}")
        await query.message.reply_photo(buf, caption=f"💚 Pemasukan per Kategori — {month_display(month)}")

    elif query.data == "chart_bar_6m":
        now = datetime.now()
        months, incomes, expenses = [], [], []
        for i in range(5, -1, -1):
            m = now.month - i
            y = now.year
            while m <= 0:
                m += 12
                y -= 1
            month_str = f"{y}-{m:02d}"
            s = await get_summary(user_id, month_str)
            months.append(f"{m:02d}/{y % 100}")
            incomes.append(s.get("income", 0))
            expenses.append(s.get("expense", 0))

        buf = generate_bar_chart(incomes, expenses, months, "Pemasukan vs Pengeluaran (6 Bulan)")
        await query.message.reply_photo(buf, caption="📊 Perbandingan 6 Bulan Terakhir")


# ─── BUDGET ──────────────────────────────────────────────────────────────────

async def budget_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = []
    row = []
    for i, cat in enumerate(EXPENSE_CATEGORIES):
        row.append(cat)
        if len(row) == 2:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)
    keyboard.append(["❌ Batal"])

    await update.message.reply_text(
        "🎯 *Atur Anggaran*\n\nPilih kategori yang ingin diatur batas anggarannya:",
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    )
    return BUDGET_CATEGORY


async def budget_receive_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if text == "❌ Batal":
        return await cancel(update, context)

    if text not in EXPENSE_CATEGORIES:
        await update.message.reply_text("❌ Pilih kategori dari daftar.")
        return BUDGET_CATEGORY

    context.user_data["budget_category"] = clean_category(text)

    # Show current budget if exists
    user_id = update.effective_user.id
    month = get_current_month()
    budgets = await get_budgets(user_id, month)
    current = next((b["amount"] for b in budgets if b["category"] == clean_category(text)), None)
    current_text = f"\n💡 Anggaran saat ini: *{format_currency(current)}*" if current else ""

    await update.message.reply_text(
        f"💰 Masukkan batas anggaran untuk *{clean_category(text)}*:{current_text}\n\n"
        "_Contoh: 500000, 500rb, 1jt_",
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=ReplyKeyboardRemove()
    )
    return BUDGET_AMOUNT


async def budget_receive_amount(update: Update, context: ContextTypes.DEFAULT_TYPE):
    amount = parse_amount(update.message.text)
    if not amount or amount <= 0:
        await update.message.reply_text("❌ Jumlah tidak valid. Coba lagi:")
        return BUDGET_AMOUNT

    user_id = update.effective_user.id
    month = get_current_month()
    category = context.user_data["budget_category"]

    await set_budget(user_id, category, amount, month)

    await update.message.reply_text(
        f"✅ *Anggaran berhasil disimpan\\!*\n\n"
        f"🏷 Kategori: {category}\n"
        f"💰 Batas: *{format_currency(amount)}*\n"
        f"📅 Bulan: {month_display(month)}",
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=main_menu_keyboard()
    )
    context.user_data.pop("budget_category", None)
    return ConversationHandler.END


# ─── SHOW BUDGETS ─────────────────────────────────────────────────────────────

async def show_budgets_summary(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    month = get_current_month()
    budgets = await get_budgets(user_id, month)

    if not budgets:
        await update.message.reply_text(
            "🎯 Belum ada anggaran yang diatur\\.\nGunakan menu *Atur Anggaran* untuk mulai\\.",
            parse_mode=ParseMode.MARKDOWN_V2
        )
        return

    breakdown = await get_category_breakdown(user_id, month, "expense")
    spent_by_cat = {d["category"]: d["total"] for d in breakdown}

    text = f"🎯 *Status Anggaran {month_display(month)}*\n{'─' * 28}\n"
    for b in budgets:
        spent = spent_by_cat.get(b["category"], 0)
        pct = (spent / b["amount"] * 100) if b["amount"] > 0 else 0
        remaining = b["amount"] - spent

        if pct >= 100:
            emoji = "🔴"
            status = "MELEBIHI ANGGARAN"
        elif pct >= 80:
            emoji = "🟡"
            status = f"{pct:.0f}% terpakai"
        else:
            emoji = "🟢"
            status = f"{pct:.0f}% terpakai"

        text += (
            f"{emoji} *{b['category']}*\n"
            f"   Budget: {format_currency(b['amount'])} | Terpakai: {format_currency(spent)}\n"
            f"   Sisa: {format_currency(remaining)} — _{status}_\n\n"
        )

    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN_V2,
                                     reply_markup=main_menu_keyboard())


# ─── CANCEL ──────────────────────────────────────────────────────────────────

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(
        "❌ Operasi dibatalkan.", reply_markup=main_menu_keyboard()
    )
    return ConversationHandler.END


# ─── MESSAGE ROUTER ───────────────────────────────────────────────────────────

async def handle_menu_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if text == "📊 Ringkasan Bulan Ini":
        await show_summary(update, context)
    elif text == "📋 Riwayat Transaksi":
        await show_history(update, context)
    elif text == "📈 Grafik":
        await show_charts_menu(update, context)
    elif text == "❓ Bantuan":
        await help_command(update, context)
    else:
        await update.message.reply_text(
            "Gunakan menu di bawah atau ketik /start untuk memulai ulang\\.",
            parse_mode=ParseMode.MARKDOWN_V2
        )


# ─── MAIN ─────────────────────────────────────────────────────────────────────

def main():
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise ValueError("TELEGRAM_BOT_TOKEN tidak ditemukan di file .env!")

    import asyncio
    asyncio.get_event_loop().run_until_complete(init_db())

    app = Application.builder().token(token).build()

    # Add transaction conversation
    add_conv = ConversationHandler(
        entry_points=[
            MessageHandler(filters.Regex("^➕ Tambah Pemasukan$"), add_income_start),
            MessageHandler(filters.Regex("^➖ Tambah Pengeluaran$"), add_expense_start),
        ],
        states={
            ENTERING_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_amount)],
            CHOOSING_CATEGORY: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_category)],
            ENTERING_DESCRIPTION: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_description),
                CommandHandler("skip", receive_description)
            ],
            ENTERING_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_date)],
        },
        fallbacks=[CommandHandler("batal", cancel)],
    )

    # Budget conversation
    budget_conv = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^🎯 Atur Anggaran$"), budget_start)],
        states={
            BUDGET_CATEGORY: [MessageHandler(filters.TEXT & ~filters.COMMAND, budget_receive_category)],
            BUDGET_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, budget_receive_amount)],
        },
        fallbacks=[CommandHandler("batal", cancel)],
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("ringkasan", show_summary))
    app.add_handler(CommandHandler("riwayat", show_history))
    app.add_handler(CommandHandler("hapus", delete_command))
    app.add_handler(CommandHandler("anggaran", show_budgets_summary))
    app.add_handler(add_conv)
    app.add_handler(budget_conv)
    app.add_handler(CallbackQueryHandler(summary_callback, pattern="^summary_"))
    app.add_handler(CallbackQueryHandler(chart_callback, pattern="^chart_"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_menu_message))

    logger.info("🤖 MoneyTracker Bot berjalan...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
