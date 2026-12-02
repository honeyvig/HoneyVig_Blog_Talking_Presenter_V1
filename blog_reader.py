"""Fetch and clean posts from a Blogger blog."""
from __future__ import annotations
import re
import requests
from bs4 import BeautifulSoup

DEFAULT_BLOG = "https://honeyvig.blogspot.com/"
HEADERS = {"User-Agent": "HoneyVigTutorialPresenter/1.0 (+Blogger feed reader)"}


def clean_html(html: str) -> str:
    soup = BeautifulSoup(html or "", "html.parser")
    for tag in soup(["script", "style", "noscript", "iframe", "svg"]):
        tag.decompose()
    for br in soup.find_all(["br"]):
        br.replace_with("\n")
    for tag in soup.find_all(["p", "div", "li", "h1", "h2", "h3", "h4"]):
        tag.append("\n")
    text = soup.get_text(" ", strip=True)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\s*\n\s*", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _alt_link(entry: dict) -> str:
    for link in entry.get("link", []):
        if link.get("rel") == "alternate":
            return link.get("href", "")
    return ""


def fetch_posts(blog_url: str = DEFAULT_BLOG, limit: int = 50) -> list[dict]:
    root = blog_url.strip().rstrip("/")
    feed_url = f"{root}/feeds/posts/default?alt=json&max-results={max(1, min(int(limit), 150))}"
    response = requests.get(feed_url, headers=HEADERS, timeout=25)
    response.raise_for_status()
    data = response.json()
    entries = data.get("feed", {}).get("entry", [])
    posts = []
    for entry in entries:
        title = entry.get("title", {}).get("$t", "Untitled post")
        published = entry.get("published", {}).get("$t", "")
        content = entry.get("content", {}).get("$t") or entry.get("summary", {}).get("$t", "")
        text = clean_html(content)
        if title and text:
            posts.append({"title": title, "url": _alt_link(entry), "published": published, "text": text})
    return posts


def fetch_post_url(url: str) -> dict:
    response = requests.get(url, headers=HEADERS, timeout=25)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    title_tag = soup.find("h1", class_=re.compile("post-title")) or soup.find("h1") or soup.find("title")
    title = title_tag.get_text(" ", strip=True) if title_tag else "HoneyVig Tutorial"
    body = soup.select_one(".post-body") or soup.select_one("article") or soup.body
    text = clean_html(str(body) if body else response.text)
    return {"title": title, "url": url, "published": "", "text": text}
