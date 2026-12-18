from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

import cache
import main

FUTURE = 4_000_000_000


def _contest(platform, title="Round", url=None, start=FUTURE):
    return {
        "title": title,
        "start_time": start,
        "duration": 7200,
        "platform": platform,
        "url": url or f"https://{platform.lower()}.example/{title}",
    }


@pytest.fixture
def fetchers(monkeypatch):
    """Replace every platform fetcher with an AsyncMock; reset shared state."""
    mocks = {
        name: AsyncMock(return_value=[_contest(name)]) for name in main.PLATFORM_NAMES
    }
    monkeypatch.setattr(main, "FETCHERS", list(mocks.items()))
    monkeypatch.setattr(main, "_rate_limit_buckets", {})
    monkeypatch.setattr(cache, "_memory_cache", cache.MemoryCache())
    monkeypatch.setattr(main.settings, "upstash_redis_rest_url", None)
    return mocks


@pytest.fixture
def client(fetchers):
    return TestClient(main.app)


@pytest.mark.asyncio
async def test_fetch_all_keeps_attribution_when_rate_limited(fetchers, monkeypatch):
    monkeypatch.setattr(
        main, "check_rate_limit", lambda name: name != main.PLATFORM_NAMES[0]
    )
    contests = await main.fetch_all()
    platforms = sorted(c["platform"] for c in contests)
    assert platforms == sorted(main.PLATFORM_NAMES[1:])
    fetchers[main.PLATFORM_NAMES[0]].assert_not_called()


def test_memory_cache_is_shared_between_requests(client, fetchers):
    assert client.get("/contests.ics").status_code == 200
    assert client.get("/contests.ics").status_code == 200
    assert client.get("/calendar").status_code == 200
    for mock in fetchers.values():
        assert mock.await_count == 1


def test_calendar_fills_cache(client, fetchers):
    client.get("/calendar")
    client.get("/contests.ics")
    for mock in fetchers.values():
        assert mock.await_count == 1


def test_calendar_escapes_html(client, fetchers):
    fetchers["Codeforces"].return_value = [
        _contest(
            "Codeforces", title="<script>alert(1)</script>", url="javascript:alert(1)"
        )
    ]
    body = client.get("/calendar").text
    assert "<script>alert(1)</script>" not in body
    assert "&lt;script&gt;" in body
    assert 'href="javascript:' not in body


def test_calendar_has_no_stray_noqa(client):
    assert "noqa" not in client.get("/calendar").text


def test_platform_filter_case_insensitive(client):
    ics = client.get("/contests.ics", params={"platforms": "codeforces"}).text
    assert ics.count("BEGIN:VEVENT") == 1
    assert "codeforces" in ics.lower()


def test_invalid_timezone_rejected(client):
    assert (
        client.get("/contests.ics", params={"timezone": "Nope/Zone"}).status_code == 400
    )


def test_health_does_not_call_fetchers(client, fetchers):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["checks"] == {"cache": "up"}
    for mock in fetchers.values():
        mock.assert_not_called()


def test_deep_health_checks_platforms(client, fetchers):
    checks = client.get("/health", params={"deep": "true"}).json()["checks"]
    assert all(checks[name] == "up" for name in main.PLATFORM_NAMES)


def test_correlation_id_validated(client):
    good = client.get("/", headers={"X-Correlation-ID": "abc-123"})
    assert good.headers["X-Correlation-ID"] == "abc-123"
    bad = client.get("/", headers={"X-Correlation-ID": "evil\tinjected"})
    assert bad.headers["X-Correlation-ID"] != "evil\tinjected"
