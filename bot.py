import os
import smtplib
import time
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
            articles.append((entry.title, entry.link))
    except Exception as exc:
        print(f"  SKIP {url}: {exc}", flush=True)

if not articles:
    raise RuntimeError("No RSS articles fetched.")

news_text = "\n".join(f"- {title}\n  {link}" for title, link in articles)

print("2/3 Calling Gemini...", flush=True)
api_key = os.environ.get("GEMINI_API_KEY", "").strip()
email_body = None

if api_key:
    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=90_000),
    )
    prompt = (
        "Turn these AI news headlines into a short, clean morning email brief. "
        "Pick the 5 most interesting ones, write a 1-sentence takeaway for each, "
        "and include the exact link. Plain text only (no * or #).\n\n"
        f"{news_text}"
    )
    models = ("gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-4-hydrogen")
    for model_name in models:
        for attempt in range(1, 3):  # up to 2 attempts per model
            try:
                print(f"  Trying {model_name} (attempt {attempt})...", flush=True)
                interaction = client.interactions.create(
                    model=model_name,
                    input=prompt,
                )
                text = getattr(interaction, "output_text", None)
                if text:
                    email_body = text
                    print(f"  Success with {model_name}", flush=True)
                    break
            except Exception as exc:
                msg = str(exc)
                print(f"  {model_name} failed: {msg}", flush=True)
                if "404" in msg or "NOT_FOUND" in msg:
                    break  # don't retry a missing/deprecated model
                if attempt < 2:
                    time.sleep(3 * attempt)
        if email_body:
            break

if not email_body:
    print("  Falling back to raw headlines digest so email still sends.", flush=True)
    email_body = "AI News Brief (fallback digest - Gemini busy):\n\n" + news_text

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
