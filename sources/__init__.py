from sources.mangadex import MangaDexSource
from sources.mangaclash import MangaClashSource
from sources.aquareader import AquaReaderSource
from sources.mangaplaza import MangaPlazaSource
from config import ENABLED_SOURCES


SOURCE_MAP = {
    "mangadex": MangaDexSource,
    "mangaclash": MangaClashSource,
    "aquareader": AquaReaderSource,
    "mangaplaza": MangaPlazaSource,
}


def get_source(name: str):
    if name not in SOURCE_MAP:
        raise ValueError(f"Unknown source: {name}")
    return SOURCE_MAP[name]()


def get_all_sources():
    return {name: SOURCE_MAP[name]() for name in ENABLED_SOURCES if name in SOURCE_MAP}
