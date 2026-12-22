import os
import re
import sqlite3
import statistics
from datetime import datetime, timezone

import pytesseract
from PIL import Image
from telegram import Update
from telegram.ext import (
    Application, CommandHandler, MessageHandler, ContextTypes, filters
)

DB_PATH = os.getenv("DB_PATH", "aviator_data.db")
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

# Detect only multiplier-like values, e.g. 1.23x or 12x.
MULTIPLIER_RE = re.compile(r"(?<![\w.])(\d{1,5}(?:[.,]\d{1,4})?)\s*[xX×]")

def init_db():
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS rounds (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER NOT NULL,
                multiplier REAL NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

def extract_multipliers(image_path: str):
    image = Image.open(image_path).convert("RGB")
    # OCR is imperfect; screenshots may contain unrelated numbers.
    text = pytesseract.image_to_string(image, config="--psm 6")
    values = []
    for match in MULTIPLIER_RE.findall(text):
        try:
            value = float(match.replace(",", "."))
            if 1.0 <= value <= 100000:
                values.append(value)
        except ValueError:
            pass
    # Keep order, remove duplicates caused by OCR overlap.
    result = []
    for value in values:
        if not result or value != result[-1]:
            result.append(value)
    return text, result

def save_rounds(chat_id: int, values):
    now = datetime.now(timezone.utc).isoformat()
    with sqlite3.connect(DB_PATH) as con:
        con.executemany(
            "INSERT INTO rounds(chat_id, multiplier, created_at) VALUES (?, ?, ?)",
            [(chat_id, v, now) for v in values]
        )

def get_values(chat_id: int):
    with sqlite3.connect(DB_PATH) as con:
        rows = con.execute(
            "SELECT multiplier FROM rounds WHERE chat_id=? ORDER BY id",
            (chat_id,)
        ).fetchall()
    return [row[0] for row in rows]

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "¡Hola! Soy tu analizador estadístico de Aviator. ✈️\n\n"
        "Envíame una captura donde se vean los multiplicadores. "
        "Revisaré el texto y te mostraré los valores detectados; "
        "tú decides si los guardas.\n\n"
        "/stats — estadísticas de los datos guardados\n"
        "/confirm — guardar los valores detectados más recientes\n"
        "/cancel — descartar los valores detectados\n"
        "/reset — borrar tu historial guardado\n\n"
        "Importante: esto analiza resultados pasados; no predice ni garantiza "
        "el resultado de rondas futuras."
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start(update, context)

async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    photo = update.message.photo[-1]
    file = await context.bot.get_file(photo.file_id)
    local_path = f"/tmp/aviator_{update.effective_chat.id}.jpg"
    await file.download_to_drive(local_path)

    try:
        raw_text, values = extract_multipliers(local_path)
    except Exception as exc:
        await update.message.reply_text(
            f"No pude leer esa imagen ({type(exc).__name__}). "
            "Prueba con una captura más nítida y recortada."
        )
        return
    finally:
        if os.path.exists(local_path):
            os.remove(local_path)

    if not values:
        await update.message.reply_text(
            "No detecté multiplicadores con formato como 1.25x o 8.4x. "
            "Prueba otra captura, recortada y con buena resolución."
        )
        return

    context.user_data["pending_values"] = values
    preview = ", ".join(f"{v:g}x" for v in values)
    await update.message.reply_text(
        f"Detecté {len(values)} valor(es):\n{preview}\n\n"
        "Si la lectura es correcta, escribe /confirm para guardarlos. "
        "Si hay errores, escribe /cancel y vuelve a enviar una captura."
    )

async def confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    values = context.user_data.get("pending_values")
    if not values:
        await update.message.reply_text("No hay valores pendientes. Envíame una captura primero.")
        return
    save_rounds(update.effective_chat.id, values)
    context.user_data.pop("pending_values", None)
    await update.message.reply_text(f"Guardé {len(values)} multiplicador(es). Usa /stats para ver el análisis.")

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.pop("pending_values", None)
    await update.message.reply_text("Lectura descartada. No guardé esos valores.")

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    values = get_values(update.effective_chat.id)
    if not values:
        await update.message.reply_text("Aún no hay datos. Envíame capturas y confirma los valores detectados.")
        return

    n = len(values)
    under2 = sum(v < 2 for v in values)
    over2 = sum(v >= 2 for v in values)
    over10 = sum(v >= 10 for v in values)
    recent = values[-10:]
    lines = [
        f"📊 Estadísticas descriptivas ({n} rondas guardadas)",
        f"Promedio: {statistics.mean(values):.2f}x",
        f"Mediana: {statistics.median(values):.2f}x",
        f"Menores de 2x: {under2}/{n} ({under2/n:.1%})",
        f"De 2x o más: {over2}/{n} ({over2/n:.1%})",
        f"De 10x o más: {over10}/{n} ({over10/n:.1%})",
        "Últimos valores: " + ", ".join(f"{v:g}x" for v in recent),
        "",
        "Estos porcentajes describen únicamente tu historial guardado. "
        "No indican la probabilidad de la siguiente ronda ni permiten predecirla."
    ]
    await update.message.reply_text("\n".join(lines))

async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    with sqlite3.connect(DB_PATH) as con:
        con.execute("DELETE FROM rounds WHERE chat_id=?", (update.effective_chat.id,))
    context.user_data.pop("pending_values", None)
    await update.message.reply_text("Tu historial de este chat fue borrado.")

def main():
    if not BOT_TOKEN:
        raise RuntimeError("Configura la variable TELEGRAM_BOT_TOKEN antes de iniciar.")
    init_db()
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("confirm", confirm))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(MessageHandler(filters.PHOTO, photo_handler))
    print("Bot iniciado. Presiona Ctrl+C para detenerlo.")
    app.run_polling()

if __name__ == "__main__":
    main()
