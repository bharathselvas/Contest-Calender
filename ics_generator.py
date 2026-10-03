from datetime import UTC, datetime
from typing import Any

Contest = dict[str, Any]


def escape(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(",", "\\,")
        .replace(";", "\\;")
        .replace("\n", "\\n")
    )


def generate_ics(contests: list[Contest], _timezone_str: str = "UTC") -> str:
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

    for c in sorted_contests:
        start = datetime.fromtimestamp(c["start_time"], tz=UTC)
        end = datetime.fromtimestamp(c["start_time"] + c["duration"], tz=UTC)
        uid = f"{c['platform'].lower()}-{c['start_time']}@contest-calendar"

        description = f"Platform: {c['platform']}\\nLink: {c['url']}"

        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:{uid}",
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
    return "\r\n".join(lines) + "\r\n"
