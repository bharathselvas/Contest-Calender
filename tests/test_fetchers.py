import time
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from fetchers.atcoder import fetch_contests as fetch_ac
from fetchers.codechef import fetch_contests as fetch_cc
from fetchers.codeforces import fetch_contests as fetch_cf
from fetchers.hackereath import fetch_contests as fetch_he
from fetchers.leetcode import fetch_contests as fetch_lc
from ics_generator import escape, generate_ics

TWO_HOURS = 7200


class TestEscape:
    def test_escape_basic(self):
        assert escape("Hello, World!") == "Hello\\, World!"

    def test_escape_semicolon(self):
        assert escape("A;B") == "A\\;B"

    def test_escape_newline(self):
        assert escape("Line1\nLine2") == "Line1\\nLine2"

    def test_escape_backslash(self):
        assert escape(r"C:\path") == r"C:\\path"


class TestICSGenerator:
    def test_generate_empty(self):
        ics = generate_ics([])
        assert "BEGIN:VCALENDAR" in ics
        assert "END:VCALENDAR" in ics
        assert "PRODID:-//Contest Calendar//EN" in ics

    def test_generate_single_contest(self):
        contest = {
            "title": "Test Contest",
            "start_time": int(datetime(2024, 1, 15, 10, 0, tzinfo=UTC).timestamp()),
            "duration": TWO_HOURS,
            "platform": "Codeforces",
            "url": "https://codeforces.com/contest/123",
        }
        ics = generate_ics([contest])
        assert "BEGIN:VEVENT" in ics
        assert "SUMMARY:Test Contest" in ics
        assert "DTSTART:20240115T100000Z" in ics
        assert "DTEND:20240115T120000Z" in ics
        assert "UID:codeforces-" in ics
        assert "URL:https://codeforces.com/contest/123" in ics

    def test_generate_multiple_sorted(self):
        now = int(time.time())
        contests = [
            {
                "title": "Later",
                "start_time": now + 7200,
                "duration": 3600,
                "platform": "A",
                "url": "a",
            },
            {
                "title": "Earlier",
                "start_time": now,
                "duration": 3600,
                "platform": "B",
                "url": "b",
            },
        ]
        ics = generate_ics(contests)
        earlier_idx = ics.index("SUMMARY:Earlier")
        later_idx = ics.index("SUMMARY:Later")
        assert earlier_idx < later_idx


class TestFetchers:
    @pytest.fixture
    def mock_client(self):
        with patch("httpx.AsyncClient") as mock:
            client = AsyncMock()
            mock.return_value.__aenter__.return_value = client
            yield client

    @pytest.mark.asyncio
    async def test_codeforces_success(self, mock_client):
        mock_resp = MagicMock()
        mock_resp.json.return_value = {
            "status": "OK",
            "result": [
                {
                    "name": "Round 1",
                    "startTimeSeconds": 1700000000,
                    "durationSeconds": TWO_HOURS,
                    "id": 123,
                    "phase": "BEFORE",
                },
                {
                    "name": "Round 2",
                    "startTimeSeconds": 1700000000,
                    "durationSeconds": TWO_HOURS,
                    "id": 124,
                    "phase": "FINISHED",
                },
            ],
        }
        mock_resp.raise_for_status = MagicMock()
        mock_client.get.return_value = mock_resp

        result = await fetch_cf()
        assert len(result) == 1
        assert result[0]["title"] == "Round 1"
        assert result[0]["platform"] == "Codeforces"

    @pytest.mark.asyncio
    async def test_codeforces_error_status(self, mock_client):
        mock_resp = MagicMock()
        mock_resp.json.return_value = {"status": "FAILED"}
        mock_resp.raise_for_status = MagicMock()
        mock_client.get.return_value = mock_resp

        result = await fetch_cf()
        assert result == []

    @pytest.mark.asyncio
    async def test_leetcode_filters_past(self, mock_client):
        now = int(time.time())
        mock_resp = MagicMock()
        mock_resp.json.return_value = {
            "data": {
                "allContests": [
                    {
                        "title": "Future",
                        "titleSlug": "future",
                        "startTime": now + 86400,
                        "duration": TWO_HOURS,
                    },
                    {
                        "title": "Past",
                        "titleSlug": "past",
                        "startTime": now - 86400,
                        "duration": TWO_HOURS,
                    },
                ]
            }
        }
        mock_resp.raise_for_status = MagicMock()
        mock_client.post.return_value = mock_resp

        result = await fetch_lc()
        assert len(result) == 1
        assert result[0]["title"] == "Future"

    @pytest.mark.asyncio
    async def test_codechef_parses_dates(self, mock_client):
        mock_resp = MagicMock()
        mock_resp.json.return_value = {
            "future_contests": [
                {
                    "contest_name": "Test Contest",
                    "contest_code": "TEST1",
                    "contest_start_date_iso": "2024-01-15T10:00:00Z",
                    "contest_end_date_iso": "2024-01-15T12:00:00Z",
                }
            ]
        }
        mock_resp.raise_for_status = MagicMock()
        mock_client.get.return_value = mock_resp

        result = await fetch_cc()
        assert len(result) == 1
        assert result[0]["title"] == "Test Contest"
        assert result[0]["duration"] == TWO_HOURS

    @pytest.mark.asyncio
    async def test_hackerearth_filters_status(self, mock_client):
        mock_resp = MagicMock()
        mock_resp.json.return_value = {
            "response": [
                {
                    "title": "Upcoming",
                    "status": "UPCOMING",
                    "start_tz": "2024-01-15 10:00:00+05:30",
                    "end_tz": "2024-01-15 12:00:00+05:30",
                    "url": "https://he.com/1",
                },
                {
                    "title": "Ongoing",
                    "status": "ONGOING",
                    "start_tz": "2024-01-15 10:00:00+05:30",
                    "end_tz": "2024-01-15 12:00:00+05:30",
                    "url": "https://he.com/2",
                },
            ]
        }
        mock_resp.raise_for_status = MagicMock()
        mock_client.get.return_value = mock_resp

        result = await fetch_he()
        assert len(result) == 1
        assert result[0]["title"] == "Upcoming"

    @pytest.mark.asyncio
    async def test_atcoder_parses_html(self, mock_client):
        # ruff: noqa: E501
        html = """
        <html><body>
        <h3>Upcoming Contests</h3>
        <table>
            <tr><th>Time</th><th>Contest</th><th>Duration</th></tr>
            <tr><td>2024-01-15 10:00:00+0900</td><td><a href="/contests/abc123">ABC 123</a></td><td>2:00</td></tr>
        </table>
        </body></html>
        """
        mock_resp = MagicMock()
        mock_resp.text = html
        mock_resp.raise_for_status = MagicMock()
        mock_client.get.return_value = mock_resp

        result = await fetch_ac()
        assert len(result) == 1
        assert result[0]["title"] == "ABC 123"
        assert result[0]["duration"] == TWO_HOURS
