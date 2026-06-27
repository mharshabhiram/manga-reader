from typing import List, Dict
from bs4 import BeautifulSoup
from sources.base import MangaSource
from utils.helpers import safe_request
from cache import Cache


class AquaReaderSource(MangaSource):
    name = "aquareader"
    # Updated domain based on search results
    BASE_URL = "https://aquareader.org"

    def __init__(self, cache: Cache = None):
        self.cache = cache or Cache()

    def _extract_id(self, href: str) -> str:
        """Extract manga ID from URL."""
        if not href:
            return ""
        # Remove trailing slash and get last part
        href = href.rstrip("/")
        parts = href.split("/")
        # Filter out empty parts and common path segments
        valid_parts = [p for p in parts if p and p not in ('https:', 'http:', '', 'manga', 'manhwa', 'manhua', 'series')]
        if valid_parts:
            return valid_parts[-1]
        return ""

    def search_manga(self, query: str = "", limit: int = 20) -> List[Dict]:
        cache_key = f"aquareader_search_{query}_{limit}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached.get("data", [])

        url = f"{self.BASE_URL}/?s={query}&post_type=wp-manga" if query else f"{self.BASE_URL}/manga/"
        try:
            resp = safe_request(url)
        except Exception as e:
            # Fallback to alternative domains if main fails
            try:
                self.BASE_URL = "https://aquareader.net"
                url = f"{self.BASE_URL}/?s={query}&post_type=wp-manga" if query else f"{self.BASE_URL}/manga/"
                resp = safe_request(url)
            except:
                return []

        soup = BeautifulSoup(resp.text, "html.parser")

        results = []
        # Try multiple selectors for different site layouts
        selectors = [
            ".c-tabs-item__content",
            ".page-item-detail",
            ".manga-item",
            ".comic-item",
            ".series-item",
            ".post-title",
            ".item-thumb",
            ".manga-card"
        ]

        items = []
        for sel in selectors:
            items = soup.select(sel)
            if items:
                break

        items = items[:limit]

        for item in items:
            link = item.select_one("a")
            if not link:
                continue
            href = link.get("href", "")
            manga_id = self._extract_id(href)
            if not manga_id or manga_id == "undefined":
                continue

            title = link.get("title") or link.text.strip()
            cover = item.select_one("img")
            cover_url = ""
            if cover:
                cover_url = cover.get("data-src") or cover.get("src", "") or cover.get("data-original", "")

            results.append({
                "id": manga_id,
                "title": title,
                "cover": cover_url,
                "source": self.name
            })

        self.cache.set(cache_key, {"data": results})
        return results

    def get_manga_details(self, manga_id: str) -> Dict:
        cache_key = f"aquareader_manga_{manga_id}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached

        url = f"{self.BASE_URL}/manga/{manga_id}"
        try:
            resp = safe_request(url)
        except Exception:
            return {
                "title": manga_id,
                "chapters": [],
                "cover": "",
                "source": self.name,
                "error": "Manga not found"
            }

        soup = BeautifulSoup(resp.text, "html.parser")

        title = soup.select_one("h1, .manga-title, .series-title, .post-title h1")
        title = title.text.strip() if title else manga_id

        cover = soup.select_one(".cover img, .thumbnail img, .summary_image img, .manga-thumb img")
        cover_url = cover.get("src", "") if cover else ""
        if cover and not cover_url:
            cover_url = cover.get("data-src", "")

        chapters = []
        ch_list = soup.select(".wp-manga-chapter a, .chapter-item a, .chapters-list a, .chapter-list a")
        for ch_link in reversed(ch_list):
            href = ch_link.get("href", "")
            ch_id = self._extract_id(href)
            if not ch_id or ch_id == "undefined":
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
        cache_key = f"aquareader_chapter_{chapter_id}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached

        url = f"{self.BASE_URL}/manga/{manga_id}/{ch_id}"
        try:
            resp = safe_request(url)
        except Exception:
            return {"images": [], "source": self.name, "error": "Chapter not found"}

        soup = BeautifulSoup(resp.text, "html.parser")

        images = []
        for img in soup.select(".reading-content img, .reader-page img, .chapter-page img, #reader img, .page-break img"):
            src = img.get("data-src") or img.get("src", "") or img.get("data-original", "")
            if src and not src.startswith("data:"):
                images.append(src.strip())

        result = {"images": images, "source": self.name}
        self.cache.set(cache_key, result)
        return result
