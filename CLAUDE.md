# hengyiteah.com — maintenance guide for Claude Code

Personal homepage of Heng Yi Teah (sustainability scientist, life cycle systems analyst, consultant).
Static site, **Python standard library only** (no pip, no npm). Build: `python3 build.py` → `dist/`.
Preview: `python3 serve.py 8787` then open http://localhost:8787 (rebuilds on every page load).
Deploy: push to `main`; `.github/workflows/deploy.yml` builds and publishes to GitHub Pages.
Live at https://hyteah.github.io (public repository `hyteah/hyteah.github.io`). The domain hengyiteah.com is not
registered yet; once it is, set `base_url` and `cname` in `site.json`. Links are root-relative, so the site must stay at the root of its address.

The owner supervises but does not edit code. Keep changes small, preview them in the browser pane,
and describe what changed in plain words. Never commit `dist/`.

## Where things live

| What | File | Notes |
|---|---|---|
| Name, tagline, email, affiliations, social links, consulting offer, `base_url` | `site.json` | `links.*` are `null` until the owner supplies URLs; null links are hidden. Set `"cname": "domain"` to emit a CNAME file once the domain is connected. |
| Publications (62) | `data/publications.json` | One object per paper. `group`: `core` or `liu` (supporting collaborations, listed separately). `theme` (one of `data/themes.json` keys), `theme2` (extra themes), `skills` (keys of `data/skills.json`), `roles`, `credit`, `hook` (one-sentence plain-language result shown everywhere), `lead` (bool), `wiki` (key of a Sources page in `data/wiki.json` or null), `doi` (may be null), optional `link` (full-text URL) and `note` (short remark; exactly `Book chapter` marks a chapter). |
| Headline numbers and highlights | `data/meta.json` | `highlights[]` = the six "Selected results" cards on the home page (`id` refers to a publication `id`). Citation counts come from Crossref; update `cites` per paper and `cites_all`/`h_all`/`cites_date` here together. |
| Methods (11) and themes (6) | `data/skills.json`, `data/themes.json` | Colours, names, descriptions. The method × theme heatmap is computed from core papers. |
| Research wiki (84 pages) | `data/wiki.json` | `{key: {g: group, t: title, h: html}}`. Pages `index` and `log` are not published. The 20 `People` pages are held back until the owner has reviewed them: they live only on the owner's Mac in `private/wiki-people.json` (ignored by git); merge its `pages` back into `data/wiki.json` to publish them. Sources pages are not published as wiki pages; their content is embedded in the matching paper page instead. |
| Tools / apps | `content/tools.json` | `status`: `coming-soon` or `live`. Set `launch_url` (and optional `repo_url`) when live. `paper` = slug of the related paper. `cover`: `lab`, `soc` or `bio` (generated artwork) — a real screenshot can replace it later. |
| Columns | `content/writing.json` | `series` (the 毅论环境 column in Sin Chew Daily) + `items[]` with `date`, `title_zh`, `title` (English translation), `summary`, `url` (null → no link; add the sinchew.com.my URL when known), optional `coauthor`. Newspaper scans are NOT published (copyright). |
| Videos | `content/videos.json` | Either `youtube_id`, or `file` + `poster` in `static/video/` (H.264 MP4, keep under ~25 MB; optional `duration` "m:ss" and `paper` slug, which also shows the video on the paper page). Neither → entry hidden. With no visible video, the whole Videos section (page, menu, footer, home card) is hidden; it comes back by itself once one is added. Set `channel_url` when known. |
| About, CV, Work with me, Join me | `content/pages/*.md` | Front matter `title`, `description`. Minimal Markdown (headings, lists, bold, links). `{{email}}`, `{{n_all}}`, `{{n_liu}}`, `{{cites_all}}`, `{{h_all}}`, `{{cites_date}}` expand. The CV page gives no grant amounts, and leaves out confidential contracts and papers still under review. |
| Hero photo | `hero_photo` in `site.json`, file in `static/img/` | Landscape photo at the top of the home page with `alt` and `caption`. Takes the place of the portrait; remove the entry to go back to it. |
| Portrait | `static/img/portrait.jpg` | 4:5 ratio, ~1000px wide. Used when there is no `hero_photo`; absent → monogram placeholder. |
| Paper icons | `icons.py` | Flat 64×64 SVG icons keyed by name; each paper picks one via `icon` in `data/publications.json`. Preview all at `/icons/` (not indexed). Add a new icon by adding an entry; use the palette names in braces. |
| Styles, scripts | `static/css/style.css`, `static/js/main.js` | Design tokens at the top of the CSS. Light and dark themes. |

## Common tasks

**Add a paper.** Append to `data/publications.json` (copy a sibling as template, give a new unique `id`),
write a one-sentence `hook`, set `theme`/`skills`/`roles`/`lead`. If the owner provides notes, add a
Sources page to `data/wiki.json` with key `YYYY-firstauthor-shortslug` and set `wiki` to that key.
Update `data/meta.json` counts (`n_all`, `n_lead`, `n_first`) if applicable. Rebuild and check `/papers/`.

**Publish an app.** In `content/tools.json` set `status: "live"` and `launch_url`. Prefer Streamlit
Community Cloud or Hugging Face Spaces for hosted apps; light apps can be converted to stlite and served
from `static/`.

**Refresh citations.** Query Crossref `https://api.crossref.org/works/{doi}` → `is-referenced-by-count`
for each paper with a DOI, update `cites`, recompute `cites_all` and `h_all` in `data/meta.json`. Note the
retrieval date in the commit message.

**Change wording on the home page.** Hero text and the consulting offer are in `site.json`; section
titles and blurbs are in `build_home()` in `build.py`.

## Conventions

- URLs are directory style with trailing slash (`/papers/<slug>/`). Paper slugs are stable; do not rename.
- Every page gets `<title>`, meta description, canonical URL and, where applicable, JSON-LD
  (Person/WebSite on home, ScholarlyArticle on papers, SoftwareApplication on tools). `sitemap.xml` and
  `robots.txt` are generated.
- No external JS, no trackers. Fonts from Google Fonts only.
- The wiki is LLM-compiled; keep the disclaimer on wiki and paper-note pages.
- Commit messages: imperative, one line on what changed for the reader of the site.
