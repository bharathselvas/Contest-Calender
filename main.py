import asyncio
import html
import logging
import re
import time
from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from cache import get_cache
from config import settings
from fetchers import (
    fetch_atcoder,
    fetch_codechef,
    fetch_codeforces,
    fetch_hackerearth,
    fetch_leetcode,
)
from ics_generator import generate_ics, is_valid_timezone
from logging_config import get_correlation_id, set_correlation_id, setup_logging

setup_logging()
logger = logging.getLogger(__name__)

FETCHERS = [
    ("Codeforces", fetch_codeforces),
    ("AtCoder", fetch_atcoder),
    ("LeetCode", fetch_leetcode),
    ("CodeChef", fetch_codechef),
    ("HackerEarth", fetch_hackerearth),
]

PLATFORM_NAMES = [name for name, _ in FETCHERS]

_rate_limit_buckets: dict[str, list[float]] = {}


def check_rate_limit(platform: str) -> bool:
    """Simple in-memory rate limiting per platform."""
    now = time.time()
    minute_ago = now - 60

    if platform not in _rate_limit_buckets:
        _rate_limit_buckets[platform] = []

    _rate_limit_buckets[platform] = [
        t for t in _rate_limit_buckets[platform] if t > minute_ago
    ]

    if len(_rate_limit_buckets[platform]) >= settings.rate_limit_per_minute:
        return False

    _rate_limit_buckets[platform].append(now)
    return True


async def fetch_all() -> list[dict[str, Any]]:
    names: list[str] = []
    tasks = []
    for name, fn in FETCHERS:
        if not check_rate_limit(name):
            logger.warning("Rate limit exceeded for %s", name)
            continue
        names.append(name)
        tasks.append(fn())

    results = await asyncio.gather(*tasks, return_exceptions=True)

    contests: list[dict[str, Any]] = []
    platform_counts: dict[str, int] = {}
    for name, r in zip(names, results, strict=True):
        if isinstance(r, BaseException):
            logger.warning("%s fetcher failed: %s", name, r)
            platform_counts[name] = 0
            continue
        assert isinstance(r, list)
        contests.extend(r)
        platform_counts[name] = len(r)

    contests.sort(key=lambda c: c["start_time"])

    logger.info(
        "Fetched contests from all platforms",
        extra={"platform_counts": platform_counts, "total": len(contests)},
    )
    return contests


CONTESTS_CACHE_KEY = "contests"


async def get_contests() -> list[dict[str, Any]]:
    """Return contests from the cache, fetching and storing them on a miss."""
    async with get_cache() as cache:
        cached = await cache.get(CONTESTS_CACHE_KEY)
        if cached:
            logger.info("Cache hit")
            return list(cached)
        contests = await fetch_all()
        if contests:
            await cache.set(CONTESTS_CACHE_KEY, contests, settings.cache_ttl)
        logger.info("Cache miss, fetched fresh")
        return contests


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    logger.info("Starting Contest Calendar")
    yield
    logger.info("Shutting down Contest Calendar")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; " "style-src 'self' 'unsafe-inline'"
    )
    return response


_CORRELATION_ID_RE = re.compile(r"[A-Za-z0-9-]{1,64}")


