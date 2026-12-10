// Serverless endpoint for site/analytics.js (Vercel: put it at api/track.js).
// Drops bots and floods, adds a timestamp, coarse geo from edge headers, device and traffic source,
// then appends the event as one JSON line to an Upstash Redis list. No IP address is stored.
// Env vars: UPSTASH_REDIS_REST_URL, UPSTASH_REDIS_REST_TOKEN (Vercel's KV integration names
// KV_REST_API_URL / KV_REST_API_TOKEN also work). Optional: TRACK_LIST (default "events"),
// TRACK_MAX (events kept, default 50000).
// Read the events back with hub/tools/traffic.py (see site/README.md).

function creds() {
  const e = process.env;
  return {
    url: e.UPSTASH_REDIS_REST_URL || e.KV_REST_API_URL || '',
    token: e.UPSTASH_REDIS_REST_TOKEN || e.KV_REST_API_TOKEN || '',
  };
}

const recent = globalThis.__track_rl || (globalThis.__track_rl = new Map());
const BOT = /bot|crawler|spider|crawling|preview|facebookexternalhit|slackbot|discordbot|whatsapp|headless|lighthouse/i;

function ua(s) {
  s = String(s || '');
  const os = /iPhone|iPad|iPod/.test(s) ? 'iOS' : /Android/.test(s) ? 'Android' : /Mac OS X/.test(s) ? 'macOS'
    : /Windows/.test(s) ? 'Windows' : /Linux/.test(s) ? 'Linux' : 'Other';
  const browser = /Edg\//.test(s) ? 'Edge' : /OPR\//.test(s) ? 'Opera' : /Chrome\//.test(s) ? 'Chrome'
    : /Firefox\//.test(s) ? 'Firefox' : /Safari\//.test(s) ? 'Safari' : 'Other';
  return { os, browser, bot: BOT.test(s) };
}

function source(ref, utm) {
  if (utm) return String(utm).slice(0, 40).toLowerCase();
  if (!ref) return 'direct';
  try {
    const h = new URL(ref).hostname.replace(/^www\./, '');
    if (/google\./.test(h)) return 'google';
    if (/linkedin\.|lnkd\.in/.test(h)) return 'linkedin';
    if (/github\./.test(h)) return 'github';
    if (/mail\.|outlook\./.test(h)) return 'email';
    return h.slice(0, 40);
  } catch { return 'direct'; }
}

export default async function handler(req, res) {
  if (req.method !== 'POST') return res.status(405).end();

  // at most 80 events a minute per address (per warm instance); floods are dropped silently
  const ip = String(req.headers['x-forwarded-for'] || 'unknown').split(',')[0].trim();
  const now = Date.now();
  const times = (recent.get(ip) || []).filter((t) => now - t < 60_000);
  if (times.length >= 80) return res.status(204).end();
  recent.set(ip, [...times, now]);
  if (recent.size > 5000) recent.clear();

  const b = typeof req.body === 'string' ? JSON.parse(req.body || '{}') : (req.body || {});
  if (typeof b.e !== 'string' || !b.e || typeof b.sid !== 'string') return res.status(400).end();
  const agent = ua(req.headers['user-agent']);
  if (agent.bot) return res.status(204).end();

  let city = '';
  try { city = decodeURIComponent(req.headers['x-vercel-ip-city'] || ''); } catch { /* bad header */ }
  const ev = {
    t: new Date(now).toISOString(),
    e: b.e.slice(0, 40), m: String(b.m ?? '').slice(0, 100), sid: b.sid.slice(0, 20), page: String(b.page || '').slice(0, 80),
    country: req.headers['x-vercel-ip-country'] || req.headers['cf-ipcountry'] || '', city,
    os: agent.os, browser: agent.browser,
  };
  if (b.e === 'pageview') {
    Object.assign(ev, {
      source: source(b.ref, b.utm), ref: String(b.ref || '').slice(0, 120), campaign: String(b.campaign || '').slice(0, 40),
      device: b.touch ? (Number(b.vw) < 768 ? 'mobile' : 'tablet') : 'desktop',
      vw: Number(b.vw) || 0, lang: String(b.lang || '').slice(0, 12), tz: String(b.tz || '').slice(0, 40),
    });
  }
  if (typeof b.label === 'string') ev.label = b.label.slice(0, 60);
  if (Number.isInteger(b.i)) ev.i = b.i;
  if (b.dwell && typeof b.dwell === 'object') {
    ev.dwell = Object.fromEntries(Object.entries(b.dwell).slice(0, 30).map(([k, v]) => [String(k).slice(0, 40), Math.min(1800, Math.max(0, Number(v) || 0))]));
  }

  const { url, token } = creds();
  if (!url || !token) return res.status(204).end();
  const list = process.env.TRACK_LIST || 'events';
  const max = Number(process.env.TRACK_MAX || 50000);
  try {
    await fetch(`${url}/pipeline`, {
      method: 'POST',
      headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
      body: JSON.stringify([['RPUSH', list, JSON.stringify(ev)], ['LTRIM', list, String(-max), '-1']]),
    });
  } catch (err) { /* analytics never blocks */ }
  return res.status(204).end();
}
