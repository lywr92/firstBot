import os
import smtplib
from email.message import EmailMessage
import feedparser
from google import genai

# 1. Pull latest headlines from free RSS feeds
FEEDS = [
    "https://techcrunch.com/category/artificial-intelligence/feed/",
    "https://huggingface.co/blog/feed.xml",
]

articles = []
for url in FEEDS:
    feed = feedparser.parse(url)
    for entry in feed.entries[:4]:
        articles.append(f"- {entry.title}\n  {entry.link}")

news_text = "\n".join(articles)

# 2. Summarize with Gemini (reads GEMINI_API_KEY automatically)
client = genai.Client()
prompt = f"""
Turn these AI news headlines into a short, clean morning email brief.
Pick the 5 most interesting ones, write a 1-sentence takeaway for each, and include the exact link.
Use plain text formatting (no markdown asterisks or # headings).

{news_text}
"""

interaction = client.interactions.create(
    model="gemini-4-hydrogen",
    input=prompt,
)
email_body = interaction.output_text

# 3. Send via Gmail SMTP (built into Python — no extra packages needed)
sender_email = os.environ["SENDER_EMAIL"]
app_password = os.environ["GMAIL_APP_PASSWORD"]
recipient_email = os.environ["RECIPIENT_EMAIL"]

msg = EmailMessage()
msg["Subject"] = "Your Daily AI News Brief"
msg["From"] = sender_email
msg["To"] = recipient_email
msg.set_content(email_body)

with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
    smtp.login(sender_email, app_password)
    smtp.send_message(msg)

print("Email sent successfully!")
