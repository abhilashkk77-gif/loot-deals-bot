import feedparser
import requests
import time
import json
import os
import re

BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
MIN_DISCOUNT_PERCENT = 0  # Test cheyyaan 0 ittu; pinne 50 aakkaam

RSS_FEEDS = [
    "https://www.desidime.com/deals.rss",
    "https://www.indiafreestuff.in/feed/",
    "https://www.freekaamaal.com/feed"
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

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

def is_loot_deal(title, summary):
    text = (title + " " + summary).lower()
    if MIN_DISCOUNT_PERCENT == 0:
        return True
    if any(word in text for word in ["loot", "price drop", "steal", "error", "free", "₹1", "rs.1", "rs 1"]):
        return True
    match = re.search(r'(\d{2,3})\s*%', text)
    if match and int(match.group(1)) >= MIN_DISCOUNT_PERCENT:
        return True
    return False

def check_feeds():
    sent_deals = load_sent_deals()
    new_deals_found = False

    for feed_url in RSS_FEEDS:
        try:
            resp = requests.get(feed_url, headers=HEADERS, timeout=15)
            feed = feedparser.parse(resp.content)
            print(f"{feed_url} -> Found {len(feed.entries)} entries")

            for entry in feed.entries[:5]: # Aadyam spam ozhivaakkaan 5 deals mathram
                deal_id = entry.get("link", "")
                title = entry.get("title", "No Title")
                summary = entry.get("summary", "")

                if deal_id and deal_id not in sent_deals:
                    if is_loot_deal(title, summary):
                        msg = (
                            f"🔥 <b>LOOT DEAL ALERT!</b>\n\n"
                            f"📦 <b>{title}</b>\n\n"
                            f"🔗 <a href='{deal_id}'>View Deal</a>"
                        )
                        send_telegram_message(msg)
                        print(f"Sent: {title}")
                        sent_deals.add(deal_id)
                        new_deals_found = True
                        time.sleep(1)
        except Exception as e:
            print(f"Error reading {feed_url}: {e}")

    if new_deals_found:
        save_sent_deals(sent_deals)

if _name_ == "_main_":
    check_feeds()
