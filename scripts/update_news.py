#!/usr/bin/env python3
"""Aggiorna il feed pubblico delle news dell'intranet (senza CORS nel browser)."""
import datetime
import html
import json
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlparse, urljoin

BASE = "https://www.porticonlus.it"
OUTPUT = Path("news/news.json")
HEADERS = {"User-Agent": "IlPorticoIntranetNews/1.0", "Accept": "application/json, application/xml, text/xml, */*"}

def request(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()

def text(value):
    value = re.sub(r"<[^>]*>", " ", html.unescape(value or ""))
    return re.sub(r"\s+", " ", value).strip()


class MetaImages(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = {}
        self.featured = []
    def handle_starttag(self, tag, attrs):
        if tag.lower() != "meta":
            return
        data = dict(attrs)
        key = data.get("property") or data.get("name") or ""
        if key.lower() in ("og:image", "og:image:url", "og:image:secure_url", "twitter:image", "twitter:image:src"):
            self.images[key.lower()] = html.unescape(data.get("content") or "")
        if tag.lower() == "img" and ("wp-post-image" in data.get("class", "") or "attachment-post-thumbnail" in data.get("class", "")):
            self.featured.append(data.get("data-src") or data.get("src") or "")

def valid_image(url):
    try:
        p = urlparse(url)
        return p.scheme == "https" and bool(p.hostname) and not p.username and not p.password
    except (TypeError, ValueError):
        return False

def article_image(url):
    try:
        p = urlparse(url)
        if p.hostname not in ("www.porticonlus.it", "porticonlus.it"):
            return ""
        raw = request(url)
        parser = MetaImages()
        parser.feed(raw.decode("utf-8", errors="ignore"))
        for key in ("og:image:secure_url", "og:image", "og:image:url", "twitter:image", "twitter:image:src"):
            image = parser.images.get(key, "")
            if valid_image(image):
                return image
        for image in parser.featured:
            image = urljoin(url, image)
            if valid_image(image):
                return image
    except Exception as exc:
        print("Immagine articolo non disponibile:", url, exc)
    return ""

def complete_images(posts):
    for p in posts:
        if not valid_image(p.get("image", "")):
            p["image"] = article_image(p.get("link", ""))
        print("Copertina", "presente" if p.get("image") else "assente", p.get("link", ""))
    return posts

def from_api():
    raw = request(BASE + "/wp-json/wp/v2/posts?per_page=5&orderby=date&order=desc&_embed=1")
    posts = json.loads(raw)
    if not isinstance(posts, list) or not posts:
        raise RuntimeError("API senza articoli")
    output = []
    for p in posts:
        media = (p.get("_embedded") or {}).get("wp:featuredmedia") or []
        meta = media[0] if media else {}
        images = (meta.get("media_details") or {}).get("sizes") or {}
        cover = (images.get("large") or {}).get("source_url") or meta.get("source_url") or p.get("jetpack_featured_media_url") or ""
        output.append({"title": text((p.get("title") or {}).get("rendered")),
                       "excerpt": text((p.get("excerpt") or {}).get("rendered"))[:360],
                       "date": p.get("date", ""), "link": p.get("link", ""), "image": cover})
    return output

def from_rss():
    raw = request(BASE + "/feed/")
    root = ET.fromstring(raw)
    ns_content = "{http://purl.org/rss/1.0/modules/content/}encoded"
    media_ns = "{http://search.yahoo.com/mrss/}"
    output = []
    for item in root.findall(".//channel/item")[:5]:
        val = lambda name: item.findtext(name) or ""
        body = item.findtext(ns_content) or val("description")
        found = re.search(r'<img\b[^>]*src=["\']([^"\']+)', body, flags=re.I)
        date = val("pubDate")
        try:
            from email.utils import parsedate_to_datetime
            date = parsedate_to_datetime(date).isoformat()
        except (ValueError, TypeError):
            pass
        media = item.find(media_ns + "content")
        if media is None:
            media = item.find(media_ns + "thumbnail")
        image = (media.get("url", "") if media is not None else "") or (html.unescape(found.group(1)) if found else "")
        output.append({"title": text(val("title")), "excerpt": text(val("description"))[:360],
                       "date": date, "link": val("link"), "image": image})
    if not output:
        raise RuntimeError("RSS senza articoli")
    return output

def fetch_posts():
    delays = (0, 15, 30)
    for attempt, delay in enumerate(delays, 1):
        if delay:
            time.sleep(delay)
        print(f"Tentativo {attempt}/{len(delays)}", flush=True)
        for loader in (from_api, from_rss):
            try:
                posts = [p for p in loader() if p["link"].startswith(
                    ("https://www.porticonlus.it/", "https://porticonlus.it/"))]
                if not posts:
                    raise RuntimeError("Nessun link Portico valido")
                print(f"Recuperati {len(posts)} articoli tramite {loader.__name__}")
                return posts
            except Exception as exc:
                print(f"{loader.__name__}: {exc}", file=sys.stderr)
    sys.exit("Impossibile aggiornare le news dopo 3 tentativi")


def main():
    posts = fetch_posts()
    posts = complete_images(posts)
    # JSON identico se non cambiano le news: evita commit inutili.
    data = {"posts": posts}
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Scritto " + str(OUTPUT))

if __name__ == "__main__":
    main()
