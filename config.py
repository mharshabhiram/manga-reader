import os

MANGADEX_API_URL = "https://api.mangadex.org"
CACHE_DB_PATH = os.getenv("CACHE_DB_PATH", "manga_cache.db")
CACHE_TTL_HOURS = int(os.getenv("CACHE_TTL_HOURS", "24"))
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "30"))
USER_AGENT = "MangaReaderApp/1.0"

ENABLED_SOURCES = ["mangadex", "mangaclash", "aquareader", "mangaplaza"]
