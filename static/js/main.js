(function () {
  var d = document, root = d.documentElement;

  // theme toggle
  var tt = d.getElementById('theme-toggle');
  if (tt) tt.addEventListener('click', function () {
    var dark = root.dataset.theme ? root.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
    root.dataset.theme = dark ? 'light' : 'dark';
    try { localStorage.setItem('theme', root.dataset.theme); } catch (e) {}
  });

  // mobile nav
  var burger = d.getElementById('nav-burger'), links = d.getElementById('nav-links');
  if (burger && links) burger.addEventListener('click', function () {
    var open = links.classList.toggle('open');
    burger.setAttribute('aria-expanded', open);
  });

  // reveal on scroll
  var els = d.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window && els.length) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
    }, { rootMargin: '0px 0px -8% 0px' });
    els.forEach(function (el, i) { el.style.transitionDelay = Math.min(i % 6, 5) * 60 + 'ms'; io.observe(el); });
  } else { els.forEach(function (el) { el.classList.add('in'); }); }

  // paper filters
  var filters = d.getElementById('filters'), pubs = d.getElementById('pubs');
  if (filters && pubs) {
    var state = { theme: new Set(), skill: new Set(), role: new Set() };
    var params = new URLSearchParams(location.search);
    ['theme', 'skill', 'role'].forEach(function (k) {
      (params.get(k) || '').split(',').filter(Boolean).forEach(function (v) { state[k].add(v); });
    });
    var items = Array.prototype.slice.call(pubs.querySelectorAll('.pub'));
    var count = d.getElementById('f-count'), clear = d.getElementById('f-clear');
    function has(set, val) { return set.size === 0 || val.split(' ').some(function (x) { return set.has(x); }); }
    function apply() {
      var n = 0;
      items.forEach(function (li) {
        var ok = has(state.theme, li.dataset.theme) && has(state.skill, li.dataset.skills);
        if (ok && state.role.size) {
          ok = (state.role.has('lead') && li.dataset.lead === '1') || (state.role.has('first') && li.dataset.first === '1');
        }
        li.classList.toggle('hide', !ok); if (ok) n++;
      });
      filters.querySelectorAll('button.chip[data-f]').forEach(function (b) { b.classList.toggle('on', state[b.dataset.f].has(b.dataset.v)); });
      var any = state.theme.size || state.skill.size || state.role.size;
      if (count) count.textContent = any ? n + ' of ' + items.length + ' papers' : items.length + ' papers';
      if (clear) clear.hidden = !any;
      var q = new URLSearchParams();
      ['theme', 'skill', 'role'].forEach(function (k) { if (state[k].size) q.set(k, Array.from(state[k]).join(',')); });
      var qs = q.toString();
      history.replaceState(null, '', location.pathname + (qs ? '?' + qs : ''));
    }
    filters.addEventListener('click', function (e) {
      var b = e.target.closest('button.chip[data-f]');
      if (b) { var s = state[b.dataset.f]; s.has(b.dataset.v) ? s.delete(b.dataset.v) : s.add(b.dataset.v); apply(); }
      if (e.target.closest('#f-clear')) { state.theme.clear(); state.skill.clear(); state.role.clear(); apply(); }
    });
    apply();
    if (params.toString()) filters.scrollIntoView({ block: 'start' });
  }

  // wiki search
  var q = d.getElementById('wiki-q');
  if (q) q.addEventListener('input', function () {
    var v = q.value.trim().toLowerCase();
    d.querySelectorAll('#wiki-side a[data-t]').forEach(function (a) { a.classList.toggle('hide', v && a.dataset.t.indexOf(v) < 0); });
    d.querySelectorAll('#wiki-side details').forEach(function (det) { if (v) det.open = true; });
  });
})();
