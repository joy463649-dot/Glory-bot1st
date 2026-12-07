#!/data/data/com.termux/files/usr/bin/bash
cd "$(dirname "$0")"
termux-wake-lock
pip install -q python-telegram-bot
tmux kill-session -t rcx_tg 2>/dev/null
tmux new-session -d -s rcx_tg "python tg_bot.py"
echo "=========================================="
echo "✅ টেলিগ্রাম বট ব্যাকগ্রাউন্ডে (tmux) চালু হয়েছে!"
echo "বটের লাইভ স্ক্রিন দেখতে লিখুন: tmux attach -t rcx_tg"
echo "=========================================="
