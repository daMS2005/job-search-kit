// Cookieless analytics for a personal site. Add before </body>:
//   <script src="/analytics.js" defer></script>
// Sends small JSON events to ENDPOINT. Visitors get no cookies and no local storage: the session id
// lives in memory for the life of the tab. Opt-out for your own devices: open any page once with
// ?notrack=1 (stores a single "notrack" flag on that device only; ?notrack=0 removes it).
// Label anything you want counted by name with data-track="Label" (e.g. a portfolio card or CV link).
(function () {
  const ENDPOINT = '/api/track';
  const params = new URLSearchParams(location.search);
  try {
    if (params.get('notrack') === '1') localStorage.setItem('notrack', '1');
    if (params.get('notrack') === '0') localStorage.removeItem('notrack');
    if (localStorage.getItem('notrack')) { window.track = function () {}; return; }
  } catch (err) { /* storage blocked: keep tracking */ }

  const sid = Math.random().toString(36).slice(2, 10) + Date.now().toString(36).slice(-4);
  const start = Date.now();
  const page = location.pathname;

  function send(e, m, extra) {
    try {
      const body = JSON.stringify(Object.assign({ e, m, sid, page }, extra || {}));
      if (navigator.sendBeacon) navigator.sendBeacon(ENDPOINT, new Blob([body], { type: 'application/json' }));
      else fetch(ENDPOINT, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body, keepalive: true });
    } catch (err) { /* analytics must never break the page */ }
  }
  window.track = send;

  // visit start: where they came from and what they're on
  send('pageview', page, {
    ref: document.referrer || '',
    utm: params.get('utm_source') || params.get('ref') || '',
    campaign: params.get('utm_campaign') || '',
    vw: innerWidth, vh: innerHeight, sw: screen.width,
    touch: (navigator.maxTouchPoints || 0) > 0,
    lang: navigator.language || '',
    tz: Intl.DateTimeFormat().resolvedOptions().timeZone || '',
  });

  // scroll depth: 25 / 50 / 75 / 100
  const hit = new Set();
  addEventListener('scroll', () => {
    const h = document.documentElement.scrollHeight - innerHeight;
    const pct = h > 0 ? Math.min(100, Math.round((scrollY / h) * 100)) : 100;
    for (const mark of [25, 50, 75, 100]) if (pct >= mark && !hit.has(mark)) { hit.add(mark); send('scroll', String(mark)); }
  }, { passive: true });

  // section reach and dwell: every <section id="..."> in page order (i = its position)
  const sections = [...document.querySelectorAll('section[id]')];
  const dwell = {};
  let current = null, entered = Date.now();
  const leave = () => { if (current) dwell[current] = (dwell[current] || 0) + Math.round((Date.now() - entered) / 1000); };
  if ('IntersectionObserver' in window) {
    const io = new IntersectionObserver((entries) => {
      for (const en of entries) {
        if (en.isIntersecting && en.target.id !== current) {
          leave();
          current = en.target.id; entered = Date.now();
          send('section', current, { i: sections.indexOf(en.target) });
        }
      }
    }, { threshold: [0.4] });
    sections.forEach((s) => io.observe(s));
  }

  // labelled clicks: work items, CV, contact, outbound links, in-page navigation
  document.addEventListener('click', (ev) => {
    const el = ev.target.closest('[data-track], a, button, summary');
    if (!el) return;
    const href = el.getAttribute('href') || '';
    const heading = el.querySelector && el.querySelector('h2, h3, h4');
    const label = (el.dataset.track || (heading && heading.textContent) || el.getAttribute('aria-label') || el.textContent || href)
      .replace(/\s+/g, ' ').trim().slice(0, 60);
    let e = 'click';
    if (el.closest('[data-work], .project-card, .portfolio-item, .case-study')) e = 'work-item';
    else if (/(cv|resume)[^/]*\.pdf$/i.test(href) || /\b(cv|resume)\b/i.test(label)) e = 'cv';
    else if (/^(mailto|tel):/.test(href) || /contact/i.test(href)) e = 'contact';
    else if (/^https?:/.test(href) && !href.includes(location.host)) e = 'outbound';
    else if (href.startsWith('#')) e = 'nav';
    send(e, href.slice(0, 100), { label });
  }, { capture: true, passive: true });

  // visit end: total seconds and seconds per section
  let done = false;
  function finish() {
    if (done) return;
    done = true; leave();
    send('visit-end', String(Math.round((Date.now() - start) / 1000)), { dwell });
  }
  addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden') finish(); });
  addEventListener('pagehide', finish);
})();
