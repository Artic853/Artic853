# Handoff — the portfolio hub

Everything the hub needs is in `index.html`: one file, no build step, no dependencies.
This document covers the three things that need a human decision.

---

## 1. Filling in the demo URLs

Near the bottom of `index.html`, at the top of the `<script>`, there is one constant:

```js
var DEMOS = {
  finsight:  null,
  arbitrage: null,
  kdbtrade:  null,
  flashcart: null   // no free tier fits this stack; set only if self-hosted
};
```

Replace a `null` with the deployed origin — scheme and host, **no trailing slash, no path**:

```js
var DEMOS = {
  finsight:  "https://finsight-abc1.onrender.com",
  arbitrage: "https://arbitrage-demo.onrender.com",
  kdbtrade:  null,
  flashcart: null
};
```

What changes per entry:

- **Non-null** → that project's card grows a blue **Live demo** button pointing at the origin,
  and the hub asks that backend for its visitor count.
- **Still null** → the card keeps the dashed **Demo not yet deployed** chip. No dead link is
  ever rendered, and nothing has to be edited elsewhere.
- `flashcart` is a special case: its card has no "not yet deployed" chip, because the card
  already explains that the stack does not fit a free tier. Set the value only if you
  self-host it somewhere; the Live demo button then appears.

Anything that is not an `http(s)://…` string is ignored, so a half-finished edit degrades to
the "not deployed" state rather than breaking the page.

Nothing else in the file contains a URL that has to be kept in sync.

## 2. The visitor counter needs CORS on the demo backends

The badge in the header sums `unique_visitors` from `GET /api/usage` across every non-null
`DEMOS` entry. That is a cross-origin request — the hub is on `artic853.github.io`, the demos
are on their own hosts — so **each demo backend must allow the hub's origin** or the browser
will block the response. Until that is added, the badge simply stays hidden: no error, no
placeholder number.

For the FastAPI demos (`finsight`, `arbitrage`, `kdbtrade`), add this where the app is created:

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://artic853.github.io"],   # the hub; add more origins if it moves
    allow_methods=["GET"],                          # /api/usage is all the hub reads
    allow_headers=["*"],
)
```

For the FlashCart gateway (Spring Cloud Gateway), if you ever host it:

```yaml
spring:
  cloud:
    gateway:
      globalcors:
        cors-configurations:
          '[/api/usage]':
            allowedOrigins: "https://artic853.github.io"
            allowedMethods: GET
```

Notes:

- Only the **read** needs CORS. Each demo records its own visits same-origin from its own page;
  the hub never posts a visit, so hub views are not counted as demo visitors.
- Keep the allow-list to the hub origin. `allow_origins=["*"]` on an endpoint that writes would
  be worse than useless.
- If the hub moves (see §3), update this origin in every backend, or the badge goes quiet.
- Free Render instances sleep after ~15 minutes. The hub gives the fetch 6 seconds and then
  gives up, so a sleeping backend means the badge is hidden rather than the page hanging. That
  is deliberate: an unknown count is shown as nothing, never as `0`.

## 3. If you want the hub at the root domain

As it stands, `index.html` lives in the profile repo `Artic853` and the included workflow
publishes it to **`https://artic853.github.io/Artic853/`** — a *project* page. Moving the same
file into a new repo named exactly **`Artic853.github.io`** publishes it to
**`https://artic853.github.io/`** instead, which is the URL the demo headers already use for
their "All projects" link, and it is a nicer thing to put on a CV. The tradeoff: this repo is
also your profile repo, so its `README.md` is what renders on github.com/Artic853 and the
`intelligent-highway-ai/` project lives here — splitting the hub out means maintaining two
repositories, re-pointing the relative `intelligent-highway-ai/` link on the hub to its GitHub
URL (or copying the folder), and updating the CORS origin only if the origin actually changes
(it does not — `artic853.github.io` covers both). Both work; the split is worth it mainly if
you care about the shorter URL.

To do it: create `Artic853.github.io`, move `index.html`, `docs/hub.png` and
`.github/workflows/pages.yml` into it, fix the `intelligent-highway-ai/` link on the hub card,
and leave this repo's `README.md` (and its link to the hub) in place.

## 4. Turning Pages on for this repo

Settings → Pages → **Source: GitHub Actions**. Then merge `feat/portfolio` into `main`;
`.github/workflows/pages.yml` runs on any push that touches `index.html` or
`intelligent-highway-ai/`, and can also be run by hand from the Actions tab
(**Run workflow**). The workflow copies `index.html` plus `intelligent-highway-ai/` into the
published site, so the "Open the simulation" button on that card works.

## 5. Housekeeping worth doing

- `Financial-research-agent-with-rag-` on your account contains only a README and duplicates
  `finsight`. Archive or delete it — a visitor who lands there sees an empty repo. It is
  deliberately not listed on the hub.
- `docs/hub.png` is a screenshot of the hub in its current state. If you restyle the page,
  retake it, or drop it — nothing links to it except the repo itself.
- When a demo goes live, that repo's own README already has a "Live demo" section; add the URL
  there too so the repo and the hub agree.
