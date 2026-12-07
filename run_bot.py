import asyncio
import sys
from telegram.ext import Application, CommandHandler, MessageHandler, ConversationHandler, filters

BOT_TOKEN = "8673625522:AAEy7-5oO7MuYD7uI_YuwvvVrqRC-xKpnD0"
BOT_DIR = "/storage/emulated/0/Glory web/RCX_GG_BOT"
LOG_FILE = f"{BOT_DIR}/bot.log"
C, S, G = range(3)

async def st(u, c):
    await u.message.reply_text("1=4 Bots, 2=8 Bots")
    return C

async def sc(u, c):
    c.user_data["b"] = u.message.text.strip()
    await u.message.reply_text("1=BD, 2=IND")
    return S

async def ss(u, c):
    c.user_data["s"] = u.message.text.strip()
    await u.message.reply_text("Guild ID?")
    return G

async def rg(u, c):
    gid = u.message.text.strip()
    lf = open(LOG_FILE, "a")
    p = await asyncio.create_subprocess_exec(
        sys.executable, "-u", "main.py",
        cwd=BOT_DIR,
        stdin=asyncio.subprocess.PIPE,
        stdout=lf,
        stderr=asyncio.subprocess.STDOUT,
        start_new_session=True,
    )
    payload = f"{c.user_data['b']}\n{c.user_data['s']}\n{gid}\n".encode()
    p.stdin.write(payload)
    await p.stdin.drain()
    await u.message.reply_text("Success! Running in background.")
    return ConversationHandler.END

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    conv = ConversationHandler(
        entry_points=[CommandHandler("start", st)],
        states={
            C: [MessageHandler(filters.TEXT & ~filters.COMMAND, sc)],
            S: [MessageHandler(filters.TEXT & ~filters.COMMAND, ss)],
            G: [MessageHandler(filters.TEXT & ~filters.COMMAND, rg)],
        },
        fallbacks=[],
    )
    app.add_handler(conv)
    print("BOT_STARTED", flush=True)
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
