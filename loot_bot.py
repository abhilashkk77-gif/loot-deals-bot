import requests
import time
import json
import os
import re
import html

BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")

# Test cheyyaan 0 ittu; messages varaan thudangiyal 50 aakkaam
MIN_DISCOUNT_PERCENT = 0

# Public Telegram Deal Channels (username mathram koduthaal mathi)
# Ningalkku ishtamulla vere public Amazon/Flipkart deal channel usernames ivide add cheyyaam
CHANNELS = [
    "desidime",
    "dealnloot"
]

SENT_DEALS_FILE = "sent_deals.json"

def load_sent_deals():
    if os.path.exists(SENT_DEALS_FILE):
        with open(SENT_DEALS_FILE, "r") as f:
            return set(json.load(f))
    return set()

def save_sent_deals(sent_deals):
    with open(SENT_DEALS_FILE, "w") as f:
        json.dump(list(sent_deals)[-500:], f)

def send_telegram_message(text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": False
    }
    try:
        res = requests.post(url, data=payload, timeout=10)
        if res.status_code != 200:
            print("Telegram Error:", res.text)
    except Exception as e:
        print("Connection Error:", e)

def is_loot_deal(text):
    lower_text = text.lower()
    if MIN_DISCOUNT_PERCENT == 0:
        return True
    if not any(store in lower_text for store in ["amazon", "flipkart", "amzn", "fkrt"]):
        return False
    if any(word in lower_text for word in ["loot", "price drop", "steal", "error", "free", "₹1", "rs.1", "rs 1"]):
        return True
    match = re.search(r'(\d{2,3})\s*%', lower_text)
    if match and int(match.group(1)) >= MIN_DISCOUNT_PERCENT:
        return True
    return False

def clean_html(raw_html):
    text = re.sub(r'<br\s*/?>', '\n', raw_html)
    text = re.sub(r'<a[^>]href="([^"]+)"[^>]>(.*?)</a>', r'\2 (\1)', text)
    text = re.sub(r'<[^>]+>', '', text)
    return html.unescape(text).strip()

def check_channels():
    sent_deals = load_sent_deals()
    new_deals_found = False

    for channel in CHANNELS:
        try:
            url = f"https://t.me/s/{channel}"
            resp = requests.get(url, timeout=15)
            posts = re.findall(
                r'data-post="([^"]+)".?<div class="tgme_widget_message_text[^"]"[^>]>(.?)</div>',
                resp.text,
                re.DOTALL
            )
            print(f"@{channel} -> Found {len(posts)} posts")

            # Ettavum puthiya 3 posts mathram check cheyyum
            for post_id, raw_msg in posts[-3:]:
                if post_id not in sent_deals:
                    clean_msg = clean_html(raw_msg)
                    if clean_msg and is_loot_deal(clean_msg):
                        msg = f"🔥 <b>LOOT DEAL ALERT!</b>\n\n{clean_msg[:800]}"
                        send_telegram_message(msg)
                        print(f"Sent: {post_id}")
                        sent_deals.add(post_id)
                        new_deals_found = True
                        time.sleep(1)
        except Exception as e:
            print(f"Error reading @{channel}: {e}")

    if new_deals_found:
        save_sent_deals(sent_deals)

check_channels()
