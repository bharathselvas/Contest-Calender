"""Contest fetchers for various competitive programming platforms."""

from .atcoder import fetch_contests as fetch_atcoder
from .codechef import fetch_contests as fetch_codechef
from .codeforces import fetch_contests as fetch_codeforces
from .hackereath import fetch_contests as fetch_hackerearth
from .leetcode import fetch_contests as fetch_leetcode

__all__ = [
    "fetch_atcoder",
    "fetch_codechef",
    "fetch_codeforces",
    "fetch_hackerearth",
    "fetch_leetcode",
]
