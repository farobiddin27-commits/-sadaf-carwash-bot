import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler, MessageHandler,
    ContextTypes, filters
)

TOKEN = os.getenv("BOT_TOKEN", "PASTE_NEW_TOKEN_HERE")
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID", "PASTE_YOUR_TELEGRAM_ID_HERE")

PRICES = {
    "sedan": ("Sedan", "120 000 сўм"),
    "crossover": ("Crossover", "140 000 сўм"),
    "jeep": ("Jeep", "160 000 сўм"),
}

user_data = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("🚗 Буюртма бериш", callback_data="order")],
        [InlineKeyboardButton("💰 Нарҳлар", callback_data="prices")],
        [InlineKeyboardButton("📋 Буюртмаларим", callback_data="orders")],
        [InlineKeyboardButton("📞 Алоқа", callback_data="contact")],
    ]
    await update.message.reply_text(
        "🚗 *SADAF CARWASH*\n\nВыездная автомойка.\n"
        "Сизга қулай бўлган жойга борамиз!",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )

async def show_prices(update, context):
    text = (
        "💰 *SADAF нарҳлари:*\n\n"
        "🚗 Sedan — 120 000 сўм\n"
        "🚙 Crossover — 140 000 сўм\n"
        "🚘 Jeep — 160 000 сўм"
    )
    await update.effective_message.reply_text(text, parse_mode="Markdown")

async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "prices":
        await show_prices(update, context)
        return

    if query.data == "contact":
        await query.message.reply_text(
            "📞 *SADAF CARWASH*\n\n"
            "Выездная автомойка\n"
            "📱 Телефон: +998 __ ___ __ __\n"
            "📸 Instagram: @sadaf_carwash",
            parse_mode="Markdown",
        )
        return

    if query.data == "orders":
        await query.message.reply_text("📋 Ҳозирча буюртмаларингиз йўқ.")
        return

    if query.data == "order":
        keyboard = [
            [InlineKeyboardButton("🚗 Sedan — 120 000", callback_data="car_sedan")],
            [InlineKeyboardButton("🚙 Crossover — 140 000", callback_data="car_crossover")],
            [InlineKeyboardButton("🚘 Jeep — 160 000", callback_data="car_jeep")],
        ]
        await query.message.reply_text(
            "🚗 Машинангизни танланг:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return

    if query.data.startswith("car_"):
        car_key = query.data.replace("car_", "")
        car_name, price = PRICES[car_key]
        user_data[query.from_user.id] = {
            "car": car_name,
            "price": price,
            "status": "waiting_location",
        }
        location_keyboard = ReplyKeyboardMarkup(
            [[KeyboardButton("📍 Манзилни юбориш", request_location=True)]],
            resize_keyboard=True,
            one_time_keyboard=True,
        )
        await query.message.reply_text(
            f"Танланди: *{car_name} — {price}*\n\n"
            "Энди машина турган жойни юборинг:",
            parse_mode="Markdown",
            reply_markup=location_keyboard,
        )

async def location(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if uid not in user_data:
        await update.message.reply_text("Аввал /start босинг.")
        return

    d = user_data[uid]
    d["lat"] = update.message.location.latitude
    d["lon"] = update.message.location.longitude
    d["status"] = "waiting_time"

    keyboard = [
        [InlineKeyboardButton("Ҳозир", callback_data="time_now")],
        [InlineKeyboardButton("14:00–15:00", callback_data="time_14")],
        [InlineKeyboardButton("15:00–16:00", callback_data="time_15")],
        [InlineKeyboardButton("16:00–17:00", callback_data="time_16")],
    ]
    await update.message.reply_text(
        "📍 Манзил қабул қилинди.\n\n🕐 Қачон боришимизни хоҳлайсиз?",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )

async def time_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = query.from_user.id
    if uid not in user_data:
        await query.message.reply_text("Аввал /start босинг.")
        return

    times = {
        "time_now": "Ҳозир",
        "time_14": "14:00–15:00",
        "time_15": "15:00–16:00",
        "time_16": "16:00–17:00",
    }
    user_data[uid]["time"] = times[query.data]
    d = user_data[uid]

    keyboard = [[InlineKeyboardButton("✅ Буюртмани тасдиқлаш", callback_data="confirm")]]
    await query.message.reply_text(
        f"📋 *Буюртма маълумотлари*\n\n"
        f"🚗 Машина: {d['car']}\n"
        f"💰 Нарҳ: {d['price']}\n"
        f"🕐 Вақт: {d['time']}\n"
        f"📍 GPS: {d['lat']:.6f}, {d['lon']:.6f}\n\n"
        "Ҳаммаси тўғрими?",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )

async def confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = query.from_user.id
    d = user_data.get(uid)
    if not d:
        await query.message.reply_text("Буюртма маълумотлари топилмади. /start босинг.")
        return

    order_id = f"SADAF-{uid}-{query.message.message_id}"
    admin = ADMIN_CHAT_ID

    admin_text = (
        f"🚨 *ЯНГИ SADAF БУЮРТМА*\n\n"
        f"🆔 {order_id}\n"
        f"👤 {query.from_user.full_name}\n"
        f"📱 @{query.from_user.username or 'username йўқ'}\n"
        f"🚗 {d['car']}\n"
        f"💰 {d['price']}\n"
        f"🕐 {d['time']}\n"
        f"📍 GPS: {d['lat']:.6f}, {d['lon']:.6f}"
    )

    try:
        await context.bot.send_message(chat_id=int(admin), text=admin_text, parse_mode="Markdown")
        await context.bot.send_location(chat_id=int(admin), latitude=d["lat"], longitude=d["lon"])
    except Exception:
        pass

    await query.message.reply_text(
        f"✅ *Буюртмангиз қабул қилинди!*\n\n"
        f"🆔 {order_id}\n"
        f"🚗 {d['car']}\n"
        f"💰 {d['price']}\n"
        f"🕐 {d['time']}\n\n"
        "👨‍🔧 Яқиндаги мойкачи бириктирилмоқда.",
        parse_mode="Markdown",
        reply_markup=ReplyKeyboardMarkup(
            [[KeyboardButton("🏠 Бош саҳифа")]], resize_keyboard=True
        ),
    )

async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.text == "🏠 Бош саҳифа":
        await start(update, context)

def main():
    if TOKEN == "PASTE_NEW_TOKEN_HERE" or ADMIN_CHAT_ID == "PASTE_YOUR_TELEGRAM_ID_HERE":
        raise RuntimeError("BOT_TOKEN ва ADMIN_CHAT_ID environment variables'ни созланг.")
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button, pattern=r"^(order|prices|orders|contact|car_)"))
    app.add_handler(CallbackQueryHandler(time_button, pattern=r"^time_"))
    app.add_handler(CallbackQueryHandler(confirm, pattern=r"^confirm$"))
    app.add_handler(MessageHandler(filters.LOCATION, location))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))
    app.run_polling()

if __name__ == "__main__":
    main()
