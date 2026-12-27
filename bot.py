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
    # 120s timeout in milliseconds (120_000) avoids premature 30s client cutoffs
    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=120_000),
    )
    prompt = (
        "Turn these AI news headlines into a short, clean morning email brief. "
        "Pick the 5 most interesting ones, write a 1-sentence takeaway for each, "
        "and include the exact link. Plain text only (no * or #).\n\n"
        f"{news_text}"
    )
    for model_name in ("gemini-2.5-flash", "gemini-2.0-flash", "gemini-3.8-flash", "gemini-4-hydrogen"):
        try:
            print(f"  Trying {model_name}...", flush=True)
            resp = client.models.generate_content(
                model=model_name,
                contents=prompt,
            )
            if resp and resp.text:
                email_body = resp.text
                print(f"  Success with {model_name}", flush=True)
                break
        except Exception as exc:
            print(f"  {model_name} failed: {exc}", flush=True)

if not email_body:
    print("  Falling back to raw headlines digest so email still sends.", flush=True)
    email_body = "AI News Brief (fallback digest - Gemini timed out):\n\n" + news_text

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
