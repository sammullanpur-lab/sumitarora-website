# IT Insights — Technology Intelligence Hub

Personal professional site for Sumit Arora (sumitarora.ca): enterprise
infrastructure, cybersecurity, Microsoft cloud and identity, virtualization,
IT leadership, and healthcare IT.

## Structure

- `index.html` — homepage (profile, expertise, project proof, latest insights,
  Technology Intelligence, contact form).
- `insights/` — generated Original Insights archive and one page per article
  at `/insights/<article-id>/`.
- `pulse/` — generated The Pulse weekly IT brief: landing page at `/pulse/`
  (latest issue) and one page per issue at `/pulse/<issue-id>/`.
- `news.html` — Technology Intelligence briefing with topic filters.
- `content/articles.json` — **single source of truth for articles.**
- `content/newsletter.json` — **single source of truth for The Pulse issues**
  (theme, sections, why-it-matters/do-this callouts, sources).
- `content/news.json` — scheduled snapshot of official-source headlines.
- `content/site.json` — LinkedIn URL and contact email.
- `scripts/build_site.py` — generates article pages, archive, The Pulse
  pages, `sitemap.xml`, `feed.xml` (RSS), and `robots.txt` from
  `content/articles.json` and `content/newsletter.json`.
- `scripts/update_news.py` — optional scheduled headline updater (GitHub
  Actions workflow in `.github/workflows/update-news.yml`).
- `404.html`, `thanks/` — custom not-found and contact-form thank-you pages.
- `_headers`, `_redirects`, and the repository-root `netlify.toml` — security
  and cache headers, redirects, and Netlify build settings.

## Publishing The Pulse (weekly format since 2026-12-26)

The weekly format is The Pulse newsletter, replacing the standalone weekly
blog article. The Insights archive and existing articles remain.

1. Add the new issue to `content/newsletter.json` (newest first) with `id`
   (lowercase slug, e.g. `issue-2`), `number`, `date`, `week_label`,
   `reading_time`, `theme`, `theme_intro`, `excerpt`, and `sections`
   (each with `kicker`, `title`, `body` paragraphs, and optional
   `why_it_matters`, `do_this`, and `source`).
2. Commit to `main` with `[skip netlify]` in the commit message so the issue
   rides the next automated industry-news deploy and uses no extra Netlify
   deploy credit. Netlify runs `scripts/build_site.py`, which refreshes
   `/pulse/`, creates `/pulse/<issue-id>/`, and updates the sitemap and RSS.
3. There is no email signup backend yet; do not add a subscribe form that
   implies one. Link readers to LinkedIn or the contact form instead.

## Publishing a new article

1. Add the article to `content/articles.json` (newest first) with `id`
   (lowercase slug), `title`, `category`, `date` (`YYYY-MM-DD`), `icon`,
   `excerpt`, and `body` (plain paragraphs separated by blank lines).
2. Commit to `main`. Netlify runs `scripts/build_site.py`, which creates
   `/insights/<id>/` and refreshes the archive, sitemap, and RSS feed.
3. Generated outputs are also committed so the site works even if Netlify
   dashboard settings differ. To refresh them locally before committing:

   ```sh
   python3 scripts/build_site.py
   ```

   The build is deterministic: unchanged input produces unchanged output.

## Local preview

```sh
python3 scripts/build_site.py
python3 -m http.server 8000
```

Then open <http://localhost:8000/>. A local server is required because pages
fetch JSON; `file://` URLs will not load articles or headlines. The contact
form only submits on Netlify — locally it has no backend.

## Netlify notes

- Root `netlify.toml` sets the build command
  (`python3 it-insights-intelligence-hub/scripts/build_site.py`) and publish
  directory (`it-insights-intelligence-hub`). If the dashboard uses different
  settings, align them with the file; committed generated pages keep the site
  functional either way.
- Contact form: static Netlify Forms markup (`data-netlify="true"`, honeypot
  field, `/thanks/` success page). Form detection must be enabled once in the
  Netlify UI (Forms → Enable form detection), then redeploy. Configure
  submission notifications in the Netlify UI so messages reach email.
- Headers: security and cache headers are defined in both `_headers` (publish
  directory) and `netlify.toml`. Keep the two in sync. The CSP allows Google
  Fonts and the client-side CISA KEV fetch from `raw.githubusercontent.com`.
- Caching: HTML and `/assets/*` revalidate (`no-cache` / `max-age=0,
  must-revalidate`) because asset filenames are stable. CSS/JS references
  carry content-hash `?v=` versions — generated pages get them from
  `scripts/build_site.py`; if you edit a CSS/JS file referenced by the static
  pages (`index.html`, `news.html`, `404.html`, `thanks/index.html`), update
  its `?v=` hash there too (first 10 chars of the file's SHA-256). Long
  fresh-cache lifetimes on `/assets/*` previously paired new HTML with stale
  CSS/JS on the deploy preview.
- The former `editor.html` is no longer deployed; `/editor.html` and
  `/editor` return the custom 404. Edit articles in `content/articles.json`.

## Technology Intelligence

- Headlines come from `content/news.json`, refreshed by the scheduled GitHub
  Actions workflow from official public feeds. Items link to publishers with
  attribution and dates; automated items are not original reporting or
  endorsements. If updates fail, the last successful snapshot remains.
- CISA Known Exploited Vulnerabilities entries are fetched live in the browser
  from the official CISA dataset, with a fallback link if unavailable.

## Decisions still needed

These were intentionally left out rather than invented:

- Primary site goal (consulting, employment, speaking, networking) and any
  location/service area or availability statement.
- Certifications, testimonials/recommendations, and a professional headshot.
- Analytics (for example privacy-conscious analytics or GA4) and Google
  Search Console / Bing Webmaster Tools verification.
- A PNG social-share image (currently a branded SVG; some platforms prefer
  PNG for Open Graph previews).
