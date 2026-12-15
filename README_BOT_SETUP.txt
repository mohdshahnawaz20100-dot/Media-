SHAHNAWAZ API + TELEGRAM BOT UPDATE

Replace ONLY these existing files in your GitHub project:
- app.py
- requirements.txt
- Procfile

Render Environment: add BOT_TOKEN = your Telegram bot token (keep it secret).
Render Start Command: gunicorn --workers 1 --threads 4 --timeout 120 app:app
Build Command: pip install -r requirements.txt

Deploy again. Open your Telegram bot and send /start, then send a public link to media you own or are authorized to download. The bot attempts to send files up to 45 MB. Platform restrictions and extractor changes may prevent some links from working.

Do not post BOT_TOKEN publicly. If it leaks, revoke it through BotFather and create a new one.
