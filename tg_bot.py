cd ~/RCX_GG_BOT
cat << 'EOF' > tg_bot.py
import asyncio
import json
import os
import re
import signal
import sys
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)

# ================= কনফিগারেশন =================
BOT_TOKEN = "9139614693:AAHJxve6gHxDlyICdrUutqoWgGW8_urklC0"  # এখানে @BotFather থেকে পাওয়া টোকেন বসাবে
ADMIN_IDS = []  # চাইলে নিজের টেলিগ্রাম User ID বসাতে পারো (যেমন: [123456789]), খালি রাখলে সবাই ব্যবহার করতে পারবে

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MAIN_SCRIPT = os.path.join(BASE_DIR, "main.py")
STATE_FILE = os.path.join(BASE_DIR, "active_bots.json")
LOG_DIR = os.path.join(BASE_DIR, "bot_logs")

BOT_COUNT, SERVER_SELECT, GUILD_ID = range(3)
START_LOCK = asyncio.Lock()


def load_jobs() -> dict:
    if not os.path.exists(STATE_FILE):
        return {}
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_jobs(jobs: dict) -> None:
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(jobs, f, indent=2, ensure_ascii=False)


def is_pid_alive(pid: int) -> bool:
    if not pid:
        return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def is_authorized(user_id: int) -> bool:
    if not ADMIN_IDS:
        return True
    return user_id in ADMIN_IDS


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not is_authorized(update.effective_user.id):
        await update.message.reply_text("⛔ আপনার এই বট ব্যবহারের অনুমতি নেই।")
        return ConversationHandler.END

    context.user_data.clear()
    await update.message.reply_text(
        "🤖 **RCX GG GLORY BOT**\n\n"
        "কতগুলো বট জেনারেট করতে চান? নিচের সংখ্যা লিখুন:\n"
        "1️⃣ লিখুন `1` — **4টি বট**\n"
        "2️⃣ লিখুন `2` — **8টি বট**\n\n"
        "বাতিল করতে /cancel লিখুন।",
        parse_mode="Markdown",
    )
    return BOT_COUNT


