import hashlib
from datetime import UTC, datetime
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

Contest = dict[str, Any]

MAX_LINE_OCTETS = 75


def escape(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(",", "\\,")
        .replace(";", "\\;")
        .replace("\r\n", "\\n")
        .replace("\r", "\\n")
        .replace("\n", "\\n")
    )


def fold(line: str) -> str:
    """Fold a content line at 75 octets (RFC 5545 section 3.1).

    Never splits a multi-byte UTF-8 character.
    """
    if len(line.encode("utf-8")) <= MAX_LINE_OCTETS:
        return line
    parts: list[str] = []
    current = ""
    current_len = 0
    limit = MAX_LINE_OCTETS
    for ch in line:
        ch_len = len(ch.encode("utf-8"))
        if current_len + ch_len > limit:
            parts.append(current)
            current, current_len = "", 0
            limit = MAX_LINE_OCTETS - 1  # continuation lines start with a space
        current += ch
        current_len += ch_len
    parts.append(current)
    return "\r\n ".join(parts)


def is_valid_timezone(name: str) -> bool:
    try:
        ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        return False
    return True


def make_uid(contest: Contest) -> str:
    """A UID that stays the same across refreshes and is unique per contest."""
    key = contest.get("url") or f"{contest['title']}-{contest['start_time']}"
    digest = hashlib.sha1(key.encode("utf-8"), usedforsecurity=False).hexdigest()[:16]
    return f"{contest['platform'].lower()}-{digest}@contest-calendar"


def generate_ics(contests: list[Contest], timezone_str: str = "UTC") -> str:
    """Build the feed. Event times are always UTC (Z); timezone_str only sets
    X-WR-TIMEZONE, the display hint some clients use."""
    now = datetime.now(UTC)
    sorted_contests = sorted(contests, key=lambda c: c["start_time"])
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Contest Calendar//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:Programming Contests",
    ]
    if is_valid_timezone(timezone_str):
        lines.append(f"X-WR-TIMEZONE:{timezone_str}")

    for c in sorted_contests:
        start = datetime.fromtimestamp(c["start_time"], tz=UTC)
        end = datetime.fromtimestamp(c["start_time"] + c["duration"], tz=UTC)

        description = f"Platform: {c['platform']}\nLink: {c['url']}"

        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:{make_uid(c)}",
                f"DTSTAMP:{now.strftime('%Y%m%dT%H%M%SZ')}",
                f"SUMMARY:{escape(c['title'])}",
                f"DTSTART:{start.strftime('%Y%m%dT%H%M%SZ')}",
                f"DTEND:{end.strftime('%Y%m%dT%H%M%SZ')}",
                f"DESCRIPTION:{escape(description)}",
                f"URL:{c['url']}",
                "END:VEVENT",
            ]
        )

    lines.append("END:VCALENDAR")
    return "\r\n".join(fold(line) for line in lines) + "\r\n"
