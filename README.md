# 📅 Contest Calendar

**Every upcoming programming contest in one calendar feed.** Codeforces, AtCoder, LeetCode, CodeChef and HackerEarth, served as a standard `.ics` file you can subscribe to in Google Calendar, Apple Calendar, Outlook or any other calendar app.

[![CI](https://github.com/bharathselvas/Contest-Calender/actions/workflows/ci.yml/badge.svg)](https://github.com/bharathselvas/Contest-Calender/actions/workflows/ci.yml)
[![Update .ics](https://github.com/bharathselvas/Contest-Calender/actions/workflows/update-ics.yml/badge.svg)](https://github.com/bharathselvas/Contest-Calender/actions/workflows/update-ics.yml)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Hosted on Render](https://img.shields.io/badge/Hosted%20on-Render-46E3B7?logo=render&logoColor=white)](https://contest-calender-ndxt.onrender.com/calendar)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 🔗 Subscribe

Pick one feed and add it to your calendar app as a **subscription** (not a one-time import), so new contests show up on their own.

### Option 1: Live feed (freshest)

```
https://contest-calender-ndxt.onrender.com/contests.ics
```

[**➕ Add to Google Calendar**](https://calendar.google.com/calendar/r?cid=webcal://contest-calender-ndxt.onrender.com/contests.ics) · [**👀 View in browser**](https://contest-calender-ndxt.onrender.com/calendar) · [**⬇️ Download .ics**](https://contest-calender-ndxt.onrender.com/contests.ics)

Apple Calendar / Outlook: paste `webcal://contest-calender-ndxt.onrender.com/contests.ics` into your browser's address bar to open it as a subscription.

### Option 2: Static .ics on GitHub (always on)

```
https://raw.githubusercontent.com/bharathselvas/Contest-Calender/calendar/contests.ics
```

[**➕ Add to Google Calendar**](https://calendar.google.com/calendar/r?cid=https://raw.githubusercontent.com/bharathselvas/Contest-Calender/calendar/contests.ics) · [**⬇️ Download .ics**](https://raw.githubusercontent.com/bharathselvas/Contest-Calender/calendar/contests.ics)

| | Live feed | Static GitHub file |
|---|---|---|
| Freshness | Within 5 minutes | Rebuilt every 6 hours |
| Availability | Free Render instance sleeps when idle; first request can take ~50 s | Always up (served by GitHub) |
| Platform filter | ✅ `?platforms=…` | ❌ all platforms |

### Only some platforms?

Add `?platforms=` to the live feed (case-insensitive, comma-separated):

| Feed | URL |
|---|---|
| Codeforces | `https://contest-calender-ndxt.onrender.com/contests.ics?platforms=codeforces` |
| AtCoder | `https://contest-calender-ndxt.onrender.com/contests.ics?platforms=atcoder` |
| LeetCode | `https://contest-calender-ndxt.onrender.com/contests.ics?platforms=leetcode` |
| CodeChef | `https://contest-calender-ndxt.onrender.com/contests.ics?platforms=codechef` |
| HackerEarth | `https://contest-calender-ndxt.onrender.com/contests.ics?platforms=hackerearth` |
| Mix | `https://contest-calender-ndxt.onrender.com/contests.ics?platforms=codeforces,leetcode` |

### Adding it by hand

| App | Steps |
|---|---|
| Google Calendar | Other calendars **+** → **From URL** → paste the feed URL |
| Apple Calendar | **File → New Calendar Subscription** → paste the feed URL |
| Outlook | **Add calendar → Subscribe from web** → paste the feed URL |
| Thunderbird | **New Calendar → On the Network** → paste the feed URL |

> Calendar apps refresh subscriptions on their own schedule. Google Calendar can take up to ~24 h to show new contests.

## 🏆 Supported platforms

| Platform | Source |
|---|---|
| [Codeforces](https://codeforces.com/contests) | Official REST API |
| [AtCoder](https://atcoder.jp/contests/) | Contests page (HTML) |
| [LeetCode](https://leetcode.com/contest/) | Public GraphQL API |
| [CodeChef](https://www.codechef.com/contests) | Public contests API |
| [HackerEarth](https://www.hackerearth.com/challenges/) | Events API |

## 🧩 API

Base URL: `https://contest-calender-ndxt.onrender.com`

| Endpoint | Returns |
|---|---|
| `GET /contests.ics` | iCalendar feed of upcoming contests |
| `GET /calendar` | HTML table of the next 50 contests |
| `GET /health` | Service and cache status (fast; doesn't call any platform) |
| `GET /health?deep=true` | Also checks every platform, in parallel |
| `GET /` | Service info and platform list |

Query parameters for `/contests.ics`:

| Parameter | Example | Notes |
|---|---|---|
| `platforms` | `codeforces,leetcode` | Case-insensitive. Default: all platforms. |
| `timezone` | `Asia/Kolkata` | IANA name, written as the `X-WR-TIMEZONE` display hint. Event times are always UTC, and calendar apps convert them to your local time. Unknown zones return `400`. |

## 🚀 Run locally

```bash
git clone https://github.com/bharathselvas/Contest-Calender.git
cd Contest-Calender
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn main:app --reload
# open http://localhost:8000/calendar
```

Or with Docker:

```bash
docker build -t contest-calendar .
docker run -p 8000:8000 contest-calendar
```

## ⚙️ Configuration

Everything is optional. Settings come from environment variables or a `.env` file.

| Variable | Default | Description |
|---|---|---|
| `CACHE_TTL` | `300` | Seconds to cache contests |
| `REQUEST_TIMEOUT` | `10.0` | HTTP timeout per platform (seconds) |
| `MAX_RETRIES` | `3` | Attempts per platform request |
| `RETRY_BASE_DELAY` | `1.0` | Base delay for exponential backoff (seconds) |
| `RATE_LIMIT_PER_MINUTE` | `30` | Maximum fetches per platform per minute |
| `UPSTASH_REDIS_REST_URL` | none | Upstash Redis URL (persistent cache) |
| `UPSTASH_REDIS_REST_TOKEN` | none | Upstash Redis token |
| `LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING` or `ERROR` |
| `LOG_FORMAT` | `json` | `json` or `text` |

## 🛠️ How it works

```mermaid
flowchart LR
    P[Codeforces · AtCoder · LeetCode · CodeChef · HackerEarth] --> F[Fetchers]
    F --> C[(Cache: Upstash or memory)]
    C --> A[FastAPI]
    A --> ICS[/contests.ics/]
    A --> UI[/calendar/]
    GH[GitHub Action, every 6h] --> S[(calendar branch: contests.ics)]
```

- **Concurrent fetching.** All platforms are queried in parallel. If one platform fails, the others still appear in the feed.
- **Retries.** Network errors, `429` and `5xx` responses are retried with exponential backoff; other `4xx` errors are not.
- **Shared cache.** Results are cached for 5 minutes, in Upstash Redis if it's configured and in memory otherwise.
- **Standards-compliant ICS.** Output follows RFC 5545. Each event's UID comes from its contest URL, so events stay the same across refreshes.

## 📁 Project structure

```text
├── main.py               # FastAPI app, routes, aggregation
├── ics_generator.py      # RFC 5545 calendar output
├── cache.py              # Upstash Redis + in-memory cache
├── config.py             # Settings (env / .env)
├── logging_config.py     # JSON logging with correlation IDs
├── fetchers/             # One module per platform + shared retry helper (_http.py)
├── scripts/build_ics.py  # Builds the static contests.ics
├── tests/                # pytest suite (fetchers, ICS, API)
└── .github/workflows/    # ci.yml (lint + tests), update-ics.yml (static feed)
```

## 🧪 Development

```bash
pytest -v                    # tests (HTTP is mocked)
ruff check . && black --check .
mypy .
```

CI runs lint and tests on every push and PR. Render deploys `main` automatically.

## ⚠️ Limitations

- **AtCoder** has no public API, so its contests are scraped from the website and may break if the page layout changes.
- **HackerEarth** uses an undocumented endpoint.
- **Rate limiting and the in-memory cache** are per instance. On the free Render plan the cache is lost when the instance sleeps; set Upstash variables for a cache that persists.

## 🤝 Contributing

Issues and PRs are welcome. Branch from `main`, add tests, and make sure `pytest`, `ruff`, `black` and `mypy` pass.

## 📄 License

[MIT](LICENSE)
