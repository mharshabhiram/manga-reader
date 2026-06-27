from typing import List, Dict
from bs4 import BeautifulSoup
from sources.base import MangaSource
from utils.helpers import safe_request
from cache import Cache


class MangaClashSource(MangaSource):
    name = "mangaclash"
    BASE_URL = "https://mangaclash.com"

    def __init__(self, cache: Cache = None):
        self.cache = cache or Cache()

    def _extract_id(self, href: str) -> str:
        if not href:
            return ""
        href = href.rstrip("/")
        parts = href.split("/")
        valid_parts = [p for p in parts if p and p not in ('https:', 'http:', '', 'manga', 'manhwa', 'manhua', 'chapter')]
        return valid_parts[-1] if valid_parts else ""

    def search_manga(self, query: str = "", limit: int = 20) -> List[Dict]:
        cache_key = f"mangaclash_search_{query}_{limit}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached.get("data", [])

        url = f"{self.BASE_URL}/?s={query}&post_type=wp-manga" if query else f"{self.BASE_URL}/manga/"
        resp = safe_request(url)
        soup = BeautifulSoup(resp.text, "html.parser")

        results = []
        items = soup.select(".c-tabs-item__content, .page-item-detail")[:limit]

        for item in items:
            link = item.select_one("a")
            if not link:
                continue
            href = link.get("href", "")
            manga_id = self._extract_id(href)
            if not manga_id:
                continue
            title = link.get("title") or link.text.strip()
            cover_img = item.select_one("img")
            cover = cover_img.get("data-src") or cover_img.get("src", "") if cover_img else ""

            results.append({
                "id": manga_id,
                "title": title,
                "cover": cover,
                "source": self.name
            })

        self.cache.set(cache_key, {"data": results})
        return results

    def get_manga_details(self, manga_id: str) -> Dict:
        cache_key = f"mangaclash_manga_{manga_id}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached

        url = f"{self.BASE_URL}/manga/{manga_id}/"
        resp = safe_request(url)
        soup = BeautifulSoup(resp.text, "html.parser")

        title = soup.select_one(".post-title h1")
        title = title.text.strip() if title else manga_id

        cover_img = soup.select_one(".summary_image img")
        cover = cover_img.get("data-src") or cover_img.get("src", "") if cover_img else ""

        chapters = []
        chapter_list = soup.select(".wp-manga-chapter a")
        for ch_link in reversed(chapter_list):
            ch_url = ch_link.get("href", "")
            ch_id = self._extract_id(ch_url)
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
            "cover": cover,
            "source": self.name
        }
        self.cache.set(cache_key, result)
        return result

    def get_chapter_pages(self, chapter_id: str) -> Dict:
        parts = chapter_id.split("/")
        if len(parts) != 2:
            return {"images": [], "source": self.name, "error": "Invalid chapter ID format"}

        manga_id, ch_id = parts
        cache_key = f"mangaclash_chapter_{chapter_id}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached

        url = f"{self.BASE_URL}/manga/{manga_id}/{ch_id}/"
        resp = safe_request(url)
        soup = BeautifulSoup(resp.text, "html.parser")

        images = []
        for img in soup.select(".reading-content img"):
            src = img.get("data-src") or img.get("src", "")
            if src:
                images.append(src.strip())

        result = {"images": images, "source": self.name}
        self.cache.set(cache_key, result)
        return result
