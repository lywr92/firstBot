import json
import os
import urllib.parse
import urllib.request

print("1/3 Fetching AI news from NewsData.io...", flush=True)
newsdata_key = os.environ["NEWSDATA_API_KEY"].strip()

params = urllib.parse.urlencode({
    "apikey": newsdata_key,
    "q": '"artificial intelligence"',
    "language": "en",
    "size": 10,  # max 10 on free plan
})
url = f"https://newsdata.io/api/2/news?{params}"

with urllib.request.urlopen(url, timeout=15) as resp:
    data = json.loads(resp.read().decode("utf-8"))

articles = []
for item in data.get("results", []):
    title = item.get("title", "No title")
    link = item.get("link", "")
    if link:
        articles.append((title, link))

print(f"  OK: fetched {len(articles)} articles", flush=True)

if not articles:
    raise RuntimeError("No articles returned from NewsData.io.")

news_text = "\n".join(f"- {title}\n  {link}" for title, link in articles)
