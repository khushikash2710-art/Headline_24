import json
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import html
import re

FEEDS = {
    "India": "https://news.google.com/rss/headlines/section/topic/NATION?hl=en-IN&gl=IN&ceid=IN:en",
    "Bihar": "https://news.google.com/rss/search?q=Bihar+Patna+news&hl=en-IN&gl=IN&ceid=IN:en",
    "World": "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-IN&gl=IN&ceid=IN:en",
    "Technology": "https://news.google.com/rss/headlines/section/topic/TECHNOLOGY?hl=en-IN&gl=IN&ceid=IN:en",
    "AI": "https://news.google.com/rss/search?q=Artificial+Intelligence+India&hl=en-IN&gl=IN&ceid=IN:en",
    "Education": "https://news.google.com/rss/search?q=India+education+exams+CBSE+BPSC&hl=en-IN&gl=IN&ceid=IN:en",
    "Sports": "https://news.google.com/rss/headlines/section/topic/SPORTS?hl=en-IN&gl=IN&ceid=IN:en",
    "Business": "https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=en-IN&gl=IN&ceid=IN:en",
    "Entertainment": "https://news.google.com/rss/headlines/section/topic/ENTERTAINMENT?hl=en-IN&gl=IN&ceid=IN:en",
}

def clean_text(raw):
    text = html.unescape(raw or "")
    text = re.sub(r"<[^>]+>", "", text)
    return " ".join(text.split()).strip()

def fetch_feed(category, url, limit=5):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    items = []
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            xml_data = resp.read()
        root = ET.fromstring(xml_data)
        for item in root.findall(".//item")[:limit]:
            raw_title = item.findtext("title", "")
            # Google News format: "Headline - Source Name"
            if " - " in raw_title:
                title, source = raw_title.rsplit(" - ", 1)
            else:
                title, source = raw_title, "Google News"

            pub_str = item.findtext("pubDate", "")
            try:
                dt = parsedate_to_datetime(pub_str).astimezone(timezone.utc)
            except Exception:
                dt = datetime.now(timezone.utc)

            link = item.findtext("link", "")
            desc = clean_text(item.findtext("description", ""))
            if not desc or desc == title:
                desc = f"Latest {category} update reported by {source}."

            items.append({
                "category": category,
                "source": source.strip(),
                "title": clean_text(title),
                "desc": desc,
                "link": link,
                "publishedAt": dt.isoformat(),
                "date": dt.strftime("%b %d, %Y"),
                "time": dt.strftime("%I:%M %p"),
            })
    except Exception as e:
        print(f"Error fetching {category}: {e}")
    return items

def main():
    all_articles = []
    for cat, url in FEEDS.items():
        all_articles.extend(fetch_feed(cat, url, limit=4))

    # Remove duplicate headlines
    seen = set()
    unique = []
    for art in all_articles:
        key = art["title"].lower()[:70]
        if key not in seen:
            seen.add(key)
            unique.append(art)

    # Sort newest first
    unique.sort(key=lambda x: x["publishedAt"], reverse=True)

    # Assign IDs and mark top story as breaking
    for idx, art in enumerate(unique, start=1):
        art["id"] = idx
        art["breaking"] = (idx == 1)
        art["thumbText"] = art["title"][:28]

    output = {
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "articles": unique
    }

    with open("news.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"Saved {len(unique)} fresh articles to news.json")

if __name__ == "__main__":
    main()
