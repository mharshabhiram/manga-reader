from typing import List, Dict
from sources.base import MangaSource
from utils.helpers import safe_request
from config import MANGADEX_API_URL
from cache import Cache


class MangaDexSource(MangaSource):
    name = "mangadex"

    def __init__(self, cache: Cache = None):
        self.base_url = MANGADEX_API_URL
        self.cache = cache or Cache()

    def _get_title(self, attr: Dict) -> str:
        """Extract title from manga attributes, trying multiple language keys."""
        title_obj = attr.get("title", {})
        if not title_obj:
            return "Unknown"

        # Try common language keys in order of preference
        for key in ["en", "ja", "ja-ro", "ko", "zh", "zh-hk", "fr", "de", "es", "pt-br", "it", "ru"]:
            if key in title_obj and title_obj[key]:
                return title_obj[key]

        # If no preferred key found, use any available key
        if title_obj:
            return list(title_obj.values())[0]

        return "Unknown"

    def _get_alt_titles(self, attr: Dict) -> List[str]:
        """Extract alternative titles."""
        alt_titles = attr.get("altTitles", [])
        results = []
        for t in alt_titles:
            if isinstance(t, dict):
                for v in t.values():
                    if v:
                        results.append(v)
        return results

    def search_manga(self, query: str = "", limit: int = 20) -> List[Dict]:
        cache_key = f"mangadex_search_{query}_{limit}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached.get("data", [])

        params = {"limit": limit, "offset": 0}
        if query:
            params["title"] = query

        resp = safe_request(f"{self.base_url}/manga", params=params)
        data = resp.json()

        results = []
        for item in data.get("data", []):
            attr = item.get("attributes", {})
            title = self._get_title(attr)
            cover = self._get_cover(item["id"])
            results.append({
                "id": item["id"],
                "title": title,
                "cover": cover,
                "source": self.name
            })

        self.cache.set(cache_key, {"data": results})
        return results

    def get_manga_details(self, manga_id: str) -> Dict:
        cache_key = f"mangadex_manga_{manga_id}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached

        resp = safe_request(f"{self.base_url}/manga/{manga_id}")
        manga_data = resp.json().get("data", {})
        attr = manga_data.get("attributes", {})
        title = self._get_title(attr)

        # Get description
        description_obj = attr.get("description", {})
        description = description_obj.get("en", "")
        if not description:
            # Try any available description
            if description_obj:
                description = list(description_obj.values())[0]

        # Get tags/genres
        tags = []
        for tag in attr.get("tags", []):
            tag_attr = tag.get("attributes", {})
            tag_name = tag_attr.get("name", {})
            if tag_name:
                tag_title = tag_name.get("en", list(tag_name.values())[0] if tag_name else "")
                if tag_title:
                    tags.append(tag_title)

        # Get year and status
        year = attr.get("year", "")
        status = attr.get("status", "unknown")

        # Fetch chapters
        chapters_resp = safe_request(
            f"{self.base_url}/manga/{manga_id}/feed",
            params={"limit": 500, "order[chapter]": "asc", "translatedLanguage[]": "en"}
        )
        chapters_data = chapters_resp.json().get("data", [])

        chapters = []
        for ch in chapters_data:
            ch_attr = ch.get("attributes", {})
            ch_num = ch_attr.get("chapter", "0")
            ch_title = ch_attr.get("title", "")
            ch_id = ch["id"]
            display_num = ch_num
            if ch_title:
                display_num = f"{ch_num}: {ch_title}"
            chapters.append({
                "number": ch_num,
                "title": ch_title,
                "display": display_num,
                "url": f"/chapter/{self.name}/{ch_id}",
                "images": []
            })

        result = {
            "title": title,
            "description": description,
            "tags": tags,
            "year": year,
            "status": status,
            "chapters": chapters,
            "cover": self._get_cover(manga_id),
            "source": self.name
        }
        self.cache.set(cache_key, result)
        return result

    def get_chapter_pages(self, chapter_id: str) -> Dict:
        cache_key = f"mangadex_chapter_{chapter_id}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached

        resp = safe_request(f"{self.base_url}/at-home/server/{chapter_id}")
        data = resp.json()

        base_url = data.get("baseUrl", "")
        chapter_hash = data.get("chapter", {}).get("hash", "")
        pages = data.get("chapter", {}).get("data", [])

        images = [f"{base_url}/data/{chapter_hash}/{page}" for page in pages]

        result = {"images": images, "source": self.name}
        self.cache.set(cache_key, result)
        return result

    def _get_cover(self, manga_id: str) -> str:
        try:
            resp = safe_request(
                f"{self.base_url}/cover",
                params={"manga[]": manga_id, "limit": 1}
            )
            covers = resp.json().get("data", [])
            if covers:
                filename = covers[0].get("attributes", {}).get("fileName", "")
                return f"https://uploads.mangadex.org/covers/{manga_id}/{filename}"
        except Exception:
            pass
        return ""
