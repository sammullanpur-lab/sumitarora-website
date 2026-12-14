(() => {
  'use strict';
  const search = document.querySelector('#article-search');
  const buttons = [...document.querySelectorAll('[data-filter]')];
  const cards = [...document.querySelectorAll('.archive-card')];
  const count = document.querySelector('#archive-count');
  const empty = document.querySelector('#archive-empty');
  let category = 'All';

  function apply() {
    const query = (search?.value || '').trim().toLowerCase();
    let visible = 0;
    cards.forEach((card) => {
      const matchesCategory = category === 'All' || card.dataset.category === category;
      const matchesSearch = !query || (card.dataset.search || '').includes(query);
      const show = matchesCategory && matchesSearch;
      card.hidden = !show;
      card.classList.toggle('is-hidden', !show);
      // Inline display as a belt-and-suspenders measure: filtering must
      // work even if a stale cached stylesheet lacks the [hidden] rule
      // (the card's display:flex would otherwise override it).
      card.style.display = show ? '' : 'none';
      if (show) visible += 1;
    });
    if (count) count.textContent = `Showing ${visible} article${visible === 1 ? '' : 's'}`;
    if (empty) {
      empty.hidden = visible !== 0;
      empty.style.display = visible === 0 ? '' : 'none';
    }
  }

  buttons.forEach((button) => button.addEventListener('click', () => {
    category = button.dataset.filter;
    buttons.forEach((b) => {
      const active = b === button;
      b.classList.toggle('active', active);
      b.setAttribute('aria-pressed', String(active));
    });
    apply();
  }));
  search?.addEventListener('input', apply);
  const params = new URLSearchParams(window.location.search);
  const requestedCategory = params.get('category');
  const requestedQuery = params.get('q');
  if (requestedQuery && search) search.value = requestedQuery;
  const initial = buttons.find((b) => b.dataset.filter === requestedCategory);
  if (initial) initial.click(); else apply();
})();
