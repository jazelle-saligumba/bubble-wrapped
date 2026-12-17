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
    """Slide 5. Return the totals for texts and calls."""
    total = len(data.texts)
    sent = sum(text.from_me for text in data.texts)
    received = total - sent
    green = sum(text.is_green for text in data.texts)
    blue = total - green

    connected = [call for call in data.calls if call.connected]
    total_seconds = sum(call.seconds for call in connected)
    minutes = round(total_seconds / 60)
    count = len(connected)
    return {
        "texts": {"total": total, "sent": sent, "received": received, "blue": blue, "green": green},
        "calls": {"count": count, "minutes": minutes},
    }

def most_texted(data: Data) -> list[dict]:
    sent = Counter()
    received = Counter()
    for text in data.texts:
        if not text.person:          # skip group chats and anything with no other person
            continue
        if text.from_me:
            sent[text.person] += 1
        else:
            received[text.person] += 1
    people = set(sent) | set(received)
    rows = [{"personId": p, "sent": sent[p], "received": received[p]} for p in people]
    # sort: biggest total (sent + received) first, ties by personId
    rows.sort(key=lambda row: (-(row["sent"] + row["received"]), row["personId"]))
    return rows[:10]