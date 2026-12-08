import asyncio
import logging
import os
import sys
from aiohttp import web
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ConversationHandler,
    filters,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("rcx_tg_bot")

BOT_TOKEN = os.environ.get("BOT_TOKEN") or "9139614693:AAHJxve6gHxDlyICdrUutqoWgGW8_urklC0"
PORT = int(os.environ.get("PORT", "8080"))

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MAIN_SCRIPT = os.path.join(BASE_DIR, "main.py")
LOG_FILE = os.path.join(BASE_DIR, "bot.log")

BOT_COUNT, SERVER_SELECT, GUILD_ID = range(3)


async def start(update, context):
    await update.message.reply_text("কতগুলো বট চান?\n1 = 4 Bots\n2 = 8 Bots")
    return BOT_COUNT


async def select_bot_count(update, context):
    choice = update.message.text.strip()
    if choice not in ("1", "2"):
        await update.message.reply_text("শুধু 1 অথবা 2 লিখুন।")
        return BOT_COUNT
    context.user_data["bot_choice"] = choice
    await update.message.reply_text("1 = BD, 2 = IND")
    return SERVER_SELECT


async def select_server(update, context):
    choice = update.message.text.strip()
    if choice not in ("1", "2"):
        await update.message.reply_text("শুধু 1 অথবা 2 লিখুন।")
        return SERVER_SELECT
    context.user_data["server_choice"] = choice
    await update.message.reply_text("Guild ID?")
    return GUILD_ID


async def receive_guild_id(update, context):
    guild_id = update.message.text.strip()
    bot_choice = context.user_data.get("bot_choice", "1")
    server_choice = context.user_data.get("server_choice", "1")

    log_fp = open(LOG_FILE, "a", encoding="utf-8", buffering=1)
    proc = await asyncio.create_subprocess_exec(
        sys.executable,
        "-u",
        MAIN_SCRIPT,
        cwd=BASE_DIR,
        stdin=asyncio.subprocess.PIPE,
        stdout=log_fp,
        stderr=asyncio.subprocess.STDOUT,
        start_new_session=True,
    )

    payload = f"{bot_choice}\n{server_choice}\n{guild_id}\n".encode("utf-8")
    proc.stdin.write(payload)
    await proc.stdin.drain()

    await update.message.reply_text(f"Success! Running in background. (PID: {proc.pid})")
    return ConversationHandler.END


async def health_check(request):
    return web.Response(text="OK")


async def start_web_server():
    app = web.Application()
    app.router.add_get("/", health_check)
    app.router.add_get("/health", health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()


async def run_all():
    await start_web_server()
    tg_app = Application.builder().token(BOT_TOKEN).build()
    conv = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            BOT_COUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, select_bot_count)],
            SERVER_SELECT: [MessageHandler(filters.TEXT & ~filters.COMMAND, select_server)],
            GUILD_ID: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_guild_id)],
        },
        fallbacks=[CommandHandler("start", start)],
    )
    tg_app.add_handler(conv)

    await tg_app.initialize()
    await tg_app.start()
    await tg_app.updater.start_polling(drop_pending_updates=True)

    try:
        while True:
            await asyncio.sleep(3600)
    finally:
        await tg_app.updater.stop()
        await tg_app.stop()
        await tg_app.shutdown()


if __name__ == "__main__":
    asyncio.run(run_all())
