import json
import os
import urllib.parse
import urllib.request
import feedparser

print("1/3 Fetching AI news from NewsData.io...", flush=True)
newsdata_key = os.environ.get("NEWSDATA_API_KEY", "").strip()
if not newsdata_key:
    raise RuntimeError("NEWSDATA_API_KEY is missing or empty.")

articles = []
for query in ("AI OR LLM OR GPT", "artificial intelligence"):
    params = urllib.parse.urlencode({
        "apikey": newsdata_key,
        "q": query,
        "language": "en",
        "category": "technology",
    })
    url = f"https://newsdata.io/api/2/news?{params}"

    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    status = data.get("status")
    total = data.get("total_results")
    results = data.get("results") or []
    print(f"  query={query!r} -> status={status}, total_results={total}, returned={len(results)}", flush=True)

    if status != "success":
        print(f"  NewsData error: {data.get('message') or data}", flush=True)
        continue

    for item in results[:10]:
        title = item.get("title") or "No title"
        link = item.get("link") or ""
        if link:
            articles.append((title, link))

    if articles:
        break

# Safety net so a quiet NewsData response still delivers your morning brief
if not articles:
    print("  Falling back to Hugging Face RSS feed...", flush=True)
    feed = feedparser.parse("https://huggingface.co/blog/feed.xml")
    for entry in feed.entries[:5]:
        articles.append((entry.title, entry.link))

print(f"  OK: using {len(articles)} articles", flush=True)
if not articles:
    raise RuntimeError("No articles returned from NewsData.io or RSS fallback.")

news_text = "\n".join(f"- {title}\n  {link}" for title, link in articles)
