from datetime import datetime


EXPENSE_CATEGORIES = [
    "🍔 Makanan", "🚗 Transportasi", "🏠 Rumah", "💊 Kesehatan",
    "👗 Belanja", "🎮 Hiburan", "📚 Pendidikan", "💡 Tagihan",
    "✈️ Liburan", "🎁 Hadiah", "💪 Olahraga", "📱 Pulsa/Internet",
    "🐾 Hewan Peliharaan", "💼 Bisnis", "❓ Lainnya"
]

INCOME_CATEGORIES = [
    "💰 Gaji", "💼 Freelance", "📈 Investasi", "🏠 Sewa",
    "🎁 Hadiah", "💸 Bonus", "📦 Penjualan", "❓ Lainnya"
]


def format_currency(amount: float) -> str:
    """Format amount as Indonesian Rupiah."""
    return f"Rp {amount:,.0f}".replace(",", ".")


def get_current_month() -> str:
    """Get current month in YYYY-MM format."""
    return datetime.now().strftime("%Y-%m")


def get_current_date() -> str:
    """Get current date in YYYY-MM-DD format."""
    return datetime.now().strftime("%Y-%m-%d")


def month_display(month_str: str) -> str:
    """Convert YYYY-MM to readable month name in Indonesian."""
    months_id = {
        "01": "Januari", "02": "Februari", "03": "Maret",
        "04": "April", "05": "Mei", "06": "Juni",
        "07": "Juli", "08": "Agustus", "09": "September",
        "10": "Oktober", "11": "November", "12": "Desember"
    }
    year, month = month_str.split("-")
    return f"{months_id.get(month, month)} {year}"


def clean_category(category: str) -> str:
    """Remove emoji prefix from category for storage."""
    # Store clean category name (without emoji) for easier querying
    parts = category.split(" ", 1)
    return parts[1] if len(parts) > 1 else category


def build_summary_text(summary: dict, month: str, username: str = None) -> str:
    """Build a formatted summary text."""
    income = summary.get("income", 0)
    expense = summary.get("expense", 0)
    balance = income - expense
    balance_emoji = "✅" if balance >= 0 else "⚠️"

    header = f"📊 *Ringkasan {month_display(month)}*"
    if username:
        header += f"\n👤 {username}"

    text = (
        f"{header}\n"
        f"{'─' * 28}\n"
        f"💚 *Pemasukan :* {format_currency(income)}\n"
        f"❤️ *Pengeluaran:* {format_currency(expense)}\n"
        f"{'─' * 28}\n"
        f"{balance_emoji} *Saldo      :* {format_currency(balance)}\n"
    )
    return text
