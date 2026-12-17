import sqlite3
from collections import Counter
from dataclasses import fields
from datetime import date

import pytest
from core import LAUGH_PATTERN, AddressBook, Text, decode_attributed_body, open_database, read_message
from make_sample_db import encode_attributed_body


@pytest.mark.parametrize("text", ["hi", "café ✨", "x" * 127, "x" * 128, "é" * 5000, ""])
def test_decodes_attributed_body(text):
    assert decode_attributed_body(encode_attributed_body(text)) == text


def test_decodes_the_longest_length_format():
    size = (70000).to_bytes(4, "little")
    assert decode_attributed_body(b"NSString-----\x82" + size + b"x" * 70000) == "x" * 70000


@pytest.mark.parametrize("blob", [None, b"", b"no marker here", b"NSString"])
def test_unreadable_body_does_not_crash(blob):
    assert not decode_attributed_body(blob)


@pytest.mark.parametrize("text", ["haha", "HAHAHAHA", "ha ha", "ha-ha", "lol", "lololol", "lolll", "lmaooo", "im 💀"])
def test_laughs(text):
    assert LAUGH_PATTERN.search(text)


@pytest.mark.parametrize("text", ["lollipop", "omaha", "ha", "aha", "that", "lola"])
def test_not_laughs(text):
    assert not LAUGH_PATTERN.search(text)


def test_contacts_join_every_handle_to_one_person(sample):
    handles = sample.chat_answers["handles"] | sample.call_answers["handles"]
    people = sample.load().people
    assert {a: people.name(people.person_id(a)) for a in handles} == handles
    assert people.person_id("+1 (555) 010-0002") == people.person_id("DANA@example.com")


def test_unknown_number_is_its_own_name():
    people = AddressBook()
    assert people.name(people.person_id("+15550109999")) == "+15550109999"
    assert people.person_id(None) is None


def test_only_real_texts_in_the_date_range(data, sample):
    assert len(data.texts) == sample.chat_answers["totals"]["total"]
    assert len(data.calls) == sample.call_answers["rowsIncludingMissed"]


def test_date_range_includes_both_ends(sample):
    one_day = sample.load(start=date(2026, 8, 14), end=date(2026, 8, 14))
    assert len(one_day.texts) == sample.chat_answers["busiestDay"]["count"]


def test_funny_reactions_and_tiktoks(data, sample):
    name = data.people.name
    groups = {row["group"]: row["people"] for row in sample.chat_answers["funnyByGroup"]}
    council = next(g for g in data.groups.values() if g.name == "Snack Council")
    funny = Counter(
        r.text.sender for r in data.reactions if r.is_funny and r.text.group == council.id
    )
    expected = {row["name"]: row["funnyReactions"] for row in groups["Snack Council"]}
    assert {"me" if p == "me" else name(p): n for p, n in funny.items()} == expected

    links = sum(text.tiktok_links for text in data.texts)
    assert links == sum(row["count"] for row in sample.chat_answers["tiktokSenders"])


def test_unnamed_group_is_labeled_by_its_members(data):
    assert "Moss, Cousin Beep" in {group.name for group in data.groups.values()}


def test_excluded_person_is_gone_everywhere(sample):
    data = sample.load(exclude=("moss",))
    moss = data.people.person_id("+15550100004")
    everyone = {t.sender for t in data.texts} | {t.person for t in data.texts}
    everyone |= {r.reactor for r in data.reactions} | {r.text.sender for r in data.reactions}
    everyone |= {c.person for c in data.calls}
    assert moss not in everyone
    assert not any("Moss" in group.name for group in data.groups.values())


def test_blocked_keyword_drops_the_text_and_its_reactions(sample, data):
    blocked = sample.load(blocked_keywords=("RACCOON",))
    assert len(blocked.texts) == len(data.texts) - 1
    assert len(blocked.reactions) == len(data.reactions) - 4


def test_words_are_not_kept_but_one_message_can_be_read(data, sample):
    assert not {"text", "body", "words"} & {field.name for field in fields(Text)}
    funny = Counter(r.text.guid for r in data.reactions if r.is_funny)
    guid, count = funny.most_common(1)[0]
    answer = sample.chat_answers["funniestMessage"]
    assert (read_message(sample.chat_db, guid), count) == (answer["text"], answer["funnyReactions"])


def test_files_open_read_only(tmp_path):
    path = tmp_path / "a file with spaces"
    with sqlite3.connect(path) as conn:
        conn.execute("CREATE TABLE t (x)")
    conn.close()
    with pytest.raises(sqlite3.OperationalError, match="readonly"):
        open_database(path).execute("INSERT INTO t VALUES (1)")
