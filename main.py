import os
import sqlite3
import logging
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

# ========== CONFIG ==========
BOT_TOKEN = os.environ.get("BOT_TOKEN")
PORT = int(os.environ.get("PORT", 8080))
RAILWAY_DOMAIN = os.environ.get("RAILWAY_PUBLIC_DOMAIN", "")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

DB_PATH = "finance_bot.db"


# ========== DATABASE ==========
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        username TEXT,
        first_name TEXT,
        registered_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        type TEXT,
        amount REAL,
        category TEXT,
        note TEXT,
        created_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS invoices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        customer TEXT,
        amount REAL,
        description TEXT,
        status TEXT DEFAULT 'unpaid',
        created_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        customer TEXT,
        amount REAL,
        invoice_id INTEGER,
        note TEXT,
        created_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS debts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        customer TEXT,
        amount REAL,
        due_date TEXT,
        status TEXT DEFAULT 'outstanding',
        created_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        title TEXT,
        content TEXT,
        created_at TEXT)""")
    conn.commit()
    conn.close()


def register_user(user):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT user_id FROM users WHERE user_id=?", (user.id,))
    if not c.fetchone():
        c.execute(
            "INSERT INTO users (user_id, username, first_name, registered_at) VALUES (?,?,?,?)",
            (user.id, user.username or "", user.first_name or "", datetime.now().isoformat()),
        )
    conn.commit()
    conn.close()


def db_exec(query, params=()):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(query, params)
    conn.commit()
    conn.close()


def db_fetch(query, params=()):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(query, params)
    rows = c.fetchall()
    conn.close()
    return rows


def now_iso():
    return datetime.now().isoformat()


# ========== KEYBOARDS ==========
def main_menu():
    kb = [
        [InlineKeyboardButton("💰 Income", callback_data="menu_income")],
        [InlineKeyboardButton("💸 Expense", callback_data="menu_expense")],
        [InlineKeyboardButton("🧾 Invoices", callback_data="menu_invoices")],
        [InlineKeyboardButton("💳 Payments", callback_data="menu_payments")],
        [InlineKeyboardButton("📈 Profit / Loss", callback_data="menu_profit")],
        [InlineKeyboardButton("🗂 Business Records", callback_data="menu_records")],
        [InlineKeyboardButton("📊 Reports", callback_data="menu_reports")],
        [InlineKeyboardButton("📌 Outstanding Debts", callback_data="menu_debts")],
        [InlineKeyboardButton("❓ Help", callback_data="menu_help")],
    ]
    return InlineKeyboardMarkup(kb)


def back_kb():
    return InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Main Menu", callback_data="main_menu")]])


# ========== START ==========
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    register_user(user)
    await update.message.reply_text(
        f"👋 Welcome {user.first_name} to the Business Management & Finance Bot!\n\n"
        "I can help you:\n"
        "• Track income and expenses\n"
        "• Manage business transactions\n"
        "• Generate invoices\n"
        "• Record customer payments\n"
        "• Monitor profits and losses\n"
        "• Manage business records\n"
        "• Generate financial reports\n"
        "• Track outstanding debts\n\n"
        "Choose an option below:",
        reply_markup=main_menu(),
    )


# ========== MENU CALLBACKS ==========
async def menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    d = q.data

    if d == "main_menu":
        await q.edit_message_text("🏠 Main Menu\nChoose an option:", reply_markup=main_menu())

    elif d == "menu_income":
        await q.edit_message_text(
            "💰 *Income*\n\n/addincome <amount> | <category> | <note>\n"
            "Example: /addincome 5000 | Sales | Website order\n\n"
            "/listtransactions — view recent transactions",
            parse_mode="Markdown", reply_markup=back_kb())

    elif d == "menu_expense":
        await q.edit_message_text(
            "💸 *Expense*\n\n/addexpense <amount> | <category> | <note>\n"
            "Example: /addexpense 1200 | Supplies | Office paper\n\n"
            "/listtransactions — view recent transactions",
            parse_mode="Markdown", reply_markup=back_kb())

    elif d == "menu_invoices":
        await q.edit_message_text(
            "🧾 *Invoices*\n\n/newinvoice <customer> | <amount> | <description>\n"
            "/listinvoices — view invoices\n"
            "/paid <invoice_id> — mark invoice as paid\n"
            "/delinvoice <invoice_id> — delete invoice",
            parse_mode="Markdown", reply_markup=back_kb())

    elif d == "menu_payments":
        await q.edit_message_text(
            "💳 *Customer Payments*\n\n/addpayment <customer> | <amount> | <note>\n"
            "Example: /addpayment John | 500 | Partial payment\n\n"
            "/listpayments — view payments",
            parse_mode="Markdown", reply_markup=back_kb())

    elif d == "menu_profit":
        await q.edit_message_text(
            "📈 *Profit / Loss*\n\nUse /profit to see total income, total expenses, and net profit/loss.",
            parse_mode="Markdown", reply_markup=back_kb())

    elif d == "menu_records":
        await q.edit_message_text(
            "🗂 *Business Records*\n\n/addrecord <title> | <content>\n"
            "/listrecords — view records\n"
            "/delrecord <id> — delete record",
            parse_mode="Markdown", reply_markup=back_kb())

    elif d == "menu_reports":
        await q.edit_message_text(
            "📊 *Financial Reports*\n\nUse /report to generate a full financial summary.",
            parse_mode="Markdown", reply_markup=back_kb())

    elif d == "menu_debts":
        await q.edit_message_text(
            "📌 *Outstanding Debts*\n\n/adddebt <customer> | <amount> | <due_date>\n"
            "Example: /adddebt John | 1000 | 2026-02-01\n\n"
            "/listdebts — view debts\n"
            "/cleardebt <id> — mark debt as paid\n"
            "/deldebt <id> — delete debt",
            parse_mode="Markdown", reply_markup=back_kb())

    elif d == "menu_help":
        await q.edit_message_text(
            "❓ *Help*\n\nUse /start to open the menu.\n"
            "All commands use the format: command <arg> | <arg> | <arg>\n"
            "Amounts must be numbers.\n"
            "Use /cancel to cancel any pending input.",
            parse_mode="Markdown", reply_markup=back_kb())


# ========== INCOME / EXPENSE ==========
async def add_income(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _add_transaction(update, "income")


async def add_expense(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _add_transaction(update, "expense")


async def _add_transaction(update: Update, tx_type: str):
    text = update.message.text
    if "|" not in text:
        await update.message.reply_text(
            f"Usage: /add{tx_type} <amount> | <category> | <note>")
        return
    raw = text.split(" ", 1)[1] if " " in text else ""
    parts = [p.strip() for p in raw.split("|")]
    if len(parts) < 2:
        await update.message.reply_text(
            f"Usage: /add{tx_type} <amount> | <category> | <note>")
        return
    try:
        amount = float(parts[0])
    except ValueError:
        await update.message.reply_text("Amount must be a number.")
        return
    category = parts[1] if len(parts) > 1 else "General"
    note = parts[2] if len(parts) > 2 else ""
    db_exec(
        "INSERT INTO transactions (user_id, type, amount, category, note, created_at) VALUES (?,?,?,?,?,?)",
        (update.effective_user.id, tx_type, amount, category, note, now_iso()),
    )
    await update.message.reply_text(
        f"✅ {tx_type.capitalize()} recorded: {amount} ({category})",
        reply_markup=main_menu())


async def list_transactions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = db_fetch(
        "SELECT id, type, amount, category, note, created_at FROM transactions WHERE user_id=? ORDER BY id DESC LIMIT 30",
        (update.effective_user.id,))
    if not rows:
        await update.message.reply_text("No transactions yet.", reply_markup=main_menu())
        return
    lines = ["📒 *Recent Transactions*\n"]
    for tid, ttype, amount, category, note, created in rows:
        icon = "💰" if ttype == "income" else "💸"
        lines.append(f"{icon} #{tid} {ttype}: {amount} | {category}" + (f" | {note}" if note else ""))
    text = "\n".join(lines)
    if len(text) > 4000:
        text = text[:4000] + "\n... (truncated)"
    await update.message.reply_text(text, parse_mode="Markdown", reply_markup=main_menu())


# ========== INVOICES ==========
async def new_invoice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if "|" not in text:
        await update.message.reply_text("Usage: /newinvoice <customer> | <amount> | <description>")
        return
    raw = text.split(" ", 1)[1] if " " in text else ""
    parts = [p.strip() for p in raw.split("|")]
    if len(parts) < 3:
        await update.message.reply_text("Usage: /newinvoice <customer> | <amount> | <description>")
        return
    customer = parts[0]
    try:
        amount = float(parts[1])
    except ValueError:
        await update.message.reply_text("Amount must be a number.")
        return
    description = parts[2]
    db_exec(
        "INSERT INTO invoices (user_id, customer, amount, description, created_at) VALUES (?,?,?,?,?)",
        (update.effective_user.id, customer, amount, description, now_iso()))
    inv_id = db_fetch("SELECT last_insert_rowid()")[0][0]
    await update.message.reply_text(
        f"🧾 Invoice #{inv_id} created\nCustomer: {customer}\nAmount: {amount}\nDescription: {description}\nStatus: unpaid",
        reply_markup=main_menu())


async def list_invoices(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = db_fetch(
        "SELECT id, customer, amount, description, status FROM invoices WHERE user_id=? ORDER BY id DESC LIMIT 30",
        (update.effective_user.id,))
    if not rows:
        await update.message.reply_text("No invoices yet.", reply_markup=main_menu())
        return
    lines = ["🧾 *Invoices*\n"]
    for iid, customer, amount, desc, status in rows:
        icon = "✅" if status == "paid" else "🕒"
        lines.append(f"{icon} #{iid} {customer} — {amount} — {status}\n   {desc}")
    text = "\n".join(lines)
    if len(text) > 4000:
        text = text[:4000] + "\n... (truncated)"
    await update.message.reply_text(text, parse_mode="Markdown", reply_markup=main_menu())


async def paid_invoice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /paid <invoice_id>")
        return
    try:
        iid = int(context.args[0])
    except ValueError:
        await update.message.reply_text("ID must be a number.")
        return
    db_exec("UPDATE invoices SET status='paid' WHERE id=? AND user_id=?",
            (iid, update.effective_user.id))
    await update.message.reply_text(f"✅ Invoice #{iid} marked as paid.")


async def del_invoice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /delinvoice <invoice_id>")
        return
    try:
        iid = int(context.args[0])
    except ValueError:
        await update.message.reply_text("ID must be a number.")
        return
    db_exec("DELETE FROM invoices WHERE id=? AND user_id=?", (iid, update.effective_user.id))
    await update.message.reply_text(f"🗑 Invoice #{iid} deleted.")


# ========== PAYMENTS ==========
async def add_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if "|" not in text:
        await update.message.reply_text("Usage: /addpayment <customer> | <amount> | <note>")
        return
    raw = text.split(" ", 1)[1] if " " in text else ""
    parts = [p.strip() for p in raw.split("|")]
    if len(parts) < 2:
        await update.message.reply_text("Usage: /addpayment <customer> | <amount> | <note>")
        return
    customer = parts[0]
    try:
        amount = float(parts[1])
    except ValueError:
        await update.message.reply_text("Amount must be a number.")
        return
    note = parts[2] if len(parts) > 2 else ""
    db_exec(
        "INSERT INTO payments (user_id, customer, amount, note, created_at) VALUES (?,?,?,?,?)",
        (update.effective_user.id, customer, amount, note, now_iso()))
    # also record as income
    db_exec(
        "INSERT INTO transactions (user_id, type, amount, category, note, created_at) VALUES (?,?,?,?,?,?)",
        (update.effective_user.id, "income", amount, f"Payment: {customer}", note, now_iso()))
    await update.message.reply_text(
        f"✅ Payment recorded: {customer} paid {amount}",
        reply_markup=main_menu())


async def list_payments(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = db_fetch(
        "SELECT id, customer, amount, note, created_at FROM payments WHERE user_id=? ORDER BY id DESC LIMIT 30",
        (update.effective_user.id,))
    if not rows:
        await update.message.reply_text("No payments yet.", reply_markup=main_menu())
        return
    lines = ["💳 *Customer Payments*\n"]
    for pid, customer, amount, note, created in rows:
        lines.append(f"#{pid} {customer} — {amount}" + (f" | {note}" if note else ""))
    text = "\n".join(lines)
    if len(text) > 4000:
        text = text[:4000] + "\n... (truncated)"
    await update.message.reply_text(text, parse_mode="Markdown", reply_markup=main_menu())


# ========== PROFIT / LOSS ==========
async def profit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    income = db_fetch(
        "SELECT COALESCE(SUM(amount),0) FROM transactions WHERE user_id=? AND type='income'",
        (uid,))[0][0]
    expense = db_fetch(
        "SELECT COALESCE(SUM(amount),0) FROM transactions WHERE user_id=? AND type='expense'",
        (uid,))[0][0]
    net = income - expense
    status = "📈 Profit" if net >= 0 else "📉 Loss"
    await update.message.reply_text(
        f"📈 *Profit / Loss Summary*\n\n"
        f"Total Income: {income:.2f}\n"
        f"Total Expense: {expense:.2f}\n"
        f"Net: {net:.2f} ({status})",
        parse_mode="Markdown", reply_markup=main_menu())


# ========== BUSINESS RECORDS ==========
async def add_record(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if "|" not in text:
        await update.message.reply_text("Usage: /addrecord <title> | <content>")
        return
    raw = text.split(" ", 1)[1] if " " in text else ""
    parts = raw.split("|", 1)
    if len(parts) < 2:
        await update.message.reply_text("Usage: /addrecord <title> | <content>")
        return
    title = parts[0].strip()
    content = parts[1].strip()
    db_exec(
        "INSERT INTO records (user_id, title, content, created_at) VALUES (?,?,?,?)",
        (update.effective_user.id, title, content, now_iso()))
    await update.message.reply_text(f"✅ Record saved: {title}", reply_markup=main_menu())


async def list_records(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = db_fetch(
        "SELECT id, title, content FROM records WHERE user_id=? ORDER BY id DESC LIMIT 30",
        (update.effective_user.id,))
    if not rows:
        await update.message.reply_text("No records yet.", reply_markup=main_menu())
        return
    lines = ["🗂 *Business Records*\n"]
    for rid, title, content in rows:
        lines.append(f"#{rid} {title}\n   {content}")
    text = "\n".join(lines)
    if len(text) > 4000:
        text = text[:4000] + "\n... (truncated)"
    await update.message.reply_text(text, parse_mode="Markdown", reply_markup=main_menu())


async def del_record(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /delrecord <id>")
        return
    try:
        rid = int(context.args[0])
    except ValueError:
        await update.message.reply_text("ID must be a number.")
        return
    db_exec("DELETE FROM records WHERE id=? AND user_id=?", (rid, update.effective_user.id))
    await update.message.reply_text(f"🗑 Record #{rid} deleted.")


# ========== DEBTS ==========
async def add_debt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if "|" not in text:
        await update.message.reply_text("Usage: /adddebt <customer> | <amount> | <due_date>")
        return
    raw = text.split(" ", 1)[1] if " " in text else ""
    parts = [p.strip() for p in raw.split("|")]
    if len(parts) < 2:
        await update.message.reply_text("Usage: /adddebt <customer> | <amount> | <due_date>")
        return
    customer = parts[0]
    try:
        amount = float(parts[1])
    except ValueError:
        await update.message.reply_text("Amount must be a number.")
        return
    due = parts[2] if len(parts) > 2 else ""
    db_exec(
        "INSERT INTO debts (user_id, customer, amount, due_date, created_at) VALUES (?,?,?,?,?)",
        (update.effective_user.id, customer, amount, due, now_iso()))
    await update.message.reply_text(
        f"📌 Debt added: {customer} owes {amount}" + (f" (due {due})" if due else ""),
        reply_markup=main_menu())


async def list_debts(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = db_fetch(
        "SELECT id, customer, amount, due_date, status FROM debts WHERE user_id=? ORDER BY id DESC LIMIT 30",
        (update.effective_user.id,))
    if not rows:
        await update.message.reply_text("No debts yet.", reply_markup=main_menu())
        return
    lines = ["📌 *Outstanding Debts*\n"]
    total = 0.0
    for did, customer, amount, due, status in rows:
        icon = "✅" if status == "paid" else "🕒"
        lines.append(f"{icon} #{did} {customer} — {amount}" + (f" (due {due})" if due else "") + f" — {status}")
        if status != "paid":
            total += amount
    lines.append(f"\nTotal outstanding: {total:.2f}")
    text = "\n".join(lines)
    if len(text) > 4000:
        text = text[:4000] + "\n... (truncated)"
    await update.message.reply_text(text, parse_mode="Markdown", reply_markup=main_menu())


async def clear_debt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /cleardebt <id>")
        return
    try:
        did = int(context.args[0])
    except ValueError:
        await update.message.reply_text("ID must be a number.")
        return
    db_exec("UPDATE debts SET status='paid' WHERE id=? AND user_id=?",
            (did, update.effective_user.id))
    await update.message.reply_text(f"✅ Debt #{did} marked as paid.")


async def del_debt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /deldebt <id>")
        return
    try:
        did = int(context.args[0])
    except ValueError:
        await update.message.reply_text("ID must be a number.")
        return
    db_exec("DELETE FROM debts WHERE id=? AND user_id=?", (did, update.effective_user.id))
    await update.message.reply_text(f"🗑 Debt #{did} deleted.")


# ========== FINANCIAL REPORT ==========
async def report(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    income = db_fetch(
        "SELECT COALESCE(SUM(amount),0) FROM transactions WHERE user_id=? AND type='income'",
        (uid,))[0][0]
    expense = db_fetch(
        "SELECT COALESCE(SUM(amount),0) FROM transactions WHERE user_id=? AND type='expense'",
        (uid,))[0][0]
    net = income - expense
    tx_count = db_fetch(
        "SELECT COUNT(*) FROM transactions WHERE user_id=?", (uid,))[0][0]
    inv_total = db_fetch(
        "SELECT COUNT(*), COALESCE(SUM(amount),0) FROM invoices WHERE user_id=?", (uid,))[0]
    inv_unpaid = db_fetch(
        "SELECT COUNT(*), COALESCE(SUM(amount),0) FROM invoices WHERE user_id=? AND status='unpaid'",
        (uid,))[0]
    pay_total = db_fetch(
        "SELECT COUNT(*), COALESCE(SUM(amount),0) FROM payments WHERE user_id=?", (uid,))[0]
    debt_out = db_fetch(
        "SELECT COUNT(*), COALESCE(SUM(amount),0) FROM debts WHERE user_id=? AND status='outstanding'",
        (uid,))[0]
    records_count = db_fetch(
        "SELECT COUNT(*) FROM records WHERE user_id=?", (uid,))[0][0]

    await update.message.reply_text(
        "📊 *Financial Report*\n\n"
        f"💰 Total Income: {income:.2f}\n"
        f"💸 Total Expense: {expense:.2f}\n"
        f"📈 Net: {net:.2f}\n\n"
        f"📒 Transactions: {tx_count}\n"
        f"🧾 Invoices: {inv_total[0]} (total {inv_total[1]:.2f})\n"
        f"   Unpaid: {inv_unpaid[0]} ({inv_unpaid[1]:.2f})\n"
        f"💳 Payments: {pay_total[0]} (total {pay_total[1]:.2f})\n"
        f"📌 Outstanding debts: {debt_out[0]} ({debt_out[1]:.2f})\n"
        f"🗂 Records: {records_count}",
        parse_mode="Markdown", reply_markup=main_menu())


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❌ Cancelled.", reply_markup=main_menu())


async def fallback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Please use the menu or a command. Send /start to open the menu.",
        reply_markup=main_menu())


# ========== MAIN ==========
def main():
    init_db()
    if not BOT_TOKEN:
        logger.error("Missing BOT_TOKEN environment variable")
        raise SystemExit(1)

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(CommandHandler("addincome", add_income))
    app.add_handler(CommandHandler("addexpense", add_expense))
    app.add_handler(CommandHandler("listtransactions", list_transactions))
    app.add_handler(CommandHandler("newinvoice", new_invoice))
    app.add_handler(CommandHandler("listinvoices", list_invoices))
    app.add_handler(CommandHandler("paid", paid_invoice))
    app.add_handler(CommandHandler("delinvoice", del_invoice))
    app.add_handler(CommandHandler("addpayment", add_payment))
    app.add_handler(CommandHandler("listpayments", list_payments))
    app.add_handler(CommandHandler("profit", profit))
    app.add_handler(CommandHandler("addrecord", add_record))
    app.add_handler(CommandHandler("listrecords", list_records))
    app.add_handler(CommandHandler("delrecord", del_record))
    app.add_handler(CommandHandler("adddebt", add_debt))
    app.add_handler(CommandHandler("listdebts", list_debts))
    app.add_handler(CommandHandler("cleardebt", clear_debt))
    app.add_handler(CommandHandler("deldebt", del_debt))
    app.add_handler(CommandHandler("report", report))
    app.add_handler(CallbackQueryHandler(menu_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, fallback))

    if RAILWAY_DOMAIN:
        webhook_url = f"https://{RAILWAY_DOMAIN}/webhook"
        logger.info(f"Starting Webhook mode: {webhook_url}")
        app.run_webhook(
            listen="0.0.0.0",
            port=PORT,
            url_path="/webhook",
            webhook_url=webhook_url,
            allowed_updates=Update.ALL_TYPES,
        )
    else:
        logger.info("Starting polling mode (local test)")
        app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
