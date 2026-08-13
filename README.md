## Shreya Kumari

Backend systems and quantitative/financial infrastructure. BITS Pilani, Hyderabad campus.

I work on services that have to stay correct under concurrency — distributed transactions,
event-driven flows, caching and locking — and on the data side of that: tick storage,
backtests, and retrieval pipelines whose answers trace back to a source document.

Every number below was produced by code in the repository it belongs to, on hardware that is
named next to it. Where something is unmeasured, it says so instead of carrying a plausible
figure.

---

### Projects

| Repo | What it is | What it demonstrates | Headline (measured) |
|---|---|---|---|
| [**finsight**](https://github.com/Artic853/finsight) | RAG over financial filings + streaming anomaly detection, joined by an agent | Hybrid BM25/dense retrieval, an eval harness that grades it, citation-grounded answers, async stream processing | recall@5 **95.1%**, MRR **0.798** (61 queries / 54 docs); **122–131k ticks/s** through detection + storage on a 2-vCPU container |
| [**flashcart**](https://github.com/Artic853/flashcart) | 5-service e-commerce backend in Java 21 / Spring Boot 3 | Saga orchestration over Kafka, pessimistic locking, idempotent payments, cache-aside Redis, gateway rate limiting and request tracing | 10 concurrent reservations against 5 units of stock settle to exactly **5** successes (TestContainers, real PostgreSQL) |
| [**arbitrage**](https://github.com/Artic853/arbitrage) | Statistical arbitrage research pipeline | Cointegration pair selection, z-score mean reversion, a strict formation/trading split, walk-forward validation | Out-of-sample Sharpe **0.65** (5-pair portfolio, Jan 2025 – Jul 2026, 33 trades, 10 bps costs); walk-forward Sharpe **0.22** |
| [**kdbtrade**](https://github.com/Artic853/kdbtrade) | Tick database on kdb+/q with a Python bridge | Tick schema and ingestion, microstructure analytics in q (VWAP, OHLCV, realised vol, spread), date-partitioned persistence | pandas fallback ingests a 500,000-tick set in **0.29 s** (~240 MB RSS) on a 2-vCPU container |
| [**intelligent-highway-ai**](intelligent-highway-ai) | Layered highway-safety simulation (lives in this repo) | Sensor-fusion and tracking concepts, TTC risk state machine, explainable agent output, Gazebo world | Prototype — rule-based risk logic over synthetic traffic, not a certified controller |

Each of the first four has a browser demo built on a shared design system, a `Dockerfile`,
and a `DEPLOY.md` with the exact click-path. FlashCart is the exception on hosting: five JVMs
plus Kafka, PostgreSQL and Redis do not fit a free tier, so it ships a Compose path and a
single-JVM stub profile that badges itself as stubbed rather than a crippled hosted demo.

### Where the numbers come from

| Figure | Source | Measured on |
|---|---|---|
| recall@1 70.5% / @3 88.5% / @5 95.1%, MRR 0.798 | `finsight/data/eval_at_scale.json` (`scripts/eval_at_scale.py`) | 61 synthetic queries over a 54-document corpus, BM25 + MMR |
| 122–131k ticks/s | `finsight/stream/bench.py` | 200,000 ticks through z-score detection and WAL-mode SQLite, 2-vCPU Linux container, Python 3.11 (the same benchmark gives 50–62k on a Windows 11 laptop) |
| Sharpe 0.65 / 0.22, drawdowns, per-pair returns | `arbitrage/results/metrics.json` (`python run_all.py`) | Pairs selected on Jan 2022 – Dec 2024, traded on Jan 2025 – Jul 2026 — selection never saw the trading window |
| 0.29 s ingest, ~240 MB RSS | `kdbtrade/DEPLOY.md` | 500,000 simulated ticks, pandas path, 2-vCPU container |
| 5 of 10 concurrent reservations succeed | `flashcart` inventory integration test | TestContainers against a real PostgreSQL |

### Limitations I am not hiding

- **arbitrage** — the edge decays. One of the five traded pairs (ACN/BRK-B) stopped
  mean-reverting out-of-sample and lost 16.4%; re-fitting the hedge ratio each quarter drops
  the portfolio Sharpe from 0.65 to 0.22. Diversification across pairs, not signal quality, is
  what holds the drawdown at −3.8%.
- **kdbtrade** — kdb+ personal edition needs a per-user licence I have not registered, so the q
  layer's ingestion and query numbers are unbenchmarked and are not quoted anywhere. The web
  demo detects the absence of a q process and computes the same analytics in pandas, saying so
  in its header badge.
- **finsight** — recall@1 is 70.5%: roughly three questions in ten do not surface the right
  passage first. That is why answers are shown with citations you can open rather than as
  prose you have to trust.
- **flashcart** — a k6 script ramping to 1,000 virtual users is in the repo, but it has not been
  run on hardware worth quoting, so there is no throughput or p99 number.
- Demo visitor counters start at zero and are never seeded; on a free host with an ephemeral
  disk they reset on redeploy, which the pages state.

### Portfolio hub

`index.html` in this repository is a single-page hub for the above, with the same design system
as the demos. With GitHub Pages enabled for this repo (see `.github/workflows/pages.yml`) it
publishes to `https://artic853.github.io/Artic853/`, and the highway simulation is served
alongside it. Live-demo links appear on the hub only once a demo URL is filled in — see
[HANDOFF.md](HANDOFF.md).

### Contact

GitHub [@Artic853](https://github.com/Artic853) — issues and pull requests on any of these
repositories reach me.
