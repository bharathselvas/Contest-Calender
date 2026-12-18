"""Build a static contests.ics file (used by the update-ics workflow).

Usage: python scripts/build_ics.py OUTPUT_PATH
"""

import asyncio
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ics_generator import generate_ics  # noqa: E402
from main import fetch_all  # noqa: E402

logger = logging.getLogger("build_ics")


def main() -> int:
    if len(sys.argv) != 2:  # noqa: PLR2004
        logger.error("Usage: python scripts/build_ics.py OUTPUT_PATH")
        return 2
    contests = asyncio.run(fetch_all())
    if not contests:
        logger.error("No contests fetched; refusing to write an empty calendar")
        return 1
    out = Path(sys.argv[1])
    out.write_text(generate_ics(contests), encoding="utf-8", newline="")
    logger.warning("Wrote %d contests to %s", len(contests), out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