async def select_bot_count(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    choice = update.message.text.strip()
    if choice == "1":
        context.user_data["bot_choice"] = "1"
        context.user_data["bot_count"] = 4
    elif choice == "2":
        context.user_data["bot_choice"] = "2"
        context.user_data["bot_count"] = 8
    else:
        await update.message.reply_text(
            "❌ ভুল ইনপুট! শুধু `1` (4টি বট) অথবা `2` (8টি বট) লিখুন।",
            parse_mode="Markdown",
        )
        return BOT_COUNT

    await update.message.reply_text(
        f"✅ **{context.user_data['bot_count']}টি বট** সিলেক্ট করা হয়েছে।\n\n"
        "এবার সার্ভার সিলেক্ট করুন:\n"
        "1️⃣ লিখুন `1` — **বাংলাদেশ সার্ভার (BD)**\n"
        "2️⃣ লিখুন `2` — **ইন্ডিয়া সার্ভার (IND)**",
        parse_mode="Markdown",
    )
    return SERVER_SELECT


async def select_server(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    choice = update.message.text.strip()
    if choice == "1":
        context.user_data["server_choice"] = "1"
        context.user_data["server_name"] = "BD"
    elif choice == "2":
        context.user_data["server_choice"] = "2"
        context.user_data["server_name"] = "IND"
    else:
        await update.message.reply_text(
            "❌ ভুল ইনপুট! শুধু `1` (বাংলাদেশ) অথবা `2` (ইন্ডিয়া) লিখুন।",
            parse_mode="Markdown",
        )
        return SERVER_SELECT

    await update.message.reply_text(
        f"✅ সার্ভার: **{context.user_data['server_name']}**\n\n"
        "এবার আপনার **Guild ID** লিখুন:",
        parse_mode="Markdown",
    )
    return GUILD_ID


async def monitor_guild_join(log_path: str, timeout: int = 90) -> tuple[bool, str]:
    success_patterns = re.compile(
        r"(joined|join.*success|guild.*success|clan.*joined|success|glory|logged in)",
        re.IGNORECASE,
    )
    error_patterns = re.compile(
        r"(traceback|syntaxerror|modulenotfounderror|failed to join|invalid guild)",
        re.IGNORECASE,
    )

    elapsed = 0
    while elapsed < timeout:
        await asyncio.sleep(3)
        elapsed += 3
        if os.path.exists(log_path):
            try:
                with open(log_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                if error_patterns.search(content):
                    last_lines = "\n".join(content.strip().splitlines()[-5:])
                    return False, f"স্ক্রিপ্টে সমস্যা হয়েছে:\n`{last_lines}`"
                if success_patterns.search(content):
                    return True, "বটগুলো সফলভাবে জেনারেট হয়ে গিল্ডে যুক্ত হয়েছে এবং গ্লোরি দেওয়া শুরু করেছে!"
            except Exception:
                pass

    return True, "ব্যাকগ্রাউন্ডে বট প্রসেস চালু আছে (লগ দেখতে /log লিখুন)।"


async def receive_guild_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    guild_id = update.message.text.strip()
    if not guild_id.isdigit():
        await update.message.reply_text("❌ সঠিক সংখ্যার **Guild ID** দিন।", parse_mode="Markdown")
        return GUILD_ID

    bot_choice = context.user_data["bot_choice"]
    bot_count = context.user_data["bot_count"]
    server_choice = context.user_data["server_choice"]
    server_name = context.user_data["server_name"]

    if not os.path.exists(MAIN_SCRIPT):
        await update.message.reply_text(
            f"⚠️ `{MAIN_SCRIPT}` ফাইলটি পাওয়া যায়নি! `tg_bot.py` ফাইলটি `RCX_GG_BOT` ফোল্ডারের ভেতরে রাখুন।",
            parse_mode="Markdown",
        )
        return ConversationHandler.END

    os.makedirs(LOG_DIR, exist_ok=True)
    log_path = os.path.join(LOG_DIR, f"guild_{guild_id}.log")

    with open(log_path, "w", encoding="utf-8") as f:
        f.write(f"--- Starting Job: Guild={guild_id}, Bots={bot_count}, Server={server_name} ---\n")

    status_msg = await update.message.reply_text(
        f"⏳ **প্রসেস শুরু হচ্ছে...**\n"
        f"• বট সংখ্যা: `{bot_count}`\n"
        f"• সার্ভার: `{server_name}`\n"
        f"• গিল্ড আইডি: `{guild_id}`\n\n"
        "ব্যাকগ্রাউন্ডে বট জেনারেট ও গিল্ডে পাঠানোর কাজ চলছে, অনুগ্রহ করে অপেক্ষা করুন...",
        parse_mode="Markdown",
    )

    async with START_LOCK:
        jobs = load_jobs()
        old_job = jobs.get(guild_id)
        if old_job and is_pid_alive(old_job.get("pid", 0)):
            try:
                os.killpg(os.getpgid(old_job["pid"]), signal.SIGTERM)
                await asyncio.sleep(1)
            except Exception:
                pass

        log_file = open(log_path, "a", encoding="utf-8", buffering=1)

        proc = await asyncio.create_subprocess_exec(
            sys.executable,
            "-u",
            MAIN_SCRIPT,
            cwd=BASE_DIR,
            stdin=asyncio.subprocess.PIPE,
            stdout=log_file,
            stderr=log_file,
            start_new_session=True,
        )

        auto_inputs = f"{bot_choice}\n{server_choice}\n{guild_id}\n".encode("utf-8")
        try:
            proc.stdin.write(auto_inputs)
            await proc.stdin.drain()
        except Exception:
            pass

        jobs[guild_id] = {
            "pid": proc.pid,
            "bot_count": bot_count,
            "server": server_name,
            "log_path": log_path,
        }
        save_jobs(jobs)

    joined, info_text = await monitor_guild_join(log_path, timeout=45)

    if not is_pid_alive(proc.pid):
        await status_msg.edit_text(
            f"❌ **প্রসেস চালু হওয়ার পর বন্ধ হয়ে গেছে!**\n"
            f"কারণ জানতে `/log {guild_id}` লিখে চেক করুন।",
            parse_mode="Markdown",
        )
        return ConversationHandler.END

    if joined:
        await status_msg.edit_text(
            f"🎉 **সাকসেস!**\n\n"
            f"{info_text}\n\n"
            f"📌 **বিস্তারিত:**\n"
            f"• গিল্ড আইডি: `{guild_id}`\n"
            f"• বট সংখ্যা: `{bot_count}`\n"
            f"• সার্ভার: `{server_name}`\n"
            f"• ব্যাকগ্রাউন্ড PID: `{proc.pid}`\n\n"
            f"🔄 এটি ব্যাকগ্রাউন্ডে ২৪ ঘণ্টা চলতে থাকবে যতক্ষণ না আপনি বন্ধ করেন।\n"
            f"🛑 বন্ধ করতে লিখুন: `/stop {guild_id}`\n"
            f"📊 স্ট্যাটাস দেখতে: `/status`",
            parse_mode="Markdown",
        )
    else:
        await status_msg.edit_text(
            f"⚠️ **সতর্কতা:**\n{info_text}\n\n"
            f"লগ দেখতে: `/log {guild_id}` | বন্ধ করতে: `/stop {guild_id}`",
            parse_mode="Markdown",
        )

    return ConversationHandler.END


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_authorized(update.effective_user.id):
        return

    jobs = load_jobs()
    lines = []
    updated_jobs = {}

    for gid, data in jobs.items():
        pid = data.get("pid", 0)
        if is_pid_alive(pid):
            updated_jobs[gid] = data
            lines.append(
                f"🟢 **Guild:** `{gid}` | **Bots:** `{data['bot_count']}` | "
                f"**Server:** `{data['server']}` | **PID:** `{pid}`"
            )

    save_jobs(updated_jobs)

    if not lines:
        await update.message.reply_text("😴 বর্তমানে ব্যাকগ্রাউন্ডে কোনো বট চলছে না।")
    else:
        await update.message.reply_text(
            "📡 **বর্তমানে সচল বটসমূহ:**\n\n" + "\n".join(lines),
            parse_mode="Markdown",
        )


async def stop_bot(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_authorized(update.effective_user.id):
        return

    jobs = load_jobs()
    if not context.args:
        await update.message.reply_text(
            "কোন গিল্ডের বট বন্ধ করবেন তার ID দিন।\nউদাহরণ: `/stop 1234567890`\nসব বন্ধ করতে: `/stopall`",
            parse_mode="Markdown",
        )
        return

    gid = context.args[0].strip()
    data = jobs.get(gid)
    if not data or not is_pid_alive(data.get("pid", 0)):
        await update.message.reply_text(f"❌ Guild `{gid}`-এর কোনো সচল বট পাওয়া যায়নি।", parse_mode="Markdown")
        return

    try:
        os.killpg(os.getpgid(data["pid"]), signal.SIGTERM)
    except Exception:
        try:
            os.kill(data["pid"], signal.SIGKILL)
        except Exception:
            pass

    del jobs[gid]
    save_jobs(jobs)
    await update.message.reply_text(f"🛑 Guild `{gid}`-এর ব্যাকগ্রাউন্ড বট বন্ধ করা হয়েছে।", parse_mode="Markdown")


async def stop_all(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_authorized(update.effective_user.id):
        return

    jobs = load_jobs()
    count = 0
    for gid, data in jobs.items():
        pid = data.get("pid", 0)
        if is_pid_alive(pid):
            try:
                os.killpg(os.getpgid(pid), signal.SIGTERM)
                count += 1
            except Exception:
                pass

    save_jobs({})
    await update.message.reply_text(f"🛑 মোট `{count}`টি ব্যাকগ্রাউন্ড বট প্রসেস বন্ধ করা হয়েছে।", parse_mode="Markdown")


async def view_log(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_authorized(update.effective_user.id):
        return

    if not context.args:
        await update.message.reply_text("ব্যবহার: `/log <guild_id>`", parse_mode="Markdown")
        return

    gid = context.args[0].strip()
    log_path = os.path.join(LOG_DIR, f"guild_{gid}.log")
    if not os.path.exists(log_path):
        await update.message.reply_text("এই গিল্ডের কোনো লগ ফাইল পাওয়া যায়নি।")
        return

    with open(log_path, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()[-20:]

    text = "".join(lines).strip() or "লগ খালি আছে।"
    await update.message.reply_text(f"📄 **সর্বশেষ লগ ({gid}):**\n```text\n{text[-3500:]}\n```", parse_mode="Markdown")


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    await update.message.reply_text("❌ বাতিল করা হয়েছে। আবার শুরু করতে /start লিখুন।")
    return ConversationHandler.END


def main() -> None:
    if BOT_TOKEN == "YOUR_TELEGRAM_BOT_TOKEN" or not BOT_TOKEN:
        print("ERROR: আগে tg_bot.py ফাইলের ভেতরে BOT_TOKEN বসান!")
        return

    app = Application.builder().token(BOT_TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            BOT_COUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, select_bot_count)],
            SERVER_SELECT: [MessageHandler(filters.TEXT & ~filters.COMMAND, select_server)],
            GUILD_ID: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_guild_id)],
        },
        fallbacks=[CommandHandler("cancel", cancel), CommandHandler("start", start)],
    )

    app.add_handler(conv_handler)
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("stop", stop_bot))
    app.add_handler(CommandHandler("stopall", stop_all))
    app.add_handler(CommandHandler("log", view_log))

    print("Telegram Bot is running 24/7...")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
EOF
