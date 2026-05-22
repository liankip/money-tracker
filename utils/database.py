import aiosqlite
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "money_tracker.db")


async def init_db():
    """Initialize the database and create tables if they don't exist."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                type TEXT NOT NULL CHECK(type IN ('income', 'expense')),
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                description TEXT,
                date TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                month TEXT NOT NULL,
                UNIQUE(user_id, category, month)
            )
        """)
        await db.execute("""
            CREATE INDEX IF NOT EXISTS idx_transactions_user_id ON transactions(user_id)
        """)
        await db.commit()


async def add_transaction(user_id: int, type_: str, amount: float, category: str, description: str, date: str):
    """Add a new transaction."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO transactions (user_id, type, amount, category, description, date, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user_id, type_, amount, category, description, date, datetime.now().isoformat())
        )
        await db.commit()


async def get_transactions(user_id: int, month: str = None, type_: str = None):
    """Get transactions for a user, optionally filtered by month and type."""
    query = "SELECT id, type, amount, category, description, date FROM transactions WHERE user_id = ?"
    params = [user_id]

    if month:
        query += " AND strftime('%Y-%m', date) = ?"
        params.append(month)
    if type_:
        query += " AND type = ?"
        params.append(type_)

    query += " ORDER BY date DESC, created_at DESC"

    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(query, params) as cursor:
            rows = await cursor.fetchall()
            return [
                {"id": r[0], "type": r[1], "amount": r[2], "category": r[3], "description": r[4], "date": r[5]}
                for r in rows
            ]


async def delete_transaction(user_id: int, transaction_id: int):
    """Delete a transaction by ID (only if it belongs to the user)."""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "DELETE FROM transactions WHERE id = ? AND user_id = ?",
            (transaction_id, user_id)
        )
        await db.commit()
        return cursor.rowcount > 0


async def get_summary(user_id: int, month: str):
    """Get income/expense summary for a user in a given month."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            """SELECT type, SUM(amount) FROM transactions
               WHERE user_id = ? AND strftime('%Y-%m', date) = ?
               GROUP BY type""",
            (user_id, month)
        ) as cursor:
            rows = await cursor.fetchall()
            summary = {"income": 0.0, "expense": 0.0}
            for row in rows:
                summary[row[0]] = row[1]
            return summary


async def get_category_breakdown(user_id: int, month: str, type_: str):
    """Get spending/income breakdown by category."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            """SELECT category, SUM(amount) as total FROM transactions
               WHERE user_id = ? AND strftime('%Y-%m', date) = ? AND type = ?
               GROUP BY category ORDER BY total DESC""",
            (user_id, month, type_)
        ) as cursor:
            rows = await cursor.fetchall()
            return [{"category": r[0], "total": r[1]} for r in rows]


async def set_budget(user_id: int, category: str, amount: float, month: str):
    """Set or update a budget for a category in a month."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT INTO budgets (user_id, category, amount, month)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(user_id, category, month) DO UPDATE SET amount = excluded.amount""",
            (user_id, category, amount, month)
        )
        await db.commit()


async def get_budgets(user_id: int, month: str):
    """Get all budgets for a user in a month."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT category, amount FROM budgets WHERE user_id = ? AND month = ?",
            (user_id, month)
        ) as cursor:
            rows = await cursor.fetchall()
            return [{"category": r[0], "amount": r[1]} for r in rows]
