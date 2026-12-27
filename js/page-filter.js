// Search and topic filter for the long list pages (cases.html, blog.html).
// Markup: a [data-filter] form that names its list, with data-filter-item as the item selector.
// The form ships hidden, so a reader without JavaScript sees the whole list and no dead control.
(function (root) {
  // Lower case, accents and curly quotes folded, so "facebook" and "Levidow's" match as typed.
  function norm(s) {
    return String(s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[\u2018\u2019]/g, "'").replace(/\s+/g, ' ').trim();
  }
  // Every word typed must appear somewhere in the item.
  function matches(haystack, query) {
    var words = norm(query).split(' ').filter(Boolean);
    return words.every(function (w) { return haystack.indexOf(w) !== -1; });
  }
  if (typeof module !== 'undefined' && module.exports) { module.exports = { norm: norm, matches: matches }; return; }

  document.querySelectorAll('form[data-filter]').forEach(function (form) {
    var list = document.querySelector(form.dataset.filter);
    if (!list) return;
    var input = form.querySelector('input[type="search"]');
    var topic = form.querySelector('select');
    var status = form.querySelector('[role="status"]');
    var noun = form.dataset.filterNoun || 'results';
    var items = Array.prototype.map.call(list.querySelectorAll(form.dataset.filterItem), function (el) {
      return { el: el, text: norm(el.textContent + ' ' + (el.dataset.search || '')), topic: el.dataset.topic || '' };
    });
    // Headings of a grouped list hide when nothing under them matches.
    var groups = Array.prototype.map.call(list.querySelectorAll('[data-filter-group]'), function (el) {
      return { el: el, topic: el.dataset.filterGroup };
    });
    var extras = list.querySelectorAll('[data-filter-hide]');

    function apply() {
      var q = input ? input.value : '', t = topic ? topic.value : '', shown = 0, live = {};
      items.forEach(function (i) {
        var ok = (!t || i.topic === t) && matches(i.text, q);
        i.el.hidden = !ok;
        if (ok) { shown++; live[i.topic] = true; }
      });
      groups.forEach(function (g) { g.el.hidden = !live[g.topic]; });
      var on = Boolean(q.trim() || t);
      extras.forEach(function (e) { e.hidden = on; });
      status.textContent = !on ? '' : shown ? 'Showing ' + shown + ' of ' + items.length + ' ' + noun + '.'
        : 'Nothing matches. Try another word' + (topic ? ' or choose all topics.' : '.');
    }
    form.addEventListener('submit', function (e) { e.preventDefault(); });
    form.addEventListener('input', apply);
    form.addEventListener('change', apply);
    form.hidden = false;
    apply(); // a browser that restores the typed word on Back also gets the filtered list
  });
})(this);