@app.middleware("http")
async def add_correlation_id(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    header_cid = request.headers.get("X-Correlation-ID", "")
    if _CORRELATION_ID_RE.fullmatch(header_cid):
        cid = header_cid
    else:
        set_correlation_id("")
        cid = get_correlation_id()
    set_correlation_id(cid)
    response = await call_next(request)
    response.headers["X-Correlation-ID"] = cid
    return response


class HealthResponse(BaseModel):
    status: str
    timestamp: str
    checks: dict[str, str]
    latency_ms: int


HEALTH_PLATFORM_TIMEOUT = 8.0


async def _check_platform(fn: Callable[[], Awaitable[Any]]) -> str:
    try:
        await asyncio.wait_for(fn(), timeout=HEALTH_PLATFORM_TIMEOUT)
    except Exception:
        return "down"
    return "up"


@app.get("/health", response_model=HealthResponse)
async def health(
    deep: bool = Query(False, description="Also query every platform (slow)"),
) -> HealthResponse:
    """Liveness plus cache check. Platforms are only queried with ?deep=true,
    in parallel and outside the request rate limiter."""
    start = time.time()
    checks: dict[str, str] = {}

    async with get_cache() as cache:
        checks["cache"] = "up" if await cache.health_check() else "down"

    if deep:
        statuses = await asyncio.gather(*(_check_platform(fn) for _, fn in FETCHERS))
        checks.update(zip(PLATFORM_NAMES, statuses, strict=True))

    all_up = all(v == "up" for v in checks.values())
    latency_ms = int((time.time() - start) * 1000)

    return HealthResponse(
        status="healthy" if all_up else "degraded",
        timestamp=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        checks=checks,
        latency_ms=latency_ms,
    )


@app.get("/")
async def root() -> dict[str, Any]:
    return {
        "message": "Contest Calendar API",
        "version": settings.app_version,
        "endpoints": {
            "calendar": "/contests.ics",
            "health": "/health",
            "web_ui": "/calendar",
        },
        "platforms": PLATFORM_NAMES,
        "cache_ttl_seconds": settings.cache_ttl,
    }


@app.get("/contests.ics")
async def get_calendar(
    timezone: str = Query("UTC", description="IANA timezone for display"),
    platforms: str = Query("", description="Comma-separated platform filter"),
) -> Response:
    start = time.time()
    cid = get_correlation_id()

    platform_filter = {p.strip().lower() for p in platforms.split(",") if p.strip()}

    if not is_valid_timezone(timezone):
        raise HTTPException(status_code=400, detail=f"Unknown timezone: {timezone}")

    contests = await get_contests()

    if platform_filter:
        contests = [c for c in contests if c["platform"].lower() in platform_filter]

    ics = generate_ics(contests, timezone)

    duration_ms = int((time.time() - start) * 1000)
    logger.info(
        "Served calendar",
        extra={
            "correlation_id": cid,
            "count": len(contests),
            "duration_ms": duration_ms,
        },
    )

    return Response(
        content=ics,
        media_type="text/calendar",
        headers={
            "Content-Disposition": 'attachment; filename="contests.ics"',
            "Cache-Control": f"public, max-age={settings.cache_ttl}",
        },
    )


# ruff: noqa: E501
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Contest Calendar</title>
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; max-width: 900px; margin: 0 auto; padding: 2rem; background: #fafafa; }}
        h1 {{ color: #1a1a2e; margin-bottom: 0.5rem; }}
        .subtitle {{ color: #666; margin-bottom: 2rem; }}
        .controls {{ margin-bottom: 1.5rem; display: flex; gap: 1rem; flex-wrap: wrap; }}
        .btn {{ padding: 0.5rem 1rem; background: #1a1a2e; color: white; border: none; border-radius: 4px; cursor: pointer; text-decoration: none; display: inline-block; }}
        .btn:hover {{ background: #16213e; }}
        .btn.secondary {{ background: #e94560; }}
        table {{ width: 100%; border-collapse: collapse; background: white; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }}
        th, td {{ padding: 1rem; text-align: left; border-bottom: 1px solid #eee; }}
        th {{ background: #1a1a2e; color: white; font-weight: 600; }}
        tr:hover {{ background: #f5f5f5; }}
        .platform {{ font-weight: 600; padding: 0.25rem 0.5rem; border-radius: 4px; font-size: 0.875rem; }}
        .platform-codeforces {{ background: #1f8acb; color: white; }}
        .platform-atcoder {{ background: #00a8e8; color: white; }}
        .platform-leetcode {{ background: #f5a623; color: white; }}
        .platform-codechef {{ background: #5b4638; color: white; }}
        .platform-hackerearth {{ background: #3d1b5a; color: white; }}
        .time {{ font-family: monospace; color: #333; }}
        .title {{ font-weight: 500; }}
        .duration {{ color: #666; font-size: 0.875rem; }}
        .empty {{ text-align: center; padding: 3rem; color: #999; }}
        footer {{ margin-top: 2rem; text-align: center; color: #999; font-size: 0.875rem; }}
        @media (max-width: 600px) {{ th, td {{ padding: 0.75rem 0.5rem; }} }}
    </style>
</head>
<body>
    <h1>📅 Contest Calendar</h1>
    <p class="subtitle">Upcoming programming contests from {platform_count} platforms</p>
    <div class="controls">
        <a href="/contests.ics" class="btn">📥 Subscribe to Calendar (.ics)</a>
        <a href="/health" class="btn secondary">🏥 Health Check</a>
    </div>
    {table_html}
    <footer>Data cached for {cache_ttl}s | <a href="https://github.com/your-repo/contest-calendar" target="_blank">Source</a></footer>
</body>
</html>
"""


def _format_contest_row(c: dict[str, Any]) -> str:
    start_str = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(c["start_time"]))
    hours = c["duration"] // 3600
    minutes = (c["duration"] % 3600) // 60
    platform = html.escape(str(c["platform"]))
    platform_cls = re.sub(r"[^a-z0-9-]", "", str(c["platform"]).lower())
    title = html.escape(str(c["title"]))
    url = str(c["url"])
    if url.lower().startswith(("https://", "http://")):
        title_html = (
            f'<a href="{html.escape(url, quote=True)}" target="_blank" '
            f'rel="noopener noreferrer">{title}</a>'
        )
    else:
        title_html = title
    return (
        f'<tr><td><span class="platform platform-{platform_cls}">'
        f"{platform}</span></td>"
        f'<td class="title">{title_html}</td>'
        f'<td class="time">{start_str}</td>'
        f'<td class="duration">{hours}h {minutes}m</td></tr>'
    )


@app.get("/calendar", response_class=HTMLResponse)
async def web_ui() -> HTMLResponse:
    contests = await get_contests()

    now = time.time()
    upcoming = [c for c in contests if c["start_time"] > now][:50]

    if upcoming:
        rows = "".join(_format_contest_row(c) for c in upcoming)
        table_html = (
            "<table><thead><tr><th>Platform</th><th>Contest</th>"
            "<th>Start Time (UTC)</th><th>Duration</th></tr></thead>"
            f"<tbody>{rows}</tbody></table>"
        )
    else:
        table_html = "<div class='empty'>No upcoming contests found</div>"

    html = HTML_TEMPLATE.format(
        platform_count=len(PLATFORM_NAMES),
        table_html=table_html,
        cache_ttl=settings.cache_ttl,
    )
    return HTMLResponse(html)
