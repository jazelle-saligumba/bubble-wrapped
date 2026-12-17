import pytest
from metrics import daily_texts, year_overview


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
