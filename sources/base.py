from abc import ABC, abstractmethod
from typing import List, Dict


class MangaSource(ABC):
    name: str = ""

    @abstractmethod
    def search_manga(self, query: str = "", limit: int = 20) -> List[Dict]:
        pass

    @abstractmethod
    def get_manga_details(self, manga_id: str) -> Dict:
        pass

    @abstractmethod
    def get_chapter_pages(self, chapter_id: str) -> Dict:
        pass
