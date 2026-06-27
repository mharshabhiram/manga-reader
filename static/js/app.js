class MangaReaderApp {
    constructor() {
        this.API_BASE = window.location.origin;
        this.currentPage = 'home';
        this.currentManga = null;
        this.currentChapter = null;
        this.chapters = [];
        this.favorites = JSON.parse(localStorage.getItem('favorites') || '[]');
        this.history = JSON.parse(localStorage.getItem('history') || '[]');
        this.settings = JSON.parse(localStorage.getItem('settings') || '{}');
        this.source = 'all';
        this.init();
    }

    init() {
        this.bindEvents();
        this.applySettings();
        this.loadHomeData();
        setTimeout(() => {
            document.getElementById('loading-screen').classList.add('hidden');
            document.getElementById('app').classList.remove('hidden');
        }, 1500);
    }

    bindEvents() {
        // Sidebar navigation
        document.querySelectorAll('.nav-section li').forEach(item => {
            item.addEventListener('click', () => {
                const page = item.dataset.page;
                if (page) this.navigate(page);
            });
        });

        // Sidebar toggle
        document.getElementById('sidebar-toggle').addEventListener('click', () => {
            document.getElementById('sidebar').classList.toggle('collapsed');
        });

        // Theme toggle
        document.getElementById('theme-toggle').addEventListener('click', () => {
            const body = document.body;
            const isDark = body.classList.contains('theme-dark');
            body.classList.remove('theme-dark', 'theme-light');
            body.classList.add(isDark ? 'theme-light' : 'theme-dark');
            const icon = document.querySelector('#theme-toggle i');
            icon.className = isDark ? 'fas fa-sun' : 'fas fa-moon';
        });

        // Source selector
        document.getElementById('source-select').addEventListener('change', (e) => {
            this.source = e.target.value;
            this.loadHomeData();
        });

        // Global search
        const searchInput = document.getElementById('global-search');
        let searchTimeout;
        searchInput.addEventListener('input', (e) => {
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(() => {
                if (e.target.value.length > 2) {
                    this.navigate('search');
                    this.performSearch(e.target.value);
                }
            }, 500);
        });

        searchInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && e.target.value.length > 0) {
                this.navigate('search');
                this.performSearch(e.target.value);
            }
        });

        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                if (!document.getElementById('image-modal').classList.contains('hidden')) {
                    this.closeModal();
                } else if (document.getElementById('page-reader').classList.contains('active')) {
                    this.exitReader();
                }
            }
        });
    }

    navigate(page) {
        // Update sidebar
        document.querySelectorAll('.nav-section li').forEach(li => {
            li.classList.remove('active');
            if (li.dataset.page === page) li.classList.add('active');
        });

        // Hide all pages
        document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));

        // Show target page
        const target = document.getElementById(`page-${page}`);
        if (target) {
            target.classList.add('active');
            this.currentPage = page;
        }

        // Page-specific logic
        if (page === 'favorites') this.loadFavorites();
        if (page === 'history') this.loadHistory();
        if (page === 'settings') this.loadSettings();
    }

    goBack() {
        this.navigate('home');
    }

    // API Methods
    async apiGet(endpoint) {
        try {
            const resp = await fetch(`${this.API_BASE}${endpoint}`);
            if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
            return await resp.json();
        } catch (err) {
            this.showToast('API Error: ' + err.message, 'error');
            throw err;
        }
    }

    async loadHomeData() {
        try {
            // Load trending/popular from MangaDex as default
            const data = await this.apiGet('/manga?limit=12');
            this.renderMangaGrid('trending-grid', data.results || []);
            this.renderMangaGrid('latest-grid', (data.results || []).slice(0, 8));
        } catch (err) {
            console.error('Failed to load home data:', err);
        }
    }

    async performSearch(query) {
        const grid = document.getElementById('search-results');
        grid.innerHTML = '<div class="loading-skeleton"><div class="skeleton-card"></div><div class="skeleton-card"></div><div class="skeleton-card"></div><div class="skeleton-card"></div></div>';

        try {
            const endpoint = this.source === 'all' 
                ? `/manga?q=${encodeURIComponent(query)}&limit=24`
                : `/manga?q=${encodeURIComponent(query)}&source=${this.source}&limit=24`;
            const data = await this.apiGet(endpoint);
            this.renderMangaGrid('search-results', data.results || []);
        } catch (err) {
            grid.innerHTML = '<div class="empty-state"><i class="fas fa-exclamation-circle"></i><h3>Search failed</h3><p>Please try again later</p></div>';
        }
    }

    async loadMangaDetail(source, mangaId) {
        this.navigate('manga-detail');

        // Reset detail view
        document.getElementById('detail-title').textContent = 'Loading...';
        document.getElementById('detail-description').textContent = 'Loading description...';
        document.getElementById('chapters-list').innerHTML = '<div class="loading-skeleton"><div class="skeleton-chapter"></div><div class="skeleton-chapter"></div><div class="skeleton-chapter"></div></div>';

        try {
            const data = await this.apiGet(`/manga/${source}/${mangaId}`);
            this.currentManga = { ...data, source, id: mangaId };
            this.chapters = data.chapters || [];

            // Update UI
            document.getElementById('detail-title').textContent = data.title || 'Unknown';
            document.getElementById('detail-cover').src = data.cover || '';
            document.getElementById('detail-source').textContent = source;
            document.getElementById('detail-chapters-count').textContent = (data.chapters || []).length;

            // Check favorite status
            const isFav = this.favorites.some(f => f.id === mangaId && f.source === source);
            const favBtn = document.getElementById('detail-fav-btn');
            favBtn.innerHTML = isFav ? '<i class="fas fa-heart"></i>' : '<i class="far fa-heart"></i>';
            favBtn.classList.toggle('active', isFav);

            // Render chapters
            this.renderChapters(data.chapters || []);

            // Add to history
            this.addToHistory({ id: mangaId, source, title: data.title, cover: data.cover });
        } catch (err) {
            document.getElementById('detail-title').textContent = 'Error loading manga';
        }
    }

    async loadChapter(source, chapterId, chapterNum) {
        this.currentChapter = { source, id: chapterId, number: chapterNum };

        // Show reader
        document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
        document.getElementById('page-reader').classList.add('active');

        document.getElementById('reader-manga-title').textContent = this.currentManga?.title || 'Manga';
        document.getElementById('reader-chapter-title').textContent = `Chapter ${chapterNum}`;

        const content = document.getElementById('reader-content');
        content.innerHTML = '<div class="reader-loading"><div class="spinner"></div><p>Loading chapter...</p></div>';

        try {
            const data = await this.apiGet(`/chapter/${source}/${chapterId}`);
            const images = data.images || [];

            content.innerHTML = '';
            images.forEach((img, idx) => {
                const imgEl = document.createElement('img');
                imgEl.src = img;
                imgEl.className = 'reader-page-image';
                imgEl.alt = `Page ${idx + 1}`;
                imgEl.loading = idx < 3 ? 'eager' : 'lazy';
                imgEl.addEventListener('click', () => this.openModal(img));
                content.appendChild(imgEl);
            });

            document.getElementById('total-pages').textContent = images.length;
            document.getElementById('current-page').textContent = '1';

            // Update nav buttons
            const currentIdx = this.chapters.findIndex(c => c.number === chapterNum);
            document.getElementById('prev-chapter').disabled = currentIdx <= 0;
            document.getElementById('next-chapter').disabled = currentIdx >= this.chapters.length - 1;
        } catch (err) {
            content.innerHTML = '<div class="reader-loading"><p>Failed to load chapter</p></div>';
        }
    }

    // Rendering
    renderMangaGrid(containerId, items) {
        const container = document.getElementById(containerId);
        if (!items || items.length === 0) {
            container.innerHTML = '<div class="empty-state"><i class="fas fa-inbox"></i><h3>No manga found</h3></div>';
            return;
        }

        container.innerHTML = items.map(item => {
            const isFav = this.favorites.some(f => f.id === item.id && f.source === item.source);
            return `
                <div class="manga-card" onclick="app.loadMangaDetail('${item.source}', '${item.id}')">
                    <div class="card-image">
                        <img src="${item.cover || 'https://via.placeholder.com/300x400/252540/6366f1?text=No+Cover'}" 
                             alt="${this.escapeHtml(item.title)}" loading="lazy">
                        <span class="card-badge">${item.source}</span>
                        <button class="card-favorite ${isFav ? 'active' : ''}" 
                                onclick="event.stopPropagation(); app.toggleFavoriteCard('${item.source}', '${item.id}', '${this.escapeHtml(item.title)}', '${item.cover}')">
                            <i class="${isFav ? 'fas' : 'far'} fa-heart"></i>
                        </button>
                    </div>
                    <div class="card-info">
                        <div class="card-title">${this.escapeHtml(item.title)}</div>
                        <div class="card-meta">
                            <span><i class="fas fa-book"></i> ${item.source}</span>
                        </div>
                    </div>
                </div>
            `;
        }).join('');
    }

    renderChapters(chapters) {
        const container = document.getElementById('chapters-list');
        if (!chapters || chapters.length === 0) {
            container.innerHTML = '<div class="empty-state"><p>No chapters available</p></div>';
            return;
        }

        container.innerHTML = chapters.map((ch, idx) => {
            const read = this.isChapterRead(this.currentManga?.id, ch.number);
            return `
                <div class="chapter-item ${read ? 'read' : ''}" onclick="app.loadChapter('${this.currentManga.source}', '${ch.url.split('/').pop()}', '${ch.number}')">
                    <div class="chapter-number">${ch.number}</div>
                    <div class="chapter-info">
                        <div class="chapter-title">Chapter ${ch.number}</div>
                        <div class="chapter-date">${read ? 'Read' : 'Unread'}</div>
                    </div>
                    <div class="chapter-status">
                        ${!read ? '<div class="read-indicator"></div>' : '<i class="fas fa-check" style="color: var(--text-muted)"></i>'}
                    </div>
                </div>
            `;
        }).join('');
    }

    // Favorites
    toggleFavorite() {
        if (!this.currentManga) return;
        const { source, id, title, cover } = this.currentManga;
        this.toggleFavoriteCard(source, id, title, cover);
    }

    toggleFavoriteCard(source, id, title, cover) {
        const idx = this.favorites.findIndex(f => f.id === id && f.source === source);
        if (idx >= 0) {
            this.favorites.splice(idx, 1);
            this.showToast('Removed from favorites', 'info');
        } else {
            this.favorites.push({ id, source, title, cover, addedAt: Date.now() });
            this.showToast('Added to favorites', 'success');
        }
        localStorage.setItem('favorites', JSON.stringify(this.favorites));
        this.updateFavCount();

        // Update UI if on detail page
        const favBtn = document.getElementById('detail-fav-btn');
        if (favBtn) {
            const isFav = idx < 0; // toggled
            favBtn.innerHTML = isFav ? '<i class="fas fa-heart"></i>' : '<i class="far fa-heart"></i>';
            favBtn.classList.toggle('active', isFav);
        }
    }

    loadFavorites() {
        const grid = document.getElementById('favorites-grid');
        if (this.favorites.length === 0) {
            grid.innerHTML = '<div class="empty-state"><i class="fas fa-heart"></i><h3>No favorites yet</h3><p>Manga you favorite will appear here</p></div>';
            return;
        }
        this.renderMangaGrid('favorites-grid', this.favorites);
    }

    updateFavCount() {
        document.getElementById('fav-count').textContent = this.favorites.length;
    }

    // History
    addToHistory(manga) {
        this.history = this.history.filter(h => !(h.id === manga.id && h.source === manga.source));
        this.history.unshift({ ...manga, readAt: Date.now() });
        if (this.history.length > 50) this.history = this.history.slice(0, 50);
        localStorage.setItem('history', JSON.stringify(this.history));
    }

    isChapterRead(mangaId, chapterNum) {
        const key = `read_${mangaId}`;
        const read = JSON.parse(localStorage.getItem(key) || '[]');
        return read.includes(chapterNum);
    }

    markChapterRead(mangaId, chapterNum) {
        const key = `read_${mangaId}`;
        const read = JSON.parse(localStorage.getItem(key) || '[]');
        if (!read.includes(chapterNum)) {
            read.push(chapterNum);
            localStorage.setItem(key, JSON.stringify(read));
        }
    }

    loadHistory() {
        const container = document.getElementById('history-list');
        if (this.history.length === 0) {
            container.innerHTML = '<div class="empty-state"><i class="fas fa-history"></i><h3>No history yet</h3><p>Start reading manga to see your history</p></div>';
            return;
        }

        container.innerHTML = this.history.map(h => `
            <div class="history-item" onclick="app.loadMangaDetail('${h.source}', '${h.id}')">
                <img src="${h.cover || 'https://via.placeholder.com/60x80'}" class="history-thumb" alt="">
                <div class="history-info">
                    <h4>${this.escapeHtml(h.title)}</h4>
                    <p>${h.source} • ${new Date(h.readAt).toLocaleDateString()}</p>
                </div>
                <div class="history-time">${this.timeAgo(h.readAt)}</div>
            </div>
        `).join('');
    }

    // Reader
    readFirstChapter() {
        if (!this.currentManga || !this.chapters.length) return;
        const first = this.chapters[0];
        const chId = first.url.split('/').pop();
        this.loadChapter(this.currentManga.source, chId, first.number);
    }

    prevChapter() {
        if (!this.currentChapter || !this.chapters.length) return;
        const idx = this.chapters.findIndex(c => c.number === this.currentChapter.number);
        if (idx > 0) {
            const prev = this.chapters[idx - 1];
            this.loadChapter(this.currentManga.source, prev.url.split('/').pop(), prev.number);
        }
    }

    nextChapter() {
        if (!this.currentChapter || !this.chapters.length) return;
        const idx = this.chapters.findIndex(c => c.number === this.currentChapter.number);
        if (idx < this.chapters.length - 1) {
            const next = this.chapters[idx + 1];
            this.loadChapter(this.currentManga.source, next.url.split('/').pop(), next.number);
        }
    }

    exitReader() {
        document.getElementById('page-reader').classList.remove('active');
        this.navigate('manga-detail');
    }

    toggleReaderSettings() {
        document.getElementById('reader-settings').classList.toggle('hidden');
    }

    toggleFullscreen() {
        if (!document.fullscreenElement) {
            document.documentElement.requestFullscreen();
        } else {
            document.exitFullscreen();
        }
    }

    // Settings
    loadSettings() {
        const theme = this.settings.theme || 'theme-dark';
        document.getElementById('theme-select').value = theme;

        const accent = this.settings.accent || '#6366f1';
        document.querySelectorAll('.accent-btn').forEach(btn => {
            btn.classList.toggle('active', btn.dataset.accent === accent);
        });
    }

    changeTheme(theme) {
        document.body.className = theme;
        this.settings.theme = theme;
        this.saveSettings();
        this.showToast('Theme updated', 'success');
    }

    changeAccent(btn) {
        const color = btn.dataset.accent;
        document.documentElement.style.setProperty('--accent', color);
        document.querySelectorAll('.accent-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        this.settings.accent = color;
        this.saveSettings();
    }

    saveSetting(key, value) {
        this.settings[key] = value;
        this.saveSettings();
    }

    saveSettings() {
        localStorage.setItem('settings', JSON.stringify(this.settings));
    }

    applySettings() {
        if (this.settings.theme) {
            document.body.className = this.settings.theme;
        }
        if (this.settings.accent) {
            document.documentElement.style.setProperty('--accent', this.settings.accent);
        }
    }

    clearCache() {
        localStorage.removeItem('favorites');
        localStorage.removeItem('history');
        this.favorites = [];
        this.history = [];
        this.updateFavCount();
        this.showToast('Cache cleared', 'success');
    }

    exportData() {
        const data = {
            favorites: this.favorites,
            history: this.history,
            settings: this.settings,
            exportedAt: new Date().toISOString()
        };
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'manga-reader-data.json';
        a.click();
        URL.revokeObjectURL(url);
        this.showToast('Data exported', 'success');
    }

    // Utilities
    showToast(message, type = 'info') {
        const container = document.getElementById('toast-container');
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        toast.innerHTML = `
            <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-circle' : 'info-circle'}"></i>
            <span>${message}</span>
        `;
        container.appendChild(toast);
        setTimeout(() => toast.remove(), 3000);
    }

    openModal(imgSrc) {
        document.getElementById('modal-image').src = imgSrc;
        document.getElementById('image-modal').classList.remove('hidden');
    }

    closeModal() {
        document.getElementById('image-modal').classList.add('hidden');
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    timeAgo(timestamp) {
        const seconds = Math.floor((Date.now() - timestamp) / 1000);
        if (seconds < 60) return 'Just now';
        const minutes = Math.floor(seconds / 60);
        if (minutes < 60) return `${minutes}m ago`;
        const hours = Math.floor(minutes / 60);
        if (hours < 24) return `${hours}h ago`;
        const days = Math.floor(hours / 24);
        if (days < 30) return `${days}d ago`;
        return new Date(timestamp).toLocaleDateString();
    }

    toggleChapterOrder() {
        this.chapters.reverse();
        this.renderChapters(this.chapters);
    }

    markAllRead() {
        if (!this.currentManga) return;
        const key = `read_${this.currentManga.id}`;
        const nums = this.chapters.map(c => c.number);
        localStorage.setItem(key, JSON.stringify(nums));
        this.renderChapters(this.chapters);
        this.showToast('All chapters marked as read', 'success');
    }
}

// Initialize
const app = new MangaReaderApp();
