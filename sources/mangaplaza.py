from typing import List, Dict
from bs4 import BeautifulSoup
from sources.base import MangaSource
from utils.helpers import safe_request
from cache import Cache


class MangaPlazaSource(MangaSource):
    name = "mangaplaza"
    BASE_URL = "https://mangaplaza.com"

    def __init__(self, cache: Cache = None):
        self.cache = cache or Cache()

    def _extract_id(self, href: str) -> str:
        if not href:
            return ""
        href = href.rstrip("/")
        parts = href.split("/")
        valid_parts = [p for p in parts if p and p not in ('https:', 'http:', '', 'manga', 'manhwa', 'manhua', 'title', 'series')]
        return valid_parts[-1] if valid_parts else ""

    def search_manga(self, query: str = "", limit: int = 20) -> List[Dict]:
        cache_key = f"mangaplaza_search_{query}_{limit}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached.get("data", [])

        url = f"{self.BASE_URL}/search?q={query}" if query else f"{self.BASE_URL}/browse"
        resp = safe_request(url)
        soup = BeautifulSoup(resp.text, "html.parser")

        results = []
        items = soup.select(".manga-card, .series-card, .item")[:limit]

        for item in items:
            link = item.select_one("a")
            if not link:
                continue
            href = link.get("href", "")
            manga_id = self._extract_id(href)
            if not manga_id:
                continue
            title = link.get("title") or link.text.strip()
            cover = item.select_one("img")
            cover_url = cover.get("data-src") or cover.get("src", "") if cover else ""

            results.append({
                "id": manga_id,
                "title": title,
                "cover": cover_url,
                "source": self.name
            })

        self.cache.set(cache_key, {"data": results})
        return results

    def get_manga_details(self, manga_id: str) -> Dict:
        cache_key = f"mangaplaza_manga_{manga_id}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached

        url = f"{self.BASE_URL}/title/{manga_id}"
        resp = safe_request(url)
        soup = BeautifulSoup(resp.text, "html.parser")

        title = soup.select_one("h1, .title")
        title = title.text.strip() if title else manga_id

        cover = soup.select_one(".cover img, .poster img")
        cover_url = cover.get("src", "") if cover else ""

        chapters = []
        ch_list = soup.select(".chapter-row, .episode-item, .chapter-list a")
        for ch in reversed(ch_list):
            ch_link = ch if ch.name == "a" else ch.select_one("a")
            if not ch_link:
                continue
            href = ch_link.get("href", "")
            ch_id = self._extract_id(href)
            if not ch_id:
                continue
            ch_text = ch_link.text.strip()
            ch_num = "0"
            for part in ch_text.split():
                if part.replace(".", "", 1).isdigit():
                    ch_num = part
                    break

            chapters.append({
                "number": ch_num,
                "url": f"/chapter/{self.name}/{manga_id}/{ch_id}",
                "images": []
            })

        result = {
            "title": title,
            "chapters": chapters,
            "cover": cover_url,
            "source": self.name
        }
        self.cache.set(cache_key, result)
        return result

    def get_chapter_pages(self, chapter_id: str) -> Dict:
        parts = chapter_id.split("/")
        if len(parts) != 2:
            return {"images": [], "source": self.name, "error": "Invalid format"}

        manga_id, ch_id = parts
        cache_key = f"mangaplaza_chapter_{chapter_id}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached

        url = f"{self.BASE_URL}/title/{manga_id}/{ch_id}"
        resp = safe_request(url)
        soup = BeautifulSoup(resp.text, "html.parser")

        images = []
        for img in soup.select(".page-image, .viewer img, .reader img"):
            src = img.get("data-src") or img.get("src", "")
            if src:
                images.append(src.strip())

        result = {"images": images, "source": self.name}
        self.cache.set(cache_key, result)
        return result
