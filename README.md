# ⚽️ TeteBot: The "Next Goal" Ninja 🏹

Welcome to **TeteBot**, your personal football odds scout that never sleeps (but does enjoy a good halftime snack). TeteBot is designed to hunt down value in the "Next Goal" (Over/Under) markets while you're busy doing... well, anything else!

## 🕵️‍♂️ What does it do?

Imagine you're watching a match. It's the 70th minute, it's 0-0, and you *know* a goal is coming. But who has time to sit there refreshing the odds? **TeteBot does.**

- **Surgical Monitoring**: It doesn't waste time checking every team in history. It only watches matches you explicitly tell it to, and *only* when they are live.
- **Smart Timing**: It's patient. It waits until the 19th minute (for First Half) or 60th minute (for Full Match) to start looking, because that's when the odds get juicy. 📈
- **Next Goal Specialists**: It calculates the "Next Goal" line automatically (e.g., if it's 1-0, it looks for Over 1.5) and pings you the moment the odds hitting **2.0 or higher**.
- **Win/Loss Tracking**: It hangs around after the match to see if its prediction came true, then logs it in your history so you can see your "strike rate" like a pro.

---

## 🚀 Speed-Run Setup

Ready to turn your Telegram into a betting war room?

### 1. The Ingredients 🛒
You'll need:
- **Python 3.10+**: The brain of the operation.
- **Telegram Bot Token**: Get this from [@BotFather](https://t.me/botfather).
- **API-Football Key**: Get this from [API-Football (RapidAPI)](https://rapidapi.com/api-sports/api/api-football/).

### 2. The Build 🛠
```bash
# Clone the repository (or just download the folder)
# Create a virtual environment
python3 -m venv venv
source venv/bin/activate  # Mac/Linux

# Install the dependencies
pip install python-telegram-bot requests python-dotenv httpx
```

### 3. The Secrets 🤫
Create a `.env` file in the root directory and fill it in:
```env
TELEGRAM_TOKEN=your_bot_token_here
RAPIDAPI_KEY=your_rapid_api_key_here
```

### 4. Ignition 🏎💨
```bash
python3 main.py
```

---

## 🎮 How to Play

Once the bot is running, find it on Telegram and use these commands:

- `/add <team>` — Add a team to your watchlist. If they're playing right now, TeteBot starts monitoring immediately!
- `/add <team> H1` — Only interested in a first-half goal? Add the `H1` flag.
- `/list` — Shows you exactly which live matches TeteBot is currently "stalking".
- `/history` — See your recent alerts and whether they were a **Win** or a **Loss**.
- `/remove <team>` — Stop tracking a team.
- `/monitor` — Starts the background monitoring service (it runs automatically, but just in case!).

---

## 🛠 Tech Stack
- **Language**: Python 🐍
- **Database**: SQLite (Small, fast, and local).
- **API**: API-Football (Reliable, fast, and covers almost every league).
- **Bot Framework**: `python-telegram-bot` (The gold standard).

---

## ⚠️ Disclaimer
TeteBot is a tool for information and alerts. It doesn't place bets for you (it's not *that* reckless). Remember to gamble responsibly and only ever bet what you can afford to lose!

**Now go find some value! 🍀**
