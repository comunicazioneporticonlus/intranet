#!/usr/bin/env python3
"""Best-effort retrieval of public Instagram post metadata, without login/API keys.

If Instagram blocks public access, retain the last *verified* post. A post is
included only if its canonical post link, image URL and publication date were
found; profile links never masquerade as latest posts.
"""
import datetime as dt
import html
import json
import re
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin, urlsplit

ROOT = Path(__file__).resolve().parents[1]
ACCOUNTS = ROOT / "social/accounts.json"
OUTPUT = ROOT / "social/posts.json"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; PorticoIntranetPublicFeed/1.0)",
           "Accept": "text/html,application/xhtml+xml"}
MAX_POST_FETCH = 2


class SocialPage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta = {}
        self.links = []
    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "meta":
            key = (d.get("property") or d.get("name") or "").lower()
            if key and d.get("content"):
                self.meta[key] = html.unescape(d["content"])
        if tag == "a" and d.get("href"):
            self.links.append(d["href"])


def fetch(url):
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=6) as response:
        if urlsplit(response.geturl()).hostname not in ("www.instagram.com", "instagram.com"):
            raise ValueError("Unexpected redirect")
        return response.read(2_000_000).decode("utf-8", "replace")


def date_from_meta(meta):
    for k in ("article:published_time", "og:video:release_date", "datepublished"):
        if meta.get(k):
            try:
                value = meta[k].replace("Z", "+00:00")
                parsed = dt.datetime.fromisoformat(value)
                if parsed.tzinfo is None:
                    parsed = parsed.replace(tzinfo=dt.timezone.utc)
                if dt.datetime(2015, 1, 1, tzinfo=dt.timezone.utc) < parsed <= dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=1):
                    return parsed.isoformat()
            except ValueError:
                pass
    return None


def candidate_urls(profile_html):
    parser = SocialPage()
    parser.feed(profile_html)
    # Only public post paths, not arbitrary URLs embedded in scripts.
    found = re.findall(r'(?:href=["\']|https?://www\.instagram\.com)(/((?:p|reel)/[A-Za-z0-9_-]+/?))', profile_html)
    found.extend([(s, s) for s in parser.links if re.fullmatch(r"/(?:p|reel)/[A-Za-z0-9_-]+/?", s)])
    unique = []
    for path, _ in found:
        link = urljoin("https://www.instagram.com", path)
        if link not in unique:
            unique.append(link)
    return unique[:MAX_POST_FETCH]


def verified_post(handle, link):
    raw = fetch(link)
    parser = SocialPage()
    parser.feed(raw)
    canonical = parser.meta.get("og:url", "")
    photo = parser.meta.get("og:image", "")
    pub = date_from_meta(parser.meta)
    if not canonical.startswith(("https://www.instagram.com/p/", "https://www.instagram.com/reel/")):
        return None
    if not photo.startswith("https://") or not pub:
        return None
    return {"handle": handle, "link": canonical, "image": photo, "date": pub}


def main():
    accounts = json.loads(ACCOUNTS.read_text(encoding="utf-8"))["profiles"]
    old = {}
    if OUTPUT.exists():
        try:
            old = {p["handle"]: p for p in json.loads(OUTPUT.read_text(encoding="utf-8")).get("posts", [])}
        except (ValueError, KeyError):
            pass
    def check(account):
        handle = account["handle"]
        best = old.get(handle)
        try:
            page = fetch(account["url"])
            candidates = candidate_urls(page)
            for url in candidates:
                try:
                    post = verified_post(handle, url)
                    if post and (not best or post["date"] > best.get("date", "")):
                        best = post
                except (ValueError, urllib.error.URLError, TimeoutError, OSError):
                    continue
            print(f"{handle}: {len(candidates)} candidate post URLs")
        except (ValueError, urllib.error.URLError, TimeoutError, OSError) as exc:
            print(f"{handle}: public access unavailable ({type(exc).__name__})")
        return best

    with ThreadPoolExecutor(max_workers=5) as pool:
        result = [p for p in pool.map(check, accounts) if p]
    content = json.dumps({"posts": result}, ensure_ascii=False, indent=2) + "\n"
    if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != content:
        OUTPUT.write_text(content, encoding="utf-8")
    print(f"Verified latest posts: {len(result)} / {len(accounts)}")


if __name__ == "__main__":
    main()
