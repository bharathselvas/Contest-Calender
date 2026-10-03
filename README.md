# Contest Calendar

> A production-ready FastAPI service that aggregates upcoming programming contests from major competitive programming platforms and serves them as a standard iCalendar (.ics) feed.

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-009688.svg)](https://fastapi.tiangolo.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/Tests-13_passing-brightgreen.svg)]()
[![Type Check](https://img.shields.io/badge/Type_Check-mypy_strict-blue.svg)](https://mypy-lang.org/)
[![Docker](https://img.shields.io/badge/Docker-ready-2496ED.svg)](Dockerfile)

Contest Calendar solves a simple problem: competitive programmers participate in contests across multiple platforms (Codeforces, AtCoder, LeetCode, CodeChef, HackerEarth), but there's no unified calendar view. This service aggregates contests from all five platforms into a single iCalendar feed that works with Google Calendar, Apple Calendar, Outlook, Notion, and any other calendar application supporting the iCalendar format.

**Core value proposition**: One calendar subscription → never miss a contest again.

## Table of Contents

- [Features](#features)
- [Quick Start](#quick-start)
- [API Endpoints](#api-endpoints)
- [Configuration](#configuration)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Development](#development)
- [Testing](#testing)
- [Deployment](#deployment)
- [Docker](#docker)
- [CI/CD](#cicd)
- [Limitations](#limitations)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)

## Features

### Core Features

| Feature | Description |
|---------|-------------|
| **Multi-platform aggregation** | Fetches upcoming contests from Codeforces, AtCoder, LeetCode, CodeChef, and HackerEarth |
| **iCalendar (RFC 5545) output** | Standard `.ics` feed compatible with all major calendar applications |
| **Smart caching** | Upstash Redis with automatic in-memory fallback (5-min TTL by default) |
| **Resilient fetchers** | Exponential backoff retry (3 attempts by default), graceful degradation per platform |
| **Health checks** | `/health` endpoint verifies cache and all platform fetchers with latency reporting |
| **Web UI** | `/calendar` provides a responsive HTML table of upcoming contests |
| **Structured logging** | JSON logs with correlation IDs for request tracing |
| **Security headers** | CSP, HSTS, X-Frame-Options, X-Content-Type-Options, Referrer-Policy |
| **Rate limiting** | Per-platform in-memory rate limiting (30 req/min default) |
| **Platform filtering** | Query parameter to filter calendar by specific platforms |

### Additional Features

- **Timezone parameter** (accepted but not yet applied to ICS output — see [Limitations](#limitations))
- **CORS enabled** for browser-based calendar integrations
- **Non-root Docker user** with multi-stage build for minimal attack surface
- **Health check endpoint** suitable for load balancer probes
- **Correlation ID propagation** via `X-Correlation-ID` header

## Quick Start

### Prerequisites

- Python 3.11+
- (Optional) Upstash Redis account for persistent caching — [free tier available](https://upstash.com)

### Local Development

```bash
# 1. Clone and enter the repository
git clone https://github.com/your-org/contest-calendar.git
cd contest-calendar

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt  # includes pytest, ruff, black, mypy, pre-commit

# 4. (Optional) Configure Upstash Redis for persistent caching
export UPSTASH_REDIS_REST_URL=https://your-db.upstash.io
export UPSTASH_REDIS_REST_TOKEN=your-token

# 5. Run development server
uvicorn main:app --reload

# 6. Test endpoints
curl http://localhost:8000/contests.ics
curl http://localhost:8000/health
curl http://localhost:8000/
open http://localhost:8000/calendar  # Web UI
```

### With Docker

```bash
# Build image
docker build -t contest-calendar .

# Run with Upstash (recommended for production-like caching)
docker run -p 8000:8000 \
  -e UPSTASH_REDIS_REST_URL=$UPSTASH_REDIS_REST_URL \
  -e UPSTASH_REDIS_REST_TOKEN=$UPSTASH_REDIS_REST_TOKEN \
  contest-calendar

# Run without Upstash (uses in-memory cache)
docker run -p 8000:8000 contest-calendar
```

## API Endpoints

| Method | Endpoint | Description | Cache |
|--------|----------|-------------|-------|
| `GET` | `/contests.ics` | iCalendar feed of upcoming contests | 5 min (configurable) |
| `GET` | `/health` | Health check with dependency status | No cache |
| `GET` | `/` | Service metadata and platform list | No cache |
| `GET` | `/calendar` | Web UI showing upcoming contests | 5 min |

### Calendar Integration

Subscribe to the calendar in your preferred application:

```
https://your-domain.vercel.app/contests.ics
```

| Application | Instructions |
|-------------|--------------|
| **Google Calendar** | Settings → Add calendar → From URL |
| **Apple Calendar** | File → New Calendar Subscription |
| **Outlook** | Add Calendar → From Internet |
| **Notion** | Embed → Paste URL |
| **Thunderbird** | File → New → Calendar → On the Network |

### Query Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `timezone` | IANA timezone for display (e.g., `America/New_York`) | `UTC` |
| `platforms` | Comma-separated platform filter (e.g., `Codeforces,LeetCode`) | All platforms |

Example:
```
/contests.ics?timezone=America/Los_Angeles&platforms=Codeforces,LeetCode
```

> **Note**: The `timezone` parameter is currently accepted but not applied to the ICS output. The calendar uses UTC timestamps. See [Limitations](#limitations).

## Configuration

All configuration via environment variables (loaded from `.env` if present):

| Variable | Required | Description | Default |
|----------|----------|-------------|---------|
| `CACHE_TTL` | No | Cache TTL in seconds | `300` |
| `REQUEST_TIMEOUT` | No | HTTP request timeout (seconds) | `10.0` |
| `MAX_RETRIES` | No | Max retry attempts per fetcher | `3` |
| `RETRY_BASE_DELAY` | No | Base delay for exponential backoff (seconds) | `1.0` |
| `RATE_LIMIT_PER_MINUTE` | No | Requests per minute per platform | `30` |
| `UPSTASH_REDIS_REST_URL` | No | Upstash Redis REST URL | None (in-memory only) |
| `UPSTASH_REDIS_REST_TOKEN` | No | Upstash Redis REST token | None |
| `LOG_LEVEL` | No | Logging level (`DEBUG`, `INFO`, `WARNING`, `ERROR`) | `INFO` |
| `LOG_FORMAT` | No | `json` or `text` | `json` |

### Example `.env`

```env
CACHE_TTL=300
REQUEST_TIMEOUT=10
MAX_RETRIES=3
RETRY_BASE_DELAY=1.0
RATE_LIMIT_PER_MINUTE=30
UPSTASH_REDIS_REST_URL=https://your-db.upstash.io
UPSTASH_REDIS_REST_TOKEN=your-token
LOG_LEVEL=INFO
LOG_FORMAT=json
```

## Architecture

```mermaid
flowchart TB
    subgraph Platforms
        CF[Codeforces API]
        AC[AtCoder HTML]
        LC[LeetCode GraphQL]
        CC[CodeChef API]
        HE[HackerEarth API]
    end

    subgraph Service
        Fetchers[Platform Fetchers]
        Aggregator[Contest Aggregator]
        Cache[(Cache: Upstash / Memory)]
        ICSGen[ICS Generator]
        API[FastAPI App]
    end

    CF --> Fetchers
    AC --> Fetchers
    LC --> Fetchers
    CC --> Fetchers
    HE --> Fetchers

    Fetchers --> Aggregator
    Aggregator --> Cache
    Cache --> ICSGen
    ICSGen --> API

    Client[Calendar Client] --> API
    Browser[Web Browser] --> API
```

### Component Overview

| Component | File | Responsibility |
|-----------|------|----------------|
| **FastAPI App** | `main.py` | Routes, middleware, request/response handling |
| **Platform Fetchers** | `fetchers/*.py` | HTTP clients for each platform with retry logic |
| **Contest Aggregator** | `main.py::fetch_all()` | Concurrent fetching, sorting, error isolation |
| **Cache Abstraction** | `cache.py` | Upstash Redis + in-memory fallback |
| **ICS Generator** | `ics_generator.py` | RFC 5545 compliant calendar generation |
| **Configuration** | `config.py` | Pydantic Settings with `.env` support |
| **Logging** | `logging_config.py` | Structured JSON logging with correlation IDs |

### Data Flow

1. **Request** arrives at `/contests.ics`
2. **Cache check** — serves cached contests if fresh (5-min TTL)
3. **Cache miss** → `fetch_all()` fires concurrent requests to all 5 platforms
4. **Each fetcher** uses exponential backoff retry (3 attempts, 1s base delay)
5. **Results aggregated**, sorted by start time, cached
6. **ICS generated** with RFC 5545 compliance
7. **Response** returned with `text/calendar` content type

### Fetcher Details

| Platform | Method | Endpoint | Rate Limit | Notes |
|----------|--------|----------|------------|-------|
| Codeforces | REST API | `api/contest.list` | 30/min | Official API, filters `phase=BEFORE` |
| AtCoder | HTML (BeautifulSoup) | `contests/` | 30/min | No official public API; scrapes "Upcoming Contests" table |
| LeetCode | GraphQL | `graphql` | 30/min | Public GraphQL endpoint; filters past contests |
| CodeChef | REST API | `api/list/contests/all` | 30/min | Public API; uses `future_contests` array |
| HackerEarth | REST API | `chrome-extension/events/` | 30/min | Chrome extension endpoint; filters `status=UPCOMING` |

## Tech Stack

| Layer | Technology | Version | Purpose |
|-------|------------|---------|---------|
| **Runtime** | Python | 3.11+ | Core language |
| **Web Framework** | FastAPI | 0.109+ | ASGI framework, OpenAPI generation |
| **HTTP Client** | httpx | 0.27+ | Async HTTP requests |
| **Server** | Uvicorn | 0.27+ | ASGI server |
| **Configuration** | Pydantic Settings | 2.1+ | Type-safe env configuration |
| **Retry Logic** | Tenacity | 8.2+ | Exponential backoff retry |
| **Cache (Primary)** | Upstash Redis | 0.4+ | Serverless Redis via REST |
| **Cache (Fallback)** | In-memory | Built-in | Dict-based TTL cache |
| **HTML Parsing** | BeautifulSoup4 | 4.12+ | AtCoder HTML scraping |
| **Logging** | python-json-logger | 2.0+ | Structured JSON logging |
| **Testing** | pytest / pytest-asyncio | 8.0+ / 0.21+ | Unit & async testing |
| **Linting** | Ruff | 0.1+ | Fast Python linter |
| **Formatting** | Black | 23.0+ | Opinionated formatter |
| **Type Checking** | mypy | 1.7+ | Static type analysis |
| **Pre-commit** | pre-commit | 3.6+ | Git hook automation |
| **Container** | Docker | Multi-stage | Production images |
| **Deployment** | Vercel | Native | Serverless deployment |

## Project Structure

```text
contest-calendar/
├── main.py                 # FastAPI app, routes, middleware, aggregation logic
├── ics_generator.py        # RFC 5545 iCalendar generation
├── config.py               # Pydantic Settings configuration
├── cache.py                # Cache abstraction (Upstash + in-memory)
├── logging_config.py       # Structured JSON logging with correlation IDs
├── requirements.txt        # Production dependencies (pinned)
├── requirements-dev.txt    # Development dependencies
├── pyproject.toml          # Tool configs (mypy, ruff, pytest)
├── .pre-commit-config.yaml # Pre-commit hooks
├── vercel.json             # Vercel deployment configuration
├── Dockerfile              # Multi-stage container image
├── CHANGELOG.md            # Keep a Changelog format
├── version.txt             # Version marker (__version__ = "1.0.0")
├── .gitignore              # Comprehensive ignore patterns
├── fetchers/
│   ├── __init__.py         # Exports all fetcher functions
│   ├── codeforces.py       # Codeforces REST API fetcher
│   ├── atcoder.py          # AtCoder HTML scraper (BeautifulSoup)
│   ├── leetcode.py         # LeetCode GraphQL fetcher
│   ├── codechef.py         # CodeChef REST API fetcher
│   └── hackereath.py       # HackerEarth REST API fetcher
└── tests/
    ├── test_fetchers.py    # Unit tests for fetchers + ICS generator
    └── conftest.py         # Pytest fixtures & markers
```

## Development

### Code Quality

```bash
# Format & lint (ruff includes isort, pyupgrade, pyflakes, etc.)
ruff check --fix .
ruff format .

# Type check (strict mode, excludes tests/)
mypy .

# Pre-commit (install once: pre-commit install)
pre-commit run --all-files
```

### Running the Application

```bash
# Development with auto-reload
uvicorn main:app --reload

# Production-like (no reload, multiple workers)
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 2
```

## Testing

```bash
# Unit tests (mocked HTTP)
pytest -v

# With coverage
pytest --cov=. --cov-report=term-missing

# Integration tests (hits live APIs — requires network)
pytest -v -m integration
```

**Test Coverage**: 13 tests covering:
- ICS generator (empty, single contest, multiple sorted)
- Escape function (comma, semicolon, newline, backslash)
- Codeforces (success, error status)
- LeetCode (past contest filtering)
- CodeChef (date parsing)
- HackerEarth (status filtering)
- AtCoder (HTML parsing)

All tests run with mocked HTTP clients — no external dependencies.

## Deployment

### Vercel (Recommended)

```bash
# Install Vercel CLI
npm i -g vercel@latest

# Login and deploy
vercel login
vercel --prod

# Add environment variables in Vercel Dashboard:
# UPSTASH_REDIS_REST_URL, UPSTASH_REDIS_REST_TOKEN
```

The `vercel.json` configures the Python runtime and routes all paths to `main.py`.

### Docker (Any Platform)

```bash
# Build
docker build -t contest-calendar .

# Run
docker run -d -p 8000:8000 \
  -e UPSTASH_REDIS_REST_URL=$UPSTASH_REDIS_REST_URL \
  -e UPSTASH_REDIS_REST_TOKEN=$UPSTASH_REDIS_REST_TOKEN \
  --name contest-calendar \
  --restart unless-stopped \
  contest-calendar
```

**Docker features**:
- Multi-stage build (builder → runtime)
- Non-root user (`appuser`)
- Health check endpoint (`/health`)
- 2 Uvicorn workers
- Minimal attack surface

### Other Platforms

Any platform supporting ASGI: Fly.io, Render, Railway, AWS Lambda (via Mangum), Google Cloud Run, Azure Container Apps, etc.

## Docker

### Dockerfile Highlights

```dockerfile
# Multi-stage build for smaller production image
FROM python:3.11-slim AS builder
# ... install deps to /root/.local

FROM python:3.11-slim
# Create non-root user
RUN groupadd -r appuser && useradd -r -g appuser appuser
# Copy deps from builder
COPY --from=builder /root/.local /home/appuser/.local
# Copy app code
COPY --chown=appuser:appuser . .
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD python -c "import httpx; httpx.get('http://localhost:8000/health', timeout=5).raise_for_status()" || exit 1
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
```

### Build & Run

```bash
# Build
docker build -t contest-calendar .

# Run with environment
docker run -p 8000:8000 \
  -e UPSTASH_REDIS_REST_URL=$UPSTASH_REDIS_REST_URL \
  -e UPSTASH_REDIS_REST_TOKEN=$UPSTASH_REDIS_REST_TOKEN \
  contest-calendar

# Verify health
curl http://localhost:8000/health
```

## CI/CD

**GitHub Actions** (`.github/workflows/ci.yml`):

| Job | Trigger | Description |
|-----|---------|-------------|
| `lint` | Push/PR to main | Ruff check, Black check, mypy strict |
| `test` | Push/PR to main | Unit tests with coverage upload to Codecov |
| `integration` | Schedule / Manual | Live API integration tests (requires Upstash secrets) |
| `deploy-preview` | PR opened/updated | Deploys Vercel preview, comments PR with URL |
| `deploy-prod` | Push to main | Deploys to Vercel production |

**Pipeline flow**:
```
Push/PR → lint + test (parallel) → deploy-preview (PR only)
                                    ↓
Push to main → lint + test → deploy-prod
```

Required secrets for deployment:
- `VERCEL_TOKEN` — Vercel access token
- `UPSTASH_REDIS_REST_URL` — For integration tests
- `UPSTASH_REDIS_REST_TOKEN` — For integration tests

## Limitations

| Limitation | Status | Details |
|------------|--------|---------|
| **Timezone parameter ignored** | Known | The `timezone` query param is accepted but not applied to ICS output. All timestamps are UTC. |
| **No persistent cache without Upstash** | By design | In-memory cache is lost on cold starts (Vercel) or container restarts. |
| **AtCoder HTML scraping** | Fragile | No official public API; relies on page structure. May break on site changes. |
| **HackerEarth endpoint** | Unofficial | Uses Chrome extension API (`/chrome-extension/events/`). Not officially documented. |
| **In-memory rate limiting** | Per-instance | Not shared across workers/instances. Use external rate limiter for scaled deployments. |
| **No authentication/authorization** | By design | Public read-only calendar service. |
| **No LICENSE file in repo** | Missing | README claims MIT but no LICENSE file exists. |
| **Single cache key** | By design | All platforms cached together; cannot invalidate per-platform. |
| **No contest updates/cancellations** | Future | Only fetches "upcoming" — no handling of rescheduled/cancelled contests. |

## Roadmap

### Completed (v1.0.0)

- [x] Multi-platform aggregation (5 platforms)
- [x] iCalendar feed with RFC 5545 compliance
- [x] Upstash Redis caching with in-memory fallback
- [x] Exponential backoff retry for all fetchers
- [x] Per-platform rate limiting
- [x] Structured JSON logging with correlation IDs
- [x] Security headers middleware
- [x] Pydantic Settings configuration
- [x] Comprehensive test suite (13 tests)
- [x] GitHub Actions CI/CD pipeline
- [x] Docker support with multi-stage build
- [x] Vercel deployment configuration
- [x] Web UI at `/calendar`
- [x] Health checks with dependency verification

### In Progress

- [ ] Apply `timezone` parameter to ICS output (DTSTART/DTEND in local time)
- [ ] Add LICENSE file to repository
- [ ] Per-platform cache keys for granular invalidation

### Planned

- [ ] Contest update/cancellation detection
- [ ] Additional platforms (CodeSignal, TopCoder, Kattis, etc.)
- [ ] Prometheus metrics endpoint
- [ ] Shared rate limiter (Redis-backed) for multi-instance deployments
- [ ] Webhook notifications for contest changes
- [ ] OpenAPI documentation at `/docs` (FastAPI built-in)
- [ ] Integration tests in CI (currently manual/scheduled only)

## Contributing

1. **Fork** the repository
2. **Clone** your fork: `git clone https://github.com/your-username/contest-calendar.git`
3. **Create branch**: `git checkout -b feat/your-feature-name`
4. **Install dependencies**: `pip install -r requirements-dev.txt`
5. **Install pre-commit**: `pre-commit install`
6. **Make changes** with tests
7. **Run quality checks**:
   ```bash
   pre-commit run --all-files
   pytest -v
   ```
8. **Commit** with conventional commits: `git commit -m "feat: add platform X support"`
9. **Push**: `git push origin feat/your-feature-name`
10. **Open Pull Request** against `main`

### Contribution Guidelines

- **Branch naming**: `feat/`, `fix/`, `docs/`, `refactor/`, `test/`, `chore/`
- **Commits**: Follow [Conventional Commits](https://www.conventionalcommits.org/)
- **Tests**: Add tests for new functionality; all tests must pass
- **Type hints**: All new code must pass `mypy .` (strict mode)
- **Formatting**: Code must pass `ruff format .` and `black --check .`
- **Documentation**: Update README.md for user-facing changes

## Development Guidelines

- **Async first**: Use `async/await` for all I/O operations
- **Error isolation**: One platform failure must not block others
- **Retry at fetch layer**: Use `tenacity` decorator on HTTP calls
- **Type safety**: Prefer `dict[str, Any]` for dynamic API responses; use `TypedDict` for internal contracts
- **Logging**: Use structured logging with `extra={}` for correlation IDs
- **Caching**: Default 5-min TTL; respect platform rate limits

## License

MIT License — see [LICENSE](LICENSE) for details.

## Acknowledgments

- **Platform APIs**: Codeforces, AtCoder, LeetCode, CodeChef, HackerEarth
- **Upstash** for serverless Redis
- **Vercel** for hosting
- **FastAPI**, **Pydantic**, **httpx**, **tenacity**, **BeautifulSoup4** — excellent libraries that make this possible