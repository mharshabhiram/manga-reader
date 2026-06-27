# Manga Reader API + Frontend

Multi-source manga reader with FastAPI backend and interactive HTML/JS frontend.

## Features

- **Backend:** FastAPI with MangaDex API + web scrapers for Mangaclash, Aquareader, Mangaplaza
- **Frontend:** Interactive SPA with themes, favorites, history, reader settings
- **Caching:** SQLite cache for manga metadata
- **Themes:** 6 color themes (Dark, Light, Ocean, Forest, Sunset, Midnight)
- **Reader:** Vertical/horizontal scroll, fit modes, custom backgrounds

## Quick Start

```bash
cd manga_reader
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## Access Points

- **API:** http://localhost:8000/
- **Frontend App:** http://localhost:8000/app
- **API Docs:** http://localhost:8000/docs

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | API info |
| GET | `/app` | Frontend application |
| GET | `/sources` | List sources |
| GET | `/manga?q=...` | Search manga |
| GET | `/manga/{source}/{id}` | Manga details |
| GET | `/chapter/{source}/{id}` | Chapter pages |
| DELETE | `/cache` | Clear cache |

## Frontend Features

- **Home:** Trending & latest manga
- **Search:** With genre/status/sort filters
- **Manga Detail:** Cover, info, chapter list
- **Reader:** Page navigation, settings panel, fullscreen
- **Favorites:** LocalStorage persistence
- **History:** Reading tracking
- **Settings:** 6 themes, accent colors, reader preferences

## Project Structure

```
manga_reader/
├── main.py              # FastAPI app
├── config.py            # Configuration
├── cache.py             # SQLite cache
├── requirements.txt
├── README.md
├── sources/             # Backend sources
│   ├── base.py
│   ├── mangadex.py
│   ├── mangaclash.py
│   ├── aquareader.py
│   └── mangaplaza.py
├── utils/
│   └── helpers.py
└── static/              # Frontend
    ├── index.html
    ├── css/
    │   └── style.css
    └── js/
        └── app.js
```
