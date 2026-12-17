"""The metrics. Each function takes the loaded Data and returns one piece of the stats
JSON, in the shape described in parser/schema.md.
"""

from collections import Counter
from datetime import timedelta

from core import Data


def daily_texts(data: Data) -> list[dict]:
    """Slide 4. A worked example to copy the pattern from."""
    if not data.texts:
        return []
    counts = Counter(text.when.date() for text in data.texts)
    day, last_day = data.texts[0].when.date(), data.texts[-1].when.date()
    rows = []
    while day <= last_day:
        rows.append({"date": day.isoformat(), "count": counts[day]})  # 0 on quiet days
        day += timedelta(days=1)
    return rows


def year_overview(data: Data) -> dict:
    """Slide 3. Jazelle's first metric: see "yearOverview" in schema.md.

    Useful: text.from_me, text.is_green, call.connected, call.seconds
    """
    raise NotImplementedError
