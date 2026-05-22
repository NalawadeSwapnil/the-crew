# news_fetcher.py
# Fetches live news headlines from BBC RSS feed.
# Results are cached for 5 minutes so we don't hammer the feed on every rerun.

import re
import streamlit as st
import feedparser

BBC_FEED = "https://feeds.bbci.co.uk/news/rss.xml"
REUTERS_FEED = "https://feeds.reuters.com/reuters/topNews"


def _strip_html(text: str) -> str:
    """Remove any HTML tags from a string."""
    return re.sub(r"<[^>]+>", "", text).strip()


@st.cache_data(ttl=300)  # cache for 5 minutes
def fetch_top_headlines(max_items: int = 10) -> str:
    """
    Pull the latest headlines from BBC News RSS.
    Falls back to Reuters if BBC fails.
    Returns a formatted string ready to inject into Cyrus's system prompt.
    Returns empty string if both feeds fail.
    """
    for feed_url in [BBC_FEED, REUTERS_FEED]:
        try:
            feed = feedparser.parse(feed_url)
            lines = []
            for entry in feed.entries[:max_items]:
                title = _strip_html(entry.get("title", "")).strip()
                summary = _strip_html(entry.get("summary", "")).strip()
                if title:
                    # Include summary only if it adds something beyond the title
                    if summary and summary.lower() != title.lower():
                        lines.append(f"• {title} — {summary[:120]}")
                    else:
                        lines.append(f"• {title}")
            if lines:
                source = "BBC News" if "bbc" in feed_url else "Reuters"
                return (
                    f"LIVE NEWS HEADLINES (from {source}, fetched right now):\n"
                    + "\n".join(lines)
                    + "\n\nUse these headlines as the basis for your response. "
                    "Reference specific stories. If asked about something not in the list, "
                    "say you don't have that story right now but offer what you do have."
                )
        except Exception as e:
            print(f"[news_fetcher] {feed_url} failed: {e}")
            continue

    return ""
