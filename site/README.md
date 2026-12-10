# Site tracker

`analytics.js` is a small, cookieless tracker for a personal site or portfolio. It records where visitors came from, how far they scroll, which sections they reach and for how long, and what they click (work samples, CV, contact, outbound links). `hub/tools/traffic.py` turns the events into a report, and the `portfolio-traffic` skill tells you what to change.

## Add it to your site

1. Copy `analytics.js` to your site and load it on every page: `<script src="/analytics.js" defer></script>`.
2. Give each part of the page its own `<section id="...">` (e.g. `hero`, `about`, `work`, `contact`). Section ids are what the retention curve shows, in page order.
3. Optional labels: add `data-work` to a work sample's container (or use the classes `project-card`, `portfolio-item`, `case-study`), and `data-track="Name"` to anything you want counted by name.
4. Open your site once on each of your own devices with `?notrack=1` (e.g. `https://example.com/?notrack=1`). That device stops sending events; `?notrack=0` undoes it. This is the only thing the tracker ever stores, and only on devices where you do this.
5. Pick a backend below and set `ENDPOINT` at the top of `analytics.js` if it isn't `/api/track`.

Events are small JSON objects: `{t, e, m, sid, page, ...}` where `e` is `pageview`, `scroll`, `section`, `work-item`, `cv`, `contact`, `outbound`, `nav`, `click` or `visit-end`.

## Backend (a): serverless function + Upstash Redis

For sites on Vercel (or any host running Node serverless functions with the same `req`/`res` shape):

1. Copy `api/track.js` to your project's `api/` folder.
2. Create a free Upstash Redis database and set these environment variables on the host: `UPSTASH_REDIS_REST_URL`, `UPSTASH_REDIS_REST_TOKEN` (Vercel's KV integration names `KV_REST_API_URL` / `KV_REST_API_TOKEN` also work). Optional: `TRACK_LIST` (default `events`), `TRACK_MAX` (default 50000 events kept).
3. Deploy. The function drops bots and floods (80 events a minute per address), adds the time, a coarse country and city from the host's edge headers, device, OS, browser and traffic source, and appends each event to the list. It stores no IP addresses.

Read the events into a report (use a read-only token if your provider offers one):

```sh
export TRAFFIC_TOKEN=<your Upstash REST token>
python3 tools/traffic.py "$UPSTASH_REDIS_REST_URL/lrange/events/0/-1"
```

On other hosts, adapt the handler's signature (for example Netlify Functions return a `Response`) and the geo header names (Cloudflare sends `cf-ipcountry`).

## Backend (b): any endpoint that writes JSON lines

Anything that accepts a POST and appends the body as one line to a file works: a small server you already run, a form backend, a cloud function writing to storage. Add a timestamp `t` (ISO date-time) if your endpoint can; without coarse `city`, `device`, `os` and `source` fields the report has less to say, but it still runs (it derives the source from the referrer). Then:

```sh
python3 tools/traffic.py /path/to/events.jsonl
```

## Privacy notice (adapt and add to your site)

> This site counts visits with a small first-party script. It uses no cookies and stores nothing on your device. It records the page, the referring site, rough location (country and city), device type, how far the page was scrolled and which links were clicked. It does not record IP addresses or anything that identifies you, and the data is never sold or shared.

Check the rules where you and your visitors live; some places require more than this.
