import asyncio
import time
import logging

from fastapi import FastAPI, Response

from fetchers import codeforces, atcoder, leetcode, codechef, hackereath
from ics_generator import generate_ics

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Contest Calendar")

CACHE_TTL = 300
cache = {"data": None, "expires": 0}

FETCHERS = [
    ("Codeforces", codeforces.fetch_contests),
    ("AtCoder", atcoder.fetch_contests),
    ("LeetCode", leetcode.fetch_contests),
    ("CodeChef", codechef.fetch_contests),
    ("HackerEarth", hackereath.fetch_contests),
]


async def fetch_all():
    tasks = [fn() for _, fn in FETCHERS]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    contests = []
    for (name, _), r in zip(FETCHERS, results):
        if isinstance(r, Exception):
            logger.warning("%s fetcher failed: %s", name, r)
            continue
        contests.extend(r)

    contests.sort(key=lambda c: c["start_time"])
    return contests


@app.get("/contests.ics")
async def get_calendar():
    now = time.time()
    if not cache["data"] or cache["expires"] < now:
        cache["data"] = await fetch_all()
        cache["expires"] = now + CACHE_TTL

    ics = generate_ics(cache["data"])
    return Response(content=ics, media_type="text/calendar")


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/")
async def root():
    return {
        "message": "Contest Calendar API",
        "endpoint": "/contests.ics",
        "platforms": [name for name, _ in FETCHERS],
    }
