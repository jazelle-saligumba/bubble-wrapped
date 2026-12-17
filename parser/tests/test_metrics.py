import pytest
from metrics import daily_texts, most_texted, year_overview



def test_daily_texts(data, sample):
    rows = daily_texts(data)
    answers = sample.chat_answers

    assert max(rows, key=lambda row: row["count"]) == answers["busiestDay"]
    assert sum(row["count"] for row in rows) == answers["totals"]["total"]
    assert sum(row["count"] > 0 for row in rows) == answers["daysWithTexts"]
    assert len(rows) == 350  # Jan 1 to Dec 16, quiet days included

def test_year_overview(data, sample):
    assert year_overview(data) == {
        "texts": sample.chat_answers["totals"],
        "calls": sample.call_answers["calls"],
    }

def test_most_texted(data, sample):
    rows = most_texted(data)
    got = [
        {"name": data.people.name(row["personId"]), "sent": row["sent"], "received": row["received"]}
        for row in rows
    ]
    assert got == sample.chat_answers["mostTexted"]


def test_year_overview_empty(sample):
    from datetime import date

    empty = sample.load(start=date(2030, 1, 1), end=date(2030, 1, 2))  # a range with nothing in it
    assert year_overview(empty) == {
        "texts": {"total": 0, "sent": 0, "received": 0, "blue": 0, "green": 0},
        "calls": {"count": 0, "minutes": 0},
    }