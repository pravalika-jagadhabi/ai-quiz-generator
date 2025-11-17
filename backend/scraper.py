# scraper.py
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse
import re

WIKIPEDIA_DOMAINS = ("en.wikipedia.org", "wikipedia.org", "www.wikipedia.org")

def scrape_wikipedia(url: str) -> dict:
    # Basic validation
    parsed = urlparse(url)
    if not parsed.netloc:
        raise ValueError("Invalid URL")
    # Fetch
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    # Title
    title_tag = soup.find(id="firstHeading") or soup.find("h1")
    title = title_tag.get_text(strip=True) if title_tag else ""

    # Main content: wikipedia uses #mw-content-text; fallback to article body tags
    content_div = soup.find(id="mw-content-text") or soup.find("article") or soup.find("body")
    if not content_div:
        content_div = soup

    # Remove tables (infobox), references, scripts, sup tags, navboxes
    for selector in content_div.select("table, sup, .reference, .navbox, script, style, .mw-references-wrap"):
        selector.decompose()

    # Extract paragraphs
    paragraphs = []
    for p in content_div.find_all("p"):
        text = p.get_text(" ", strip=True)
        if text:
            paragraphs.append(text)

    # Also collect section headings for summary
    headings = [h.get_text(" ", strip=True) for h in content_div.find_all(['h2','h3','h4'])][:20]

    clean_text = "\n\n".join(paragraphs)
    # Normalize whitespace
    clean_text = re.sub(r'\s+\[.+?\]', '', clean_text)  # remove bracketed references like [1]
    clean_text = re.sub(r'\s{2,}', ' ', clean_text).strip()

    return {
        "title": title,
        "clean_text": clean_text,
        "sections": headings,
        "raw_html": str(content_div)[:500000]  # optional: truncated to avoid huge storage
    }
