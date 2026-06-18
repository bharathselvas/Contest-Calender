from datetime import datetime, timezone


def escape(text):
    return text.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;").replace("\n", "\\n")


def generate_ics(contests):
    now = datetime.now(timezone.utc)
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Contest Calendar//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:Programming Contests",
    ]

    for c in contests:
        start = datetime.fromtimestamp(c["start_time"], tz=timezone.utc)
        end = datetime.fromtimestamp(c["start_time"] + c["duration"], tz=timezone.utc)
        uid = f"{c['platform'].lower()}-{c['start_time']}@contest-calendar"

        description = f"Platform: {c['platform']}\\nLink: {c['url']}"

        lines.extend([
            "BEGIN:VEVENT",
            f"UID:{uid}",
            f"DTSTAMP:{now.strftime('%Y%m%dT%H%M%SZ')}",
            f"SUMMARY:{escape(c['title'])}",
            f"DTSTART:{start.strftime('%Y%m%dT%H%M%SZ')}",
            f"DTEND:{end.strftime('%Y%m%dT%H%M%SZ')}",
            f"DESCRIPTION:{escape(description)}",
            f"URL:{c['url']}",
            "END:VEVENT",
        ])

    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"
