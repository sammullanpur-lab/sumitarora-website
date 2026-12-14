(() => {
  'use strict';
  const grid = document.querySelector('#article-grid');
  const esc = (value) => String(value ?? '').replace(/[&<>"']/g, (c) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  }[c]));
  const humanDate = (value) => {
    const parsed = new Date(`${value}T12:00:00`);
    return Number.isNaN(parsed.getTime())
      ? value
      : parsed.toLocaleDateString('en-CA', { year: 'numeric', month: 'long', day: 'numeric' });
  };
  const readingMinutes = (body) => Math.max(1, Math.ceil(String(body || '').split(/\s+/).filter(Boolean).length / 200));

  async function init() {
    if (!grid) return;
    try {
      const response = await fetch('content/articles.json');
      if (!response.ok) throw new Error('Articles unavailable');
      const articles = await response.json();
      const latest = [...articles]
        .sort((a, b) => String(b.date).localeCompare(String(a.date)))
        .slice(0, 3);
      grid.innerHTML = latest.map((a) => `
        <article class="article-card">
          <div class="article-visual" aria-hidden="true">${esc(a.icon || '✦')}</div>
          <div class="article-body">
            <span class="article-meta">${esc(a.category).toUpperCase()} · ${esc(humanDate(a.date)).toUpperCase()}</span>
            <h3><a href="/insights/${esc(a.id)}/">${esc(a.title)}</a></h3>
            <p>${esc(a.excerpt)}</p>
            <p class="meta-line">By Sumit Arora · ${readingMinutes(a.body)} min read</p>
            <a class="read-btn" href="/insights/${esc(a.id)}/">Read article →</a>
          </div>
        </article>`).join('');
    } catch {
      grid.innerHTML = '<p>Latest insights are available in the <a class="text-link" href="/insights/">insights archive</a>.</p>';
    }
  }
  init();
})();
