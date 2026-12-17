"""Shared test setup. Everything is fake and built in memory; no files are opened."""

from datetime import date
from types import SimpleNamespace

import make_sample_calls
import make_sample_db
import pytest
from core import load


@pytest.fixture(scope="session")
def sample():
    """The fake inputs and their answer keys. sample.load() accepts load()'s options."""
    chat_db, chat_answers = make_sample_db.build()
    calls_db, contacts, call_answers = make_sample_calls.build()

    def load_sample(**options):
        options = {"start": date(2026, 1, 1), "end": date(2026, 12, 31), **options}
        return load(chat_db, calls_db, contacts, **options)

    return SimpleNamespace(
        chat_db=chat_db, chat_answers=chat_answers, call_answers=call_answers, load=load_sample
    )


@pytest.fixture(scope="session")
def data(sample):
    """All of fake 2026, with nobody excluded."""
    return sample.load()
