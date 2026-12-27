import os
import smtplib
import urllib.request
from email.message import EmailMessage
import feedparser
from google import genai
from google.genai import types

FEEDS = [
    "https://huggingface.co/blog/feed.xml",
]

print("1/3 Fetching feeds...", flush=True)
articles = []
for url in FEEDS:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            feed = feedparser.parse(resp.read())
        print(f"  OK: {url} ({len(feed.entries)} entries)", flush=True)
        for entry in feed.entries[:5]:
            articles.append(f"- {entry.title}\n  {entry.link}")
    except Exception as exc:
        print(f"  SKIP {url}: {exc}", flush=True)

if not articles:
    raise RuntimeError("No RSS articles fetched.")

news_text = "\n".join(articles)

print("2/3 Calling Gemini...", flush=True)
api_key = os.environ.get("GEMINI_API_KEY", "").strip()
if not api_key:
    raise RuntimeError("GEMINI_API_KEY is missing or empty.")

client = genai.Client(
    api_key=api_key,
    http_options=types.HttpOptions(timeout=30),
)

prompt = f"""
Turn these AI news headlines into a short, clean morning email brief.
Pick the 5 most interesting ones, write a 1-sentence takeaway for each, and include the exact link.
Use plain text formatting (no markdown asterisks or # headings).

{news_text}
"""

email_body = None
for model_name in ("gemini-4-hydrogen", "gemini-3.8-flash"):
    try:
        print(f"  Trying {model_name}...", flush=True)
        interaction = client.interactions.create(
            model=model_name,
            input=prompt,
        )
        email_body = interaction.output_text
        if email_body:
            break
    except Exception as exc:
        print(f"  {model_name} failed: {exc}", flush=True)

if not email_body:
    raise RuntimeError("All Gemini model calls failed.")

print("3/3 Sending email...", flush=True)
msg = EmailMessage()
msg["Subject"] = "Your Daily AI News Brief"
msg["From"] = os.environ["SENDER_EMAIL"]
msg["To"] = os.environ["RECIPIENT_EMAIL"]
msg.set_content(email_body)

with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as smtp:
    smtp.login(os.environ["SENDER_EMAIL"], os.environ["GMAIL_APP_PASSWORD"])
    smtp.send_message(msg)

print("Done!", flush=True)
